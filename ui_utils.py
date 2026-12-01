"""Общие элементы интерфейса для всех экранов."""
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

TEAL = (0.10, 0.73, 0.61, 1)


def show_styled_popup(title, message, size_hint=(0.88, 0.45)):
    """Окно с прокручиваемым текстом и кнопкой «Понятно».

    Текст переносится по ширине окна и никогда не выходит за его границы:
    длинные правила прокручиваются.
    """
    content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))

    scroll = ScrollView(
        do_scroll_x=False,
        do_scroll_y=True,
        bar_width=dp(4),
        scroll_type=['bars', 'content']
    )

    lbl = Label(
        text=str(message),
        font_size='15sp',
        halign='center',
        valign='middle',
        size_hint_y=None,
        color=(0.93, 0.95, 0.95, 1)
    )

    popup = Popup(
        title=str(title),
        content=content,
        size_hint=size_hint,
        auto_dismiss=True,  # кнопка «Назад» на Android закрывает окно
        title_color=TEAL,
        title_size='17sp',
        separator_color=TEAL
    )

    def _update_text_size(*args):
        lbl.text_size = (popup.width * 0.85, None)

    def _update_height(*args):
        # Короткий текст центрируется, длинный — прокручивается
        lbl.height = max(lbl.texture_size[1] + dp(16), scroll.height)

    popup.bind(size=_update_text_size)
    lbl.bind(texture_size=_update_height)
    scroll.bind(height=_update_height)

    # Начальная ширина до первой раскладки окна
    if size_hint and size_hint[0]:
        popup.width = Window.width * size_hint[0]
    _update_text_size()

    scroll.add_widget(lbl)
    content.add_widget(scroll)

    btn_ok = Button(
        text="Понятно",
        size_hint_y=None,
        height=dp(48),
        bold=True,
        background_normal='',
        background_color=TEAL
    )
    btn_ok.bind(on_release=popup.dismiss)
    content.add_widget(btn_ok)

    popup.open()
    return popup
