import os
from paths import res_path
import random
from kivy.metrics import dp
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock

from stats import update_max_stat, increment_stat
from ui_utils import show_styled_popup


RULES_TEXT = (
    "Как играть в «Города»:\n\n"
    "1. Вы ходите первым: введите любой город из базы игры и нажмите «Отправить».\n\n"
    "2. Компьютер называет город на последнюю букву вашего. "
    "Если город оканчивается на «Ь», «Ы» или «Ъ», берётся предыдущая буква.\n\n"
    "3. Затем вы называете город на последнюю букву города компьютера. "
    "Так продолжается по очереди.\n\n"
    "4. Города повторять нельзя.\n\n"
    "5. Не можете вспомнить город? Нажмите красную кнопку «Сдаться»: "
    "игра подскажет, какой город можно было назвать, и начнётся новая партия.\n\n"
    "6. Вы побеждаете, если у компьютера закончились города.\n\n"
    "Победы и лучшая серия (сколько городов вы назвали за партию) "
    "сохраняются в разделе «Рекорды»."
)


class CitiesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # Загрузка базы городов
        self.cities_pool = self.load_cities("cities_db.txt")
        self.used_cities = set()
        self.last_letter = ""
        self.player_turn = True
        self.player_count = 0      # сколько городов назвал игрок в текущей партии
        self.game_over = False
        self._bot_event = None     # отложенный ход компьютера (чтобы его можно было отменить)

        # Главный контейнер
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(6))

        # 1. Верхняя панель навигации: «Меню», «Новая игра», «?», «Сдаться»
        top_bar = BoxLayout(size_hint_y=0.08, spacing=dp(5))
        btn_back = Button(
            text="<< Меню",
            size_hint_x=0.25,
            font_size='14sp',
            background_normal='',
            background_color=(0.20, 0.28, 0.36, 1),
            color=(0.10, 0.73, 0.61, 1),
            bold=True
        )
        btn_back.bind(on_release=self.go_back)

        btn_restart = Button(
            text="Новая игра",
            size_hint_x=0.30,
            font_size='14sp',
            background_normal='',
            background_color=(0.10, 0.73, 0.61, 1),
            bold=True
        )
        btn_restart.bind(on_release=lambda x: self.restart_game())

        btn_help = Button(
            text="?",
            size_hint_x=0.11,
            font_size='18sp',
            background_normal='',
            background_color=(0.20, 0.28, 0.36, 1),
            color=(0.10, 0.73, 0.61, 1),
            bold=True
        )
        btn_help.bind(on_release=lambda x: self.show_help())

        btn_giveup = Button(
            text="Сдаться",
            size_hint_x=0.34,
            font_size='14sp',
            background_normal='',
            background_color=(0.91, 0.30, 0.24, 1),
            bold=True
        )
        btn_giveup.bind(on_release=lambda x: self.give_up())

        top_bar.add_widget(btn_back)
        top_bar.add_widget(btn_restart)
        top_bar.add_widget(btn_help)
        top_bar.add_widget(btn_giveup)
        main_layout.add_widget(top_bar)

        # 2. Информационная плашка (чей ход / какая буква)
        self.lbl_status = Label(
            text="Ваш ход! Начните с любого города.",
            font_size='16sp',
            bold=True,
            size_hint_y=0.07,
            color=(0.10, 0.73, 0.61, 1),
            halign='center'
        )
        main_layout.add_widget(self.lbl_status)

        # 3. Область истории сообщений (Чат/Scroll)
        self.scroll = ScrollView(size_hint_y=0.69)
        self.history_layout = BoxLayout(
            orientation='vertical',
            spacing=dp(2),
            padding=[dp(4), dp(2)],
            size_hint_y=None
        )
        self.history_layout.bind(minimum_height=self.history_layout.setter('height'))
        self.scroll.add_widget(self.history_layout)
        main_layout.add_widget(self.scroll)

        # 4. Панель ввода (Поле + Кнопка Отправить)
        input_bar = BoxLayout(size_hint_y=0.10, spacing=dp(5))
        self.txt_input = TextInput(
            hint_text="Введите город...",
            multiline=False,
            font_size='16sp',
            size_hint_x=0.7,
            padding=[dp(10), dp(10), dp(10), dp(10)]
        )
        self.txt_input.bind(on_text_validate=lambda x: self.handle_player_turn())

        btn_send = Button(
            text="Отправить",
            size_hint_x=0.3,
            background_normal='',
            background_color=(0.10, 0.73, 0.61, 1),
            bold=True
        )
        btn_send.bind(on_release=lambda x: self.handle_player_turn())

        input_bar.add_widget(self.txt_input)
        input_bar.add_widget(btn_send)
        main_layout.add_widget(input_bar)

        self.add_widget(main_layout)
        self.system_message("Игра началась! Введите название любого города.")

    def load_cities(self, filename):
        """Загрузка городов из файла."""
        cities = set()
        filename = res_path(filename)
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    for line in f:
                        city = line.strip().lower().replace('ё', 'е')
                        if city:
                            cities.add(city)
                return cities
            except Exception as e:
                print(f"[Warning] Ошибка чтения базы городов: {e}")

        # Резервный набор, если файл отсутствует
        return {"москва", "анапа", "архангельск", "воронеж", "иркутск", "казань", "новгород"}

    def append_to_history(self, sender, text, color):
        """Добавляет новое сообщение в историю с компактной автовысотой."""
        lbl = Label(
            text=f"[b]{sender}:[/b] {text}",
            markup=True,
            font_size='15sp',
            size_hint_y=None,
            color=color,
            halign='left',
            valign='middle',
            padding=[0, dp(2)]
        )
        lbl.bind(
            width=lambda inst, val: setattr(inst, 'text_size', (val, None)),
            texture_size=lambda inst, val: setattr(inst, 'height', val[1] + dp(4))
        )
        self.history_layout.add_widget(lbl)
        # Автопрокрутка вниз
        Clock.schedule_once(lambda dt: setattr(self.scroll, 'scroll_y', 0))

    def system_message(self, text):
        """Системное сообщение сервиса."""
        lbl = Label(
            text=f"[i]{text}[/i]",
            markup=True,
            font_size='13sp',
            size_hint_y=None,
            color=(0.7, 0.7, 0.7, 1),
            halign='center',
            valign='middle',
            padding=[0, dp(2)]
        )
        lbl.bind(
            width=lambda inst, val: setattr(inst, 'text_size', (val, None)),
            texture_size=lambda inst, val: setattr(inst, 'height', val[1] + dp(4))
        )
        self.history_layout.add_widget(lbl)

    def get_valid_letter(self, city):
        """Определяет правильную последнюю букву с учетом правил русского языка."""
        last_char = city[-1]
        if last_char in ["ь", "ы", "ъ"] and len(city) > 1:
            last_char = city[-2]
        return last_char

    def handle_player_turn(self):
        """Логика хода игрока."""
        if not self.player_turn:
            return

        city = self.txt_input.text.lower().strip().replace('ё', 'е')
        self.txt_input.text = ""

        if not city:
            return

        # Валидация хода
        if city not in self.cities_pool:
            show_styled_popup("Внимание", "Я не знаю такого города (или его нет в нашей базе)!")
            return
        if city in self.used_cities:
            show_styled_popup("Внимание", f"Город '{city.title()}' уже использовался в этой игре!")
            return
        if self.last_letter and city[0] != self.last_letter:
            show_styled_popup("Внимание", f"Город должен начинаться на букву '{self.last_letter.upper()}'!")
            return

        # Принимаем ход игрока
        self.used_cities.add(city)
        self.player_count += 1
        update_max_stat('cities_streak', self.player_count)
        self.append_to_history("Вы", city.title(), (0.92, 0.94, 0.94, 1))

        self.last_letter = self.get_valid_letter(city)
        self.player_turn = False
        self.lbl_status.text = f"Компьютер думает над буквой '{self.last_letter.upper()}'..."

        # Реалистичная задержка для ответа бота
        self._bot_event = Clock.schedule_once(lambda dt: self.handle_computer_turn(), 0.8)

    def handle_computer_turn(self):
        """Логика хода компьютера."""
        self._bot_event = None
        options = [c for c in self.cities_pool if c.startswith(self.last_letter) and c not in self.used_cities]

        if not options:
            self.append_to_history("Бот", "У меня закончились города... Вы победили!", (0.10, 0.73, 0.61, 1))
            self.game_over = True
            increment_stat('cities_wins')
            update_max_stat('cities_streak', self.player_count)
            show_styled_popup("Победа!", "Поздравляем! Компьютер признал поражение.")
            self.lbl_status.text = "Игра завершена."
            return

        bot_city = random.choice(options)
        self.used_cities.add(bot_city)
        self.append_to_history("Бот", bot_city.title(), (0.10, 0.73, 0.61, 1))

        self.last_letter = self.get_valid_letter(bot_city)
        self.player_turn = True
        self.lbl_status.text = f"Ваш ход! Назовите город на букву: '{self.last_letter.upper()}'"

    def restart_game(self):
        """Перезапуск сессии."""
        if self._bot_event is not None:
            self._bot_event.cancel()
            self._bot_event = None
        self.game_over = False
        self.player_count = 0
        self.used_cities.clear()
        self.last_letter = ""
        self.player_turn = True
        self.history_layout.clear_widgets()
        self.txt_input.text = ""
        self.lbl_status.text = "Ваш ход! Начните с любого города."
        self.system_message("Игра перезапущена. Напишите любой город.")

    def give_up(self):
        """Игрок сдаётся: показываем возможный город, сохраняем рекорд, начинаем новую партию."""
        if self.game_over:
            show_styled_popup("Внимание", "Партия уже завершена. Нажмите «Новая игра».")
            return
        if not self.player_turn:
            return  # компьютер сейчас отвечает — подождите секунду

        named = self.player_count
        options = [
            c for c in self.cities_pool
            if c not in self.used_cities and (not self.last_letter or c.startswith(self.last_letter))
        ]

        update_max_stat('cities_streak', named)

        if options:
            hint = random.choice(options).title()
            text = f"Вы сдались! Можно было назвать: {hint}. Названо городов: {named}"
        else:
            text = f"Вы сдались! В базе не осталось подходящих городов. Названо городов: {named}"

        self.restart_game()
        show_styled_popup("Вы сдались", text)

    def show_help(self):
        show_styled_popup("Города — правила", RULES_TEXT)

    def go_back(self, instance):
        """Возврат в Главное меню."""
        if self.manager:
            self.manager.current = 'menu'


# Блок для отдельного автономного тестирования файла
if __name__ == "__main__":
    from kivy.app import App
    from kivy.core.window import Window

    Window.size = (360, 640)

    class TestApp(App):
        def build(self):
            return CitiesScreen()

    TestApp().run()
