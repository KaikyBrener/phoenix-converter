; Instalador do PHOENIX Converter (Inno Setup 6).
;
; Gerado por scripts\build_windows.ps1 depois do PyInstaller, a partir de dist\PHOENIX_Converter\:
;   ISCC.exe /DAppVersion=2.0.0 [/DAppVersionLabel=2.0.0-rc.1] installer\phoenix_converter.iss
; Resultado: dist\installer\PHOENIX_Converter_Setup_<versão>.exe
;
; Instala por usuário, sem pedir administrador (a tela inicial deixa escolher "todos os usuários").
; Os dados do usuário (histórico, logs, backups) ficam em %LOCALAPPDATA%\PHOENIX Converter: o
; desinstalador pergunta se também devem ser apagados.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
; Versão exibida e usada no nome do arquivo; pode ter sufixo (2.0.0-rc.1). AppVersion é só numérica.
#ifndef AppVersionLabel
  #define AppVersionLabel AppVersion
#endif
#define AppName "PHOENIX Converter"
#define AppExe "PHOENIX_Converter.exe"
#define SourceDir "..\dist\PHOENIX_Converter"

[Setup]
; Nunca mude o AppId: é por ele que o Windows reconhece atualizações e a desinstalação
AppId={{C81FE026-F0D7-441A-9602-CE89790ADA44}
AppName={#AppName}
AppVersion={#AppVersionLabel}
AppVerName={#AppName} {#AppVersionLabel}
AppPublisher=Phoenix Development Team
AppPublisherURL=https://github.com/KaikyBrener/phoenix-converter
AppSupportURL=https://github.com/KaikyBrener/phoenix-converter/issues
AppUpdatesURL=https://github.com/KaikyBrener/phoenix-converter/releases
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dist\installer
OutputBaseFilename=PHOENIX_Converter_Setup_{#AppVersionLabel}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
LicenseFile=..\LICENSE
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
; Fecha o app aberto antes de atualizar ou desinstalar
CloseApplications=yes
RestartApplications=no
#if FileExists(AddBackslash(SourcePath) + "..\app\assets\icons\app.ico")
SetupIconFile=..\app\assets\icons\app.ico
#endif

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  DataFolderName = 'PHOENIX Converter';

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep <> usPostUninstall then
    Exit;
  DataDir := ExpandConstant('{localappdata}\' + DataFolderName);
  if not DirExists(DataDir) then
    Exit;
  { Silent uninstalls (e.g. an upgrade script) always keep the user's data }
  if UninstallSilent then
    Exit;
  if MsgBox('Deseja apagar também o histórico de conversões, os logs e os backups?' + #13#10 + #13#10 +
            DataDir + #13#10 + #13#10 +
            'Escolha "Não" para mantê-los (por exemplo, se for reinstalar o programa).',
            mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
  begin
    if not DelTree(DataDir, True, True, True) then
      MsgBox('Não foi possível apagar todos os arquivos de ' + DataDir + '.', mbError, MB_OK);
  end;
end;
