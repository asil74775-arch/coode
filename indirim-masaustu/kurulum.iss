; İndirim Botu - Windows kurulum sihirbazı (Inno Setup 6)
; Derleme: iscc /DSurum=1.1.0 kurulum.iss  (önce PyInstaller ile dist\IndirimBotu oluşturulur)

#ifndef Surum
  #define Surum "1.0.0"
#endif

[Setup]
AppId={{8F3C2A51-6B1E-4D7A-9C2E-5A1B7D4E9F10}
AppName=İndirim Botu
AppVersion={#Surum}
AppVerName=İndirim Botu {#Surum}
AppPublisher=İndirim Botu
AppPublisherURL=https://asil74775-arch.github.io/coode/indirim/
DefaultDirName={autopf}\İndirim Botu
DefaultGroupName=İndirim Botu
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=IndirimBotu-Kurulum
SetupIconFile=indirim.ico
UninstallDisplayIcon={app}\IndirimBotu.exe
UninstallDisplayName=İndirim Botu
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "masaustu"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Kısayollar:"

[Files]
Source: "dist\IndirimBotu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\İndirim Botu"; Filename: "{app}\IndirimBotu.exe"
Name: "{autodesktop}\İndirim Botu"; Filename: "{app}\IndirimBotu.exe"; Tasks: masaustu

[Run]
Filename: "{app}\IndirimBotu.exe"; Description: "İndirim Botu'nu başlat"; Flags: nowait postinstall skipifsilent

[Code]
const
  WV2 = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function WebView2Var: Boolean;
var
  s: String;
begin
  Result := RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\' + WV2, 'pv', s) and (s <> '') and (s <> '0.0.0.0');
  if not Result then
    Result := RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\' + WV2, 'pv', s) and (s <> '') and (s <> '0.0.0.0');
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  kod: Integer;
begin
  if (CurStep = ssPostInstall) and (not WizardSilent) and (not WebView2Var) then
    if MsgBox('Uygulamanın çalışması için Microsoft Edge WebView2 gerekiyor ve bu bilgisayarda bulunamadı.' + #13#10#13#10 +
              'İndirme sayfasını şimdi açayım mı?', mbConfirmation, MB_YESNO) = IDYES then
      ShellExec('open', 'https://go.microsoft.com/fwlink/p/?LinkId=2124703', '', '', SW_SHOWNORMAL, ewNoWait, kod);
end;
