"""Optional controls for WO Mic BangBang."""
import ctypes
from ctypes import wintypes
import math
import os
from ipaddress import IPv4Address
from time import monotonic

from comtypes import COMError
from PySide6.QtCore import QProcess, QTimer, Qt
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QMessageBox
import windows_audio as win


def switch(menu, title, value, callback):
    action = menu.addAction(title)
    action.setCheckable(True)
    action.setChecked(value)
    action.triggered.connect(callback)
    return action


def dark_style(style):
    colors = {"#19213c":"#e6eaf9", "#f3f5fc":"#111522", "#67728b":"#abb6d1",
              "#435be4":"#a7baff", "#3347b4":"#cedaff", "#536181":"#bbc7e6",
              "#e6ebfb":"#303d60", "#e2e6f1":"#343d56", "#d9e0ff":"#445580",
              "#e4e9f8":"#243150", "#354ddb":"#cedaff", "#c03852":"#ff94a9",
              "#f2ced7":"#693e58", "#d8deef":"#48536e", "#e6eaf5":"#3c4560",
              "#e8ebf4":"#2b3042", "#c5d0ff":"#5466aa"}
    for old, new in colors.items():
        style = style.replace(old,new)
    return style.replace("background:white","background:#1d2335") + """
    QDialog, QMessageBox, QSpinBox, QComboBox {background:#1d2335;}
    QMenu::item:disabled {color:#8893ab;}
    """


