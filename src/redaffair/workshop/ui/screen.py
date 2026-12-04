from pathlib import Path

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Rectangle
from ...case import load_case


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



FlavorEditorScreen = None
ImportScreen = None
