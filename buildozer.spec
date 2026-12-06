[app]
p4a.branch = v2024.01.21
title = Mio Planner
package.name = mioplanner
package.domain = org.mio
source.dir = .
source.include_exts = py,png,ttf,json,md
source.exclude_dirs = tests,bin,.buildozer
version = 1.0.0

# app icon (legacy + adaptive) and the native start-up screen shown before Python is ready
icon.filename = %(source.dir)s/assets/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/assets/icon_fg.png
icon.adaptive_background.filename = %(source.dir)s/assets/icon_bg.png
presplash.filename = %(source.dir)s/assets/icon.png
android.presplash_color = #FFFFFF

# python-bidi 0.4.2 is pure Python (newer versions need Rust and will not build for Android)
requirements = python3,kivy==2.3.0,arabic-reshaper,python-bidi==0.4.2,six,future

orientation = portrait
fullscreen = 0

# --- Android 14 (API 34) and above ---
android.api = 33
android.minapi = 24
# NDK r25b only knows API levels up to 33, so compile against 24; the app still installs only on Android 14+
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = False

# The app only uses its private storage, so it needs no permissions.
android.permissions =

[buildozer]
log_level = 2
warn_on_root = 1
