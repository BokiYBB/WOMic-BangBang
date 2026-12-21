"""Windows interfaces used by WOMic-BangBang. Only target WO Mic capture endpoints."""
import ctypes as c
from pathlib import Path
import os
import subprocess
import winreg
import psutil
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

u = c.windll.user32


def client():
    h = u.FindWindowW("WO Mic Window Class", "WO Mic Client")
    if h:
        pid = c.c_ulong()
        u.GetWindowThreadProcessId(h, c.byref(pid))
        try:
            if psutil.Process(pid.value).name().lower() == "womicclient.exe":
                return h
        except psutil.Error:
            pass
    return 0


UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\WOMic"
PREFERENCES = r"Software\WOMic-BangBang\MicPanel"


def candidates():
    """Read client locations without executing any registry command."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PREFERENCES) as key:
            yield Path(winreg.QueryValueEx(key, "clientPath")[0])
    except (OSError, TypeError):
        pass
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive, UNINSTALL, 0, winreg.KEY_READ | view) as key:
                    for value in ("InstallLocation", "UninstallString"):
                        try:
                            raw = os.path.expandvars(winreg.QueryValueEx(key,value)[0]).strip()
                            if value == "InstallLocation":
                                folder = Path(raw.strip('"'))
                            else:
                                folder = Path(raw.split('"')[1] if raw.startswith('"') else raw).parent
                            yield folder / "WOMicClient.exe"
                        except (OSError, TypeError, AttributeError):
                            continue
            except OSError:
                continue
    for var in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432"):
        if os.getenv(var):
            for sub in ("WOMic", "WO Mic", r"WO Mic\WOMic"):
                yield Path(os.environ[var]) / sub / "WOMicClient.exe"


def locate():
    return next((p for p in candidates() if p.is_absolute() and p.drive.endswith(":")
                 and p.name.lower() == "womicclient.exe" and p.is_file()), None)


def launch():
    exe = locate()
    if not exe:
        raise FileNotFoundError("未找到官方 WO Mic Client，请先安装或选择 WOMicClient.exe。")
    start = subprocess.STARTUPINFO()
    start.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    start.wShowWindow = 0
    subprocess.Popen([str(exe)], cwd=str(exe.parent), startupinfo=start)


def message(h, msg, wp=0, lp=0):
    result = c.c_size_t()
    if not h or not u.SendMessageTimeoutW(h, msg, wp, lp, 2, 400, c.byref(result)):
        raise OSError("请在 WO Mic 窗口确认操作")
    return result.value


def caption(h):
    buf = c.create_unicode_buffer(256)
    message(h, 13, 256, buf)
    return buf.value.strip()


def status(h):
    if not h:
        return False, ""
    try:
        state = caption(u.FindWindowExW(h, 0, "msctls_statusbar32", None))
    except OSError:
        return None, ""
    if state.lower() not in ("已连接", "connected"):
        return (False if u.GetMenuState(u.GetSubMenu(u.GetMenu(h), 0), 211, 0) == 0 else None), ""
    pid = c.c_ulong()
    u.GetWindowThreadProcessId(h, c.byref(pid))
    try:
        peers = psutil.Process(pid.value).net_connections(kind="tcp")
        for conn in peers:
            if conn.status == "ESTABLISHED" and conn.raddr and not conn.raddr.ip.startswith('127.'):
                return True, conn.raddr.ip
    except psutil.Error:
        pass
    return True, ""


def command(h, connect):
    item = 211 if connect else 212
    menu = u.GetSubMenu(u.GetMenu(h), 0)
    if not u.IsWindowEnabled(h) or u.GetMenuState(menu, item, 0) & 3:
        raise OSError("请先处理 WO Mic 中的弹窗")
    if not u.PostMessageW(h, 0x111, item, 0):
        raise OSError("无法控制 WO Mic，请检查运行权限")


class Input:
    def __init__(self):
        self.device = next(d for d in AudioUtilities.GetAllDevices(data_flow=1, device_state=1)
                           if "wo mic" in (d.FriendlyName or "").lower())
        self.volume = self.device.EndpointVolume
        self.meter = self.device._dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None
                                               ).QueryInterface(IAudioMeterInformation)

# Track only windows on the verified client's UI thread. The hook runs in
# WOMic-BangBang's event loop, never inside the WO Mic process.
Event = c.WINFUNCTYPE(None, c.c_void_p, c.c_ulong, c.c_void_p, c.c_long,
                      c.c_long, c.c_ulong, c.c_ulong)
u.SetWinEventHook.restype = c.c_void_p
u.UnhookWinEvent.argtypes = [c.c_void_p]


def dialog_window(k):
    buf = c.create_unicode_buffer(64)
    u.GetClassNameW(k, buf, 64)
    return buf.value == "#32770"


def dialogs(h):
    found = []

    @c.WINFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p)
    def collect(k, _):
        if dialog_window(k) and u.GetAncestor(k, 3) == h:
            found.append(k)
        return 1

    if h:
        u.EnumThreadWindows(u.GetWindowThreadProcessId(h, None), collect, 0)
    return found


class Background:
    def __init__(self):
        self.h = self.hook = 0
        self.callback = Event(self.event)

    def event(self, hook, event, k, obj, child, thread, stamp):
        if obj or child or not k:
            return
        if k == self.h or (dialog_window(k) and u.GetAncestor(k, 3) == self.h):
            if k != self.h and event == 0x8000:
                u.SetWindowPos(k, 0, -30000, -30000, 0, 0, 0x4015)
            if event == 0x8002:
                u.ShowWindowAsync(k, 0)

    def watch(self, h):
        if self.h != h:
            if self.hook:
                u.UnhookWinEvent(self.hook)
            self.h = h
            self.hook = 0
            if h:
                thread = u.GetWindowThreadProcessId(h, None)
                if thread:
                    self.hook = u.SetWinEventHook(0x8000, 0x8002, None, self.callback,
                                                  0, thread, 0)
        if h and u.IsWindowVisible(h):
            u.ShowWindowAsync(h, 0)


def option(h, item):
    menu = u.GetSubMenu(u.GetMenu(h), 1)
    if item in (216, 219):
        menu = u.GetSubMenu(menu, 2)
    return u.GetMenuState(menu, item, 0)


def select_mode(d, mode):
    radio = u.GetDlgItem(d, mode)
    if not message(radio, 0xf0):
        message(radio, 0xf5)
    if not message(radio, 0xf0):
        raise OSError("无法选择连接方式")


def submit(d, mode, ip="", index=-1):
    select_mode(d, mode)
    if mode in (253, 254):
        edit = u.GetDlgItem(d, 250)
        if u.IsWindowEnabled(edit):
            message(edit, 12, 0, ip)
            if caption(edit) != ip:
                raise OSError("无法设置手机地址")
    if mode == 251:
        box = u.GetDlgItem(d, 276)
        if index < 0 or message(box, 0x14e, index) != index:
            raise OSError("请先在 Windows 中配对蓝牙手机")
        message(d, 273, 276 | (1 << 16), box)
    if not u.PostMessageW(d, 273, 1, u.GetDlgItem(d, 1)):
        raise OSError("未能提交连接请求")


def paired(d):
    select_mode(d, 251)
    box = u.GetDlgItem(d, 276)
    count = message(box, 0x146)
    names = []
    for i in range(min(count, 128)):
        size = message(box, 0x149, i)
        if size > 2048:
            break
        buf = c.create_unicode_buffer(size+1)
        message(box, 0x148, i, buf)
        names.append(buf.value)
    return names
