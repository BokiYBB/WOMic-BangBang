from pathlib import Path
import os
# Run from WOMic-BangBang/. The installer uses loose DLLs. Keep a standalone build for local use.
a = Analysis(['panel.py'], excludes=['numpy', 'PySide6.QtWebEngineCore'])
pyz = PYZ(a.pure)
options = dict(console=False, upx=False, icon='bangbang.ico', version='version.txt')
app = EXE(pyz, a.scripts, [], exclude_binaries=True, name='WOMic-BangBang', **options)
bundle = COLLECT(app, a.binaries, a.datas, upx=False, name='WOMic-BangBang')
if os.environ.get('BANGBANG_PORTABLE') == '1':
    portable = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='WOMic-BangBang-Portable', **options)

