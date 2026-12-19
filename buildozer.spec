[app]
title = Catatan Pengeluaran
package.name = catatanpengeluaran
package.domain = id.ac.kampus
source.dir = .
source.include_exts = py,png,kv,ttf
source.exclude_dirs = tools,.github,bin,.buildozer,__pycache__
version = 1.0.0

requirements = python3,kivy==2.3.0,sqlite3

icon.filename = %(source.dir)s/assets/icon.png
presplash.filename = %(source.dir)s/assets/presplash.png
android.presplash_color = #1B242A

orientation = portrait
fullscreen = 0

android.archs = arm64-v8a, armeabi-v7a
android.api = 34
android.minapi = 24
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
