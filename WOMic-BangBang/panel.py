import sys
from comtypes import COMError
import math
import warnings
from ipaddress import IPv4Address
from time import monotonic
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QSettings
from PySide6.QtGui import (QPainter, QColor, QPen, QLinearGradient, QPainterPath,
                           QPixmap, QIcon, QFont)
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QVBoxLayout,
                               QHBoxLayout, QSlider, QLineEdit, QFrame)
from PySide6.QtWidgets import (QMenu, QSystemTrayIcon, QDialog, QDialogButtonBox,
                               QFormLayout, QSpinBox, QCheckBox, QInputDialog)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
import windows_audio as win
import login
from PySide6.QtWidgets import QMessageBox, QFileDialog
from pathlib import Path

warnings.filterwarnings("ignore", module="pycaw.*")


def logo():
    pix = QPixmap(256, 256)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(2,2)
    p.setPen(Qt.NoPen)
    bg = QLinearGradient(8, 6, 120, 120)
    bg.setColorAt(0, QColor("#2563ff"))
    bg.setColorAt(1, QColor("#6034d5"))
    p.setBrush(bg)
    p.drawRoundedRect(0, 0, 128, 128, 32, 32)
    p.setBrush(Qt.white)
    p.drawRoundedRect(46, 18, 36, 60, 18, 18)
    p.setPen(QPen(Qt.white, 7, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(33, 29, 62, 62, 0, -180*16)
    p.drawLine(64,91,64,105)
    p.drawLine(49,106,79,106)
    p.setPen(QPen(QColor("#83f6ff"), 6, Qt.SolidLine, Qt.RoundCap))
    for x,h in [(15,9),(26,21),(102,21),(113,9)]:
        p.drawLine(x,46-h//2,x,46+h//2)
    p.setPen(QPen(QColor("#4450eb"), 4, Qt.SolidLine, Qt.RoundCap))
    for y in (40,49,58):
        p.drawLine(58,y,70,y)
    p.end()
    return pix


class Banner(QWidget):
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        g = QLinearGradient(0, 0, w, 180)
        for pos, color in [(0, "#273dc6"), (.54, "#465bfa"), (1, "#8585ff")]:
            g.setColorAt(pos, QColor(color))
        mask = QPainterPath()
        mask.addRoundedRect(QRectF(self.rect()), 22, 22)
        p.fillPath(mask, g)
        p.setClipPath(mask)
        p.translate(w-150, 90)
        for i in range(40):
            path = QPainterPath(QPointF(-390, 135-i*1.45))
            path.cubicTo(-210, 135-i*2, -150, -110+i*5, -25, 8+i)
            path.cubicTo(60, 100-i*2, 95, -120+i*2, 200, -58+i*4)
            p.setPen(QPen(QColor(174, 239, 255, 100-i), 1))
            p.drawPath(path)
        shade = QLinearGradient(-320, 0, -65, 0)
        shade.setColorAt(0, QColor(47, 66, 215, 240))
        shade.setColorAt(1, QColor(47, 66, 215, 0))
        p.fillRect(QRectF(150-w, -90, w, 180), shade)
        p.translate(33, 0)
        p.rotate(16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(31, 33, 162, 100))
        p.drawRoundedRect(-29, -55, 68, 99, 34, 34)
        p.setPen(QPen(QColor("#bdeaff"), 8, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(-45, -43, 90, 90, 0, -180*16)
        p.drawLine(0, 48, 0, 65)
        p.drawLine(-18, 66, 18, 66)
        body = QLinearGradient(-32, -40, 33, 20)
        body.setColorAt(0, QColor("#ffffff"))
        body.setColorAt(.55, QColor("#e4faff"))
        body.setColorAt(1, QColor("#91c6ff"))
        p.setBrush(body)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(-32, -65, 64, 98, 32, 32)
        p.setBrush(QColor("#5264dc"))
        for i, size in enumerate([10, 22, 36, 18, 10]):
            p.drawRoundedRect(-22+i*10, -17-size//2, 5, size, 2.5, 2.5)
        p.end()


class Meter(QWidget):
    idle = "#e6eaf4"
    level = 0

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        step = self.width()/54
        for i in range(54):
            color = "#4961f4" if i < 42 else "#ef923d" if i < 50 else "#f05264"
            p.setBrush(QColor(color if i < round(self.level*54) else self.idle))
            p.drawRoundedRect(QRectF(i*step, 0, step-3, self.height()), 2, 2)
        p.end()


STYLE = """
QMenu {background:white;padding:5px;} QMenu::item {padding:8px 24px;} QMenu::item:selected {background:#e6ebfb;}
QWidget {color:#19213c; font:14px 'Microsoft YaHei UI';}
#root {background:#f3f5fc;}
#brand {font: bold 21px 'Microsoft YaHei UI';}
#muted {color:#67728b;font-size:13px;}
#hero {font-size:29px;font-weight:bold;color:white;}
#detail {color:#e5ebff;font:16px 'Segoe UI';}
#badge {background:rgba(16,24,116,90);border-radius:11px;color:white;font-size:13px;padding:4px 12px;}
#card {background:white;border:1px solid #e2e6f1;border-radius:20px;}
#heading {font-size:16px;font-weight:bold;}
#reading {color:#435be4;font: bold 15px 'Segoe UI';}
QPushButton {background:#e6ebfb;color:#3347b4;border:none;border-radius:11px;padding:10px 16px;font-weight:bold;}
QPushButton:hover {background:#d9e0ff;}
QPushButton:pressed {background:#c5d0ff;}
#link {background:transparent;color:#536181;font-weight:normal;padding:8px;}
#link:hover {background:#e4e9f8;color:#354ddb;}
#primary {background:#4058ef;color:white;font-size:15px;}
#primary:hover {background:#3047dc;}
#stop {background:white;color:#c03852;border:1px solid #f2ced7;}
#stop:hover, QPushButton:checked {background:#ffe6ea;color:#bd2543;}
QPushButton:disabled {background:#e8ebf4;color:#848fa9;}
QLineEdit {background:white;border:1px solid #d8deef;border-radius:11px;padding:9px 14px;font:17px 'Segoe UI';}
QLineEdit:focus {border-color:#415bfa;}
QSlider::groove:horizontal {height:6px;border-radius:3px;background:#e6eaf5;}
QSlider::sub-page:horizontal {background:#4960ed;border-radius:3px;}
QSlider::handle:horizontal {background:white;border:4px solid #435af0;width:11px;margin:-7px 0;border-radius:9px;}
"""


def label(layout, name, text=""):
    obj = QLabel(text, objectName=name)
    layout.addWidget(obj)
    return obj


def button(layout, name, text, action):
    obj = QPushButton(text, objectName=name)
    obj.setCursor(Qt.PointingHandCursor)
    obj.clicked.connect(action)
    layout.addWidget(obj)
    return obj


def row(parent):
    obj = QHBoxLayout()
    obj.setSpacing(12)
    parent.addLayout(obj)
    return obj


from features import Tools


class Panel(Tools, QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("WO Mic 邦邦版")
        self.setObjectName("root")
        self.setStyleSheet(STYLE)
        self.setWindowIcon(QIcon(logo()))
        self.setMinimumWidth(520)
        self.resize(550, 540)
        self.prefs = QSettings("WOMic-BangBang", "MicPanel")
        self.pending = self.audio = self.online = None
        self.retry = self.notice_until = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(16)
        header = row(root)
        mark = logo().scaled(108,108,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        mark.setDevicePixelRatio(3)
        label(header, "mark").setPixmap(mark)
        label(header, "brand", "WO Mic 邦邦版")
        header.addStretch()
        self.phones = button(header, "link", "我的手机  ▾", self.devices)
        self.options = button(header, "link", "设置  ▾", self.settings)
        art = Banner()
        art.setFixedHeight(180)
        root.addWidget(art)
        info = QVBoxLayout(art)
        info.setContentsMargins(26, 24, 26, 25)
        self.badge = label(info, "badge")
        info.setAlignment(self.badge, Qt.AlignLeft)
        info.addStretch()
        self.title = label(info, "hero")
        self.detail = label(info, "detail")
        card = QFrame(objectName="card")
        root.addWidget(card)
        panel = QVBoxLayout(card)
        panel.setContentsMargins(22, 18, 22, 18)
        panel.setSpacing(12)
        top = row(panel)
        label(top, "heading", "输入电平")
        top.addStretch()
        self.test = button(top,"link","测试麦克风",self.mic_test)
        self.db = label(top, "reading")
        self.meter = Meter()
        self.meter.setFixedHeight(27)
        panel.addWidget(self.meter)
        scale = row(panel)
        for text in ["−60", "−48", "−36", "−24", "−12", "0 dB"]:
            if scale.count():
                scale.addStretch()
            label(scale, "muted", text)
        controls = row(panel)
        label(controls, "heading", "音量")
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimumHeight(28)
        self.slider.setRange(0, 100)
        self.slider.setAccessibleName("WO Mic 输入音量")
        self.slider.valueChanged.connect(self.change_volume)
        controls.addWidget(self.slider, 1)
        self.percent = label(controls, "reading")
        self.percent.setFixedWidth(46)
        self.mute = button(controls, "mute", "静音", self.toggle)
        self.mute.setCheckable(True)
        self.mute.setFixedWidth(104)
        actions = row(root)
        self.ip = QLineEdit(self.prefs.value("phone", ""))
        self.ip.setPlaceholderText("手机 IPv4 地址")
        self.ip.returnPressed.connect(self.action)
        actions.addWidget(self.ip, 1)
        self.device = label(actions, "muted", "WO Mic Device")
        actions.addStretch()
        self.more = button(actions, "link", "其他方式", self.other)
        self.main = button(actions, "primary", "连接 Wi-Fi", self.action)
        self.main.setFixedSize(132, 44)
        self.note = label(root, "muted")
        self.note.setWordWrap(True)
        self.bg = win.Background()
        self.handling = False
        self.last_dialog = 0
        self.mode = self.prefs.value("mode", 253, type=int)
        self.target = self.ip.text()
        self.closing = False
        self.session_active = False
        self.title.setTextFormat(Qt.PlainText)
        self.note.setTextFormat(Qt.PlainText)
        self.init_tools(STYLE)
        self.setup_tray()
        self.poll()
        self.sample()
        self.timers = []
        for ms, fn in [(900,self.poll),(55,self.sample),(65,self.advance)]:
            timer = QTimer(self)
            timer.timeout.connect(fn)
            timer.start(ms)
            self.timers.append(timer)

    def notify(self, text):
        self.note.setText(text)
        self.note.setToolTip(text)
        self.notice_until = monotonic()+6

    def poll(self):
        h = win.client()
        self.bg.watch(h)
        if not h:
            self.session_active = False
        self.online, peer = win.status(h)
        if self.online and not self.session_active and not self.closing and self.pending != "stop":
            if peer and not self.pending and self.mode != 254:
                self.mode = 253
            self.prefs.setValue("mode", self.mode)
            self.target = peer or self.target
            self.session_active = True
        self.options.setEnabled(not self.pending and not self.closing)
        if peer and self.mode == 253 and self.prefs.value("phone") != peer:
            self.prefs.setValue("phone", peer)
        if peer and self.mode == 253:
            self.ip.setText(peer)
        if self.pending and self.online is self.goal:
            self.pending = None
        active = self.online is True
        self.badge.setText("●   已连接" if active else "○   未连接" if self.online is False else "◌   确认中")
        self.title.setText("手机麦克风" if active else "连接手机")
        mode = {251:"蓝牙",252:"USB",253:"Wi-Fi",254:"Wi-Fi 直连"}.get(self.mode,"WO Mic")
        self.detail.setText((mode + ("    /    "+peer if peer else "")) if active else "WO Mic   /   Wi-Fi")
        if not active:
            self.sample()
        self.ip.setVisible(not active)
        self.device.setVisible(active)
        self.more.setVisible(not active)
        self.main.setObjectName("stop" if active else "primary")
        self.main.style().polish(self.main)
        self.main.setText("请稍候…" if self.pending else "断开连接" if active else "连接 Wi-Fi")
        for widget in (self.main,self.more,self.ip):
            widget.setEnabled(not self.closing and not self.pending and self.online is not None)
        if monotonic() >= self.notice_until:
            self.note.setToolTip("")
            self.note.setText("关闭窗口后 WO Mic 邦邦版留在系统托盘，麦克风保持连接。" if active
                              else "在手机 WO Mic 中点 Start，再输入手机显示的 IP 地址。"
                              if self.online is False else "正在确认麦克风连接状态…")
        try:
            if self.audio is None and monotonic() >= self.retry:
                self.audio = win.Input()
            if self.audio:
                v = self.audio.volume
                if not self.slider.isSliderDown():
                    self.slider.blockSignals(True)
                    self.slider.setValue(round(v.GetMasterVolumeLevelScalar()*100))
                    self.slider.blockSignals(False)
                self.mute.setChecked(bool(v.GetMute()))
        except (OSError, COMError, StopIteration, AttributeError):
            self.lost()
        for obj in (self.slider,self.mute):
            obj.setEnabled(bool(self.audio))
        self.percent.setText(str(self.slider.value())+"%" if self.audio else "—")
        self.mute.setText("取消静音" if self.mute.isChecked() else "静音")

        self.update_tools(peer)

    def lost(self):
        self.ptt = False
        self.hot_timer.stop()
        self.audio = None
        self.retry = monotonic()+4
        self.notify("无法访问 WO Mic 录音设备，请检查驱动及设备状态。")

    def sample(self):
        try:
            peak = self.audio.meter.GetPeakValue() if self.audio and self.online else 0
        except (OSError, COMError):
            self.lost()
            peak = 0
        self.check_peak(peak)
        level = max(0, 1+math.log10(max(peak, .001))/3)
        self.meter.level = max(level, self.meter.level-.05) if self.online else 0
        self.db.setText("%.1f dB" % (60*(self.meter.level-1)) if self.meter.level else "−∞ dB")
        self.meter.update()

    def change_volume(self, val):
        if self.audio:
            try:
                self.audio.volume.SetMasterVolumeLevelScalar(val/100, None)
                self.percent.setText(str(val)+"%")
            except (OSError, COMError):
                self.lost()

    def toggle(self, checked):
        if self.audio:
            try:
                self.audio.volume.SetMute(int(checked), None)
            except (OSError, COMError):
                self.lost()
        self.poll()

    def setup_tray(self):
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip("WO Mic 邦邦版 · 手机麦克风")
        menu = QMenu(self)
        menu.addAction("打开 WO Mic 邦邦版", self.restore)
        menu.addAction("切换静音", self.quick_mute)
        menu.addAction("退出 WO Mic 邦邦版（保留麦克风连接）", self.quit_panel)
        menu.addAction("断开连接并全部退出", self.quit_all)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.restore()
                                    if reason == QSystemTrayIcon.Trigger else None)
        self.tray.show()

    def restore(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, e):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
            e.ignore()
        else:
            self.quit_panel()

    def quit_panel(self):
        if self.handling or self.pending:
            self.notify("请先完成当前操作")
            return
        if self.ptt:
            self.talk_mode(False)
        self.bg.watch(0)
        self.tray.hide()
        QApplication.quit()

    def quit_all(self):
        if self.pending or self.handling or self.closing:
            self.notify("请等待当前操作完成")
            return
        h = win.client()
        if not h:
            self.quit_panel()
            return
        self.closing = True
        self.exit_sent = False
        self.exit_deadline = monotonic()+8
        try:
            if win.status(h)[0]:
                win.command(h, False)
            self.finish_exit()
        except OSError as exc:
            self.closing = False
            self.notify(str(exc))

    def finish_exit(self):
        h = win.client()
        if not h:
            self.quit_panel()
            return
        if monotonic() > self.exit_deadline:
            self.closing = False
            self.restore()
            self.notify("后台未能正常退出，请稍后重试。")
            return
        if not self.exit_sent and win.u.IsWindowEnabled(h) and win.status(h)[0] is False:
            self.exit_sent = bool(win.u.PostMessageW(h,273,213,0))
        QTimer.singleShot(160,self.finish_exit)

    def change_login(self, checked):
        try:
            login.change(checked)
            self.notify("登录后自动打开 WO Mic 邦邦版" if checked else "已关闭登录启动")
        except OSError as exc:
            self.notify(str(exc))

    def guide(self):
        QMessageBox.information(self, "WO Mic 邦邦版 · 使用说明",
            "WO Mic BangBang  v0.1.0\n第三方增强客户端，与 WO Mic 官方无隶属关系。\n\n"
            "手机和电脑连接同一 Wi-Fi，在手机 WO Mic 里点 Start。"
            "在 WO Mic 邦邦版输入手机 IP，点连接。通话软件中选择 WO Mic Device。\n\n"
            "点 × 收到托盘。要停止传音，请点断开连接或选择全部退出。"
            "登录后只打开面板，不会自动连接手机。\n\n"
            "我的手机可以添加地址和改名。测试麦克风会检测 5 秒电平。设置中可以开启全局快捷键，按住说话模式关闭后仍保持静音。\n\n"
            "WO Mic 邦邦版使用本机 WO Mic Client 和驱动处理音频，请保留它们。")

    def settings(self):
        h = win.client()
        menu = QMenu(self)
        startup = menu.addAction("登录 Windows 后打开 WO Mic 邦邦版")
        startup.setCheckable(True)
        startup.setChecked(login.enabled())
        startup.triggered.connect(self.change_login)
        self.tools_menu(menu)
        menu.addSeparator()
        if h:
            for item, name in [(216,"异常断开时自动重连"), (215,"本地播放（建议戴耳机）"),
                               (219,"异常断开时闪烁提醒"), (218,"允许强制退出")]:
                state = win.option(h, item)
                a = menu.addAction(name)
                a.setCheckable(True)
                a.setChecked(bool(state & 8))
                a.setEnabled(not (state & 3))
                a.triggered.connect(lambda checked, n=item: self.set_option(h,n,checked))
            menu.addAction("高级设置", lambda: win.u.PostMessageW(h,273,217,0))
        else:
            menu.addAction("启动后台服务", self.start_service)
        menu.addSeparator()
        menu.addAction("指定 WO Mic 客户端位置", self.choose_client)
        menu.addAction("退出 WO Mic 邦邦版（保留麦克风连接）", self.quit_panel)
        menu.addAction("断开连接并全部退出", self.quit_all)
        menu.addSeparator()
        menu.addAction("关于与使用说明", self.guide)
        menu.exec(self.options.mapToGlobal(self.options.rect().bottomLeft()))

    def set_option(self,h,item,on):
        if not win.u.PostMessageW(h,273,item,0):
            self.notify("后台没有接受设置，请检查运行权限。")
            return
        def verify():
            state = win.option(h,item)
            if state == -1 or bool(state & 8) != on:
                self.notify("设置没有生效，请重新打开设置查看。")
            else:
                self.notify("已开启" if on else "已关闭")
        QTimer.singleShot(450,verify)

    def choose_client(self):
        selected, _ = QFileDialog.getOpenFileName(
            self,"选择官方 WO Mic Client","","WO Mic Client (WOMicClient.exe)")
        if not selected:
            return False
        path = Path(selected)
        if path.name.lower() != "womicclient.exe" or not path.is_file() or not path.drive.endswith(":"):
            self.notify("请选择本机的 WOMicClient.exe")
            return False
        self.prefs.setValue("clientPath",str(path))
        self.prefs.sync()
        self.notify("已保存客户端位置，下次启动后台时生效。")
        return True

    def start_service(self):
        try:
            try:
                win.launch()
            except FileNotFoundError:
                if not self.choose_client():
                    self.notify("需要安装 WO Mic Client 和驱动，可在设置中指定客户端位置。")
                    return False
                win.launch()
            return True
        except OSError as exc:
            self.notify(str(exc))
            return False

    def advanced(self, d):
        box = QDialog(self)
        box.setWindowTitle("WO Mic 邦邦版 · 高级设置")
        form = QFormLayout(box)
        fields = {}
        for key, title in [(260,"控制端口"), (261,"媒体端口"), (273,"缓存大小")]:
            field = QSpinBox()
            field.setRange(1 if key == 273 else 0, 10 if key == 273 else 65535)
            field.setValue(int(win.caption(win.u.GetDlgItem(d,key))))
            fields[key] = field
            form.addRow(title,field)
        debug = QCheckBox("调试模式")
        check = win.u.GetDlgItem(d,262)
        debug.setChecked(bool(win.message(check,0xf0)))
        form.addRow(debug)
        controls = QDialogButtonBox()
        controls.addButton("保存", QDialogButtonBox.AcceptRole)
        controls.addButton("取消", QDialogButtonBox.RejectRole)
        controls.accepted.connect(box.accept)
        controls.rejected.connect(box.reject)
        form.addRow(controls)
        if box.exec():
            for key, field in fields.items():
                edit = win.u.GetDlgItem(d,key)
                win.message(edit,12,0,str(field.value()))
                if win.caption(edit) != str(field.value()):
                    raise OSError("无法写入高级设置，请重试。")
            if debug.isChecked() != bool(win.message(check,0xf0)):
                win.message(check,0xf5)
            win.u.PostMessageW(d,273,1,0)
        else:
            win.u.PostMessageW(d,273,2,0)

    def handle_dialog(self, d):
        item = lambda n: win.u.GetDlgItem(d,n)
        if item(260):
            self.restore()
            self.advanced(d)
            return
        if item(253):
            if not self.pending and not self.closing and self.can_retry():
                self.goal = True
                self.pending = "fill"
            if self.pending != "fill":
                win.u.PostMessageW(d,273,2,0)
                return
            index = -1
            if self.mode == 251:
                names = win.paired(d)
                if not names:
                    raise OSError("请先在 Windows 中配对蓝牙手机")
                choice, ok = QInputDialog.getItem(self,"WO Mic 邦邦版","蓝牙设备",names,0,False)
                if not ok:
                    raise OSError("已取消蓝牙连接")
                index = names.index(choice)
            win.submit(d,self.mode,self.target,index)
            self.pending = "wait"
            self.deadline = monotonic()+12
            return
        text = win.caption(item(65535)) if item(65535) else win.caption(d)
        if item(6) and item(7):
            retry = "重新连接" in text or "reconnect" in text.lower()
            if retry and not self.closing and self.can_retry():
                self.goal = True
                self.pending = "fill"
                self.deadline = monotonic()+12
                win.u.PostMessageW(d,273,6,item(6))
                self.notify("连接中断，正在重新连接…")
                return
            if retry:
                self.session_active = False
            if retry and win.option(self.bg.h,219) & 8:
                QApplication.alert(self,5000)
            if retry or self.closing:
                answer = 6 if self.closing and not retry and "退出" in text else 7
            else:
                self.restore()
                answer = 6 if QMessageBox.question(self,"WO Mic 邦邦版",text) == QMessageBox.Yes else 7
            win.u.PostMessageW(d,273,answer,item(answer))
            if retry:
                text = "连接已中断，请点击连接重试。"
        elif item(1):
            win.u.PostMessageW(d,273,1,item(1))
        else:
            win.u.PostMessageW(d,16,0,0)
        self.pending = None
        self.notify(text)
        if not self.isVisible():
            self.tray.showMessage("WO Mic 邦邦版",text)

    def can_retry(self):
        state = win.option(self.bg.h,216)
        return (self.session_active and state != -1 and bool(state & 8) and self.mode != 251
                and (self.mode == 252 or bool(self.target)))

    def other(self):
        menu = QMenu(self)
        for name, mode in [("USB",252),("蓝牙",251),("Wi-Fi 直连",254)]:
            menu.addAction(name, lambda checked=False,m=mode: self.alternate(m))
        menu.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))

    def alternate(self, mode):
        self.target = ""
        if mode == 254:
            ip, ok = QInputDialog.getText(self,"WO Mic 邦邦版","Wi-Fi 直连地址",text="192.168.43.1")
            if not ok:
                return
            try:
                self.target = str(IPv4Address(ip.strip()))
            except ValueError:
                self.notify("请输入有效的 IPv4 地址")
                return
        self.mode = mode
        self.begin("connect")

    def action(self):
        if self.closing or self.online is None or self.pending:
            return
        if not self.online:
            try:
                self.target = str(IPv4Address(self.ip.text().strip()))
            except ValueError:
                self.notify("请输入正确的手机 IPv4 地址，例如 192.168.1.26。")
                self.ip.setFocus()
                return
        if not self.online:
            self.mode = 253
        self.begin("stop" if self.online else "connect")

    def begin(self, mode):
        if mode != "retry":
            self.session_active = False
            self.reconnect_at = self.attempts = 0
        self.goal = mode != "stop"
        self.pending = mode
        self.deadline = monotonic()+10
        if not win.client() and self.goal:
            self.handling = True
            try:
                if not self.start_service():
                    self.pending = None
                self.deadline = monotonic()+10
            finally:
                self.handling = False
        self.poll()
        self.advance()

    def advance(self):
        if self.handling:
            return
        h = self.bg.h
        if self.pending:
            h = win.client()
            self.bg.watch(h)
        if self.last_dialog and not win.u.IsWindow(self.last_dialog):
            self.last_dialog = 0
        if not h and not self.pending:
            return
        d = 0
        try:
            if h:
                for k in win.dialogs(h):
                    if win.u.IsWindowVisible(k):
                        win.u.ShowWindowAsync(k,0)
                    if k == self.last_dialog or not win.u.GetWindow(k, 5):
                        continue
                    d = self.last_dialog = k
                    self.handling = True
                    self.handle_dialog(k)
                    return
            if not self.pending:
                return
            if monotonic() > self.deadline:
                raise OSError("操作超时，请检查手机端是否已启动并处于同一网络。")
            if self.pending in ("wait","fill") or not h:
                return
            if self.goal and not win.u.GetMenu(h):
                return
            win.command(h, self.goal)
            self.pending = "fill" if self.goal else "wait"
        except (OSError, ValueError) as exc:
            if d:
                win.u.PostMessageW(d,273,2,0)
            self.pending = None
            self.notify(str(exc))
            self.poll()
        finally:
            self.handling = False


if __name__ == "__main__":
    app = QApplication(sys.argv)
    guard = QLocalServer()
    other = QLocalSocket()
    other.connectToServer("WOMic-BangBang")
    if other.waitForConnected(300):
        other.disconnectFromServer()
        sys.exit(0)
    guard.listen("WOMic-BangBang")
    app.setApplicationName("WOMic-BangBang")
    app.setApplicationDisplayName("WO Mic 邦邦版")
    login.migrate()
    panel = Panel()
    def activate():
        sock = guard.nextPendingConnection()
        if sock:
            sock.deleteLater()
        panel.restore()
    guard.newConnection.connect(activate)
    panel.show()
    sys.exit(app.exec())
