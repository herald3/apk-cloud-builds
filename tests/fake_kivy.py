"""یک Kivy ساختگیِ آزادمنش، فقط برای اینکه کد ساخت رابط (بدون صفحه نمایش) اجرا شود و خطای پایتونی نشان دهد."""
import importlib.abc
import importlib.machinery
import sys
import types

_NUM = {'x', 'y', 'width', 'height', 'right', 'top', 'center_x', 'center_y', 'minimum_height',
        'minimum_width', 'scroll_x', 'scroll_y', 'opacity'}


class Any:
    def __init__(self, *a, **kw):
        self.children = []
        self.parent = None
        self.canvas = _Canvas()
        for k, v in kw.items():
            try:
                setattr(self, k, v)
            except Exception:
                pass
        if 'size' in kw:
            self.width, self.height = kw['size']
        if 'pos' in kw:
            self.x, self.y = kw['pos']

    def __getattr__(self, n):
        if n.startswith('__'):
            raise AttributeError(n)
        if n in _NUM:
            return 0
        if n in ('texture_size', 'size', 'pos', 'size_hint', 'text_size'):
            return (0, 0)
        if n == 'text':
            return ''
        return lambda *a, **k: _Ret()

    def bind(self, **kw):
        pass

    def add_widget(self, w, *a, **k):
        self.children.append(w)
        try:
            w.parent = self
        except Exception:
            pass

    def remove_widget(self, w):
        if w in self.children:
            self.children.remove(w)
        w.parent = None

    def clear_widgets(self, *a):
        self.children = []

    def collide_point(self, *a):
        return False

    def setter(self, n):
        return lambda *a: None

    def open(self, *a, **k):
        Window.children.append(self)

    def dismiss(self, *a, **k):
        if self in Window.children:
            Window.children.remove(self)

    def texture_update(self):
        pass


class _Ret(Any):
    def __call__(self, *a, **k):
        return _Ret()


class _Canvas:
    before = after = None

    def __init__(self):
        self.before = self
        self.after = self

    def clear(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _Window(Any):
    width, height = 360, 700
    children = []
    clearcolor = None
    softinput_mode = ''


Window = _Window()


class _CoreLabel:
    def __init__(self, **kw):
        self.kw = kw
        self.texture = None

    def get_extents(self, s):
        return (len(s) * 7, 14)

    def refresh(self):
        pass


def _prop(default=None, *a, **k):
    return default


class _Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path, target=None):
        if name == 'kivy' or name.startswith('kivy.'):
            return importlib.machinery.ModuleSpec(name, self, is_package=True)

    def create_module(self, spec):
        m = types.ModuleType(spec.name)
        m.__path__ = []
        return m

    def exec_module(self, module):
        n = module.__name__

        def getattr_(name):
            if name == 'Window':
                return Window
            if name == 'platform':
                return 'linux'
            if name in ('dp', 'sp'):
                return lambda v: v
            if name.endswith('Property'):
                return _prop
            if name == 'CoreLabel' or (n == 'kivy.core.text' and name == 'Label'):
                return _CoreLabel
            if name == 'Clock':
                return Any()
            if name == 'App':
                class App(Any):
                    user_data_dir = '/tmp/fake_app_data'
                return App
            return type(name, (Any,), {})
        module.__getattr__ = getattr_


def install():
    sys.meta_path.insert(0, _Finder())
