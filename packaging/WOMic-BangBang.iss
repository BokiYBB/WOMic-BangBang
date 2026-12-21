#define AppVersion "0.1.0"
#ifndef Bundle
#define Bundle "..\dist\WOMic-BangBang"
#endif
[Setup]
AppId={{9FB4E6C5-44B2-47C7-997F-BC39E33F7C5C}
AppName=WO Mic 邦邦版
AppVersion={#AppVersion}
AppVerName=WO Mic 邦邦版 {#AppVersion}
VersionInfoVersion={#AppVersion}.0
DefaultDirName={localappdata}\Programs\WOMic-BangBang
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.17763
OutputDir=..\release
OutputBaseFilename=WOMic-BangBang-Setup-v{#AppVersion}
SetupIconFile=..\WOMic-BangBang\bangbang.ico
UninstallDisplayIcon={app}\WOMic-BangBang.exe
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=yes
DisableFinishedPage=yes
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
RestartApplications=no
CloseApplications=no

[Messages]
SetupWindowTitle=安装 %1
WizardReady=安装 WO Mic 邦邦版
ReadyLabel1=安装到当前 Windows 账户。需要已安装的 WO Mic Client 和虚拟麦克风驱动。
ReadyLabel2a=点击“安装”后将创建桌面和开始菜单快捷方式，并打开 WO Mic 邦邦版。升级前请先从托盘退出旧版。
ButtonInstall=安装(&I)
ButtonCancel=取消(&C)
WizardInstalling=正在安装 WO Mic 邦邦版
InstallingLabel=正在安装，请稍候。

[InstallDelete]
Type: files; Name: "{userdesktop}\Ripple.lnk"; Check: UpgradingLegacy
Type: files; Name: "{userprograms}\Ripple.lnk"; Check: UpgradingLegacy

Type: files; Name: "{app}\Ripple.exe"; Check: UpgradingLegacy

[Files]
Source: "{#Bundle}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LGPL-3.0-only.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\WO Mic 邦邦版"; Filename: "{app}\WOMic-BangBang.exe"
Name: "{userdesktop}\WO Mic 邦邦版"; Filename: "{app}\WOMic-BangBang.exe"

[Run]
Filename: "{app}\WOMic-BangBang.exe"; Description: "WO Mic 邦邦版"; Flags: nowait skipifsilent

[Code]
function UpgradingLegacy: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\Ripple.exe')) and
    RegKeyExists(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{9FB4E6C5-44B2-47C7-997F-BC39E33F7C5C}_is1');
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Value: String;
  Key: String;
begin
  if CurUninstallStep = usUninstall then begin
    Key := 'Software\Microsoft\Windows\CurrentVersion\Run';
    if RegQueryStringValue(HKCU, Key, 'WOMic-BangBang', Value) and
        (CompareText(Value, '"' + ExpandConstant('{app}\WOMic-BangBang.exe') + '"') = 0) then
      RegDeleteValue(HKCU, Key, 'WOMic-BangBang');
  end;
end;
