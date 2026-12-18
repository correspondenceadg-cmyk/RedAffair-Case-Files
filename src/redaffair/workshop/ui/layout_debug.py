"""Debug-only layout coordinate editor.

Reachable only from the CHEATS menu. Cycle through the pages (all Workshop
sections plus every other screen), drag a block to move it, pinch to scale
it, then hit EXPORT for a plain-text dump of every block coordinate.
"""

import math

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

try:
    from kivy.core.clipboard import Clipboard
except Exception:
    Clipboard = None

WORKSHOP_SECTIONS = ['home', 'cast', 'location', 'evidence', 'coercion',
                     'dialogue', 'events', 'meta', 'verify', 'import', 'notepad']


class LayoutBlock(Widget):
    def __init__(self, key, text, **kwargs):
        super().__init__(**kwargs)
        self.key = key
        with self.canvas:
            Color(0.45, 0, 0, 0.35)
            self._rect = Rectangle(pos=self.pos, size=self.size)
            Color(1, 0.25, 0.25, 1)
            self._line = Line(rectangle=(self.x, self.y, self.width, self.height), width=1.5)
        self.lbl = Label(text=text, font_size='15sp', color=(1, 1, 1, 1),
                         halign='center', valign='middle')
        self.add_widget(self.lbl)
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rectangle = (self.x, self.y, self.width, self.height)
        self.lbl.pos = self.pos
        self.lbl.size = self.size
        self.lbl.text_size = (self.width, self.height)


