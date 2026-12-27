[Setup]
AppName=Moon Vault
AppVersion=1.8
DefaultDirName={localappdata}\Programs\MoonVault
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=MoonVault-Setup
SetupIconFile=moonvault.ico
UninstallDisplayIcon={app}\MoonVault.exe
CloseApplications=force

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktop"; Description: "Desktop-Verknüpfung / Desktop shortcut"
Name: "autostart"; Description: "Mit Windows starten / Start with Windows"; Flags: unchecked

[Files]
Source: "dist\MoonVault.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\Moon Vault"; Filename: "{app}\MoonVault.exe"
Name: "{userdesktop}\Moon Vault"; Filename: "{app}\MoonVault.exe"; Tasks: desktop
Name: "{userstartup}\Moon Vault"; Filename: "{app}\MoonVault.exe"; Parameters: "--hidden"; Tasks: autostart

[Run]
Filename: "{app}\MoonVault.exe"; Description: "Moon Vault starten / launch"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM MoonVault.exe /F"; Flags: runhidden; RunOnceId: "stop"
