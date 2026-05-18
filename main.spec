# -*- mode: python ; coding: utf-8 -*-
# 판매용 단일 EXE (onefile) 빌드 스펙.
#   - COLLECT 없이 EXE() 하나에 모든 바이너리/데이터 내장 → 파일 1개로 배포.
#   - selenium 4.x 의 Selenium Manager(selenium-manager.exe) 를 함께 번들해야
#     구매자 PC 에서 크롬 드라이버 자동 처리가 동작한다.

from PyInstaller.utils.hooks import collect_data_files

datas = [
    ('LoginUi2.ui', '.'),
    ('MainUi.ui', '.'),
    ('DeleteUi.ui', '.'),
    ('Setting.ui', '.'),
    ('SpoqaHanSansNeo_all/SpoqaHanSansNeo_OTF_original/*.otf', 'SpoqaHanSansNeo_OTF_original'),
    ('logo/*.png', 'logo'),
]
# Selenium Manager 실행파일 등 selenium 패키지 동봉 데이터 포함
datas += collect_data_files('selenium')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'pymongo', 'bson', 'dns', 'dns.resolver', 'dns.e164',
        'pymongo.srv_resolver', 'db_config',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='서이추봇',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['logo\\Last.png'],
)