class LayoutCanvas(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.blocks = {}
        self._touches = []

    def load(self, blocks):
        self.clear_widgets()
        self.blocks = {}
        self._touches = []
        for key, text, x, y, w, h in blocks:
            b = LayoutBlock(key, text, pos=(x, y), size=(w, h))
            b.base_w = w or 1.0
            self.add_widget(b)
            self.blocks[key] = b

    def _touches_for(self, key):
        return [t for t, k in self._touches if k == key]

    def on_touch_down(self, touch):
        b = None
        for blk in self.blocks.values():
            if blk.collide_point(*touch.pos):
                b = blk
                break
        if b is None:
            # allow a second finger landing anywhere to pinch the held block
            for t, k in self._touches:
                if k in self.blocks:
                    b = self.blocks[k]
                    break
        if b is None:
            return super().on_touch_down(touch)
        touch.grab(self)
        touch.ud['lb'] = b
        touch.ud['off'] = (touch.x - b.x, touch.y - b.y)
        self._touches.append((touch, b.key))
        b._pinch_d = None
        return True

    def on_touch_move(self, touch):
        b = touch.ud.get('lb')
        if b is None:
            return super().on_touch_move(touch)
        ts = self._touches_for(b.key)
        if len(ts) >= 2:
            t1, t2 = ts[0], ts[1]
            d = math.hypot(t1.x - t2.x, t1.y - t2.y)
            mx, my = (t1.x + t2.x) / 2.0, (t1.y + t2.y) / 2.0
            if not getattr(b, '_pinch_d', 0):
                b._pinch_d = d if d > 1 else 1.0
                b._pinch_size = (b.width, b.height)
                b._pinch_frac = ((mx - b.x) / max(1.0, b.width), (my - b.y) / max(1.0, b.height))
            else:
                f = d / b._pinch_d
                nw = max(40, b._pinch_size[0] * f)
                nh = max(40, b._pinch_size[1] * f)
                b.size = (nw, nh)
                b.pos = (mx - b._pinch_frac[0] * nw, my - b._pinch_frac[1] * nh)
        else:
            b.pos = (touch.x - touch.ud['off'][0], touch.y - touch.ud['off'][1])
        return True

    def on_touch_up(self, touch):
        b = touch.ud.get('lb')
        if b is not None:
            self._touches = [(t, k) for t, k in self._touches if t is not touch]
            rest = self._touches_for(b.key)
            b._pinch_d = None
            for t in rest:
                t.ud['off'] = (t.x - b.x, t.y - b.y)
            touch.ungrab(self)
            return True
        return super().on_touch_up(touch)


class LayoutDebugScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.index = 0
        self.store = {}
        self.pages = []
        self._inited = False

        root = FloatLayout()
        self.canvas_layout = LayoutCanvas(size_hint=(1, 1))
        root.add_widget(self.canvas_layout)

        bar = BoxLayout(size_hint=(1, None), height=64, pos_hint={'top': 1}, spacing=2)
        prevb = Button(text='<', font_size='22sp', size_hint_x=None, width=60)
        prevb.bind(on_press=self._prev)
        self.page_lbl = Label(text='', font_size='14sp', color=(1, 1, 1, 1))
        nextb = Button(text='>', font_size='22sp', size_hint_x=None, width=60)
        nextb.bind(on_press=self._next)
        expb = Button(text='EXPORT', font_size='15sp', size_hint_x=None, width=110,
                      background_color=(0.3, 0, 0, 1), color=(1, 1, 1, 1))
        expb.bind(on_press=self._export)
        closeb = Button(text='X', font_size='20sp', size_hint_x=None, width=52)
        closeb.bind(on_press=self._close)
        bar.add_widget(prevb)
        bar.add_widget(self.page_lbl)
        bar.add_widget(nextb)
        bar.add_widget(expb)
        bar.add_widget(closeb)
        root.add_widget(bar)

        self.add_widget(root)

    def _build_pages(self):
        sm = self.manager
        pages = []
        try:
            sm.get_screen('workshop')
            pages += ['workshop:' + k for k in WORKSHOP_SECTIONS]
        except Exception:
            pass
        for n in sm.screen_names:
            if n in ('splash', 'layoutdebug'):
                continue
            pages.append('screen:' + n)
        return pages

    def _init_defaults(self):
        sm = self.manager
        W, H = Window.width, Window.height
        for pid in self.pages:
            blocks = {}
            try:
                if pid.startswith('workshop:'):
                    ws = sm.get_screen('workshop')
                    rail = getattr(ws, 'rail', None)
                    content = getattr(ws, 'content', None)
                    if rail is not None:
                        blocks['rail'] = [rail.x, rail.y, rail.width, rail.height, 1.0]
                    if content is not None:
                        blocks['section'] = [content.x, content.y, content.width, content.height, 1.0]
                else:
                    scr = sm.get_screen(pid.split(':', 1)[1])
                    ch = scr.children[0] if scr.children else None
                    if ch is not None:
                        blocks['content'] = [ch.x, ch.y, ch.width, ch.height, 1.0]
                    else:
                        blocks['content'] = [0, 0, W, H, 1.0]
            except Exception:
                blocks['content'] = [0, 0, W, H, 1.0]
            self.store[pid] = blocks

    def on_enter(self):
        if not self._inited:
            self.pages = self._build_pages()
            self._init_defaults()
            self._inited = True
        self._show(self.index)

    def _save_current(self):
        if not self.pages:
            return
        pid = self.pages[self.index]
        for key, b in self.canvas_layout.blocks.items():
            scale = b.width / (getattr(b, 'base_w', b.width) or 1.0)
            self.store[pid][key] = [b.x, b.y, b.width, b.height, round(scale, 2)]

    def _show(self, i):
        if not self.pages:
            return
        self.index = i % len(self.pages)
        pid = self.pages[self.index]
        self.page_lbl.text = f'{self.index + 1}/{len(self.pages)} {pid}'
        items = []
        for key, v in self.store[pid].items():
            items.append((key, f'{pid}\n{key}', v[0], v[1], v[2], v[3]))
        self.canvas_layout.load(items)

    def _next(self, *a):
        self._save_current()
        self._show(self.index + 1)

    def _prev(self, *a):
        self._save_current()
        self._show(self.index - 1)

    def _close(self, *a):
        self.manager.current = 'cheats'

    def _export(self, *a):
        self._save_current()
        lines = [f'RACF LAYOUT {int(Window.width)}x{int(Window.height)}']
        for pid in self.pages:
            for key, v in self.store[pid].items():
                lines.append(f'{pid} | {key} | x={int(v[0])} y={int(v[1])} w={int(v[2])} h={int(v[3])} scale={v[4]:.2f}')
        txt = '\n'.join(lines)

        content = BoxLayout(orientation='vertical', padding=8, spacing=8)
        ti = TextInput(text=txt, multiline=True, readonly=True, font_size='11sp')
        content.add_widget(ti)
        row = BoxLayout(size_hint_y=None, height=56, spacing=8)
        copyb = Button(text='COPY ALL', font_size='16sp')
        closeb = Button(text='CLOSE', font_size='16sp')

        def do_copy(*a2):
            if Clipboard is not None:
                try:
                    Clipboard.copy(txt)
                except Exception:
                    pass

        pop = Popup(title='LAYOUT COORDS', content=content, size_hint=(0.97, 0.85))
        copyb.bind(on_press=do_copy)
        closeb.bind(on_press=pop.dismiss)
        row.add_widget(copyb)
        row.add_widget(closeb)
        content.add_widget(row)
        pop.open()
