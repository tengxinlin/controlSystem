# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（onedir 模式）

产物：dist/ShipMonitor/
  ├─ ShipMonitor.exe      主程序
  ├─ config.json          首启由模板自动复制到这里，用户可编辑
  └─ test.db              部署时放在此处（不打进包，见 build 后说明）

注意：
1. test.db 体积约 244MB 且需要用户可写，坚决不打进包内；
2. map.html 等前端资源属于只读资源，随包进入 _internal（运行期 sys._MEIPASS）；
3. config.json 打包进去只作为"首启模板"，运行期 app_paths.seed_file 会复制到
   exe 同目录，之后的读写只发生在 exe 同目录。
"""

import os

PROJECT_DIR = SPECPATH

# ---------- 只读资源 ----------
DATA_FILES = [
    "map.html",
    "leaflet.css",
    "leaflet.js",
    "leaflet.js.map",
    "qwebchannel.js",
    "ShipManager.js",
    "ships.js",
    "logo.jpg",
    "led_down.png",
    "led_forbidden.png",
    "led_half.gif",
    "led_off.png",
    "led_up.png",
    # 首次运行模板：会被复制到 exe 同目录，供用户修改
    "config.json",
]

datas = [(os.path.join(PROJECT_DIR, name), ".") for name in DATA_FILES]

# ---------- 隐式导入 ----------
hiddenimports = [
    "PyQt5.QtWebEngineWidgets",
    "PyQt5.QtWebChannel",
    "PyQt5.QtMultimedia",
    "PyQt5.QtTextToSpeech",
    "paho.mqtt.client",
    "Crypto.Cipher.AES",
    "Crypto.Util.Padding",
    "sqlalchemy",
    "flask",
    "jinja2.ext",
    "numpy",
    "requests",
]

# ---------- 排除项 ----------
# 环境里同时装了 PyQt6，必须排除，否则会重复打包一套 Qt 运行时
excludes = [
    "PyQt6",
    "PyQt6.QtCore",
    "PyQt6.QtGui",
    "PyQt6.QtWidgets",
    "PyQt6.QtNetwork",
    "PyQt6.QtWebEngineWidgets",
    "PyQt6.QtWebEngineCore",
    "PyQt6.sip",
    "PySide2",
    "PySide6",
    "tkinter",
    "matplotlib",
    "pandas",
    "scipy",
    "IPython",
    "notebook",
    "pytest",
    # 项目内的独立示例代码，未参与主程序导入
    "ship",
]

a = Analysis(
    ["main_window.py"],
    pathex=[PROJECT_DIR],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ShipMonitor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(PROJECT_DIR, "app.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ShipMonitor",
)
