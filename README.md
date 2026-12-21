# WO Mic 邦邦版

**[下载 Windows x64 安装包](https://github.com/BokiYBB/WOMic-BangBang/releases/download/v0.1.0/WOMic-BangBang-Setup-v0.1.0.exe)** · [版本说明与校验文件](https://github.com/BokiYBB/WOMic-BangBang/releases/latest) · [反馈问题](https://github.com/BokiYBB/WOMic-BangBang/issues)

用 WO Mic BangBang 在 Windows 上连接手机、查看输入电平、调整麦克风音量和静音。关闭窗口后，WO Mic 邦邦版会留在系统托盘。

WO Mic 邦邦版是独立开发的第三方前端，与 WO Mic 官方无隶属关系。音频传输和虚拟麦克风仍由官方软件提供。安装包不含官方客户端、驱动或手机应用。

## 安装与连接

1. 准备 Windows 10 1809 或更新版本的 64 位系统。先安装 [WO Mic 官方客户端、驱动和手机应用](https://wolicheng.com/womic/)。
2. 从本项目的 [Releases](https://github.com/BokiYBB/WOMic-BangBang/releases/latest) 下载 **WOMic-BangBang-Setup-v0.1.0.exe**，运行并点击「安装」。无需安装 Python。安装程序会在当前用户的桌面和开始菜单创建快捷方式。
3. 让手机和电脑连接同一 Wi-Fi。在手机 WO Mic 中点 Start，把显示的 IPv4 地址填入 WO Mic 邦邦版，点「连接 Wi-Fi」。
4. 在通话或录音软件中选择 **WO Mic Device**。点「测试麦克风」并说话 5 秒，查看峰值。电平以满刻度为参考，正常情况下会显示负数。

找不到客户端时，可通过「设置 → 指定 WO Mic 客户端位置」选择本机官方安装目录里的 WOMicClient.exe。没有录音设备时请检查官方驱动是否正常启用。

## 日常使用

| 需求 | 操作 |
| --- | --- |
| 管理常用手机 | 在「我的手机」添加、改名或移除 IP，断开后可切换设备 |
| 登录后自动打开 | 在设置中勾选「登录 Windows 后打开 WO Mic 邦邦版」，自动连接手机另有独立开关 |
| 全局静音 | 在「设置 → 快捷操作」开启 Ctrl + Alt + F9 |
| 按住说话 | 在快捷操作里开启，按住 F8 开麦，松开或退出该模式后保持静音。F8 在其他应用中也会生效 |
| 试听和诊断 | 设置中可开启本地播放，建议戴耳机。网络测试测量 Ping 往返时间，音频延迟还受缓存影响 |
| 后台运行 | 点 × 收到托盘，点击托盘图标或重新运行可打开面板 |
| 停止传音 | 点「断开连接」或「断开连接并全部退出」。只退出 WO Mic 邦邦版会保留官方连接 |

设置中的设备名称、IP、外观和程序路径保存在当前用户的 Windows 注册表。电平测试不保存录音。音量和静音会同步至系统的 WO Mic 录音端点。

升级或卸载前请先在托盘退出 WO Mic 邦邦版。可以从 Windows「已安装的应用」卸载，个人设置会保留。卸载不会移除官方 WO Mic 和驱动。

## 兼容性和限制

- 主要验证环境是 Windows x64、中文版 WO Mic Client 和 Wi-Fi 手机。USB、蓝牙和 Wi-Fi 直连入口仍需更多设备验证。
- 控制台通过 Windows 窗口和菜单与官方客户端交互。官方版本或控件改变、两者权限不同，可能导致操作失败。建议均以普通用户身份运行。
- 安装包尚未进行代码签名。发布前可使用 PowerShell 的 Get-FileHash 比对 SHA-256 校验值。

## 开发与打包

使用 Windows x64、Python 3.13 和 Inno Setup 6。在项目根目录用 PowerShell 执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B WOMic-BangBang\check_panel.py
.\.venv\Scripts\python.exe WOMic-BangBang\panel.py
```

运行下面的命令生成安装包。若编译器未加入 PATH，可传入 -ISCC 参数指定 ISCC.exe。产物位于 release 目录。GitHub Actions 的 Build Windows installer 工作流也可手动触发，只生成构建产物。

```powershell
.\packaging\build.ps1 -Python .\.venv\Scripts\python.exe
```

安装版使用独立的 Qt 动态库。第三方许可文本和组件清单位于安装目录的 licenses 子目录。packaging 中的 LGPL 文本仅适用于相关第三方组件。
