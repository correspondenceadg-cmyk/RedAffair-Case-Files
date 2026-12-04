from pathlib import Path

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.graphics import Color, Rectangle
from ...case import load_case, InvestigationItem, SpecialEvent, DialogueNode, Victim
from ..verifier import verify_gates, validate_import


FONT_PATH = str(Path(__file__).resolve().parents[2] / 'fonts' / 'veteran_typewriter.ttf')


def _font():
    return FONT_PATH if Path(FONT_PATH).exists() else 'Roboto'


class WorkshopScreen(Screen):
    SECTIONS = [
        ('home', 'HOME'),
        ('cast', 'CAST'),
        ('evidence', 'EVIDENCE'),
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
        self.case = load_case('classic')

        root = BoxLayout(orientation='horizontal')
        with root.canvas.before:
            Color(0, 0, 0, 1)
            self.bg_rect = Rectangle(size=root.size, pos=root.pos)
        root.bind(size=self._update_bg, pos=self._update_bg)

        rail = BoxLayout(orientation='vertical', size_hint_x=None, width=250,
                         padding=[12, 18], spacing=4)
        with rail.canvas.before:
            Color(0.04, 0.04, 0.04, 1)
            self.rail_bg = Rectangle(size=rail.size, pos=rail.pos)
        rail.bind(size=self._update_rail_bg, pos=self._update_rail_bg)

        title = Label(text='WORKSHOP', font_name=self._font, font_size='22sp',
                      color=(1, 0, 0, 1), size_hint_y=None, height=60)
        rail.add_widget(title)

        for key, label_text in self.SECTIONS:
            btn = Button(text=label_text, font_name=self._font, font_size='15sp',
                         background_color=(0.1, 0.1, 0.1, 1),
                         color=(0.95, 0.93, 0.86, 1),
                         size_hint_y=None, height=54)
            btn.bind(on_press=lambda inst, k=key: self._show_section(k))
            rail.add_widget(btn)

        back = Button(text='MENU', font_name=self._font, font_size='15sp',
                      background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1),
                      size_hint_y=None, height=54)
        back.bind(on_press=self._go_menu)
        rail.add_widget(back)

        self.content = BoxLayout(orientation='vertical', padding=[24, 18], spacing=10)
        root.add_widget(rail)
        root.add_widget(self.content)
        self.add_widget(root)

        self._show_section('home')

    def _update_bg(self, instance, value):
        self.bg_rect.size = instance.size
        self.bg_rect.pos = instance.pos

    def _update_rail_bg(self, instance, value):
        self.rail_bg.size = instance.size
        self.rail_bg.pos = instance.pos

    def _show_section(self, key):
        self.content.clear_widgets()
        self.content.add_widget(self._build_panel(key))

    def _build_panel(self, key):
        if key == 'cast':
            return CastEditorPanel(case=self.case)
        if key == 'evidence':
            return EvidenceEditorPanel(case=self.case)
        if key == 'verify':
            return VerifyPanel(case=self.case)
        if key == 'events':
            return EventsEditorPanel(case=self.case)
        if key == 'dialogue':
            return DialogueEditorPanel(case=self.case)
        if key == 'meta':
            return MetaEditorPanel(case=self.case)
        if key == 'import':
            return ImportPanel(case=self.case)
        label = Label(text=f'SECTION: {key.upper()}\n\nSKELETON',
                      font_name=self._font, font_size='20sp',
                      color=(1, 0, 0, 1), halign='center', valign='middle')
        label.bind(size=lambda inst, size: setattr(inst, 'text_size', (size[0], None)))
        return label

    def _go_menu(self, instance):
        self.manager.current = 'menu'



