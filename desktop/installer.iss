; installer.iss — Inno Setup betigi -> Gokturk_Setup.exe (Göktürk)
; KUR.bat otomatik derler. Elle: ISCC.exe installer.iss
; Kurulum klasoru ve AppId eski Coode ile ayni kalir: guncelleme ustune kurulur, sohbetler korunur.

#define AppName "Göktürk"
#ifndef AppVersion
  #define AppVersion "4.0.10"
#endif
#define AppPublisher "Ahmet Selim Senturk"

[Setup]
AppId={{6C0DE372-C0DE-4A1B-9E37-C0DE00003720}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\Coode
UsePreviousAppDir=yes
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Gokturk_Setup_{#AppVersion}
SetupIconFile=coode.ico
UninstallDisplayIcon={app}\Gokturk.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaustune kisayol olustur"; GroupDescription: "Kisayollar:"

[InstallDelete]
; Eski Coode adli dosya ve kisayollar
Type: files; Name: "{app}\Coode.exe"
Type: files; Name: "{autoprograms}\Coode.lnk"
Type: files; Name: "{autodesktop}\Coode.lnk"

[Files]
Source: "dist\Gokturk\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\Gokturk.exe"; IconFilename: "{app}\Gokturk.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Gokturk.exe"; IconFilename: "{app}\Gokturk.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Gokturk.exe"; Description: "Göktürk'ü şimdi başlat"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Gokturk.exe"; Flags: nowait; Check: IsUpdate

[Code]
// Uygulama icinden sessiz guncellemede (/UPDATE=1) kurulum bitince Gokturk'u yeniden ac
function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:UPDATE|0}') = '1';
end;
