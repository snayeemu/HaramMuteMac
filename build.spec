# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from PyInstaller.utils.hooks import collect_all

block_cipher = None

# Collect everything from torch and torchaudio
torch_datas, torch_binaries, torch_hiddenimports = collect_all('torch')
torchaudio_datas, torchaudio_binaries, torchaudio_hiddenimports = collect_all('torchaudio')

a = Analysis(
    ['app/main.py'],
    pathex=[],
    binaries=torch_binaries + torchaudio_binaries,
    datas=[
        ('assets', 'assets'),
        ('torch_cache', 'torch_cache'),
    ] + torch_datas + torchaudio_datas,
    hiddenimports=[
        'certifi',
        'sounddevice',
    ] + torch_hiddenimports + torchaudio_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'nvidia',
        'nvidia.*',
        'torchvision',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='MusicMute',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='MusicMute',
)

app = BUNDLE(
    coll,
    name='MusicMute.app',
    icon='assets/icon.icns',
    bundle_identifier='com.harammute.macos',
    info_plist={
        'CFBundleDisplayName': 'MusicMute',
        'CFBundleName': 'MusicMute',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'LSMinimumSystemVersion': '13.0',
        'LSUIElement': True,
        'NSMicrophoneUsageDescription': 'MusicMute captures system audio through BlackHole virtual device.',
    },
)
