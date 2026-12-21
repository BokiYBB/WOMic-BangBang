"""Collect redistributable notices from the build environment."""
from importlib.metadata import distribution
from pathlib import Path
import shutil
import sys

out = Path(sys.argv[1]) / "licenses"
out.mkdir(exist_ok=True)
shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", out / "Python.txt")
notes = ["WO Mic BangBang · runtime components", "Python " + sys.version.split()[0]]
for name in ("psutil", "comtypes", "pycaw", "PyInstaller", "PySide6-Essentials", "shiboken6"):
    pkg = distribution(name)
    notes.append(f"{name} {pkg.version}   https://pypi.org/project/{name}/{pkg.version}/")
    if name not in ("PySide6-Essentials", "shiboken6"):
        entry = next(f for f in pkg.files if f.name.upper() in ("LICENSE", "LICENSE.TXT", "COPYING.TXT"))
        shutil.copyfile(pkg.locate_file(entry), out / (name+".txt"))
notes.extend(["Qt, PySide6 and Shiboken6: LGPL v3. The DLLs are in _internal.",
              "https://download.qt.io/official_releases/qt/6.12/6.12.0/submodules/",
              "https://code.qt.io/cgit/pyside/pyside-setup.git/?h=6.12.0",
              "WO Mic Client and its driver are not bundled."])
(out / "NOTICE.txt").write_text("\n".join(notes),encoding="utf-8")
