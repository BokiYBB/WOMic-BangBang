"""Offline UI checks, with no control messages sent to WO Mic."""
from unittest.mock import patch, MagicMock
from panel import QApplication, Panel, win
from PySide6.QtCore import QSettings
from tempfile import TemporaryDirectory
sandbox = TemporaryDirectory()
settings = QSettings(sandbox.name+"/test.ini", QSettings.IniFormat)

app = QApplication([])
audio = MagicMock()
audio.volume.GetMute.return_value = 0
audio.volume.GetMasterVolumeLevelScalar.return_value = .64
audio.meter.GetPeakValue.return_value = .1
with patch("panel.QSettings",return_value=settings), patch.object(win, "client", return_value=123), patch.object(win, "Input", return_value=audio), \
     patch.object(win, "status", return_value=(False,"")) as status, \
     patch.object(win, "command") as command, patch.object(win, "submit") as fill, \
     patch.object(win, "Background"), patch.object(win, "u") as u, \
     patch.object(win, "dialogs", return_value=[]) as dialogs, patch.object(Panel, "setup_tray"):
    u.GetDlgItem.side_effect = lambda k,n: n if n==253 else 0
    panel = Panel()
    panel.ip.setText("invalid")
    panel.action()
    assert not panel.pending
    panel.ip.setText("192.168.1.10")
    panel.action()
    dialogs.return_value = [321]
    panel.advance()
    dialogs.return_value = []
    command.assert_called_once_with(123, True)
    fill.assert_called_once_with(321, 253, "192.168.1.10", -1)
    status.return_value = True, ""
    panel.poll()
    panel.sample()
    assert not panel.pending and panel.meter.level > 0
    panel.mute.click()
    audio.volume.SetMute.assert_called_once_with(1, None)
    panel.slider.setValue(40)
    audio.volume.SetMasterVolumeLevelScalar.assert_called_once_with(.4, None)
    panel.action()
    panel.advance()
    command.assert_called_with(123, False)
    status.return_value = False, ""
    panel.poll()
    assert not panel.pending and panel.meter.level == 0
    print("UI checks passed")
    panel.tray = MagicMock()
    u.GetDlgItem.side_effect = lambda k,n: n if n in (6,7,65535) else 0
    with patch.object(win, "option", return_value=8), patch.object(win, "caption", return_value="重新连接？"):
        assert not panel.can_retry()  # intentional disconnect
        status.return_value = True, ""
        panel.poll()
        status.return_value = False, ""
        panel.poll()
        panel.handle_dialog(400)
        u.PostMessageW.assert_called_with(400,273,6,6)
        assert panel.pending == "fill"
        u.GetDlgItem.side_effect = lambda k,n: n if n==253 else 0
        panel.handle_dialog(401)
        fill.assert_called_with(401,253,"192.168.1.10",-1)
        assert panel.pending == "wait"
    panel.pending = None
    with patch.object(win, "client", return_value=0), patch.object(win,"launch") as launch:
        panel.poll()
        assert not panel.can_retry()
        launch.assert_not_called()
        panel.action()
        launch.assert_called_once()
    print("Reconnect and manual login flow checks passed")
    panel.remember("192.168.1.22")
    panel.remember("192.168.1.22")
    assert settings.value("phones",[],type=list)==["192.168.1.22"]
    panel.forget("192.168.1.22")
    assert settings.value("phones",[],type=list)==[]
    status.return_value = True, "192.168.1.10"
    panel.poll()
    panel.mic_test()
    panel.test_until=1
    panel.sample()
    assert "dBFS" in panel.note.text()
    panel.apply_theme(True)
    assert panel.pref("dark")
    panel.ptt=True
    u.GetAsyncKeyState.return_value=0
    panel.press_to_talk()
    audio.volume.SetMute.assert_called_with(1,None)
    audio.volume.GetMute.return_value=1
    u.GetAsyncKeyState.return_value=0x8000
    panel.press_to_talk()
    audio.volume.SetMute.assert_called_with(0,None)
    panel.ptt=False
    print("Saved phones, theme, meter and push-to-talk checks passed")
    with patch.object(win, "candidates",return_value=iter([])):
        assert win.locate() is None
    from pathlib import Path
    exe = Path(sandbox.name)/"WOMicClient.exe"
    exe.touch()
    with patch.object(win, "candidates",return_value=iter([exe.with_name("other.exe"),exe])), patch.object(win.subprocess,"Popen") as start:
        win.launch()
        assert start.call_args.args[0]==[str(exe)]
    print("Client discovery checks passed")
