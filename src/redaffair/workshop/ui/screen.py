from pathlib import Path

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.graphics import Color, Rectangle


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
        label = Label(text=f'SECTION: {key.upper()}\n\nSKELETON',
                      font_name=self._font, font_size='20sp',
                      color=(1, 0, 0, 1), halign='center', valign='middle')
        label.bind(size=lambda inst, size: setattr(inst, 'text_size', (size[0], None)))
        return label

    def _go_menu(self, instance):
        self.manager.current = 'menu'


FlavorEditorScreen = None
ImportScreen = None
