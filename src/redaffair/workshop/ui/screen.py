from pathlib import Path
import json

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.togglebutton import ToggleButton
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle

from ...case import load_case, Case, Suspect, Victim, Location, InvestigationItem, CoercionRule, SpecialEvent, DialogueNode
from ...case.location_sets import rooms_for, tags_for, areas_for, objects_for, SPOT_TYPES
from ...case.cast import LEGACY, EXTENDED
from ..verifier import verify_gates, validate_import
from ...layout import Block, rect_for, register_blocks

FONT_PATH = str(Path(__file__).resolve().parents[2] / 'fonts' / 'veteran_typewriter.ttf')


def _font():
    return FONT_PATH if Path(FONT_PATH).exists() else 'Roboto'


def _top_gap():
    try:
        return int(Window.height * 0.03)
    except Exception:
        return 24


BLURBS = {
    'home': 'Overview of the case. Save your draft from here.',
    'cast': 'Choose Established for a pre-made suspect or Custom to author one. 10 primaries max; walk-ons do not count.',
    'location': 'Define rooms and the areas/objects inside them. These feed the Room -> Spot Type -> Spot chain in Evidence.',
    'evidence': 'Clues and evidence: where they are found (Room -> Spot Type -> Spot) and who they implicate or exonerate.',
    'coercion': 'SUSPECT = who. TRIGGER = how. EFFECT = what it reveals.',
    'dialogue': 'Conversation nodes by category. Speaker, target, and text.',
    'events': 'Special events that fire on a trigger. Free or scripted.',
    'meta': 'Case identity, location set, victim, and required incriminating count.',
    'verify': 'Run the six gates. All must pass to save a verified case.',
    'import': 'Paste a case JSON and validate it against the gates.',
    'notepad': 'Preview of how clues and evidence will read in the notepad.',
}

POOL = {}
POOL.update(LEGACY)
POOL.update(EXTENDED)
POOL_ENTRIES = sorted(((k, v) for k, v in POOL.items()), key=lambda kv: kv[1].get('name', ''))


def _spot_options(case, room, st):
    if st == 'character':
        return [s.name for s in case.suspects.values()]
    if st == 'object':
        loc = case.locations.get(room)
        if loc is not None and loc.objects:
            return list(loc.objects)
        return objects_for(room)
    if st == 'area':
        loc = case.locations.get(room)
        if loc is not None and loc.areas:
            return list(loc.areas)
        return areas_for(room)
    return []


