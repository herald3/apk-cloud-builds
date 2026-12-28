Mio Planner - Android 14+ (API 34) Kivy project
================================================
This is the final planner (same as the web version) inside a Kivy app.
The planner page is www/index.html; main.py shows it in an Android WebView.

Build the APK (Linux / WSL / Google Colab):
  pip install buildozer cython==0.29.36
  buildozer -v android debug
  -> APK appears in bin/   (install: adb install bin/*.apk)

No local machine? Upload this folder to a GitHub repo and run
Actions > "Build APK"; download the apk from the run's artifacts.

Notes
- minSdk = 34, so it installs on Android 14 or newer.
- Data is saved on the phone (private app storage).
- Back button closes popups; press it twice quickly to exit.
- Auto-translation of your own text in English mode needs Claude and works
  only in the Claude web version; in the app the interface itself is fully bilingual.
- Fonts load from Google Fonts when online; offline it uses system fonts.
