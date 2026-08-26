; PHOENIX Converter - Inno Setup installer script
; Requires Inno Setup 6.x (https://jrsoftware.org/isinfo.php) running on Windows.
; NOT COMPILED/TESTED in this environment (no Windows/Inno Setup available here) -
; validate with a real "iscc phoenix_installer.iss" run before shipping.
;
; Expects the PyInstaller COLLECT output at ..\dist\PHOENIX_Converter\ to exist
; (run pyinstaller pyinstaller.spec first).

#define MyAppName "PHOENIX Converter"
#define MyAppVersion "1.0.0-RC1"
#define MyAppPublisher "Phoenix Development Team"
#define MyAppExeName "PHOENIX_Converter.exe"
#define MyAppSourceDir "..\dist\PHOENIX_Converter"

[Setup]
AppId={{B6C6E3F0-7C7E-4B7E-9B0E-6A6F4D5E1A11}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\PHOENIX Converter
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Per-user AppData (db/logs/temp/backups) is never touched by the installer;
; the app itself creates/uses %LOCALAPPDATA%\PHOENIX Converter at runtime.
OutputDir=output
OutputBaseFilename=PHOENIX_Converter_Setup_{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Upgrades: never touch user data. We only ever replace program files under
; {app}; the AppData folder used for db/logs/backups is outside {app} and is
; not managed by this installer, so upgrades preserve it automatically.
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Pulls in everything PyInstaller's COLLECT step produced, including the
; bundled ffmpeg\ subfolder - recursesubdirs ensures nothing is missed.
Source: "{#MyAppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Only remove program files under {app}. Deliberately does NOT touch
; %LOCALAPPDATA%\PHOENIX Converter (database, logs, backups, temp) so
; uninstall/reinstall never destroys conversion history or settings.
Type: filesandordirs; Name: "{app}"
