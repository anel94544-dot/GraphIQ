# from flask import Flask, request, jsonify
# from flask_cors import CORS
# import psycopg2
# from datetime import date
# import threading
# import time
# import win32gui
# import win32process
# import psutil
#
# app = Flask(__name__)
# CORS(app)
#
# DB_CONFIG = {
#     "dbname": "your_dbname",
#     "user": "your_user",
#     "password": "your_password",
#     "host": "your_host",
#     "port": "your_port"
# }
#
# activity_buffer = {}
# CHECK_INTERVAL = 10
# DB_SAVE_INTERVAL = 60
# USER_ID = 1
#
# # Состояние браузера для JS
# browser_active = False
#
# # ================== Python мониторинг ==================
# def get_active_app_name():
#     global browser_active
#     try:
#         hwnd = win32gui.GetForegroundWindow()
#         if not hwnd:
#             browser_active = False
#             return None
#
#         _, pid = win32process.GetWindowThreadProcessId(hwnd)
#         process = psutil.Process(pid)
#         process_name = process.name().lower()
#         window_title = win32gui.GetWindowText(hwnd).strip()
#
#         if window_title in ("Program Manager", ""):
#             browser_active = False
#             return None
#
#         if process_name in ("chrome.exe", "msedge.exe", "firefox.exe"):
#             browser_active = True  # браузер активен
#             return "Browser"
#
#         browser_active = False
#         return window_title or process_name.title()
#     except Exception as e:
#         print("Ошибка получения активного приложения:", e)
#         browser_active = False
#         return None
#
# def activity_loop():
#     while True:
#         try:
#             app_name = get_active_app_name()
#             today = date.today()
#             if app_name:
#                 key = (app_name, today)
#                 activity_buffer[key] = activity_buffer.get(key, 0) + CHECK_INTERVAL
#                 print(f"🟢 {app_name} | +{CHECK_INTERVAL} сек")
#         except Exception as e:
#             print("Ошибка в activity_loop:", e)
#         time.sleep(CHECK_INTERVAL)
#
# def save_loop():
#     while True:
#         time.sleep(DB_SAVE_INTERVAL)
#         if not activity_buffer:
#             continue
#         try:
#             conn = psycopg2.connect(**DB_CONFIG)
#             cur = conn.cursor()
#             for (app_name, activity_date), seconds in list(activity_buffer.items()):
#                 cur.execute("""
#                     INSERT INTO activity_monitoring (user_id, app_name, total_seconds, activity_date)
#                     VALUES (%s, %s, %s, %s)
#                     ON CONFLICT (user_id, app_name, activity_date)
#                     DO UPDATE SET total_seconds = activity_monitoring.total_seconds + EXCLUDED.total_seconds;
#                 """, (USER_ID, app_name, seconds, activity_date))
#             conn.commit()
#             activity_buffer.clear()
#             cur.close()
#             conn.close()
#             print("💾 Данные из буфера сохранены в БД")
#         except Exception as e:
#             print("Ошибка подключения к БД:", e)
#
# def start_monitoring():
#     threading.Thread(target=activity_loop, daemon=True).start()
#     threading.Thread(target=save_loop, daemon=True).start()
#
# # ================== JS логирование ==================
# @app.route("/log_activity", methods=["POST"])
# def log_activity():
#     try:
#         data = request.json
#         site_times = data.get("site_times", {})
#         today = date.today()
#
#         if not site_times:
#             return jsonify({"status": "ok", "message": "Нет данных для сохранения"})
#
#         conn = psycopg2.connect(**DB_CONFIG)
#         cur = conn.cursor()
#         for site, seconds in site_times.items():
#             cur.execute("""
#                 INSERT INTO activity_monitoring (user_id, app_name, total_seconds, activity_date)
#                 VALUES (%s, %s, %s, %s)
#                 ON CONFLICT (user_id, app_name, activity_date)
#                 DO UPDATE SET total_seconds = activity_monitoring.total_seconds + EXCLUDED.total_seconds;
#             """, (USER_ID, site, seconds, today))
#         conn.commit()
#         cur.close()
#         conn.close()
#
#         print(f"🌐 Данные с сайтов сохранены: {site_times}")
#         return jsonify({"status": "ok"})
#     except Exception as e:
#         print("Ошибка в /log_activity:", e)
#         return jsonify({"status": "error", "message": str(e)}), 500
#
# # ================== Эндпоинт для JS ==================
# @app.route("/browser_status", methods=["GET"])
# def browser_status():
#     return jsonify({"browser_active": browser_active})
#
# # ================== Запуск ==================
# if __name__ == "__main__":
#     start_monitoring()
#     app.run(port=5000, debug=False)
#




