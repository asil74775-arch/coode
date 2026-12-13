# coode.spec — PyInstaller tarifi (KUR.bat bunu kullanir)
# Elle: pyinstaller --noconfirm coode.spec  ->  dist\Gokturk\Gokturk.exe

a = Analysis(
    ["main.py"],
    pathex=["."],
    datas=[
        ("logo.png", "."),
        ("logo_dark.png", "."),
        ("logo_light.png", "."),
        ("coode.ico", "."),
        ("theme.json", "."),
    ],
    hiddenimports=["groq", "agent", "skills", "context", "fx", "code_agent", "kod_tools", "engine", "localfix", "dialogs", "pyautogui", "psutil", "pynvml", "speech", "reminders", "PySide6.QtTextToSpeech"],
    excludes=[
        "torch", "transformers", "peft", "bitsandbytes", "datasets", "deepspeed",
        "accelerate", "tensorflow", "jax", "diffusers", "faster_whisper", "vosk",
        "sounddevice", "playwright", "fastapi", "uvicorn", "tkinter",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Gokturk",
    icon="coode.ico",
    console=False,          # siyah CMD penceresi acilmasin
    upx=False,
)

coll = COLLECT(exe, a.binaries, a.datas, name="Gokturk", upx=False)
