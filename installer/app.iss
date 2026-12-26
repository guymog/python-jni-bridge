; Packages build\stage (exe, JAR, DLL and private Java runtime). Run through VSCode task.
#define AppName "Python JNI Bridge App"
#define AppVersion "0.1.0"
#define AppExe "App.exe"

[Setup]
; Identifies the app for upgrades and uninstall. Never change it after the first release.
AppId={{352DCC29-FC63-48F8-B77A-9E2874C14C1A}
AppName={#AppName}
AppVersion={#AppVersion}
; Suggested install folder (which becomes {app} - {autopf} is the right Program Files folder for the type of install):
; Just me (default): "C:\Users\<name>\AppData\Local\Programs\<AppName>"
; All users (needs admin): "C:\Program Files\<AppName>"
DefaultDirName={autopf}\{#AppName}
; Name of the Start menu folder (which becomes {group})
DefaultGroupName={#AppName}
; Skip the page that asks the user to choose a Start menu folder
DisableProgramGroupPage=yes
; Per-user by default (no admin rights, the user may choose all users instead)
PrivilegesRequired=lowest
; Ask at the start whether to install for just this user or all users (all users needs admin)
PrivilegesRequiredOverridesAllowed=dialog
; Refuse to install on PCs that can't run 64-bit x64 programs
ArchitecturesAllowed=x64compatible
; Use the 64-bit locations (so an all-users install goes to Program Files, not Program Files (x86))
ArchitecturesInstallIn64BitMode=x64compatible
; Where the finished installer is saved, relative to .iss file
OutputDir=..\build\installer
; Installer file name (without .exe)
OutputBaseFilename=AppSetup
; Compression method (gives small files)
Compression=lzma2
; Compress all files together, not one by one (makes the installer smaller still)
SolidCompression=yes
; Use the newer look for the installer windows
WizardStyle=modern
; Icon shown beside the app in Windows' installed apps list (App.exe's own icon, from assets\app.ico)
UninstallDisplayIcon={app}\{#AppExe}
; Icon of the installer itself (AppSetup.exe), relative to the .iss file
SetupIconFile=..\assets\app.ico

[InstallDelete]
; Remove files from an older version that the new one no longer ships.
Type: filesandordirs; Name: "{app}\lib"
Type: filesandordirs; Name: "{app}\engine"
Type: filesandordirs; Name: "{app}\runtime"

[UninstallDelete]
; Also remove files created after installation (logs etc.), so the whole install folder goes.
Type: filesandordirs; Name: "{app}"
Type: filesandordirs; Name: "{group}"

[Files]
; Copy everything from build\stage into the install folder (DefaultDirName by default).
Source: "..\build\stage\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Start menu shortcuts (this section creates shortcuts, not icon images)
; WorkingDir: start the app in {app}, so files written to the current folder (such as Java crash logs) land there and are removed on uninstall
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