import flet as ft
from flet_route import Routing, path, Basket
from functools import wraps

from pages.Login import Login_page
from pages.SignUp import SignUP_page
from pages.home import Home_page
from pages.loading import Loading_page
from pages.profile import Profile_page
from pages.settings import Setting_page
from pages.schedule import Schedule_page
from pages.Detaiz_page import Detalization_page


class Router:
    def __init__(self, page: ft.Page):
        self.page = page
        self.user_id = None  # Храним ID пользователя здесь
        self.username = None  # Храним имя пользователя здесь

        def auth_required(view_func):
            """Декоратор для проверки авторизации"""

            @wraps(view_func)
            def wrapper(page: ft.Page, basket: Basket, params):
                # Проверяем user_id в классе Router
                if not self.user_id:
                    print(f"Пользователь не авторизован. Перенаправление на /login")
                    page.go("/login")
                    return ft.View(route="/login", controls=[])
                # Передаем данные авторизации в basket для использования в странице
                basket.user_id = self.user_id
                basket.username = self.username
                return view_func(page, basket, params)

            return wrapper

        # Функции для управления авторизацией
        def set_auth(user_id: str, username: str):
            """Устанавливает данные авторизации"""
            self.user_id = user_id
            self.username = username
            print(f"Пользователь авторизован: {username} (ID: {user_id})")
            # После установки авторизации перенаправляем на главную страницу
            page.go("/home")

        def clear_auth():
            """Очищает данные авторизации"""
            self.user_id = None
            self.username = None
            print("Данные авторизации очищены")
            # Перенаправляем на страницу логина
            page.go("/login")

        # Передаем функции управления авторизацией в глобальные переменные страницы
        self.page.set_auth = set_auth
        self.page.clear_auth = clear_auth
        self.page.get_user_id = lambda: self.user_id
        self.page.get_username = lambda: self.username

        # Определяем все роуты
        self.app_routes = [
            # Публичные роуты (без авторизации)
            path(url="/", clear=True, view=self.public_redirect),  # Новый роут для перенаправления
            path(url="/home", clear=False, view=self.public_home),  # Изменено на публичный доступ
            path(url="/loading", clear=False, view=Loading_page),
            path(url="/login", clear=True, view=Login_page),
            path(url="/signup", clear=False, view=SignUP_page),

            # Защищенные роуты (требуют авторизации)
            path(url="/profile", clear=False, view=auth_required(Profile_page)),
            path(url="/setting", clear=False, view=auth_required(Setting_page)),
            path(url="/schedule", clear=False, view=auth_required(Schedule_page)),
            path(url="/detaliz", clear=True, view=auth_required(Detalization_page)),
        ]

        Routing(
            page=self.page,
            app_routes=self.app_routes,
        )
        self.page.go("/loading")

    def public_redirect(self, page: ft.Page, basket: Basket, params):
        """Перенаправление с корневого пути"""
        if self.user_id:
            page.go("/home")
        else:
            page.go("/login")
        return ft.View(route="/", controls=[])

    def public_home(self, page: ft.Page, basket: Basket, params):
        """Публичная версия домашней страницы"""
        # Передаем статус авторизации в basket для отображения в Home_page
        basket.is_authenticated = bool(self.user_id)
        basket.user_id = self.user_id
        basket.username = self.username
        return Home_page(page, basket, params)