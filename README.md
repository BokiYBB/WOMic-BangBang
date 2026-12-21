# WO Mic 邦邦版

**[下载 Windows x64 安装包](https://github.com/BokiYBB/WOMic-BangBang/releases/download/v0.1.0/WOMic-BangBang-Setup-v0.1.0.exe)** · [更新记录](https://github.com/BokiYBB/WOMic-BangBang/releases) · [反馈问题](https://github.com/BokiYBB/WOMic-BangBang/issues)

同样连上手机，邦邦版可以直接看电平、调音量、点静音。

| WO Mic 原版 | WO Mic 邦邦版 |
| :---: | :---: |
| <img src="docs/wo-mic.png" width="560" alt="WO Mic 原版已连接，底部显示 Wi-Fi 状态"> | <img src="docs/bangbang.png" width="340" alt="邦邦版的实时电平、麦克风测试、音量和静音按钮"> |

## 怎么用

邦邦版是第三方前端，需要先装好 [WO Mic 官方客户端、驱动和手机 App](https://wolicheng.com/womic/)。

1. 手机和电脑连同一个 Wi-Fi，手机上点 **Start**。
2. 在邦邦版填入手机显示的 IP，点 **连接 Wi-Fi**。
3. 在通话软件里选 **WO Mic Device**。

在「设置 → 快捷操作」里可以开启 `Ctrl + Alt + F9` 切换静音，或按住 `F8` 说话。

<details>
<summary>从源码运行和打包</summary>

Windows x64、Python 3.13、Inno Setup 6。安装包未签名，主要测试了 Wi-Fi 连接。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B WOMic-BangBang\check_panel.py
.\.venv\Scripts\python.exe WOMic-BangBang\panel.py
.\packaging\build.ps1 -Python .\.venv\Scripts\python.exe
```

安装包生成在 `release/`，第三方组件的许可文本见安装目录下的 `licenses/`。

</details>
