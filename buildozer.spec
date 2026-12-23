[app]
title = Medication Notebook
package.name = medreminder
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json,md
source.exclude_dirs = tests, tools, bin, .buildozer
version = 2.0
requirements = python3,kivy==2.3.0,pyjnius,android,plyer,arabic-reshaper,python-bidi==0.4.2,future,openssl,certifi,fake_kivy,playwright
orientation = all
icon.filename = %(source.dir)s/assets/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/assets/icon_foreground.png
icon.adaptive_background.filename = %(source.dir)s/assets/icon_background.png
presplash.filename = %(source.dir)s/assets/presplash.png
presplash.color = #F2F1EE
fullscreen = 0

android.permissions = android.permission.INTERNET,android.permission.POST_NOTIFICATIONS,android.permission.VIBRATE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a
android.enable_androidx = True
android.accept_sdk_license = True
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
