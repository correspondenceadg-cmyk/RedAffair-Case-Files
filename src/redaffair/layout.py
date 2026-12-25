"""Block layout store shared by the debug layout editor and every screen.

Rect values are normalised to the screen (0..1, Kivy bottom-left origin):
x, y, w, h, plus a uniform scale factor s that scales fonts, fixed sizes,
padding and spacing inside the block.

Precedence: layout.json overrides (saved by the debug editor) > BAKED (the
coordinates exported from the editor and pasted in here) > block default.
"""

import json
from pathlib import Path

try:
    from kivy.app import App
    from kivy.uix.floatlayout import FloatLayout
    from kivy.uix.layout import Layout
    _HAS_KIVY = True
except Exception:  # allow pure-python use (tests) without kivy
    App = None
    FloatLayout = object
    Layout = ()
    _HAS_KIVY = False

# Layout coordinates exported from the debug editor get pasted here:
# page -> block -> {x, y, w, h, s}
BAKED = {}

LAYOUT = {}
REGISTRY = {}
_LOADED_FOR = None
_DEFAULTS = {'x': 0.0, 'y': 0.0, 'w': 1.0, 'h': 1.0, 's': 1.0}


def _layout_file(app=None):
    try:
        app = app or App.get_running_app()
    except Exception:
        app = None
    if app is None:
        return None
    return Path(app.user_data_dir) / 'layout.json'


def load_layout(app=None):
    global LAYOUT, _LOADED_FOR
    try:
        app = app or App.get_running_app()
    except Exception:
        app = None
    if app is None or _LOADED_FOR is app:
        return
    _LOADED_FOR = app
    try:
        p = _layout_file(app)
        if p is not None and p.exists():
            data = json.loads(p.read_text())
            if isinstance(data, dict):
                LAYOUT = data
    except Exception:
        LAYOUT = {}


def save_layout(app=None):
    try:
        app = app or App.get_running_app()
        p = _layout_file(app)
        if p is None:
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(LAYOUT, indent=2))
    except Exception:
        pass


def _clean_rect(rect, base=None):
    out = dict(base or _DEFAULTS)
    if isinstance(rect, dict):
        for key in ('x', 'y', 'w', 'h', 's'):
            val = rect.get(key)
            if isinstance(val, (int, float)):
                out[key] = float(val)
    out['w'] = max(0.02, out['w'])
    out['h'] = max(0.02, out['h'])
    out['s'] = max(0.2, min(4.0, out['s'] or 1.0))
    return out


def get_rect(page, block_id, default=None):
    base = _clean_rect(default)
    baked = BAKED.get(page, {}).get(block_id)
    if isinstance(baked, dict):
        base = _clean_rect(baked, base)
    override = LAYOUT.get(page, {}).get(block_id)
    if isinstance(override, dict):
        base = _clean_rect(override, base)
    return base


def set_rect(page, block_id, rect):
    LAYOUT.setdefault(page, {})[block_id] = _clean_rect(rect)
    seen = set()
    for blk in REGISTRY.get(page, {}).values():
        if id(blk) in seen:
            continue
        seen.add(id(blk))
        if blk.page == page and blk.block_id == block_id:
            blk.relayout()


def reset_page(page):
    LAYOUT.pop(page, None)
    seen = set()
    for blk in REGISTRY.get(page, {}).values():
        if id(blk) in seen:
            continue
        seen.add(id(blk))
        blk.relayout()


def reset_all():
    LAYOUT.clear()
    seen = set()
    for blocks in REGISTRY.values():
        for blk in blocks.values():
            if id(blk) in seen:
                continue
            seen.add(id(blk))
            blk.relayout()


def register(page, block_id, block):
    REGISTRY.setdefault(page, {})[block_id] = block


def blocks_for(page):
    return REGISTRY.get(page, {})


def scale_font(font_size, k):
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
    if not num:
        return font_size
    unit = s[len(num):] or 'sp'
    try:
        return f'{float(num) * k:.2f}{unit}'
    except Exception:
        return font_size


def _scale_metric(value, k):
    if isinstance(value, (int, float)):
        return value * k
    if isinstance(value, (list, tuple)):
        return [v * k if isinstance(v, (int, float)) else v for v in value]
    return value


if _HAS_KIVY:
    _BlockBase = FloatLayout
else:
    class _BlockBase:
        pass


