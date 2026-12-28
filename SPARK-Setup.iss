; Da salvare nella cartella SPARK (accanto a studio.py)

#define AppVersion "0.4.2"

[Setup]
AppId=SPARK-Language
AppName=SPARK
AppVersion={#AppVersion}
DefaultDirName={autopf}\SPARK
DefaultGroupName=SPARK
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesEnvironment=yes
SetupIconFile=spark.ico
UninstallDisplayIcon={app}\Studio\spark.ico
OutputDir=dist
OutputBaseFilename=SPARK-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes

[InstallDelete]
; Rimuove le librerie della versione precedente
Type: filesandordirs; Name: "{app}\Studio\_internal"

[Files]
Source: "dist\spark.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\SPARKStudio\*"; DestDir: "{app}\Studio"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "spark.ico"; DestDir: "{app}\Studio"; Flags: ignoreversion
Source: "C:\Program Files\SPARK\examples\*"; DestDir: "{app}\examples"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\SPARK Studio"; Filename: "{app}\Studio\SPARKStudio.exe"; IconFilename: "{app}\Studio\spark.ico"
Name: "{autodesktop}\SPARK Studio"; Filename: "{app}\Studio\SPARKStudio.exe"; IconFilename: "{app}\Studio\spark.ico"

[Registry]
; Aggiunge SPARK al PATH per usare il comando "spark"
Root: HKLM; Subkey: "SYSTEM\CurrentControlSet\Control\Session Manager\Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Check: NeedsAddPath

[Code]
function NeedsAddPath: Boolean;
var
  Paths: string;
begin
  if not RegQueryStringValue(HKLM,
    'SYSTEM\CurrentControlSet\Control\Session Manager\Environment',
    'Path', Paths) then
  begin
    Result := True;
    exit;
  end;

  Result := Pos(';' + Uppercase(ExpandConstant('{app}')) + ';',
    ';' + Uppercase(Paths) + ';') = 0;
end;
