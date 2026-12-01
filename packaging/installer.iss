; Inno Setup 6 — Instalador do Fiscow para Windows (por usuário, sem exigir administrador).
; Inspirado na estrutura de empacotamento do projeto Desata.

#ifndef AppVersion
  #define AppVersion "0.3.6"
#endif
#ifndef AppName
  #define AppName "Fiscow"
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\Fiscow"
#endif
#ifndef AssetsDir
  #define AssetsDir "..\build\packaging_assets"
#endif

[Setup]
AppId={{8F9E2B6C-5C71-4A1E-9B42-F15C0B010001}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Fiscow Contributors (MIT)
AppPublisherURL=https://github.com/beckz-aguiar/fiscow
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#AppName}.exe
SetupIconFile={#AssetsDir}\fiscow.ico
WizardImageFile={#AssetsDir}\wizard-large.bmp
WizardSmallImageFile={#AssetsDir}\wizard-small.bmp
OutputDir=..\dist
OutputBaseFilename={#AppName}-{#AppVersion}-setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppName}.exe"
Name: "{group}\Guia do Usuário do {#AppName}"; Filename: "{app}\Guia do Usuario.pdf"; Check: FileExists(ExpandConstant('{app}\Guia do Usuario.pdf'))
Name: "{group}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppName}.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppName}.exe"; Description: "Abrir o {#AppName} agora"; Flags: nowait postinstall skipifsilent
