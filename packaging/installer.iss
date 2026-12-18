; teach-by-doing o'rnatuvchisi (Inno Setup 6)
; CI dan chaqiriladi: ISCC /DMyVersion=.. /DSourceDir=.. /DOutDir=.. /DIconFile=.. installer.iss

#ifndef MyVersion
  #define MyVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\teach-by-doing"
#endif
#ifndef OutDir
  #define OutDir "..\dist"
#endif
#ifndef IconFile
  #define IconFile "..\build\icon.ico"
#endif

[Setup]
AppId={{8B6C2E1A-5F3D-4C71-9A2E-7D4B1C0E9F21}
AppName=teach-by-doing
AppVersion={#MyVersion}
AppVerName=teach-by-doing {#MyVersion}
AppPublisher=teach-by-doing
; Admin huquqisiz, faqat joriy foydalanuvchi uchun
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\teach-by-doing
DisableProgramGroupPage=yes
DisableDirPage=auto
OutputDir={#OutDir}
OutputBaseFilename=teach-by-doing-{#MyVersion}-setup
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\teach-by-doing.exe
UninstallDisplayName=teach-by-doing
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Ish stolida yorliq yaratish"
Name: "autostart"; Description: "Windows yoqilganda avtomatik ishga tushirish"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\teach-by-doing"; Filename: "{app}\teach-by-doing.exe"
Name: "{autoprograms}\teach-by-doing yozuvlari"; Filename: "{userdocs}\teach-by-doing\sessions"
Name: "{autodesktop}\teach-by-doing"; Filename: "{app}\teach-by-doing.exe"; Tasks: desktopicon
Name: "{userstartup}\teach-by-doing"; Filename: "{app}\teach-by-doing.exe"; Tasks: autostart

[Dirs]
Name: "{userdocs}\teach-by-doing\sessions"; Flags: uninsneveruninstall

[Run]
Filename: "{app}\teach-by-doing.exe"; Description: "teach-by-doing ni hozir ishga tushirish"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM teach-by-doing.exe"; Flags: runhidden; RunOnceId: "KillApp"

[UninstallDelete]
Type: files; Name: "{app}\config.toml"

[Code]
// Yangilashda ishlab turgan nusxani yopamiz (fayllar band bo'lmasin)
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM teach-by-doing.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Result := '';
end;

// Birinchi o'rnatishda config.toml: yozuvlar "Hujjatlar\teach-by-doing\sessions" ga
procedure CurStepChanged(CurStep: TSetupStep);
var
  Cfg, Sess: String;
begin
  if CurStep = ssPostInstall then
  begin
    Cfg := ExpandConstant('{app}\config.toml');
    if not FileExists(Cfg) then
    begin
      Sess := ExpandConstant('{userdocs}\teach-by-doing\sessions');
      SaveStringToFile(Cfg,
        '# O''rnatuvchi yaratgan. Boshqa sozlamalar: config.example.toml' + #13#10 +
        'sessions_dir = ''' + Sess + '''' + #13#10, False);
    end;
  end;
end;
