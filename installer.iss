; Inno Setup 6 script for Latoel Nexus
; Builds: dist\installer\LatoelNexusSetup.exe
;
; Installs per-user under {localappdata}\Latoel Nexus so config\, memory\,
; custom_logo.png, and holo_avatar.gif remain writable without admin rights.

#define MyAppName      "Latoel Nexus"
#define MyAppVersion   "1.0.0"
#define MyAppPublisher "Latoel Nexus"
#define MyAppExeName   "LatoelNexus.exe"

[Setup]
AppId={{8F6E3D2A-4B9C-4E15-9A7B-2C1D5E6F7A8B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist\installer
OutputBaseFilename=LatoelNexusSetup
SetupIconFile=assets\window_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat shortcut di Desktop"; GroupDescription: "Shortcut tambahan:"
Name: "startup"; Description: "Jalankan otomatis saat Windows mulai"; GroupDescription: "Opsi lain:"; Flags: unchecked

[Dirs]
Name: "{app}\assets"
Name: "{app}\config"
Name: "{app}\memory"
Name: "{app}\user_plugins"
Name: "{app}\whatsapp-bridge"
Name: "{app}\whatsapp-bridge\store"

[Files]
; PyInstaller onedir bundle (executable + _internal dependencies)
Source: "dist\LatoelNexus\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "*.log,*.tmp,*.bak,*.bak_*,*.broken-*,__pycache__\*,whatsapp-bridge\store\*"

; Explicitly ship user branding & hologram assets beside LatoelNexus.exe
; (BASE_DIR in gui/theme.py reads {app}\assets\)
Source: "assets\window_icon.ico"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "assets\window_icon.png"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "assets\custom_logo.png"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "assets\holo_avatar.gif"; DestDir: "{app}\assets"; Flags: ignoreversion

; Web dashboard static files beside executable
Source: "dashboard\static\*"; DestDir: "{app}\dashboard\static"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "*.log,*.tmp,*.bak,*.bak_*,*.broken-*"

; WhatsApp Bridge Go binary (bundled once beside executable; never copy local store\)
Source: "whatsapp-bridge\whatsapp-bridge.exe"; DestDir: "{app}\whatsapp-bridge"; Flags: ignoreversion skipifsourcedoesntexist

; Optional runtime folders beside executable (no personal api_keys.json, logs, caches, or backups)
Source: "locales\*"; DestDir: "{app}\locales"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist; Excludes: "*.log,*.tmp,*.bak,*.bak_*,*.broken-*,__pycache__\*"
Source: "plugins\*"; DestDir: "{app}\plugins"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist; Excludes: "*.log,*.tmp,*.bak,*.bak_*,*.broken-*,__pycache__\*"
Source: "skills\*"; DestDir: "{app}\skills"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist; Excludes: "*.log,*.tmp,*.bak,*.bak_*,*.broken-*,__pycache__\*"

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\window_icon.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\window_icon.ico"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\window_icon.ico"; Tasks: startup

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan {#MyAppName} sekarang"; Flags: nowait postinstall skipifsilent