class Tools:
    def init_tools(self, style):
        self.light_style = style
        self.apply_theme(self.pref("dark"))
        self.ptt = self.hot = False
        self.started = self.test_until = self.test_peak = 0
        self.reconnect_at = self.attempts = 0
        self.ping = QProcess(self)
        self.ping.finished.connect(self.ping_result)
        self.ping.errorOccurred.connect(lambda *_: self.notify("网络测试不可用"))
        self.hot_timer = QTimer(self)
        self.hot_timer.timeout.connect(self.press_to_talk)
        if self.pref("hotkey"):
            self.shortcut(True)
        if self.pref("autoWifi"):
            QTimer.singleShot(1500, self.auto_wifi)

    def pref(self, name):
        return self.prefs.value(name, False, type=bool)

    def apply_theme(self, dark):
        self.setStyleSheet(dark_style(self.light_style) if dark else self.light_style)
        self.meter.idle = "#39435b" if dark else "#e6eaf4"
        self.meter.update()
        self.prefs.setValue("dark", dark)

    def auto_wifi(self):
        saved = self.prefs.value("phone","")
        if (self.pref("autoWifi") and self.online is False and not self.pending
                and saved and saved == self.ip.text() and not self.ip.isModified()):
            self.action()

    def tools_menu(self, menu):
        switch(menu,"启动后连接上次的 Wi-Fi 手机",self.pref("autoWifi"),
               lambda on:self.prefs.setValue("autoWifi",on))
        switch(menu,"深色外观",self.pref("dark"),self.apply_theme)
        keys = menu.addMenu("快捷操作")
        switch(keys,"全局静音切换    Ctrl + Alt + F9",self.hot,self.shortcut)
        switch(keys,"按住 F8 说话（仅本次）",self.ptt,self.talk_mode).setEnabled(
            self.ptt or bool(self.audio and self.online))
        menu.addAction("测试手机网络延迟",self.network_test).setEnabled(
            bool(self.online and self.peer and not self.ping.state() == QProcess.Running))

    def shortcut(self, on):
        if on == self.hot:
            return
        if on:
            if not win.u.RegisterHotKey(int(self.winId()), 421, 0x4003, 0x78):
                self.notify("Ctrl + Alt + F9 已被占用，无法启用")
                self.prefs.setValue("hotkey", False)
                return
        else:
            win.u.UnregisterHotKey(int(self.winId()),421)
        self.hot = on
        self.prefs.setValue("hotkey",on)

    def nativeEvent(self, kind, message):
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == 0x312 and msg.wParam == 421:
            self.quick_mute()
            return True, 0
        return super().nativeEvent(kind,message)

    def quick_mute(self):
        if self.ptt:
            self.talk_mode(False)
            return
        if self.audio:
            try:
                self.toggle(not bool(self.audio.volume.GetMute()))
            except (OSError, COMError):
                self.lost()

    def talk_mode(self,on):
        if not self.audio:
            return
        if on:
            if QMessageBox.question(self,"按住说话",
                "启用后会立刻静音。按住 F8 临时开麦，松开后静音。关闭此模式后仍保持静音，需手动开麦。"
                "F8 在其他应用中也会生效。", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
        self.ptt = on
        self.hot_timer.stop()
        self.toggle(True)
        if on and self.audio and self.mute.isChecked():
            self.hot_timer.start(35)
        else:
            self.ptt = False

    def press_to_talk(self):
        if not self.ptt or not self.audio:
            return
        muted = not (self.online and win.u.GetAsyncKeyState(0x77) & 0x8000)
        try:
            if bool(self.audio.volume.GetMute()) != muted:
                self.toggle(muted)
        except (OSError,COMError):
            self.lost()

    def devices(self):
        menu = QMenu(self)
        current = self.ip.text().strip()
        for ip in sorted(self.prefs.value("phones",[],type=list)):
            name = self.prefs.value("names/"+ip,"")
            sub = menu.addMenu((name+"   " if name else "")+ip)
            sub.addAction("连接",lambda checked=False,x=ip:self.choose(x)).setEnabled(
                self.online is False and not self.pending)
            sub.addAction("改名",lambda checked=False,x=ip:self.rename(x))
            if not (self.online and ip == self.peer):
                sub.addAction("从列表移除",lambda checked=False,x=ip:self.forget(x))
        if not menu.isEmpty():
            menu.addSeparator()
        menu.addAction("添加手机",self.add_phone)
        if current and self.online and self.peer:
            menu.addAction("为当前手机改名",lambda:self.rename(self.peer))
        menu.exec(self.phones.mapToGlobal(self.phones.rect().bottomLeft()))

    def remember(self,ip):
        saved = self.prefs.value("phones",[],type=list)
        if ip not in saved:
            self.prefs.setValue("phones",saved+[ip])

    def choose(self,ip):
        if not self.online and not self.pending:
            self.ip.setText(ip)
            self.action()

    def rename(self,ip):
        key = "names/"+ip
        name, ok = QInputDialog.getText(self,"手机名称",ip,text=self.prefs.value(key,""))
        if ok:
            self.prefs.setValue(key,name.strip()[:24])
            self.poll()

    def forget(self,ip):
        self.prefs.setValue("phones",[x for x in self.prefs.value("phones",[],type=list) if x!=ip])
        self.prefs.remove("names/"+ip)
        if self.prefs.value("phone")==ip:
            self.prefs.remove("phone")
        if self.ip.text()==ip:
            self.ip.clear()

    def add_phone(self):
        ip,ok = QInputDialog.getText(self,"添加手机","手机 IPv4 地址",text="" if self.online else self.ip.text())
        if ok:
            try:
                ip = str(IPv4Address(ip.strip()))
            except ValueError:
                self.notify("手机 IP 地址无效")
                return
            self.remember(ip)
            if not self.online:
                self.ip.setText(ip)
            self.rename(ip)

    def network_test(self):
        try:
            ip = str(IPv4Address(self.peer))
        except ValueError:
            return
        self.notify("正在测试手机网络往返延迟…")
        self.ping.start(os.path.join(os.environ["SystemRoot"],"System32","PING.EXE"),
                        ["-4","-n","3","-w","900",ip])

    def ping_result(self,*_):
        import re
        data = bytes(self.ping.readAllStandardOutput())
        values = re.findall(rb"([0-9]+)\s*ms",data,re.I)
        if len(values)>=4 and b"TTL=" in data.upper():
            self.notify("手机网络平均往返延迟约 %s ms，音频还会受缓存影响。" % values[-1].decode())
        else:
            self.notify("手机未返回延迟数据，可能禁用了 Ping。")

    def mic_test(self):
        if self.test_until:
            self.test_until = 0
            self.test.setText("测试麦克风")
            self.notify("已取消测试")
        elif self.mute.isChecked():
            self.notify("请先取消静音再测试")
        else:
            self.test_peak = 0
            self.test_until = monotonic()+5
            self.test.setText("取消测试")
            self.notify("请正常说话 5 秒。只检测电平，不录音。")

    def check_peak(self,peak):
        if not self.test_until:
            return
        self.test_peak = max(self.test_peak,peak)
        if not self.online or not self.audio or self.mute.isChecked():
            self.test_until = 0
            self.test.setText("测试麦克风")
            self.notify("测试中断，请检查连接和静音状态。")
        elif monotonic() >= self.test_until:
            self.test_until = 0
            self.test.setText("测试麦克风")
            db = 20*math.log10(max(self.test_peak,0.00001))
            result = "信号较弱，请靠近手机" if db < -42 else "接近削波，建议降低音量" if db > -1 else "检测到声音"
            self.notify(f"{result}，5 秒内峰值 {db:.1f} dBFS。")

    def update_tools(self,peer):
        self.peer = peer
        if peer and self.mode == 253:
            self.remember(peer)
        if self.online:
            self.reconnect_at = self.attempts = 0
            if not self.started:
                self.started = monotonic()
            elapsed = int(monotonic()-self.started)
            self.device.setText(f"连接计时   {elapsed//3600:02d}:{elapsed//60%60:02d}:{elapsed%60:02d}")
            if peer:
                name = self.prefs.value("names/"+peer,"")
                if name:
                    self.title.setText(self.title.fontMetrics().elidedText(name,Qt.ElideRight,238))
        else:
            self.started = 0
        self.test.setEnabled(bool(self.online and self.audio))
        self.test.setText("取消测试" if self.test_until else "测试麦克风")
        if self.ptt:
            self.mute.setEnabled(False)
            self.mute.setText("按住 F8" if self.mute.isChecked() else "说话中")
        if hasattr(self,"tray"):
            self.tray.setToolTip("WO Mic 邦邦版 · "+("未连接" if not self.online else "已静音" if self.mute.isChecked() else "麦克风已连接"))
        if (self.online is False and self.session_active and not self.pending and
                not self.handling and not self.closing and self.can_retry()):
            if not self.reconnect_at:
                self.reconnect_at = monotonic()+3
            elif monotonic()>=self.reconnect_at and self.attempts < 3:
                self.attempts += 1
                self.reconnect_at = monotonic()+5
                self.notify(f"正在尝试重连（{self.attempts}/3）")
                QTimer.singleShot(0,self.retry_link)

    def retry_link(self):
        if self.online is False and self.can_retry() and not self.pending and not self.closing:
            self.begin("retry")
