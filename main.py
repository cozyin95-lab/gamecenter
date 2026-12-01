import sys
import os
from kivy.app import App
from kivy.resources import resource_add_path
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.core.window import Window
from kivy.utils import platform

from paths import res_path
from stats import get_stat
from ui_utils import show_styled_popup

# Папка проекта — в ресурсы Kivy (работает и на ПК, и на Android)
resource_add_path(res_path(""))

# Размер окна под телефон — только при тестировании на ПК
if platform not in ('android', 'ios'):
    Window.size = (360, 640)
else:
    # Клавиатура не перекрывает поле ввода
    Window.softinput_mode = 'below_target'

# Импорт экранов игр
try:
    from scrabble import ScrabbleScreen
except ImportError:
    ScrabbleScreen = None

try:
    from cities import CitiesScreen
except ImportError:
    CitiesScreen = None

try:
    from hangman import HangmanScreen
except ImportError:
    HangmanScreen = None

try:
    from balda import BaldaScreen
except ImportError:
    BaldaScreen = None


RULES_TEXT = (
    "«Игровой Центр» — сборник из четырёх словесных игр. "
    "Всё работает офлайн: интернет не нужен.\n\n"
    "1. Эрудит — составляйте слова из семи букв на плашках. "
    "Каждая буква приносит очки, чем реже буква, тем их больше.\n\n"
    "2. Игра в города — называйте города России: каждый следующий "
    "начинается на последнюю букву предыдущего. Повторять города нельзя.\n\n"
    "3. Виселица — угадывайте слово по буквам, пока не закончились попытки.\n\n"
    "4. Балда — игра на поле 5×5: ставьте по одной букве и составляйте слова. "
    "Побеждает тот, у кого больше очков.\n\n"
    "Навигация: кнопка «<< Меню» в игре возвращает в главное меню, "
    "кнопка «Новая игра» начинает партию заново, а «?» показывает правила "
    "именно этой игры. На Android кнопка «Назад» тоже возвращает в меню. "
    "Ваши рекорды сохраняются между запусками и доступны в разделе «Рекорды»."
)


class MenuScreen(Screen):
    """Главное меню Игрового Центра."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        main_layout = BoxLayout(
            orientation='vertical',
            padding=[25, 35, 25, 35],
            spacing=15
        )

        # Заголовок
        lbl_title = Label(
            text="[b]Игровой Центр[/b]",
            markup=True,
            font_size='26sp',
            size_hint_y=0.15,
            color=(0.10, 0.73, 0.61, 1)
        )
        main_layout.add_widget(lbl_title)

        lbl_subtitle = Label(
            text="Выберите игру:",
            font_size='16sp',
            size_hint_y=0.08,
            color=(0.7, 0.7, 0.7, 1)
        )
        main_layout.add_widget(lbl_subtitle)

        # Конфигурация меню игр
        games_config = [
            {"name": "1. Эрудит (Scrabble)", "screen_name": "scrabble"},
            {"name": "2. Игра в города", "screen_name": "cities"},
            {"name": "3. Виселица", "screen_name": "hangman"},
            {"name": "4. Балда", "screen_name": "balda"},
        ]

        # Создание кнопок для перехода в игры
        for game in games_config:
            btn = Button(
                text=game["name"],
                font_size='17sp',
                bold=True,
                size_hint_y=0.12,
                background_normal='',
                background_color=(0.20, 0.28, 0.36, 1),
                color=(0.10, 0.73, 0.61, 1)
            )
            btn.bind(on_release=lambda instance, name=game["screen_name"]: self.open_game(name))
            main_layout.add_widget(btn)

        # Компактный ряд: «Рекорды» и «Правила»
        info_row = BoxLayout(size_hint_y=0.08, spacing=10)

        btn_records = Button(
            text="Рекорды",
            font_size='14sp',
            bold=True,
            background_normal='',
            background_color=(0.20, 0.28, 0.36, 1),
            color=(0.10, 0.73, 0.61, 1)
        )
        btn_records.bind(on_release=self.show_records)

        btn_rules = Button(
            text="Правила",
            font_size='14sp',
            bold=True,
            background_normal='',
            background_color=(0.20, 0.28, 0.36, 1),
            color=(0.10, 0.73, 0.61, 1)
        )
        btn_rules.bind(on_release=self.show_rules)

        info_row.add_widget(btn_records)
        info_row.add_widget(btn_rules)
        main_layout.add_widget(info_row)

        # Кнопка полного выхода
        btn_exit = Button(
            text="Выход",
            font_size='16sp',
            bold=True,
            size_hint_y=0.10,
            background_normal='',
            background_color=(0.91, 0.30, 0.24, 1)
        )
        btn_exit.bind(on_release=self.exit_app)
        main_layout.add_widget(btn_exit)

        self.add_widget(main_layout)

    def open_game(self, screen_name):
        if self.manager and self.manager.has_screen(screen_name):
            self.manager.current = screen_name
        else:
            print(f"[Предупреждение] Экран '{screen_name}' не найден в менеджере!")

    def show_records(self, instance):
        """Окно со статистикой из stats.py (читается заново при каждом открытии)."""
        text = (
            "Эрудит\n"
            f"Лучший счёт: {get_stat('scrabble_best', 0)}\n\n"
            "Игра в города\n"
            f"Побед: {get_stat('cities_wins', 0)}\n"
            f"Лучшая серия: {get_stat('cities_streak', 0)}\n\n"
            "Виселица\n"
            f"Угадано слов: {get_stat('hangman_wins', 0)}\n\n"
            "Балда\n"
            f"Сыграно партий: {get_stat('balda_games', 0)}"
        )
        show_styled_popup("Рекорды", text)

    def show_rules(self, instance):
        show_styled_popup("Правила", RULES_TEXT)

    def exit_app(self, instance):
        """Мгновенное закрытие окна приложения и завершение процесса."""
        App.get_running_app().stop()


class GameCenterApp(App):
    def build(self):
        self.title = "Игровой Центр"

        # Менеджер экранов с анимацией затухания
        sm = ScreenManager(transition=FadeTransition(duration=0.12))

        # Добавляем главное меню
        sm.add_widget(MenuScreen(name='menu'))

        # Добавляем экраны игр при их наличии
        if ScrabbleScreen:
            sm.add_widget(ScrabbleScreen(name='scrabble'))
        if CitiesScreen:
            sm.add_widget(CitiesScreen(name='cities'))
        if HangmanScreen:
            sm.add_widget(HangmanScreen(name='hangman'))
        if BaldaScreen:
            sm.add_widget(BaldaScreen(name='balda'))

        self.sm = sm
        # Кнопка «Назад» на Android: из игры — в меню, из меню — выход
        Window.bind(on_keyboard=self.on_back_key)

        return sm

    def on_back_key(self, window, key, *args):
        if key == 27 and self.sm.current != 'menu':
            self.sm.current = 'menu'
            return True
        return False


if __name__ == "__main__":
    GameCenterApp().run()
