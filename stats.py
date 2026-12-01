"""Хранение рекордов между запусками через kivy.storage.jsonstore.JsonStore.

Файл records.json лежит в App.user_data_dir — на Android это приватная папка
приложения, разрешения на память не нужны.
"""
import os

from kivy.app import App
from kivy.storage.jsonstore import JsonStore

_store = None
_memory = {}  # запасной вариант, если хранилище недоступно (например, приложение ещё не запущено)


def _get_store():
    """Лениво открывает records.json; None, если приложение ещё не запущено."""
    global _store
    if _store is not None:
        return _store
    try:
        app = App.get_running_app()
        if app is None:
            return None
        _store = JsonStore(os.path.join(app.user_data_dir, "records.json"))
    except Exception as e:
        print(f"[Warning] Не удалось открыть records.json: {e}")
        _store = None
    return _store


def get_stat(key, default=0):
    """Возвращает сохранённое значение или default."""
    store = _get_store()
    if store is None:
        return _memory.get(key, default)
    try:
        if store.exists(key):
            return store.get(key).get("value", default)
    except Exception as e:
        print(f"[Warning] Ошибка чтения статистики '{key}': {e}")
        return _memory.get(key, default)
    return default


def _set_stat(key, value):
    _memory[key] = value
    store = _get_store()
    if store is None:
        return
    try:
        store.put(key, value=value)
    except Exception as e:
        print(f"[Warning] Ошибка записи статистики '{key}': {e}")


def update_max_stat(key, value):
    """Сохраняет value, если оно больше текущего рекорда. Возвращает актуальный рекорд."""
    current = get_stat(key, 0)
    if value > current:
        _set_stat(key, value)
        return value
    return current


def increment_stat(key):
    """Увеличивает счётчик на 1. Возвращает новое значение."""
    new_value = get_stat(key, 0) + 1
    _set_stat(key, new_value)
    return new_value
