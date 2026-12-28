[app]
p4a.branch = v2024.01.21
title = Mio Planner
package.name = mioplanner
package.domain = org.mio
source.dir = .
source.include_exts = py,html,png,json,txt
source.exclude_dirs = bin,.buildozer,.github
version = 2.0.0
requirements = python3,kivy==2.3.0,pyjnius,android
orientation = portrait
fullscreen = 0
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = False
android.permissions = INTERNET
android.window_soft_input_mode = adjustResize

[buildozer]
log_level = 2
warn_on_root = 1
