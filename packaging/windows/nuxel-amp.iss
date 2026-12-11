#ifndef Version
  #error Version is required
#endif
#ifndef BundleDir
  #error BundleDir is required
#endif
#ifndef OutDir
  #error OutDir is required
#endif
[Setup]
AppId={{E28F2E58-9E9B-4ED6-BCB2-52F3A8587547}
AppName=Nuxel Amp
AppVersion={#Version}
AppPublisher=Nuxel
DefaultDirName={autopf}\Nuxel Amp
DefaultGroupName=Nuxel Amp
OutputDir={#OutDir}
OutputBaseFilename=nuxel-amp-v{#Version}-windows-x64-setup
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Nuxel Amp.exe
CloseApplications=yes
#ifdef SignedBuild
SignTool=AmpSign
SignedUninstaller=yes
#endif
[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Nuxel Amp"; Filename: "{app}\Nuxel Amp.exe"
Name: "{autodesktop}\Nuxel Amp"; Filename: "{app}\Nuxel Amp.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