class LayoutBlock(_BlockBase):
    """Positions/scales one block of UI according to the layout store."""

    def __init__(self, page, block_id, default=None, **kwargs):
        kwargs.setdefault('size_hint', (None, None))
        super().__init__(**kwargs)
        self.page = page
        self.block_id = block_id
        self.default = _clean_rect(default)
        self._content = None
        self._bases = {}
        self._last_k = None
        self._parent_bound = False

    def rect(self):
        return get_rect(self.page, self.block_id, self.default)

    def set_rect(self, rect):
        set_rect(self.page, self.block_id, rect)

    def set_page(self, page):
        if page == self.page:
            return
        self.page = page
        self.relayout()

    def on_parent(self, instance, parent):
        if parent is not None and not self._parent_bound:
            self._parent_bound = True
            parent.bind(size=self.relayout, pos=self.relayout)
        self.relayout()

    def set_content(self, widget):
        if self._content is not None:
            self.remove_widget(self._content)
        self._content = widget
        widget.size_hint = (1, 1)
        widget.pos_hint = {'x': 0, 'y': 0}
        widget.pos = (0, 0)
        self.add_widget(widget)
        self.refresh_bases()
        return widget

    def refresh_bases(self):
        if self._content is None:
            self._bases = {}
            return
        self._bases = self._collect_bases(self._content)
        self._last_k = None
        self._apply_scale()

    def _collect_bases(self, root):
        bases = {}
        stack = [root]
        while stack:
            wdg = stack.pop()
            entry = {}
            fs = getattr(wdg, 'font_size', None)
            if fs is not None:
                entry['font_size'] = fs
            if not isinstance(wdg, Layout):
                sh_y = getattr(wdg, 'size_hint_y', None)
                sh_x = getattr(wdg, 'size_hint_x', None)
                h = getattr(wdg, 'height', None)
                w = getattr(wdg, 'width', None)
                if sh_y in (None, 0) and isinstance(h, (int, float)):
                    entry['height'] = h
                if sh_x in (None, 0) and isinstance(w, (int, float)):
                    entry['width'] = w
            sp = getattr(wdg, 'spacing', None)
            if isinstance(sp, (int, float)):
                entry['spacing'] = sp
            if hasattr(wdg, 'padding'):
                pd = getattr(wdg, 'padding', None)
                if isinstance(pd, (int, float)):
                    entry['padding'] = pd
                elif isinstance(pd, (list, tuple)):
                    entry['padding'] = list(pd)
            if entry:
                bases[wdg] = entry
            stack.extend(list(wdg.children))
        return bases

    def _apply_scale(self):
        if self._content is None:
            return
        k = float(self.rect().get('s', 1.0) or 1.0)
        k = max(0.2, min(4.0, k))
        for wdg, entry in list(self._bases.items()):
            try:
                if 'font_size' in entry:
                    wdg.font_size = scale_font(entry['font_size'], k)
                if 'height' in entry:
                    wdg.height = entry['height'] * k
                if 'width' in entry:
                    wdg.width = entry['width'] * k
                if 'spacing' in entry:
                    wdg.spacing = entry['spacing'] * k
                if 'padding' in entry:
                    wdg.padding = _scale_metric(entry['padding'], k)
            except Exception:
                pass

    def relayout(self, *args):
        parent = self.parent
        if parent is None:
            return
        W, H = parent.width, parent.height
        if W <= 0 or H <= 0:
            return
        r = self.rect()
        w = max(1.0, r['w'] * W)
        h = max(1.0, r['h'] * H)
        self.size = (w, h)
        self.pos = (parent.x + r['x'] * W, parent.y + r['y'] * H)
        if self._content is not None:
            self._content.pos = (0, 0)
            self._content.size = (w, h)
        k = round(float(r.get('s', 1.0) or 1.0), 4)
        if k != self._last_k:
            self._last_k = k
            self._apply_scale()


def parse_export(text):
    """Turn exported coordinate lines into the BAKED dict shape."""
    out = {}
    for raw in text.splitlines():
        line = raw.split('#', 1)[0].strip()
        if not line or line.startswith('RACF LAYOUT'):
            continue
        parts = [p.strip() for p in line.split('|')]
        if len(parts) < 3:
            continue
        page, block = parts[0], parts[1]
        rect = {}
        toks = ' '.join(parts[2:]).replace('=', ' ').split()
        for i in range(0, len(toks) - 1, 2):
            key = toks[i]
            if key in ('x', 'y', 'w', 'h', 's', 'scale'):
                try:
                    rect['s' if key == 'scale' else key] = float(toks[i + 1])
                except ValueError:
                    pass
        if rect:
            out.setdefault(page, {})[block] = _clean_rect(rect)
    return out
