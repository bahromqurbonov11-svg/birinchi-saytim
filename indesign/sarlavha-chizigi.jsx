// teach-by-doing: 3 ta sessiyada takrorlangan qo'l mehnatini avtomatlashtirish.
// Muammo: "Title" uslubidagi maqola sarlavhasi ostidagi chiziq (Абзацные линии / обводка)
// muallif ismi ustidan o'tib ketadi va har bir maqolada qo'lda tuzatiladi.
// Bu skript butun hujjatdagi "Title" abzaslaridan PASTKI chiziq va hoshiyani olib tashlaydi.
// Uslubning o'zi o'zgartirilmaydi. Hammasini bekor qilish: bitta Ctrl+Z.
#target indesign

var STYLE_NAME = "Title";

app.doScript(main, ScriptLanguage.JAVASCRIPT, undefined, UndoModes.ENTIRE_SCRIPT,
             "Sarlavha chizig'ini olib tashlash");

function findStyle(doc, name) {
    var all = doc.allParagraphStyles;
    for (var i = 0; i < all.length; i++) {
        if (all[i].name == name) return all[i];
    }
    return null;
}

function main() {
    if (app.documents.length == 0) { alert("Hujjat ochilmagan."); return; }
    var doc = app.activeDocument;
    var st = findStyle(doc, STYLE_NAME);
    if (st == null) { alert('"' + STYLE_NAME + '" abzas uslubi topilmadi.'); return; }

    var total = 0, changed = 0;
    var stories = doc.stories.everyItem().getElements();
    for (var i = 0; i < stories.length; i++) {
        var paras = stories[i].paragraphs.everyItem().getElements();
        for (var j = 0; j < paras.length; j++) {
            var p = paras[j];
            if (p.appliedParagraphStyle.id != st.id) continue;
            total++;
            var did = false;
            if (p.ruleBelow) { p.ruleBelow = false; did = true; }
            try { if (p.paragraphBorderOn) { p.paragraphBorderOn = false; did = true; } } catch (e) {}
            if (did) changed++;
        }
    }
    alert('"' + STYLE_NAME + '" sarlavhalari: ' + total + " ta.\n" +
          "Chizig'i olib tashlandi: " + changed + " ta.\n\nBekor qilish: Ctrl+Z (bir marta).");
}
