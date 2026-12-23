[Setup]
AppName=Dialogue Processor
AppVersion=0.1
PrivilegesRequired=lowest
DefaultDirName={autopf}\DialogueProcessor
OutputBaseFilename=DialogueProcessor_Setup
OutputDir=output
DiskSpanning=yes
ArchitecturesInstallIn64BitMode=x64compatible
[Files]
Source: "dist\DialogueProcessor\*"; DestDir: "{app}"; Flags: recursesubdirs
[Icons]
Name: "{autoprograms}\Dialogue Processor"; Filename: "{app}\DialogueProcessor.exe"
Name: "{autodesktop}\Dialogue Processor"; Filename: "{app}\DialogueProcessor.exe"
