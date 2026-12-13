from pathlib import Path
import json

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scatter import Scatter

LAYOUT = {}
REGISTRY = {}


def layout_path(app=None):
    if app is None:
        app = App.get_running_app()
    return Path(app.user_data_dir) / 'layout.json'


def load_layout(app=None):
    global LAYOUT
    try:
        p = layout_path(app)
        if p.exists():
            LAYOUT = json.loads(p.read_text())
    except Exception:
        LAYOUT = {}


def save_layout(app=None):
    try:
        p = layout_path(app)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(LAYOUT, indent=2))
    except Exception:
        pass


def export_layout(app=None):
    data = json.dumps(LAYOUT, indent=2)
    try:
        Clipboard.copy(data)
    except Exception:
        pass
    try:
        app = app or App.get_running_app()
        p = layout_path(app)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data)
    except Exception:
        pass
    return data


def rect_for(screen, block, default):
    entry = LAYOUT.get(screen, {}).get(block)
    if entry:
        d = dict(default)
        d.update(entry)
        return d
    return dict(default)


def register_blocks(screen, blocks):
    REGISTRY[screen] = list(blocks)


def _scale_font(font_size, k):
    if k == 1.0:
        return font_size
    if isinstance(font_size, (int, float)):
        return font_size * k
    s = str(font_size)
    num = ''
    for ch in s:
        if ch.isdigit() or ch == '.':
            num += ch
        else:
            break
    unit = s[len(num):] if num else 'sp'
    if not num:
        return font_size
    try:
        return f"{float(num) * k:.1f}{unit}"
    except Exception:
        return font_size


class Block(FloatLayout):
    def __init__(self, screen, block_id, rect, **kwargs):
        super().__init__(**kwargs)
        self.screen = screen
        self.block_id = block_id
        self.rect = {k: rect[k] for k in ('x', 'y', 'w', 'h')}
        self.text_scale = float(rect.get('text', 1.0))
        self.base_sizes = {}
        self.content = None
        self.scatter = None
        self.editing = False
        self._base_size = None

    def build(self, widget):
        self.content = widget
        self.base_sizes = {}
        def walk(wdg):
            fs = getattr(wdg, 'font_size', None)
            if fs is not None:
                self.base_sizes[wdg] = fs
            for c in wdg.children:
                walk(c)
        walk(widget)
        self.clear_widgets()
        self.add_widget(widget)
        Clock.schedule_once(lambda dt: self._apply(), 0)

    def on_parent(self, *args):
        if self.parent is not None:
            self.parent.bind(size=lambda *a: self._apply())
        Clock.schedule_once(lambda dt: self._apply(), 0)

    def _apply(self):
        if not self.content:
            return
        p = self.parent
        W, H = p.size if (p is not None and p.size and p.size[0]) else (Window.width, Window.height)
        self.pos = (self.rect['x'] * W, self.rect['y'] * H)
        self.size = (self.rect['w'] * W, self.rect['h'] * H)
        self.content.pos = (0, 0)
        self.content.size = self.size
        for wdg, base in self.base_sizes.items():
            try:
                wdg.font_size = _scale_font(base, self.text_scale)
            except Exception:
                pass

    def enter_edit(self):
        if self.editing:
            return
        self._apply()
        self._base_size = tuple(self.size)
        self.editing = True
        self.clear_widgets()
        sc = Scatter(do_rotation=False, do_translation=True, do_scale=True,
                     size_hint=(None, None), size=self.size, pos=self.pos)
        if self.content:
            self.content.pos = (0, 0)
            self.content.size = self.size
            sc.add_widget(self.content)
        self.add_widget(sc)
        self.scatter = sc

    def exit_edit(self):
        if not self.editing or self.scatter is None:
            return
        sc = self.scatter
        p = self.parent
        W, H = p.size if (p is not None and p.size and p.size[0]) else (Window.width, Window.height)
        base_w, base_h = self._base_size if self._base_size else (self.size[0], self.size[1])
        self.rect = {
            'x': sc.x / W if W else 0,
            'y': sc.y / H if H else 0,
            'w': (base_w * sc.scale) / W if W else 0,
            'h': (base_h * sc.scale) / H if H else 0,
        }
        self.text_scale = max(0.2, min(3.0, sc.scale))
        LAYOUT.setdefault(self.screen, {})[self.block_id] = dict(self.rect)
        LAYOUT[self.screen][self.block_id]['text'] = round(self.text_scale, 3)
        self.editing = False
        self.scatter = None
        self.clear_widgets()
        self.build(self.content)