class CastEditorPanel(BoxLayout):
    def __init__(self, case, **kwargs):
        super().__init__(orientation='horizontal', spacing=8, **kwargs)
        self.case = case
        self.selected_key = case.killer_key or (next(iter(case.suspects)) if case.suspects else None)

        left = BoxLayout(orientation='vertical', size_hint_x=0.34, spacing=6)
        left.add_widget(Label(text='CAST', font_name=_font(), font_size='18sp', color=(1, 0, 0, 1), size_hint_y=None, height=40))
        self.list_box = BoxLayout(orientation='vertical', spacing=2, size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.list_box)
        left.add_widget(scroll)

        right = BoxLayout(orientation='vertical', spacing=6, padding=[10, 0, 0, 0])
        self.name_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.role_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.age_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.traits_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.alibi_input = TextInput(font_name=_font(), font_size='16sp', multiline=True, size_hint_y=None, height=80)
        self.description_input = TextInput(font_name=_font(), font_size='16sp', multiline=True, size_hint_y=None, height=120)

        right.add_widget(Label(text='NAME', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.name_input)
        right.add_widget(Label(text='ROLE', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.role_input)
        right.add_widget(Label(text='AGE', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.age_input)
        right.add_widget(Label(text='TRAITS (COMMA SEPARATED)', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.traits_input)
        right.add_widget(Label(text='ALIBI', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.alibi_input)
        right.add_widget(Label(text='DESCRIPTION', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.description_input)

        save_btn = Button(text='SAVE CAST MEMBER', font_name=_font(), font_size='16sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=56)
        save_btn.bind(on_press=self._save)
        right.add_widget(save_btn)

        self.add_widget(left)
        self.add_widget(right)

        self._refresh_list()
        self._load_selected()

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for key, sus in self.case.suspects.items():
            label = sus.name
            if key == self.case.killer_key:
                label += " [KILLER]"
            btn = Button(text=label, font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=48)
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
        self.alibi_input.text = getattr(sus, "alibi", "") or ""
        self.description_input.text = getattr(sus, "description", "") or ""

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
        sus.alibi = self.alibi_input.text.strip()
        sus.description = self.description_input.text.strip()
        self._refresh_list()




class EvidenceEditorPanel(BoxLayout):
    def __init__(self, case, **kwargs):
        super().__init__(orientation='horizontal', spacing=8, **kwargs)
        self.case = case
        self.selected_id = next(iter(case.items)) if case.items else None

        left = BoxLayout(orientation='vertical', size_hint_x=0.34, spacing=6)
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=48)
        header.add_widget(Label(text='EVIDENCE', font_name=_font(), font_size='18sp', color=(1, 0, 0, 1)))
        add_btn = Button(text='[+]', font_name=_font(), font_size='16sp', size_hint_x=None, width=60,
                         background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1))
        add_btn.bind(on_press=self._add_item)
        header.add_widget(add_btn)
        left.add_widget(header)

        self.list_box = BoxLayout(orientation='vertical', spacing=2, size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.list_box)
        left.add_widget(scroll)

        right = BoxLayout(orientation='vertical', spacing=6, padding=[10, 0, 0, 0])
        self.id_label = Label(text='-', font_name=_font(), font_size='14sp', color=(0.8, 0.8, 0.8, 1), size_hint_y=None, height=24)
        self.display_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.type_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.category_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.prose_input = TextInput(font_name=_font(), font_size='16sp', multiline=True, size_hint_y=None, height=120)
        self.room_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.spot_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.acquisition_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.implicates_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.exonerates_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.misleading_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)

        right.add_widget(Label(text='ITEM ID', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.id_label)
        right.add_widget(Label(text='DISPLAY NAME', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.display_input)
        right.add_widget(Label(text='TYPE (evidence|clue)', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.type_input)
        right.add_widget(Label(text='CATEGORY', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.category_input)
        right.add_widget(Label(text='PROSE', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.prose_input)
        right.add_widget(Label(text='ROOM', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.room_input)
        right.add_widget(Label(text='SPOT', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.spot_input)
        right.add_widget(Label(text='ACQUISITION', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.acquisition_input)
        right.add_widget(Label(text='IMPLICATES (COMMA SEPARATED)', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.implicates_input)
        right.add_widget(Label(text='EXONERATES (COMMA SEPARATED)', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.exonerates_input)
        right.add_widget(Label(text='MISLEADING (true|false)', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.misleading_input)

        save_btn = Button(text='SAVE EVIDENCE', font_name=_font(), font_size='16sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=56)
        save_btn.bind(on_press=self._save)
        right.add_widget(save_btn)

        self.add_widget(left)
        self.add_widget(right)

        self._refresh_list()
        self._load_selected()

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for item_id, item in self.case.items.items():
            label = f"{item_id} {item.display_name}"
            if item.item_type == 'clue':
                label += " [CLUE]"
            btn = Button(text=label, font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=48)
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
        self.type_input.text = item.item_type
        self.category_input.text = item.category
        self.prose_input.text = item.prose
        self.room_input.text = item.room
        self.spot_input.text = item.spot
        self.acquisition_input.text = item.acquisition
        self.implicates_input.text = ", ".join(item.implicates)
        self.exonerates_input.text = ", ".join(item.exonerates)
        self.misleading_input.text = "true" if item.misleading else "false"

    def _save(self, instance):
        item = self.case.items.get(self.selected_id)
        if not item:
            return
        item.display_name = self.display_input.text.strip() or item.display_name
        new_type = self.type_input.text.strip().lower()
        if new_type in ("evidence", "clue"):
            item.item_type = new_type
        item.category = self.category_input.text.strip()
        item.prose = self.prose_input.text.strip()
        item.room = self.room_input.text.strip()
        item.spot = self.spot_input.text.strip()
        new_acq = self.acquisition_input.text.strip().lower()
        if new_acq in ("search", "examine", "take", "body_search", "coercion", "container_open"):
            item.acquisition = new_acq
        item.implicates = [t.strip() for t in self.implicates_input.text.split(',') if t.strip()]
        item.exonerates = [t.strip() for t in self.exonerates_input.text.split(',') if t.strip()]
        item.misleading = self.misleading_input.text.strip().lower() in ("true", "1", "yes")
        self._refresh_list()

    def _add_item(self, instance):
        idx = len(self.case.items) + 1
        item_id = f"E-{idx:02d}"
        while item_id in self.case.items:
            idx += 1
            item_id = f"E-{idx:02d}"
        self.case.items[item_id] = InvestigationItem(item_id=item_id, display_name=f"Evidence {idx}")
        self.selected_id = item_id
        self._refresh_list()
        self._load_selected()



class VerifyPanel(BoxLayout):
    def __init__(self, case, **kwargs):
        super().__init__(orientation='vertical', spacing=8, **kwargs)
        self.case = case
        self.results_box = BoxLayout(orientation='vertical', spacing=4, size_hint_y=None)
        self.results_box.bind(minimum_height=self.results_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1)); scroll.add_widget(self.results_box); self.add_widget(scroll)
        run_btn = Button(text='RUN VERIFICATION', font_name=_font(), font_size='16sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=56)
        run_btn.bind(on_press=self._run); self.add_widget(run_btn)
        self._run()
    def _run(self, instance=None):
        self.results_box.clear_widgets()
        for r in verify_gates(self.case):
            status = '[OK]' if r['ok'] else '[X]'
            color = (0.8, 0.8, 0.8, 1) if r['ok'] else (1, 0, 0, 1)
            text = f"{status} {r['gate']}"
            if r.get('error'):
                text += f"\n    {r['error']}"
            if r.get('convictable'):
                names = ', '.join(self.case.suspects[k].name for k in r['convictable'])
                text += f"\n    Convictable: {names}"
            lbl = Label(text=text, font_name=_font(), font_size='14sp', color=color, halign='left', valign='top', size_hint_y=None)
            lbl.bind(width=lambda inst, w: setattr(inst, 'text_size', (w, None)))
            lbl.bind(texture_size=lambda inst, size: setattr(inst, 'height', size[1] + 12))
            self.results_box.add_widget(lbl)




class EventsEditorPanel(BoxLayout):
    EVENT_TYPES = ['BLACKOUT', 'UNEXPECTED_VISITOR', 'DECOMPRESSION', 'CONFESSION', 'SUSPECT_ESCAPE', 'LOCKDOWN']

    def __init__(self, case, **kwargs):
        super().__init__(orientation='horizontal', spacing=8, **kwargs)
        self.case = case
        self.selected_id = case.special_events[0].event_id if case.special_events else None

        left = BoxLayout(orientation='vertical', size_hint_x=0.34, spacing=6)
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=48)
        header.add_widget(Label(text='EVENTS', font_name=_font(), font_size='18sp', color=(1, 0, 0, 1)))
        self.add_btn = Button(text='[+]', font_name=_font(), font_size='16sp', size_hint_x=None, width=60,
                              background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1))
        self.add_btn.bind(on_press=self._add_event)
        header.add_widget(self.add_btn)
        left.add_widget(header)

        self.list_box = BoxLayout(orientation='vertical', spacing=2, size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.list_box)
        left.add_widget(scroll)

        right = BoxLayout(orientation='vertical', spacing=6, padding=[10, 0, 0, 0])
        self.id_label = Label(text='-', font_name=_font(), font_size='14sp', color=(0.8, 0.8, 0.8, 1), size_hint_y=None, height=24)
        self.type_spinner = Spinner(text='BLACKOUT', values=self.EVENT_TYPES, font_name=_font(), font_size='16sp', size_hint_y=None, height=48)
        self.mode_spinner = Spinner(text='free', values=['free', 'scripted'], font_name=_font(), font_size='16sp', size_hint_y=None, height=48)
        self.trigger_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.prose_input = TextInput(font_name=_font(), font_size='16sp', multiline=True, size_hint_y=None, height=160)

        right.add_widget(Label(text='EVENT ID', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.id_label)
        right.add_widget(Label(text='TYPE', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.type_spinner)
        right.add_widget(Label(text='TRIGGER MODE', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.mode_spinner)
        right.add_widget(Label(text='TRIGGER', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.trigger_input)
        right.add_widget(Label(text='PROSE', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.prose_input)

        save_btn = Button(text='SAVE EVENT', font_name=_font(), font_size='16sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=56)
        save_btn.bind(on_press=self._save)
        right.add_widget(save_btn)

        self.add_widget(left)
        self.add_widget(right)

        self._refresh_list()
        self._load_selected()

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for event in self.case.special_events:
            label = f"{event.event_id} {event.event_type}"
            btn = Button(text=label, font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=48)
            btn.bind(on_press=lambda inst, eid=event.event_id: self._select(eid))
            self.list_box.add_widget(btn)
        self.add_btn.disabled = len(self.case.special_events) >= self.case.event_limit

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
        self.trigger_input.text = event.trigger
        self.prose_input.text = event.prose

    def _save(self, instance):
        event = next((e for e in self.case.special_events if e.event_id == self.selected_id), None)
        if not event:
            return
        event.event_type = self.type_spinner.text
        event.trigger_mode = self.mode_spinner.text
        event.trigger = self.trigger_input.text.strip()
        event.prose = self.prose_input.text.strip()
        self._refresh_list()

    def _add_event(self, instance):
        if len(self.case.special_events) >= self.case.event_limit:
            return
        idx = len(self.case.special_events) + 1
        event_id = f"EV-{idx:02d}"
        self.case.special_events.append(SpecialEvent(event_id=event_id, event_type='BLACKOUT', trigger_mode='free', trigger='', prose=''))
        self.selected_id = event_id
        self._refresh_list()
        self._load_selected()




class DialogueEditorPanel(BoxLayout):
    CATEGORIES = ['introduction', 'motive', 'gossip', 'confrontation', 'fight', 'surrender', 'cuff', 'reaction_evidence', 'reaction_event', 'reaction_suspect']

    def __init__(self, case, **kwargs):
        super().__init__(orientation='horizontal', spacing=8, **kwargs)
        self.case = case
        self.selected_id = case.dialogue_nodes[0].node_id if case.dialogue_nodes else None

        left = BoxLayout(orientation='vertical', size_hint_x=0.34, spacing=6)
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=48)
        header.add_widget(Label(text='DIALOGUE', font_name=_font(), font_size='18sp', color=(1, 0, 0, 1)))
        add_btn = Button(text='[+]', font_name=_font(), font_size='16sp', size_hint_x=None, width=60,
                         background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1))
        add_btn.bind(on_press=self._add_node)
        header.add_widget(add_btn)
        left.add_widget(header)

        self.list_box = BoxLayout(orientation='vertical', spacing=2, size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.list_box)
        left.add_widget(scroll)

        right = BoxLayout(orientation='vertical', spacing=6, padding=[10, 0, 0, 0])
        self.id_label = Label(text='-', font_name=_font(), font_size='14sp', color=(0.8, 0.8, 0.8, 1), size_hint_y=None, height=24)
        self.category_spinner = Spinner(text='introduction', values=self.CATEGORIES, font_name=_font(), font_size='16sp', size_hint_y=None, height=48)
        self.speaker_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.target_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=48)
        self.text_input = TextInput(font_name=_font(), font_size='16sp', multiline=True, size_hint_y=None, height=180)

        right.add_widget(Label(text='NODE ID', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.id_label)
        right.add_widget(Label(text='CATEGORY', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.category_spinner)
        right.add_widget(Label(text='SPEAKER', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.speaker_input)
        right.add_widget(Label(text='TARGET', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.target_input)
        right.add_widget(Label(text='TEXT', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        right.add_widget(self.text_input)

        save_btn = Button(text='SAVE NODE', font_name=_font(), font_size='16sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=56)
        save_btn.bind(on_press=self._save)
        right.add_widget(save_btn)

        self.add_widget(left)
        self.add_widget(right)

        self._refresh_list()
        self._load_selected()

    def _refresh_list(self):
        self.list_box.clear_widgets()
        for node in self.case.dialogue_nodes:
            label = f"{node.node_id} {node.category}"
            btn = Button(text=label, font_name=_font(), font_size='15sp', background_color=(0.1, 0.1, 0.1, 1), color=(0.95, 0.93, 0.86, 1), size_hint_y=None, height=48)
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

    def _add_node(self, instance):
        idx = len(self.case.dialogue_nodes) + 1
        node_id = f"DLG-{idx:02d}"
        self.case.dialogue_nodes.append(DialogueNode(node_id=node_id, category='introduction', speaker='', target='', text=''))
        self.selected_id = node_id
        self._refresh_list()
        self._load_selected()




class MetaEditorPanel(BoxLayout):
    def __init__(self, case, **kwargs):
        super().__init__(orientation='vertical', spacing=8, padding=[10, 0, 0, 0], **kwargs)
        self.case = case

        self.title_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=56)
        self.required_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=56)
        self.victim_name_input = TextInput(font_name=_font(), font_size='16sp', multiline=False, size_hint_y=None, height=56)
        self.victim_desc_input = TextInput(font_name=_font(), font_size='16sp', multiline=True, size_hint_y=None, height=160)

        self.add_widget(Label(text='TITLE', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        self.add_widget(self.title_input)
        self.add_widget(Label(text='REQUIRED INCRIMINATING', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        self.add_widget(self.required_input)
        self.add_widget(Label(text='VICTIM NAME', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        self.add_widget(self.victim_name_input)
        self.add_widget(Label(text='VICTIM DESCRIPTION', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        self.add_widget(self.victim_desc_input)

        save_btn = Button(text='SAVE META', font_name=_font(), font_size='16sp', background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1), size_hint_y=None, height=56)
        save_btn.bind(on_press=self._save)
        self.add_widget(save_btn)

        self._load()

    def _load(self):
        self.title_input.text = self.case.title or ""
        self.required_input.text = str(self.case.required_incriminating)
        if self.case.victim:
            self.victim_name_input.text = self.case.victim.name or ""
            self.victim_desc_input.text = self.case.victim.description or ""
        else:
            self.victim_name_input.text = ""
            self.victim_desc_input.text = ""

    def _save(self, instance):
        self.case.title = self.title_input.text.strip()
        try:
            self.case.required_incriminating = int(self.required_input.text.strip())
        except Exception:
            pass
        if not self.case.victim:
            self.case.victim = Victim()
        self.case.victim.name = self.victim_name_input.text.strip()
        self.case.victim.description = self.victim_desc_input.text.strip()




class ImportPanel(BoxLayout):
    def __init__(self, case, **kwargs):
        super().__init__(orientation='vertical', spacing=8, padding=[10, 0, 0, 0], **kwargs)
        self.case = case

        self.json_input = TextInput(font_name=_font(), font_size='14sp', multiline=True, size_hint_y=None, height=320,
                                    background_color=(0.08, 0.08, 0.08, 1), foreground_color=(0.95, 0.93, 0.86, 1))
        self.result_label = Label(text='Paste JSON and run validation.', font_name=_font(), font_size='14sp',
                                  color=(0.8, 0.8, 0.8, 1), halign='left', valign='top', size_hint_y=None, height=160)
        self.result_label.bind(width=lambda inst, w: setattr(inst, 'text_size', (w, None)))

        validate_btn = Button(text='VALIDATE IMPORT', font_name=_font(), font_size='16sp',
                              background_color=(0.2, 0, 0, 1), color=(1, 1, 1, 1),
                              size_hint_y=None, height=56)
        validate_btn.bind(on_press=self._validate)

        self.add_widget(Label(text='PASTE JSON', font_name=_font(), font_size='14sp', color=(1, 0, 0, 1), size_hint_y=None, height=24))
        self.add_widget(self.json_input)
        self.add_widget(validate_btn)
        self.add_widget(self.result_label)

    def _validate(self, instance):
        raw = self.json_input.text.strip()
        if not raw:
            self.result_label.text = '[X] Paste JSON first'
            self.result_label.color = (1, 0, 0, 1)
            return
        ok, msg = validate_import(raw)
        self.result_label.text = ('[OK] ' if ok else '[X] ') + msg
        self.result_label.color = (0.8, 0.8, 0.8, 1) if ok else (1, 0, 0, 1)



FlavorEditorScreen = None
ImportScreen = None
