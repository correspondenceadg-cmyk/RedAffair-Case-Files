"""Debug-only layout coordinate editor (overlay).

Opened from the CHEATS menu. Cycles every screen (all Workshop sections plus
every other screen), overlays the live blocks, lets you drag a block to move
it and pinch it to scale it, and exports every block's coordinates as text.
Coordinates are saved to <user_data_dir>/layout.json and applied live.
"""

import math

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, InstructionGroup, Line, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput

from ...layout import (blocks_for, get_rect, reset_page, save_layout)

try:
    from kivy.core.clipboard import Clipboard
except Exception:
    Clipboard = None

WORKSHOP_SECTIONS = ['home', 'cast', 'location', 'evidence', 'coercion',
                     'dialogue', 'events', 'meta', 'verify', 'import', 'notepad']

BLOCK_COLORS = {
    'rail': (0.35, 1.0, 0.45, 1.0),
    'section': (1.0, 0.3, 0.3, 1.0),
    'content': (1.0, 0.8, 0.2, 1.0),
}


def _fmt_line(page, block, r):
    return (f"{page} | {block} | x={r['x']:.4f} y={r['y']:.4f} "
            f"w={r['w']:.4f} h={r['h']:.4f} s={r['s']:.3f}")


class LayoutEditorOverlay(FloatLayout):
    def __init__(self, root, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, 1)
        self.root_widget = root
        self.sm = root.sm
        self.index = 0
        self._active = {}
        self._pinch = None
        self._redraw_ev = None
        self._prev_duration = None

        self.pages = self._build_pages()

        self._draw_group = InstructionGroup()
        self.canvas.add(self._draw_group)

        bar = BoxLayout(size_hint=(1, None), height=54,
                        pos_hint={'top': 0.965, 'x': 0}, spacing=2, padding=[4, 0, 4, 0])
        prevb = Button(text='<', font_size='20sp', size_hint_x=None, width=48)
        prevb.bind(on_press=self._prev)
        self.page_lbl = Label(text='', font_size='12sp', color=(1, 1, 1, 1))
        nextb = Button(text='>', font_size='20sp', size_hint_x=None, width=48)
        nextb.bind(on_press=self._next)
        copyb = Button(text='COPY', font_size='13sp', size_hint_x=None, width=76,
                       background_color=(0.0, 0.3, 0.35, 1), color=(1, 1, 1, 1))
        copyb.bind(on_press=self._copy_coords)
        expb = Button(text='VIEW', font_size='13sp', size_hint_x=None, width=68,
                      background_color=(0.35, 0, 0, 1), color=(1, 1, 1, 1))
        expb.bind(on_press=self._export)
        rstb = Button(text='RESET', font_size='12sp', size_hint_x=None, width=64)
        rstb.bind(on_press=self._reset)
        closeb = Button(text='X', font_size='18sp', size_hint_x=None, width=44)
        closeb.bind(on_press=self._close)
        for w in (prevb, self.page_lbl, nextb, copyb, expb, rstb, closeb):
            bar.add_widget(w)
        self.add_widget(bar)

        hint = Label(text='drag block = move   |   pinch block = scale',
                     font_size='11sp', color=(0.85, 0.85, 0.85, 0.9),
                     size_hint=(1, None), height=22, pos_hint={'y': 0.005})
        self.add_widget(hint)

    # -- pages -------------------------------------------------------------
    def _build_pages(self):
        pages = []
        ws = None
        try:
            ws = self.sm.get_screen('workshop')
        except Exception:
            ws = None
        if ws is not None:
            sections = [k for k, _ in getattr(ws, 'SECTIONS', [])] or WORKSHOP_SECTIONS
            for key in sections:
                pages.append('workshop.' + key)
        for name in self.sm.screen_names:
            if name in ('workshop', 'layoutdebug'):
                continue
            pages.append(name)
        return pages

    def _page(self):
        if not self.pages:
            return None
        return self.pages[self.index % len(self.pages)]

    def _blocks(self):
        page = self._page()
        if page is None:
            return []
        return list(blocks_for(page).items())

    def _wh(self):
        w, h = self.size
        if w <= 0 or h <= 0:
            w, h = Window.width, Window.height
        return max(1.0, float(w)), max(1.0, float(h))

    # -- lifecycle ---------------------------------------------------------
    def open(self):
        app = App.get_running_app()
        self._prev_duration = getattr(self.sm.transition, 'duration', None)
        try:
            self.sm.transition.duration = 0.02
        except Exception:
            pass
        if app is not None:
            app.layout_edit_mode = True
        if not self.pages:
            self.pages = self._build_pages()
        self._goto(0)
        self._redraw_ev = Clock.schedule_interval(self._redraw, 1 / 30.0)

    def _close(self, *a):
        self.close()

    def close(self):
        app = App.get_running_app()
        if self._redraw_ev is not None:
            try:
                self._redraw_ev.cancel()
            except Exception:
                pass
            self._redraw_ev = None
        save_layout()
        try:
            if self._prev_duration is not None:
                self.sm.transition.duration = self._prev_duration
        except Exception:
            pass
        if app is not None:
            app.layout_edit_mode = False
        try:
            self.sm.current = 'cheats'
        except Exception:
            pass
        rw = getattr(self, 'root_widget', None)
        if rw is not None and hasattr(rw, 'close_layout_editor'):
            rw.close_layout_editor()

    def _goto(self, i):
        if not self.pages:
            return
        self.index = i % len(self.pages)
        page = self.pages[self.index]
        try:
            if page.startswith('workshop.'):
                sec = page.split('.', 1)[1]
                ws = self.sm.get_screen('workshop')
                self.sm.current = 'workshop'
                ws._show_section(sec)
            else:
                self.sm.current = page
        except Exception:
            pass
        self.page_lbl.text = f'{self.index + 1}/{len(self.pages)}  {page}'
        self._active = {}
        self._pinch = None

    def _prev(self, *a):
        self._goto(self.index - 1)

    def _next(self, *a):
        self._goto(self.index + 1)

    # -- drawing -----------------------------------------------------------
    def _redraw(self, *a):
        g = self._draw_group
        g.clear()
        for bid, blk in self._blocks():
            col = BLOCK_COLORS.get(bid, (0.8, 0.8, 1.0, 1.0))
            g.add(Color(col[0], col[1], col[2], 0.12))
            g.add(Rectangle(pos=blk.pos, size=blk.size))
            g.add(Color(col[0], col[1], col[2], 0.95))
            g.add(Line(rectangle=(blk.x, blk.y, blk.width, blk.height), width=2))

    # -- touches -----------------------------------------------------------
    def _hit(self, pos):
        for bid, blk in reversed(self._blocks()):
            if blk.collide_point(*pos):
                return blk
        return None

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        blk = self._hit(touch.pos)
        if blk is None:
            return True
        if len(self._active.get(blk, [])) >= 2:
            return True
        touch.grab(self)
        self._active.setdefault(blk, []).append(touch)
        touch.ud['lb'] = blk
        touch.ud['lb_start_pos'] = (touch.x, touch.y)
        touch.ud['lb_start_rect'] = dict(blk.rect())
        ts = self._active[blk]
        if len(ts) == 2:
            self._start_pinch(blk, ts[0], ts[1])
        return True

    def _start_pinch(self, blk, t1, t2):
        r = blk.rect()
        W, H = self._wh()
        d = math.hypot(t1.x - t2.x, t1.y - t2.y)
        mx, my = (t1.x + t2.x) / 2.0, (t1.y + t2.y) / 2.0
        fx = ((mx / W) - r['x']) / max(r['w'], 1e-4)
        fy = ((my / H) - r['y']) / max(r['h'], 1e-4)
        self._pinch = {'blk': blk, 'd0': max(d, 1.0), 'r0': r,
                       'fx': fx, 'fy': fy, 'touches': (t1, t2)}

    def on_touch_move(self, touch):
        blk = touch.ud.get('lb')
        if blk is None:
            return super().on_touch_move(touch)
        W, H = self._wh()
        p = self._pinch
        if p is not None and p['blk'] is blk and touch in p['touches']:
            t1, t2 = p['touches']
            d = math.hypot(t1.x - t2.x, t1.y - t2.y)
            f = d / p['d0']
            r0 = p['r0']
            f = max(f, max(0.05 / max(r0['w'], 1e-4), 0.05 / max(r0['h'], 1e-4)))
            f = min(f, min(3.0 / max(r0['w'], 1e-4), 3.0 / max(r0['h'], 1e-4)))
            w = r0['w'] * f
            h = r0['h'] * f
            s = max(0.2, min(4.0, r0.get('s', 1.0) * f))
            mx, my = (t1.x + t2.x) / 2.0, (t1.y + t2.y) / 2.0
            x = mx / W - p['fx'] * w
            y = my / H - p['fy'] * h
            blk.set_rect({'x': x, 'y': y, 'w': w, 'h': h, 's': s})
        else:
            st = touch.ud['lb_start_rect']
            sx, sy = touch.ud['lb_start_pos']
            dx = (touch.x - sx) / W
            dy = (touch.y - sy) / H
            x = max(-st['w'] + 0.05, min(0.95, st['x'] + dx))
            y = max(-st['h'] + 0.05, min(0.95, st['y'] + dy))
            blk.set_rect({'x': x, 'y': y, 'w': st['w'], 'h': st['h'],
                          's': st.get('s', 1.0)})
        return True

    def on_touch_up(self, touch):
        blk = touch.ud.get('lb')
        if blk is None:
            return super().on_touch_up(touch)
        try:
            touch.ungrab(self)
        except Exception:
            pass
        ts = self._active.get(blk, [])
        if touch in ts:
            ts.remove(touch)
        if self._pinch is not None and self._pinch.get('blk') is blk:
            self._pinch = None
        if len(ts) == 1:
            t = ts[0]
            t.ud['lb_start_pos'] = (t.x, t.y)
            t.ud['lb_start_rect'] = dict(blk.rect())
        elif not ts:
            self._active.pop(blk, None)
        save_layout()
        return True

    # -- actions -----------------------------------------------------------
    def _reset(self, *a):
        page = self._page()
        if page is None:
            return
        if page.startswith('workshop.'):
            reset_page('workshop')
            reset_page(page)
        else:
            reset_page(page)
        save_layout()

    def _export_lines(self):
        W, H = self._wh()
        lines = [f'RACF LAYOUT 1 {int(W)}x{int(H)}']
        ws = None
        try:
            ws = self.sm.get_screen('workshop')
        except Exception:
            ws = None
        if ws is not None:
            rail_blk = blocks_for('workshop').get('rail')
            if rail_blk is not None:
                r = get_rect('workshop', 'rail', rail_blk.default)
                lines.append(_fmt_line('workshop', 'rail', r))
            sec_blk = None
            sections = [k for k, _ in getattr(ws, 'SECTIONS', [])] or WORKSHOP_SECTIONS
            for key in sections:
                page = 'workshop.' + key
                blk = blocks_for(page).get('section')
                if blk is None:
                    continue
                sec_blk = blk
                r = get_rect(page, 'section', blk.default)
                lines.append(_fmt_line(page, 'section', r))
            _ = sec_blk
        for name in self.sm.screen_names:
            if name in ('workshop', 'layoutdebug'):
                continue
            blocks = blocks_for(name)
            if not blocks:
                r = get_rect(name, 'content', {'x': 0.0, 'y': 0.0,
                                               'w': 1.0, 'h': 1.0, 's': 1.0})
                lines.append(_fmt_line(name, 'content', r))
                continue
            for bid, blk in blocks.items():
                r = get_rect(name, bid, blk.default)
                lines.append(_fmt_line(name, bid, r))
        return lines

    def _coords_text(self):
        save_layout()
        return '\n'.join(self._export_lines())

    def _copy_coords(self, instance=None):
        txt = self._coords_text()
        copied = False
        if Clipboard is not None:
            try:
                Clipboard.copy(txt)
                copied = True
            except Exception:
                pass
        if instance is not None:
            instance.text = 'COPIED' if copied else 'NO CLIP'
            Clock.schedule_once(lambda dt: setattr(instance, 'text', 'COPY'), 1.4)

    def _export(self, *a):
        txt = self._coords_text()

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
