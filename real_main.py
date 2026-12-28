"""Mio Planner - Kivy shell for Android 14+.
The planner itself is the final web version (www/index.html), shown full-screen in
an Android WebView, so the app is identical to the web version (calendar, finance,
goals, challenges, Persian/English, Shamsi/Gregorian, dark mode ...).
Data is kept in the WebView's localStorage (private to the app)."""
import os
import time

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.widget import Widget
from kivy.utils import platform

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, "www", "index.html")

if platform == "android":
    from android.runnable import run_on_ui_thread
    from jnius import autoclass

    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    WebView = autoclass("android.webkit.WebView")
    WebViewClient = autoclass("android.webkit.WebViewClient")
    LayoutParams = autoclass("android.view.ViewGroup$LayoutParams")
    Color = autoclass("android.graphics.Color")
else:
    def run_on_ui_thread(f):
        return f


class MioApp(App):
    title = "Mio Planner"
    wv = None
    last_back = 0.0

    def build(self):
        Window.bind(on_keyboard=self.on_key)
        return Widget()

    def on_start(self):
        if platform == "android":
            self.create_webview()
        else:
            import webbrowser
            webbrowser.open("file://" + INDEX)

    @run_on_ui_thread
    def create_webview(self):
        act = PythonActivity.mActivity
        wv = WebView(act)
        s = wv.getSettings()
        s.setJavaScriptEnabled(True)
        s.setDomStorageEnabled(True)      # localStorage = saved data
        s.setAllowFileAccess(True)
        s.setBuiltInZoomControls(False)
        s.setSupportZoom(False)
        wv.setBackgroundColor(Color.parseColor("#f3f8f4"))
        wv.setWebViewClient(WebViewClient())
        act.addContentView(wv, LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT))
        wv.loadUrl("file://" + INDEX)
        self.wv = wv

    @run_on_ui_thread
    def send_escape(self):
        if self.wv:
            self.wv.evaluateJavascript(
                "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))", None)

    def on_key(self, window, key, *args):
        if key == 27:  # Android back button: close popups; press twice quickly to exit
            now = time.time()
            if now - self.last_back < 1.2:
                self.stop()
            else:
                self.send_escape()
            self.last_back = now
            return True
        return False

    def on_pause(self):
        return True


if __name__ == "__main__":
    MioApp().run()