class WorkshopScreen(Screen):
    SECTIONS = [
        ('home', 'HOME'),
        ('cast', 'CAST'),
        ('location', 'LOCATION'),
        ('evidence', 'EVIDENCE'),
        ('coercion', 'COERCION'),
        ('dialogue', 'DIALOGUE'),
        ('events', 'EVENTS'),
        ('meta', 'META'),
        ('verify', 'VERIFY'),
        ('import', 'IMPORT'),
        ('notepad', 'NOTEPAD'),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._font = _font()
        self.case = self._load_or_create_case()
        self.auto_save_enabled = True
        self.auto_save_timer = Clock.schedule_interval(self._auto_save, 120)

        root = FloatLayout()
        with root.canvas.before:
            Color(0, 0, 0, 1)
            self.bg_rect = Rectangle(size=root.size, pos=root.pos)
        root.bind(size=self._update_bg, pos=self._update_bg)

        self.rail_block = Block('workshop', 'rail', rect_for('workshop', 'rail', {'x': 0.0, 'y': 0.0, 'w': 0.22, 'h': 1.0, 'text': 1.0}))
        rail = BoxLayout(orientation='vertical', size_hint=(1, 1), padding=[8, int(50 + _top_gap()), 8, 10], spacing=6)
        with rail.canvas.before:
            Color(0.04, 0.04, 0.04, 1)
            self.rail_bg = Rectangle(size=rail.size, pos=rail.pos)
        rail.bind(size=self._update_rail_bg, pos=self._update_rail_bg)
        title = Label(text='WORKSHOP', font_name=self._font, font_size='20sp', color=(1, 0, 0, 1), size_hint_y=None, height=52, halign='center')
        title.bind(size=lambda i, s: setattr(i, 'text_size', (s[0], None)))
        rail.add_widget(title)
        for key, label_text in self.SECTIONS:
            btn = Button(text=label_text, font_name=self._font, font_size='14sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=50)
            btn.bind(on_press=lambda inst, k=key: self._show_section(k))
            rail.add_widget(btn)
        back = Button(text='MENU', font_name=self._font, font_size='15sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=54)
        back.bind(on_press=self._go_menu)
        rail.add_widget(back)
        self.rail_block.build(rail)
        root.add_widget(self.rail_block)

        self.content_block = Block('workshop', 'content', rect_for('workshop', 'content', {'x': 0.22, 'y': 0.0, 'w': 0.78, 'h': 1.0, 'text': 1.0}))
        self.content = FloatLayout()
        self.content_block.build(self.content)
        root.add_widget(self.content_block)

        self._panel_block = None
        self.add_widget(root)
        register_blocks('workshop', [self.rail_block, self.content_block])
        self._show_section('home')

    def _update_bg(self, instance, value):
        self.bg_rect.size = instance.size
        self.bg_rect.pos = instance.pos

    def _update_rail_bg(self, instance, value):
        self.rail_bg.size = instance.size
        self.rail_bg.pos = instance.pos

    def _load_or_create_case(self):
        app = App.get_running_app()
        path = Path(app.user_data_dir) / 'drafts' / 'workshop_draft.json'
        if path.exists():
            try:
                return Case.from_dict(json.loads(path.read_text()))
            except Exception:
                pass
        return Case(case_id='Draft-001', title='Custom Case')

    def _save_draft(self):
        app = App.get_running_app()
        draft_dir = Path(app.user_data_dir) / 'drafts'
        draft_dir.mkdir(parents=True, exist_ok=True)
        path = draft_dir / 'workshop_draft.json'
        try:
            path.write_text(json.dumps(self.case.to_dict(), indent=2))
        except Exception:
            pass

    def _auto_save(self, dt):
        if self.auto_save_enabled:
            self._save_draft()

    def on_enter(self):
        app = App.get_running_app()
        flag = Path(app.user_data_dir) / 'tutorial_seen'
        if flag.exists():
            return
        from kivy.uix.popup import Popup
        box = BoxLayout(orientation='vertical', padding=20, spacing=12)
        box.add_widget(Label(text='Welcome to the Case Workshop.\n\nUse the left rail to switch sections.\nVerify passes the six gates before you can publish.', font_size='16sp', halign='center'))
        skip = Button(text='SKIP', font_size='18sp', size_hint_y=None, height=60)
        gotit = Button(text='GOT IT', font_size='18sp', size_hint_y=None, height=60)
        popup = Popup(title='Tutorial', content=box, size_hint=(0.85, 0.6))
        def close(*a):
            try:
                flag.write_text('1')
            except Exception:
                pass
            popup.dismiss()
        skip.bind(on_press=close)
        gotit.bind(on_press=close)
        box.add_widget(skip)
        box.add_widget(gotit)
        popup.open()

    def _show_section(self, key):
        if self.auto_save_enabled:
            self._save_draft()
        self.content.clear_widgets()
        panel = self._build_panel(key)
        block = Block('workshop.' + key, 'panel', rect_for('workshop.' + key, 'panel', {'x': 0.02, 'y': 0.04, 'w': 0.96, 'h': 0.92, 'text': 1.0}))
        block.build(panel)
        self.content.add_widget(block)
        self._panel_block = block
        register_blocks('workshop.' + key, [block])

    def _build_panel(self, key):
        cls = {
            'home': HomePanel,
            'cast': CastEditorPanel,
            'location': LocationEditorPanel,
            'evidence': EvidenceEditorPanel,
            'coercion': CoercionEditorPanel,
            'dialogue': DialogueEditorPanel,
            'events': EventsEditorPanel,
            'meta': MetaEditorPanel,
            'verify': VerifyPanel,
            'import': ImportPanel,
            'notepad': NotepadPanel,
        }.get(key)
        if cls is None:
            return Label(text='SECTION: ' + key.upper(), font_name=self._font, font_size='20sp', color=(1, 0, 0, 1))
        return cls(case=self.case)

    def active_blocks(self):
        blocks = [self.rail_block, self.content_block]
        if self._panel_block is not None:
            blocks.append(self._panel_block)
        return blocks

    def _go_menu(self, instance):
        self.manager.current = 'menu'


class Panel(FloatLayout):
    key = ''
    title = ''

    def __init__(self, case, **kwargs):
        super().__init__(**kwargs)
        self.case = case
        root = BoxLayout(orientation='vertical', spacing=8, padding=[16, 12, 16, 12], size_hint=(1, 1))
        hdr = Label(text=self.title, font_name=_font(), font_size='26sp', color=(1, 0, 0, 1), size_hint_y=None, height=44, halign='left', valign='middle')
        hdr.bind(size=lambda i, s: setattr(i, 'text_size', (s[0], None)))
        root.add_widget(hdr)
        bl = Label(text=BLURBS.get(self.key, ''), font_name=_font(), font_size='13sp', color=(1, 0.8, 0, 1), size_hint_y=None, height=42, halign='left', valign='top')
        bl.bind(size=lambda i, s: setattr(i, 'text_size', (s[0], None)))
        root.add_widget(bl)
        self.body = BoxLayout(orientation='horizontal', spacing=10, size_hint=(1, 1))
        root.add_widget(self.body)
        self.add_widget(root)

    def _label(self, text):
        lbl = Label(text=text, font_name=_font(), font_size='13sp', color=(1, 0, 0, 1), size_hint_y=None, height=20, halign='left', valign='middle')
        lbl.bind(size=lambda i, s: setattr(i, 'text_size', (s[0], None)))
        return lbl

    def _input(self, **kw):
        kw.setdefault('font_name', _font())
        kw.setdefault('font_size', '16sp')
        kw.setdefault('multiline', False)
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', 56)
        return TextInput(**kw)

    def _build_list_column(self):
        col = BoxLayout(orientation='vertical', size_hint_x=0.32, spacing=6)
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=56, spacing=6)
        header.add_widget(Label(text=self.title, font_name=_font(), font_size='18sp', color=(1, 0, 0, 1)))
        add_btn = Button(text='[+]', font_name=_font(), font_size='16sp', size_hint_x=None, width=64, background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1))
        add_btn.bind(on_press=self._add)
        header.add_widget(add_btn)
        col.add_widget(header)
        self.list_box = BoxLayout(orientation='vertical', spacing=2, size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.list_box)
        col.add_widget(scroll)
        return col

    def _build_form_column(self):
        self.form = BoxLayout(orientation='vertical', spacing=6, padding=[12, 0, 8, 0], size_hint_y=None)
        self.form.bind(minimum_height=self.form.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.form)
        return scroll

    def _build_vform(self):
        self.body.orientation = 'vertical'
        self.body.spacing = 8
        self.form = BoxLayout(orientation='vertical', spacing=6, padding=[0, 6, 0, 0], size_hint_y=None)
        self.form.bind(minimum_height=self.form.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.form)
        self.body.add_widget(scroll)
        return scroll

    def _add(self, instance):
        pass


class MultiSelectField(BoxLayout):
    def __init__(self, title, options, **kwargs):
        super().__init__(orientation='vertical', spacing=4, size_hint_y=None, height=124, **kwargs)
        self.options = list(options)
        self.values = []
        self.add_widget(Label(text=title, font_name=_font(), font_size='13sp', color=(1, 0, 0, 1), size_hint_y=None, height=20))
        row = BoxLayout(orientation='horizontal', spacing=4, size_hint_y=None, height=56)
        self.spinner = Spinner(text=self.options[0] if self.options else '', values=self.options, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        row.add_widget(self.spinner)
        add_btn = Button(text='[+]', font_name=_font(), font_size='16sp', size_hint_x=None, width=64, background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1))
        add_btn.bind(on_press=self._add)
        row.add_widget(add_btn)
        self.add_widget(row)
        bottom = BoxLayout(orientation='horizontal', spacing=4, size_hint_y=None, height=40)
        self.label = Label(text='(none)', font_name=_font(), font_size='13sp', color=(0.8, 0.8, 0.8, 1), halign='left', valign='middle')
        self.label.bind(size=lambda i, s: setattr(i, 'text_size', (s[0], None)))
        bottom.add_widget(self.label)
        clear_btn = Button(text='CLEAR', font_name=_font(), font_size='14sp', size_hint_x=None, width=90, background_color=(0.2, 0, 0, 1), color=(1, 0, 0, 1))
        clear_btn.bind(on_press=self._clear)
        bottom.add_widget(clear_btn)
        self.add_widget(bottom)

    def set_values(self, vals):
        self.values = []
        for v in vals:
            if v and v not in self.values:
                self.values.append(v)
        self._refresh()

    def _refresh(self):
        self.label.text = ", ".join(self.values) if self.values else "(none)"

    def _add(self, instance):
        val = self.spinner.text
        if val and val not in self.values:
            self.values.append(val)
            self._refresh()

    def _clear(self, instance):
        self.values = []
        self._refresh()


class HomePanel(Panel):
    key = 'home'
    title = 'HOME'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.body.orientation = 'vertical'
        self.body.spacing = 10
        self.info = Label(text=self._info(), font_name=_font(), font_size='18sp', color=(0.95, 0.93, 0.86, 1), halign='left', valign='top', size_hint=(1, 1))
        self.info.bind(size=lambda i, s: setattr(i, 'text_size', (s[0], None)))
        self.body.add_widget(self.info)
        self.verify_label = Label(text='', font_name=_font(), font_size='15sp', color=(1, 0.8, 0, 1), size_hint_y=None, height=30)
        self.body.add_widget(self.verify_label)
        save_btn = Button(text='SAVE DRAFT', font_name=_font(), font_size='18sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=64)
        save_btn.bind(on_press=self._save_draft)
        self.body.add_widget(save_btn)
        self._update_verify()

    def _info(self):
        c = self.case
        return f"TITLE: {c.title}\n\nCAST: {len(c.suspects)}/{c.cast_limit}\nEVIDENCE/CLUES: {len(c.items)}\nDIALOGUE NODES: {len(c.dialogue_nodes)}\nEVENTS: {len(c.special_events)}/{c.event_limit}"

    def _update_verify(self):
        gates = verify_gates(self.case)
        passed = sum(1 for g in gates if g['ok'])
        self.verify_label.text = f'VERIFY: {passed}/{len(gates)} GATES OK'

    def _save_draft(self, instance):
        app = App.get_running_app()
        draft_dir = Path(app.user_data_dir) / 'drafts'
        draft_dir.mkdir(parents=True, exist_ok=True)
        (draft_dir / 'workshop_draft.json').write_text(json.dumps(self.case.to_dict(), indent=2))


class CastEditorPanel(Panel):
    key = 'cast'
    title = 'CAST'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.selected_key = case.killer_key or (next(iter(case.suspects)) if case.suspects else None)
        self.body.add_widget(self._build_list_column())
        self.body.add_widget(self._build_form_column())
        self.mode_spinner = Spinner(text='Custom', values=['Custom', 'Established'], font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.mode_spinner.bind(text=self._on_mode)
        pool_names = [v.get('name', '') for _, v in POOL_ENTRIES]
        self.est_spinner = Spinner(text=pool_names[0] if pool_names else '', values=pool_names, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.est_spinner.bind(text=self._on_established)
        self.name_input = self._input()
        self.role_input = self._input()
        self.age_input = self._input(disabled=True, disabled_foreground_color=(1, 0, 0, 1))
        self.traits_input = self._input()
        self.curses_input = self._input()
        self.motive_input = self._input(multiline=True, height=72)
        self.alibi_input = self._input(multiline=True, height=80)
        self.description_input = self._input(multiline=True, height=110)
        self.walkon_toggle = ToggleButton(text='WALK-ON: NO', font_name=_font(), font_size='16sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=52)
        f = self.form
        f.add_widget(self._label('MODE'))
        f.add_widget(self.mode_spinner)
        f.add_widget(self._label('ESTABLISHED CAST'))
        f.add_widget(self.est_spinner)
        f.add_widget(self._label('NAME')); f.add_widget(self.name_input)
        f.add_widget(self._label('ROLE')); f.add_widget(self.role_input)
        f.add_widget(self._label('AGE')); f.add_widget(self.age_input)
        f.add_widget(self._label('TRAITS (COMMA SEPARATED)')); f.add_widget(self.traits_input)
        f.add_widget(self._label('CURSES (COMMA SEPARATED)')); f.add_widget(self.curses_input)
        f.add_widget(self._label('MOTIVE')); f.add_widget(self.motive_input)
        f.add_widget(self._label('ALIBI')); f.add_widget(self.alibi_input)
        f.add_widget(self._label('DESCRIPTION')); f.add_widget(self.description_input)
        f.add_widget(self.walkon_toggle)
        save_btn = Button(text='SAVE CAST MEMBER', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        save_btn.bind(on_press=self._save)
        f.add_widget(save_btn)
        delete_btn = Button(text='DELETE CAST', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 0, 0, 1), size_hint_y=None, height=60)
        delete_btn.bind(on_press=self._delete_cast)
        f.add_widget(delete_btn)
        self._refresh_list()
        self._load_selected()
        self._on_mode(self.mode_spinner, 'Custom')

    def _on_mode(self, spinner, text):
        self.est_spinner.disabled = (text != 'Established')

    def _on_established(self, spinner, text):
        if self.mode_spinner.text != 'Established':
            return
        for k, v in POOL_ENTRIES:
            if v.get('name') == text:
                self.name_input.text = v.get('name', '')
                self.traits_input.text = ', '.join(v.get('characteristics', []))
                self.curses_input.text = ', '.join(v.get('curses', []))
                self.role_input.text = ''
                return

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for key, sus in self.case.suspects.items():
            label = sus.name
            if key == self.case.killer_key:
                label += " [KILLER]"
            if sus.walk_on:
                label += " [WALK-ON]"
            btn = Button(text=label, font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=50)
            btn.bind(on_press=lambda inst, k=key: self._select(k))
            self.list_box.add_widget(btn)

    def _select(self, key):
        self.selected_key = key
        self._load_selected()
        self._refresh_list()

    def _load_selected(self):
        sus = self.case.suspects.get(self.selected_key)
        if not sus:
            return
        self.name_input.text = sus.name or ""
        self.role_input.text = getattr(sus, "role", "") or ""
        self.age_input.text = str(getattr(sus, "age", 0) or 0)
        self.traits_input.text = ", ".join(getattr(sus, "traits", []))
        self.curses_input.text = ", ".join(getattr(sus, "curses", []))
        self.motive_input.text = getattr(sus, "motive", "") or ""
        self.alibi_input.text = getattr(sus, "alibi", "") or ""
        self.description_input.text = getattr(sus, "description", "") or ""
        self.walkon_toggle.state = 'down' if getattr(sus, "walk_on", False) else 'normal'
        self.walkon_toggle.text = 'WALK-ON: YES' if getattr(sus, "walk_on", False) else 'WALK-ON: NO'

    def _save(self, instance):
        sus = self.case.suspects.get(self.selected_key)
        if not sus:
            return
        sus.name = self.name_input.text.strip() or sus.name
        sus.role = self.role_input.text.strip()
        try:
            sus.age = int(self.age_input.text.strip())
        except Exception:
            pass
        sus.traits = [t.strip() for t in self.traits_input.text.split(',') if t.strip()]
        sus.curses = [t.strip() for t in self.curses_input.text.split(',') if t.strip()]
        sus.motive = self.motive_input.text.strip()
        sus.alibi = self.alibi_input.text.strip()
        sus.description = self.description_input.text.strip()
        sus.walk_on = self.walkon_toggle.state == 'down'
        self._refresh_list()

    def _add(self, instance):
        if len(self.case.suspects) >= self.case.cast_limit:
            return
        idx = len(self.case.suspects) + 1
        key = f"cast_{idx}"
        while key in self.case.suspects:
            idx += 1
            key = f"cast_{idx}"
        self.case.suspects[key] = Suspect(name=f"Cast {idx}")
        self.selected_key = key
        self._refresh_list()
        self._load_selected()

    def _delete_cast(self, instance):
        if not self.selected_key or self.selected_key not in self.case.suspects:
            return
        if self.selected_key == self.case.killer_key:
            return
        del self.case.suspects[self.selected_key]
        self.selected_key = self.case.killer_key or (next(iter(self.case.suspects)) if self.case.suspects else None)
        self._refresh_list()
        self._load_selected()


class LocationEditorPanel(Panel):
    key = 'location'
    title = 'LOCATION'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.rooms = rooms_for(case.location_set)
        self.selected_room = self.rooms[0] if self.rooms else ''
        self._suspect_keys = {s.name: k for k, s in case.suspects.items()}
        self.body.add_widget(self._build_room_list())
        self.body.add_widget(self._build_form_column())
        self.areas_input = self._input()
        self.objects_input = self._input()
        self.searchable_input = self._input()
        self.examinables_input = self._input()
        self.suspects_field = MultiSelectField('SUSPECTS PRESENT', options=[s.name for s in case.suspects.values()])
        f = self.form
        f.add_widget(self._label('AREAS (COMMA SEPARATED)')); f.add_widget(self.areas_input)
        f.add_widget(self._label('OBJECTS (COMMA SEPARATED)')); f.add_widget(self.objects_input)
        f.add_widget(self._label('SEARCHABLE (COMMA SEPARATED)')); f.add_widget(self.searchable_input)
        f.add_widget(self._label('EXAMINABLES (COMMA SEPARATED)')); f.add_widget(self.examinables_input)
        f.add_widget(self.suspects_field)
        save_btn = Button(text='SAVE ROOM', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        save_btn.bind(on_press=self._save)
        f.add_widget(save_btn)
        self._refresh_list()
        self._load_selected()

    def _build_room_list(self):
        col = BoxLayout(orientation='vertical', size_hint_x=0.32, spacing=6)
        header = BoxLayout(size_hint_y=None, height=56)
        header.add_widget(Label(text='ROOMS', font_name=_font(), font_size='18sp', color=(1, 0, 0, 1)))
        col.add_widget(header)
        self.list_box = BoxLayout(orientation='vertical', spacing=2, size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.list_box)
        col.add_widget(scroll)
        return col

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for room in self.rooms:
            btn = Button(text=room, font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=50)
            btn.bind(on_press=lambda inst, r=room: self._select(r))
            self.list_box.add_widget(btn)

    def _select(self, room):
        self.selected_room = room
        self._load_selected()
        self._refresh_list()

    def _load_selected(self):
        loc = self.case.locations.get(self.selected_room)
        self.areas_input.text = ', '.join(loc.areas) if loc else ''
        self.objects_input.text = ', '.join(loc.objects) if loc else ''
        self.searchable_input.text = ', '.join(loc.searchable) if loc else ''
        self.examinables_input.text = ', '.join(loc.examinables) if loc else ''
        names = []
        if loc:
            for k in loc.suspects:
                s = self.case.suspects.get(k)
                if s:
                    names.append(s.name)
        self.suspects_field.set_values(names)

    def _save(self, instance):
        if not self.selected_room:
            return
        loc = self.case.locations.get(self.selected_room)
        if loc is None:
            loc = Location()
            self.case.locations[self.selected_room] = loc
        loc.areas = [t.strip() for t in self.areas_input.text.split(',') if t.strip()]
        loc.objects = [t.strip() for t in self.objects_input.text.split(',') if t.strip()]
        loc.searchable = [t.strip() for t in self.searchable_input.text.split(',') if t.strip()]
        loc.examinables = [t.strip() for t in self.examinables_input.text.split(',') if t.strip()]
        loc.suspects = [self._suspect_keys.get(n, n) for n in self.suspects_field.values]


class EvidenceEditorPanel(Panel):
    key = 'evidence'
    title = 'EVIDENCE'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.selected_id = next(iter(case.items)) if case.items else None
        self._rooms = rooms_for(case.location_set)
        self._tags = tags_for(case.location_set) or ['Custom']
        self._suspect_names = list(dict.fromkeys([s.name for s in case.suspects.values()] + ['Unknown']))
        self.body.add_widget(self._build_list_column())
        self.body.add_widget(self._build_form_column())
        self.id_label = Label(text='-', font_name=_font(), font_size='14sp', color=(0.8, 0.8, 0.8, 1), size_hint_y=None, height=24)
        self.display_input = self._input()
        self.type_spinner = Spinner(text='evidence', values=['evidence', 'clue'], font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.category_spinner = Spinner(text=self._tags[0], values=self._tags, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.prose_input = self._input(multiline=True, height=110)
        self.room_spinner = Spinner(text=self._rooms[0] if self._rooms else '', values=self._rooms, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.spot_type_spinner = Spinner(text='object', values=SPOT_TYPES, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.spot_spinner = Spinner(text='', values=[''], font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.acquisition_spinner = Spinner(text='examine', values=['search', 'examine', 'take', 'body_search', 'coercion', 'container_open'], font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.implicates_field = MultiSelectField('IMPLICATES', options=self._suspect_names)
        self.exonerates_field = MultiSelectField('EXONERATES', options=self._suspect_names)
        self.misleading_toggle = ToggleButton(text='MISLEADING: FALSE', font_name=_font(), font_size='16sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=52)
        self.room_spinner.bind(text=self._on_room)
        self.spot_type_spinner.bind(text=self._on_spot_type)
        f = self.form
        f.add_widget(self._label('ITEM ID')); f.add_widget(self.id_label)
        f.add_widget(self._label('DISPLAY NAME')); f.add_widget(self.display_input)
        f.add_widget(self._label('TYPE')); f.add_widget(self.type_spinner)
        f.add_widget(self._label('CATEGORY')); f.add_widget(self.category_spinner)
        f.add_widget(self._label('PROSE')); f.add_widget(self.prose_input)
        f.add_widget(self._label('ROOM')); f.add_widget(self.room_spinner)
        f.add_widget(self._label('SPOT TYPE')); f.add_widget(self.spot_type_spinner)
        f.add_widget(self._label('SPOT')); f.add_widget(self.spot_spinner)
        f.add_widget(self._label('ACQUISITION')); f.add_widget(self.acquisition_spinner)
        f.add_widget(self.implicates_field)
        f.add_widget(self.exonerates_field)
        f.add_widget(self._label('MISLEADING')); f.add_widget(self.misleading_toggle)
        save_btn = Button(text='SAVE EVIDENCE', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        save_btn.bind(on_press=self._save)
        f.add_widget(save_btn)
        delete_btn = Button(text='DELETE EVIDENCE', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 0, 0, 1), size_hint_y=None, height=60)
        delete_btn.bind(on_press=self._delete_item)
        f.add_widget(delete_btn)
        self._refresh_list()
        self._load_selected()

    def _on_room(self, spinner, text):
        self._refresh_spots()

    def _on_spot_type(self, spinner, text):
        self._refresh_spots()

    def _refresh_spots(self):
        opts = _spot_options(self.case, self.room_spinner.text, self.spot_type_spinner.text)
        if not opts:
            opts = ['']
        self.spot_spinner.values = opts
        if self.spot_spinner.text not in opts:
            self.spot_spinner.text = opts[0]

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for item_id, item in self.case.items.items():
            label = f"{item_id} {item.display_name}"
            if item.item_type == 'clue':
                label += " [CLUE]"
            btn = Button(text=label, font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=50)
            btn.bind(on_press=lambda inst, iid=item_id: self._select(iid))
            self.list_box.add_widget(btn)

    def _select(self, item_id):
        self.selected_id = item_id
        self._load_selected()
        self._refresh_list()

    def _load_selected(self):
        item = self.case.items.get(self.selected_id)
        if not item:
            return
        self.id_label.text = item.item_id
        self.display_input.text = item.display_name
        self.type_spinner.text = item.item_type
        if item.category in self.category_spinner.values:
            self.category_spinner.text = item.category
        self.prose_input.text = item.prose
        if item.spot_type in SPOT_TYPES:
            self.spot_type_spinner.text = item.spot_type
        else:
            self.spot_type_spinner.text = 'object'
        if item.room in self.room_spinner.values:
            self.room_spinner.text = item.room
        elif self.room_spinner.values:
            self.room_spinner.text = self.room_spinner.values[0]
        else:
            self.room_spinner.text = ''
        self._refresh_spots()
        if item.spot in self.spot_spinner.values:
            self.spot_spinner.text = item.spot
        elif self.spot_spinner.values:
            self.spot_spinner.text = self.spot_spinner.values[0]
        else:
            self.spot_spinner.text = ''
        self.acquisition_spinner.text = item.acquisition
        self.implicates_field.set_values(item.implicates)
        self.exonerates_field.set_values(item.exonerates)
        self.misleading_toggle.state = 'down' if item.misleading else 'normal'
        self.misleading_toggle.text = 'MISLEADING: TRUE' if item.misleading else 'MISLEADING: FALSE'

    def _save(self, instance):
        item = self.case.items.get(self.selected_id)
        if not item:
            return
        item.display_name = self.display_input.text.strip() or item.display_name
        new_type = self.type_spinner.text.strip().lower()
        if new_type in ("evidence", "clue"):
            item.item_type = new_type
        item.category = self.category_spinner.text
        item.prose = self.prose_input.text.strip()
        item.room = self.room_spinner.text
        item.spot_type = self.spot_type_spinner.text
        item.spot = self.spot_spinner.text
        new_acq = self.acquisition_spinner.text.strip().lower()
        if new_acq in ("search", "examine", "take", "body_search", "coercion", "container_open"):
            item.acquisition = new_acq
        if item.item_type == 'clue':
            item.implicates = []
            item.exonerates = []
            self.implicates_field.set_values([])
            self.exonerates_field.set_values([])
        else:
            item.implicates = list(self.implicates_field.values)
            item.exonerates = list(self.exonerates_field.values)
        item.misleading = self.misleading_toggle.state == 'down'
        self._refresh_list()

    def _add(self, instance):
        idx = len(self.case.items) + 1
        item_id = f"E-{idx:02d}"
        while item_id in self.case.items:
            idx += 1
            item_id = f"E-{idx:02d}"
        self.case.items[item_id] = InvestigationItem(item_id=item_id, display_name=f"Evidence {idx}")
        self.selected_id = item_id
        self._refresh_list()
        self._load_selected()

    def _delete_item(self, instance):
        if self.selected_id in self.case.items:
            del self.case.items[self.selected_id]
        self.selected_id = next(iter(self.case.items)) if self.case.items else None
        self._refresh_list()
        self._load_selected()


class CoercionEditorPanel(Panel):
    key = 'coercion'
    title = 'COERCION'
    TRIGGERS = ['FIGHT', 'INTIMIDATE', 'BRIBE', 'PERSUADE', 'DECEIVE']

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.selected_idx = 0 if case.coercion_rules else None
        self.body.add_widget(self._build_list_column())
        self.body.add_widget(self._build_form_column())
        self.suspect_spinner = Spinner(text='', values=[k for k in case.suspects], font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.trigger_spinner = Spinner(text='FIGHT', values=self.TRIGGERS, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.effect_input = self._input(multiline=True, height=90)
        f = self.form
        f.add_widget(self._label('SUSPECT')); f.add_widget(self.suspect_spinner)
        f.add_widget(self._label('TRIGGER')); f.add_widget(self.trigger_spinner)
        f.add_widget(self._label('EFFECT')); f.add_widget(self.effect_input)
        save_btn = Button(text='SAVE RULE', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        save_btn.bind(on_press=self._save)
        f.add_widget(save_btn)
        delete_btn = Button(text='DELETE RULE', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 0, 0, 1), size_hint_y=None, height=60)
        delete_btn.bind(on_press=self._delete_rule)
        f.add_widget(delete_btn)
        self._refresh_list()
        self._load_selected()

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for i, rule in enumerate(self.case.coercion_rules):
            btn = Button(text=f"{rule.suspect_key} | {rule.trigger}", font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=50)
            btn.bind(on_press=lambda inst, idx=i: self._select(idx))
            self.list_box.add_widget(btn)

    def _select(self, idx):
        self.selected_idx = idx
        self._load_selected()
        self._refresh_list()

    def _load_selected(self):
        if self.selected_idx is None or self.selected_idx >= len(self.case.coercion_rules):
            return
        rule = self.case.coercion_rules[self.selected_idx]
        if rule.suspect_key in self.suspect_spinner.values:
            self.suspect_spinner.text = rule.suspect_key
        if rule.trigger in self.trigger_spinner.values:
            self.trigger_spinner.text = rule.trigger
        self.effect_input.text = rule.effect

    def _save(self, instance):
        if self.selected_idx is None or self.selected_idx >= len(self.case.coercion_rules):
            return
        rule = self.case.coercion_rules[self.selected_idx]
        rule.suspect_key = self.suspect_spinner.text
        rule.trigger = self.trigger_spinner.text
        rule.effect = self.effect_input.text.strip()
        self._refresh_list()

    def _add(self, instance):
        if not self.case.suspects:
            return
        first = next(iter(self.case.suspects))
        self.case.coercion_rules.append(CoercionRule(suspect_key=first, trigger='FIGHT', effect=''))
        self.selected_idx = len(self.case.coercion_rules) - 1
        self._refresh_list()
        self._load_selected()

    def _delete_rule(self, instance):
        if self.selected_idx is None or self.selected_idx >= len(self.case.coercion_rules):
            return
        self.case.coercion_rules.pop(self.selected_idx)
        self.selected_idx = 0 if self.case.coercion_rules else None
        self._refresh_list()
        self._load_selected()


class DialogueEditorPanel(Panel):
    key = 'dialogue'
    title = 'DIALOGUE'
    CATEGORIES = ['introduction', 'motive', 'gossip', 'confrontation', 'fight', 'surrender', 'cuff', 'reaction_evidence', 'reaction_event', 'reaction_suspect']

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.selected_id = case.dialogue_nodes[0].node_id if case.dialogue_nodes else None
        self.body.add_widget(self._build_list_column())
        self.body.add_widget(self._build_form_column())
        self.id_label = Label(text='-', font_name=_font(), font_size='14sp', color=(0.8, 0.8, 0.8, 1), size_hint_y=None, height=24)
        self.category_spinner = Spinner(text='introduction', values=self.CATEGORIES, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.speaker_input = self._input()
        self.target_input = self._input()
        self.text_input = self._input(multiline=True, height=160)
        f = self.form
        f.add_widget(self._label('NODE ID')); f.add_widget(self.id_label)
        f.add_widget(self._label('CATEGORY')); f.add_widget(self.category_spinner)
        f.add_widget(self._label('SPEAKER')); f.add_widget(self.speaker_input)
        f.add_widget(self._label('TARGET')); f.add_widget(self.target_input)
        f.add_widget(self._label('TEXT')); f.add_widget(self.text_input)
        save_btn = Button(text='SAVE NODE', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        save_btn.bind(on_press=self._save)
        f.add_widget(save_btn)
        delete_btn = Button(text='DELETE NODE', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 0, 0, 1), size_hint_y=None, height=60)
        delete_btn.bind(on_press=self._delete_node)
        f.add_widget(delete_btn)
        self._refresh_list()
        self._load_selected()

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for node in self.case.dialogue_nodes:
            btn = Button(text=f"{node.node_id} {node.category}", font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=50)
            btn.bind(on_press=lambda inst, nid=node.node_id: self._select(nid))
            self.list_box.add_widget(btn)

    def _select(self, node_id):
        self.selected_id = node_id
        self._load_selected()
        self._refresh_list()

    def _load_selected(self):
        node = next((n for n in self.case.dialogue_nodes if n.node_id == self.selected_id), None)
        if not node:
            return
        self.id_label.text = node.node_id
        self.category_spinner.text = node.category
        self.speaker_input.text = node.speaker
        self.target_input.text = node.target
        self.text_input.text = node.text

    def _save(self, instance):
        node = next((n for n in self.case.dialogue_nodes if n.node_id == self.selected_id), None)
        if not node:
            return
        node.category = self.category_spinner.text
        node.speaker = self.speaker_input.text.strip()
        node.target = self.target_input.text.strip()
        node.text = self.text_input.text.strip()
        self._refresh_list()

    def _add(self, instance):
        idx = len(self.case.dialogue_nodes) + 1
        node_id = f"DLG-{idx:02d}"
        self.case.dialogue_nodes.append(DialogueNode(node_id=node_id, category='introduction', speaker='', target='', text=''))
        self.selected_id = node_id
        self._refresh_list()
        self._load_selected()

    def _delete_node(self, instance):
        self.case.dialogue_nodes = [n for n in self.case.dialogue_nodes if n.node_id != self.selected_id]
        self.selected_id = self.case.dialogue_nodes[0].node_id if self.case.dialogue_nodes else None
        self._refresh_list()
        self._load_selected()


class EventsEditorPanel(Panel):
    key = 'events'
    title = 'EVENTS'
    EVENT_TYPES = ['BLACKOUT', 'UNEXPECTED_VISITOR', 'DECOMPRESSION', 'CONFESSION', 'SUSPECT_ESCAPE', 'LOCKDOWN']
    TRIGGERS = ['ROOM_ENTRY', 'EVIDENCE_FOUND', 'MINUTE', 'ACCUSATION', 'MANUAL']

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.selected_id = case.special_events[0].event_id if case.special_events else None
        self.body.add_widget(self._build_list_column())
        self.body.add_widget(self._build_form_column())
        self.id_label = Label(text='-', font_name=_font(), font_size='14sp', color=(0.8, 0.8, 0.8, 1), size_hint_y=None, height=24)
        self.type_spinner = Spinner(text='BLACKOUT', values=self.EVENT_TYPES, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.mode_spinner = Spinner(text='free', values=['free', 'scripted'], font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.trigger_spinner = Spinner(text='ROOM_ENTRY', values=self.TRIGGERS, font_name=_font(), font_size='16sp', size_hint_y=None, height=56)
        self.prose_input = self._input(multiline=True, height=150)
        f = self.form
        f.add_widget(self._label('EVENT ID')); f.add_widget(self.id_label)
        f.add_widget(self._label('TYPE')); f.add_widget(self.type_spinner)
        f.add_widget(self._label('TRIGGER MODE')); f.add_widget(self.mode_spinner)
        f.add_widget(self._label('TRIGGER')); f.add_widget(self.trigger_spinner)
        f.add_widget(self._label('PROSE')); f.add_widget(self.prose_input)
        save_btn = Button(text='SAVE EVENT', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        save_btn.bind(on_press=self._save)
        f.add_widget(save_btn)
        delete_btn = Button(text='DELETE EVENT', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 0, 0, 1), size_hint_y=None, height=60)
        delete_btn.bind(on_press=self._delete_event)
        f.add_widget(delete_btn)
        self._refresh_list()
        self._load_selected()

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for event in self.case.special_events:
            btn = Button(text=f"{event.event_id} {event.event_type}", font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=50)
            btn.bind(on_press=lambda inst, eid=event.event_id: self._select(eid))
            self.list_box.add_widget(btn)

    def _select(self, event_id):
        self.selected_id = event_id
        self._load_selected()
        self._refresh_list()

    def _load_selected(self):
        event = next((e for e in self.case.special_events if e.event_id == self.selected_id), None)
        if not event:
            return
        self.id_label.text = event.event_id
        self.type_spinner.text = event.event_type
        self.mode_spinner.text = event.trigger_mode
        self.trigger_spinner.text = event.trigger if event.trigger else 'ROOM_ENTRY'
        self.prose_input.text = event.prose

    def _save(self, instance):
        event = next((e for e in self.case.special_events if e.event_id == self.selected_id), None)
        if not event:
            return
        event.event_type = self.type_spinner.text
        event.trigger_mode = self.mode_spinner.text
        event.trigger = self.trigger_spinner.text
        event.prose = self.prose_input.text.strip()
        self._refresh_list()

    def _add(self, instance):
        if len(self.case.special_events) >= self.case.event_limit:
            return
        idx = len(self.case.special_events) + 1
        event_id = f"EV-{idx:02d}"
        self.case.special_events.append(SpecialEvent(event_id=event_id, event_type='BLACKOUT', trigger_mode='free', trigger='ROOM_ENTRY', prose=''))
        self.selected_id = event_id
        self._refresh_list()
        self._load_selected()

    def _delete_event(self, instance):
        self.case.special_events = [e for e in self.case.special_events if e.event_id != self.selected_id]
        self.selected_id = self.case.special_events[0].event_id if self.case.special_events else None
        self._refresh_list()
        self._load_selected()


class MetaEditorPanel(Panel):
    key = 'meta'
    title = 'META'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self._build_vform()
        self.case_id_input = self._input()
        self.title_input = self._input()
        self.location_set_input = self._input()
        self.required_input = self._input()
        self.victim_name_input = self._input()
        self.victim_desc_input = self._input(multiline=True, height=150)
        f = self.form
        f.add_widget(self._label('CASE ID')); f.add_widget(self.case_id_input)
        f.add_widget(self._label('TITLE')); f.add_widget(self.title_input)
        f.add_widget(self._label('AREA / LOCATION SET')); f.add_widget(self.location_set_input)
        f.add_widget(self._label('REQUIRED INCRIMINATING')); f.add_widget(self.required_input)
        f.add_widget(self._label('VICTIM NAME')); f.add_widget(self.victim_name_input)
        f.add_widget(self._label('VICTIM DESCRIPTION')); f.add_widget(self.victim_desc_input)
        save_btn = Button(text='SAVE META', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        save_btn.bind(on_press=self._save)
        f.add_widget(save_btn)
        self._load()

    def _load(self):
        self.case_id_input.text = self.case.case_id or ""
        self.title_input.text = self.case.title or ""
        self.location_set_input.text = self.case.location_set or ""
        self.required_input.text = str(self.case.required_incriminating)
        if self.case.victim:
            self.victim_name_input.text = self.case.victim.name or ""
            self.victim_desc_input.text = self.case.victim.description or ""
        else:
            self.victim_name_input.text = ""
            self.victim_desc_input.text = ""

    def _save(self, instance):
        self.case.case_id = self.case_id_input.text.strip()
        self.case.title = self.title_input.text.strip()
        self.case.location_set = self.location_set_input.text.strip()
        try:
            self.case.required_incriminating = int(self.required_input.text.strip())
        except Exception:
            pass
        if not self.case.victim:
            self.case.victim = Victim()
        self.case.victim.name = self.victim_name_input.text.strip()
        self.case.victim.description = self.victim_desc_input.text.strip()


class ImportPanel(Panel):
    key = 'import'
    title = 'IMPORT'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.body.orientation = 'vertical'
        self.body.spacing = 8
        self.json_input = TextInput(font_name=_font(), font_size='14sp', multiline=True, size_hint=(1, 1), background_color=(0.08, 0.08, 0.08, 1), foreground_color=(0.95, 0.93, 0.86, 1))
        self.body.add_widget(self.json_input)
        self.result_label = Label(text='Paste JSON and run validation.', font_name=_font(), font_size='14sp', color=(0.8, 0.8, 0.8, 1), halign='left', valign='top', size_hint_y=None, height=100)
        self.result_label.bind(width=lambda i, w: setattr(i, 'text_size', (w, None)))
        self.body.add_widget(self.result_label)
        validate_btn = Button(text='VALIDATE IMPORT', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        validate_btn.bind(on_press=self._validate)
        self.body.add_widget(validate_btn)

    def _validate(self, instance):
        raw = self.json_input.text.strip()
        if not raw:
            self.result_label.text = '[X] Paste JSON first'
            self.result_label.color = (1, 0, 0, 1)
            return
        ok, msg = validate_import(raw)
        self.result_label.text = ('[OK] ' if ok else '[X] ') + msg
        self.result_label.color = (0.8, 0.8, 0.8, 1) if ok else (1, 0, 0, 1)


class NotepadPanel(Panel):
    key = 'notepad'
    title = 'NOTEPAD'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.body.orientation = 'vertical'
        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        self.body.add_widget(scroll)
        box = BoxLayout(orientation='vertical', spacing=6, size_hint_y=None, padding=[8, 8, 8, 8])
        box.bind(minimum_height=box.setter('height'))
        scroll.add_widget(box)

        def center(text, color, fs='16sp', height=30):
            lbl = Label(text=text, font_name=_font(), font_size=fs, color=color, halign='center', valign='middle', size_hint_y=None, height=height)
            lbl.bind(size=lambda i, s: setattr(i, 'text_size', (s[0], None)))
            return lbl

        box.add_widget(center('NOTEPAD', (1, 0, 0, 1), '20sp', 44))
        box.add_widget(center('CLUES', (1, 0, 0, 1), '16sp', 30))
        clue_count = 0
        for item in case.items.values():
            if item.item_type == 'clue':
                box.add_widget(center(f"- {item.display_name}", (0.95, 0.93, 0.86, 1), '14sp', 28))
                clue_count += 1
        if clue_count == 0:
            box.add_widget(center('No clues.', (0.5, 0.5, 0.5, 1), '14sp', 28))
        box.add_widget(center('EVIDENCE', (1, 0, 0, 1), '16sp', 30))
        for suspect in case.suspects.values():
            box.add_widget(center(suspect.name, (1, 0, 0, 1), '15sp', 28))
            ev_count = 0
            for item in case.items.values():
                if item.item_type != 'evidence':
                    continue
                if suspect.name in item.implicates:
                    box.add_widget(center(f"  - {item.display_name} [IMPLICATES]", (0.95, 0.93, 0.86, 1), '14sp', 28))
                    ev_count += 1
                elif suspect.name in item.exonerates:
                    box.add_widget(center(f"  - {item.display_name} [EXONERATES]", (0.95, 0.93, 0.86, 1), '14sp', 28))
                    ev_count += 1
            if ev_count == 0:
                box.add_widget(center('  (no evidence)', (0.5, 0.5, 0.5, 1), '14sp', 28))


class VerifyPanel(Panel):
    key = 'verify'
    title = 'VERIFY'

    def __init__(self, case, **kwargs):
        super().__init__(case, **kwargs)
        self.body.orientation = 'vertical'
        self.body.spacing = 8
        self.results_box = BoxLayout(orientation='vertical', spacing=4, size_hint_y=None)
        self.results_box.bind(minimum_height=self.results_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.results_box)
        self.body.add_widget(scroll)
        run_btn = Button(text='RUN VERIFICATION', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=60)
        run_btn.bind(on_press=self._run)
        self.body.add_widget(run_btn)
        self.promote_btn = Button(text='SAVE VERIFIED', font_name=_font(), font_size='17sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), disabled=True, size_hint_y=None, height=60)
        self.promote_btn.bind(on_press=self._save_verified)
        self.body.add_widget(self.promote_btn)
        self._run()

    def _run(self, instance=None):
        self.results_box.clear_widgets()
        results = verify_gates(self.case)
        all_ok = all(r['ok'] for r in results)
        self.promote_btn.disabled = not all_ok
        for r in results:
            status = '[OK]' if r['ok'] else '[X]'
            color = (0.8, 0.8, 0.8, 1) if r['ok'] else (1, 0, 0, 1)
            text = f"{status} {r['gate']}"
            if r.get('error'):
                text += f"\n    {r['error']}"
            if r.get('convictable'):
                names = ', '.join(self.case.suspects[k].name for k in r['convictable'])
                text += f"\n    Convictable: {names}"
            lbl = Label(text=text, font_name=_font(), font_size='14sp', color=color, halign='left', valign='top', size_hint_y=None)
            lbl.bind(width=lambda i, w: setattr(i, 'text_size', (w, None)))
            lbl.bind(texture_size=lambda i, s: setattr(i, 'height', s[1] + 12))
            self.results_box.add_widget(lbl)

    def _save_verified(self, instance):
        app = App.get_running_app()
        out = Path(app.user_data_dir) / 'verified'
        out.mkdir(parents=True, exist_ok=True)
        (out / 'workshop_case.json').write_text(json.dumps(self.case.to_dict(), indent=2))
        self.promote_btn.text = 'SAVED VERIFIED'


FlavorEditorScreen = None
ImportScreen = None
