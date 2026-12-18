"""Hudud tanlab skrinshot: ekran "muzlaydi", xiralashadi, sichqoncha bilan to'rtburchak chiziladi.

- Sichqonchani bosib, tortib qo'yib yuborish -> shu hudud saqlanadi
- Bosib, tortmasdan qo'yib yuborish -> butun ekran
- Esc yoki o'ng tugma -> bekor qilish
"""
from __future__ import annotations

import queue
import threading
from typing import Callable

MIN_DRAG = 6  # piksel: bundan kichik tortish = oddiy bosish


def normalize_box(x0: int, y0: int, x1: int, y1: int, width: int, height: int) -> tuple[int, int, int, int] | None:
    """Ikki nuqtadan (chap, yuqori, o'ng, past) to'rtburchak; juda kichik bo'lsa None (= butun ekran)."""
    left, right = sorted((x0, x1))
    top, bottom = sorted((y0, y1))
    left, top = max(0, left), max(0, top)
    right, bottom = min(width, right), min(height, bottom)
    if right - left < MIN_DRAG or bottom - top < MIN_DRAG:
        return None
    return left, top, right, bottom


class UiThread:
    """Barcha Tk oynalari bitta alohida oqimda ishlaydi (Tk shuni talab qiladi)."""

    def __init__(self):
        self._q: queue.Queue = queue.Queue()
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._ready.wait(5)

    def _run(self):
        import tkinter as tk

        self.root = tk.Tk()
        self.root.title("teach-by-doing-ui")  # asosiy oyna bilan adashmasin (FindWindow)
        self.root.withdraw()
        self._ready.set()
        self.root.after(50, self._poll)
        self.root.mainloop()
        try:
            self.root.destroy()
        except Exception:  # noqa: BLE001
            pass

    def _poll(self):
        try:
            while True:
                fn = self._q.get_nowait()
                try:
                    fn()
                except Exception:  # noqa: BLE001
                    pass
        except queue.Empty:
            pass
        self.root.after(50, self._poll)

    def call(self, fn: Callable[[], None]) -> None:
        self._q.put(fn)

    def stop(self):
        self.call(self.root.quit)

    def select_region(self, image, origin: tuple[int, int], on_done: Callable[[object], None]) -> None:
        """image: PIL.Image (butun virtual ekran). on_done(box | None | "cancel").

        Oyna ochilmasa (xato bo'lsa) — butun ekran saqlanadi, dastur qotib qolmaydi.
        """
        def open_selector():
            try:
                _RegionSelector(self.root, image, origin, on_done)
            except Exception:  # noqa: BLE001
                threading.Thread(target=on_done, args=(None,), daemon=True).start()

        self.call(open_selector)


class _RegionSelector:
    def __init__(self, root, image, origin, on_done):
        import tkinter as tk

        from PIL import ImageEnhance, ImageTk

        self.image, self.on_done = image, on_done
        self.w, self.h = image.size
        self.top = tk.Toplevel(root)
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True)
        self.top.geometry(f"{self.w}x{self.h}+{origin[0]}+{origin[1]}")
        self.top.configure(cursor="crosshair")

        self._dim = ImageTk.PhotoImage(ImageEnhance.Brightness(image).enhance(0.55))
        self.canvas = tk.Canvas(self.top, width=self.w, height=self.h, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.canvas.create_image(0, 0, image=self._dim, anchor="nw")
        self._crop_img = None
        self._crop_item = self.canvas.create_image(0, 0, anchor="nw")
        self._rect = self.canvas.create_rectangle(0, 0, 0, 0, outline="#ff3b30", width=2)
        hint = self.canvas.create_text(
            self.w // 2, 34, fill="white", font=("Segoe UI", 12),
            text="Hududni belgilang  ·  bosish — butun ekran  ·  Esc — bekor",
        )
        x0, y0, x1, y1 = self.canvas.bbox(hint)
        bg = self.canvas.create_rectangle(x0 - 16, y0 - 8, x1 + 16, y1 + 8, fill="#1c1c1e", outline="")
        self.canvas.tag_lower(bg, hint)
        self.start = None
        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.canvas.bind("<ButtonPress-3>", lambda e: self._finish("cancel"))
        self.top.bind("<Escape>", lambda e: self._finish("cancel"))
        self.top.focus_force()
        self.top.grab_set()

    def _press(self, e):
        self.start = (e.x, e.y)

    def _drag(self, e):
        if not self.start:
            return
        from PIL import ImageTk

        box = normalize_box(*self.start, e.x, e.y, self.w, self.h)
        if box is None:
            return
        self.canvas.coords(self._rect, *box)
        self._crop_img = ImageTk.PhotoImage(self.image.crop(box))
        self.canvas.itemconfigure(self._crop_item, image=self._crop_img)
        self.canvas.coords(self._crop_item, box[0], box[1])

    def _release(self, e):
        if not self.start:
            return
        self._finish(normalize_box(*self.start, e.x, e.y, self.w, self.h))

    def _finish(self, result):
        try:
            self.top.grab_release()
            self.top.destroy()
        finally:
            threading.Thread(target=self.on_done, args=(result,), daemon=True).start()
