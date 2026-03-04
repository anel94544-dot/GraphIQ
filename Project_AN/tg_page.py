# telegram_bot.py
import telebot
import psycopg2
from psycopg2 import Error
from telebot import types
import bcrypt
import threading
import time
from datetime import datetime
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ================= КОНФИГУРАЦИЯ БД =================
DB_CONFIG = {
    "host": "your_host",
    "dbname": "your_dbname",
    "user": "your_user",
    "password": "your_password",
    "port": your_port
}


class TelegramBot:
    def __init__(self, token, db_config=None, on_user_authorized=None):
        self.bot = telebot.TeleBot(token)
        # Используем DB_CONFIG если не передана другая конфигурация
        self.db_config = db_config or DB_CONFIG
        self.on_user_authorized = on_user_authorized  # Callback при авторизации

        # Подключение к БД
        try:
            self.conn = psycopg2.connect(**self.db_config)
            self.conn.autocommit = True
            logger.info("✅ Подключение к PostgreSQL успешно")
        except Error as e:
            logger.error(f"❌ Ошибка БД: {e}")
            self.conn = None

        # Стейты
        self.user_states = {}
        self.user_temp = {}
        self.authorized_users = set()

        # Регистрация обработчиков
        self.register_handlers()

    def register_handlers(self):
        # START
        @self.bot.message_handler(commands=['start', 'help'])
        def start(message):
            self.handle_start(message)

        # ВЫХОД
        @self.bot.message_handler(func=lambda m: m.text == "Выйти")
        def logout(message):
            self.handle_logout(message)

        # ПРОСМОТР РАСПИСАНИЯ
        @self.bot.message_handler(func=lambda m: m.text == "Посмотреть расписание")
        def show_schedule_days(message):
            self.handle_show_schedule_days(message)

        # ВХОД
        @self.bot.message_handler(func=lambda m: m.text == "Вход")
        def login_start(message):
            self.handle_login_start(message)

        # РЕГИСТРАЦИЯ
        @self.bot.message_handler(func=lambda m: m.text == "Регистрация")
        def register_start(message):
            self.handle_register_start(message)

        # ОБРАБОТКА ПАРОЛЯ (вход)
        @self.bot.message_handler(func=lambda m: self.user_states.get(m.from_user.id) == "login_password")
        def login_password(message):
            self.handle_login_password(message)

        # ОБРАБОТКА EMAIL (регистрация)
        @self.bot.message_handler(func=lambda m: self.user_states.get(m.from_user.id) == "reg_email")
        def register_email(message):
            self.handle_register_email(message)

        # ОБРАБОТКА ПАРОЛЯ (регистрация)
        @self.bot.message_handler(func=lambda m: self.user_states.get(m.from_user.id) == "reg_password")
        def register_password(message):
            self.handle_register_password(message)

        # CALLBACK для дней недели
        @self.bot.callback_query_handler(func=lambda call: call.data.isdigit())
        def get_schedule(call):
            self.handle_get_schedule(call)

    # ================= ОБРАБОТЧИКИ СООБЩЕНИЙ =================
    def handle_start(self, message):
        tg_id = message.from_user.id

        if tg_id in self.authorized_users:
            self.bot.send_message(
                message.chat.id,
                "Вы в аккаунте ✅",
                reply_markup=self.logout_keyboard()
            )
        else:
            text = (
                "👋 Добро пожаловать!\n\n"
                "🔐 Чтобы пользоваться ботом, войдите в аккаунт платформы "
                "«Анти-Прокрастинатор».\n"
                "Используйте тот же email и пароль, что и на платформе.\n\n"
                "🤖 Этот бот — ваш помощник по расписанию.\n"
                "После входа бот будет автоматически присылать напоминания\n"
                "о ваших задачах в нужное время.\n"
                "Все задачи берутся из вашего аккаунта на платформе."
            )

            self.bot.send_message(
                message.chat.id,
                text,
                reply_markup=self.main_keyboard()
            )

    def handle_logout(self, message):
        tg_id = message.from_user.id
        if tg_id in self.authorized_users:
            self.authorized_users.discard(tg_id)
            self.bot.send_message(message.chat.id, "Вы вышли из аккаунта 🚪",
                                  reply_markup=self.main_keyboard())

    def handle_show_schedule_days(self, message):
        tg_id = message.from_user.id
        if tg_id in self.authorized_users:
            self.bot.send_message(message.chat.id, "Выберите день недели:",
                                  reply_markup=self.days_inline_keyboard())
        else:
            self.bot.send_message(message.chat.id, "Сначала авторизуйтесь!",
                                  reply_markup=self.main_keyboard())

    # ================= ВХОД =================
    def handle_login_start(self, message):
        tg_id = message.from_user.id

        # Проверяем, есть ли уже привязанный аккаунт
        try:
            if not self.conn:
                self.bot.send_message(message.chat.id, "❌ Ошибка подключения к базе данных.")
                return

            cursor = self.conn.cursor()
            cursor.execute("SELECT user_id FROM users_tg WHERE tg_id = %s", (tg_id,))
            if cursor.fetchone():
                self.user_states[tg_id] = "login_password"
                self.bot.send_message(message.chat.id, "Введите пароль:")
            else:
                self.bot.send_message(message.chat.id, "У вас нет привязанного аккаунта. Сначала зарегистрируйтесь.",
                                      reply_markup=self.main_keyboard())
            cursor.close()
        except Exception as e:
            logger.error(f"Ошибка при проверке аккаунта: {e}")
            self.bot.send_message(message.chat.id, f"❌ Ошибка при проверке аккаунта: {str(e)}")

    def handle_login_password(self, message):
        tg_id = message.from_user.id
        password = message.text

        try:
            if not self.conn:
                self.bot.send_message(message.chat.id, "❌ Ошибка подключения к базе данных.")
                return

            cursor = self.conn.cursor()
            # Получаем хеш пароля из users_tg
            cursor.execute("SELECT password_hash FROM users_tg WHERE tg_id = %s", (tg_id,))
            row = cursor.fetchone()

            if row and bcrypt.checkpw(password.encode('utf-8'), row[0].encode('utf-8')):
                self.authorized_users.add(tg_id)
                cursor.execute("SELECT email FROM users_tg WHERE tg_id = %s", (tg_id,))
                email_result = cursor.fetchone()
                email = email_result[0] if email_result else "пользователь"

                # Вызываем callback если он установлен
                if self.on_user_authorized:
                    try:
                        cursor.execute("SELECT user_id FROM users_tg WHERE tg_id = %s", (tg_id,))
                        user_id_result = cursor.fetchone()
                        if user_id_result:
                            self.on_user_authorized(user_id_result[0])
                    except Exception as e:
                        logger.error(f"Ошибка в callback: {e}")

                self.bot.send_message(message.chat.id, f"Вход успешен! 👤 {email}",
                                      reply_markup=self.logout_keyboard())
            else:
                self.bot.send_message(message.chat.id, "❌ Неверный пароль")

            cursor.close()
        except Exception as e:
            logger.error(f"Ошибка при входе: {e}")
            self.bot.send_message(message.chat.id, f"❌ Произошла ошибка при входе: {str(e)}")

        self.user_states.pop(tg_id, None)

    # ================= РЕГИСТРАЦИЯ =================
    def handle_register_start(self, message):
        tg_id = message.from_user.id

        # Проверяем, не привязан ли уже аккаунт
        try:
            if not self.conn:
                self.bot.send_message(message.chat.id, "❌ Ошибка подключения к базе данных.")
                return

            cursor = self.conn.cursor()
            cursor.execute("SELECT user_id FROM users_tg WHERE tg_id = %s", (tg_id,))
            if cursor.fetchone():
                self.bot.send_message(message.chat.id, "У вас уже есть привязанный аккаунт. Используйте вход.",
                                      reply_markup=self.main_keyboard())
                cursor.close()
                return
            cursor.close()
        except Exception as e:
            logger.error(f"Ошибка при проверке: {e}")
            self.bot.send_message(message.chat.id, f"❌ Ошибка при проверке: {str(e)}")
            return

        self.user_states[tg_id] = "reg_email"
        self.bot.send_message(message.chat.id, "Введите email, который использовали при регистрации на платформе:")

    def handle_register_email(self, message):
        tg_id = message.from_user.id
        email = message.text.strip().lower()

        # Проверяем email в основной таблице users
        try:
            if not self.conn:
                self.bot.send_message(message.chat.id, "❌ Ошибка подключения к базе данных.")
                self.user_states.pop(tg_id, None)
                return

            cursor = self.conn.cursor()
            cursor.execute("SELECT id_user FROM users WHERE email = %s", (email,))
            if not cursor.fetchone():
                self.bot.send_message(message.chat.id,
                                      "❌ Аккаунт с таким email не найден. Сначала создайте аккаунт на сайте.",
                                      reply_markup=self.main_keyboard())
                self.user_states.pop(tg_id, None)
                cursor.close()
                return

            # Проверяем, не привязан ли уже этот email к другому Telegram аккаунту
            cursor.execute("SELECT tg_id FROM users_tg WHERE email = %s", (email,))
            if cursor.fetchone():
                self.bot.send_message(message.chat.id, "❌ Этот email уже привязан к другому Telegram аккаунту.",
                                      reply_markup=self.main_keyboard())
                self.user_states.pop(tg_id, None)
                cursor.close()
                return

            self.user_temp[tg_id] = {"email": email}
            self.user_states[tg_id] = "reg_password"
            self.bot.send_message(message.chat.id, "Введите пароль от вашего аккаунта:")
            cursor.close()
        except Exception as e:
            logger.error(f"Ошибка при проверке email: {e}")
            self.bot.send_message(message.chat.id, f"❌ Ошибка при проверке email: {str(e)}")

    def handle_register_password(self, message):
        tg_id = message.from_user.id
        if tg_id not in self.user_temp:
            self.bot.send_message(message.chat.id, "❌ Сессия устарела. Начните заново.",
                                  reply_markup=self.main_keyboard())
            self.user_states.pop(tg_id, None)
            return

        email = self.user_temp[tg_id]["email"]
        password = message.text

        try:
            if not self.conn:
                self.bot.send_message(message.chat.id, "❌ Ошибка подключения к базе данных.")
                self.user_states.pop(tg_id, None)
                self.user_temp.pop(tg_id, None)
                return

            cursor = self.conn.cursor()
            # Получаем пользователя и проверяем пароль
            cursor.execute("SELECT id_user, password_hash FROM users WHERE email = %s", (email,))
            row = cursor.fetchone()

            if not row:
                self.bot.send_message(message.chat.id, "❌ Аккаунт не найден.",
                                      reply_markup=self.main_keyboard())
            elif bcrypt.checkpw(password.encode('utf-8'), row[1].encode('utf-8')):
                # Привязываем Telegram аккаунт
                cursor.execute("""
                    INSERT INTO users_tg (user_id, tg_id, email, password_hash) 
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (user_id) DO UPDATE 
                    SET tg_id = EXCLUDED.tg_id, email = EXCLUDED.email
                """, (row[0], tg_id, email, row[1]))

                self.authorized_users.add(tg_id)

                # Вызываем callback если он установлен
                if self.on_user_authorized:
                    try:
                        self.on_user_authorized(row[0])
                    except Exception as e:
                        logger.error(f"Ошибка в callback: {e}")

                self.bot.send_message(message.chat.id, "✅ Аккаунт успешно привязан!",
                                      reply_markup=self.logout_keyboard())
            else:
                self.bot.send_message(message.chat.id, "❌ Неверный пароль")

            cursor.close()
        except Exception as e:
            logger.error(f"Ошибка при регистрации: {e}")
            self.bot.send_message(message.chat.id, f"❌ Произошла ошибка при регистрации: {str(e)}")

        self.user_states.pop(tg_id, None)
        self.user_temp.pop(tg_id, None)

    # ================= ОБРАБОТКА CALLBACK =================
    def handle_get_schedule(self, call):
        tg_id = call.from_user.id

        if tg_id not in self.authorized_users:
            self.bot.send_message(call.message.chat.id, "Сначала авторизуйтесь!",
                                  reply_markup=self.main_keyboard())
            return

        day_number = int(call.data)

        try:
            if not self.conn:
                self.bot.send_message(call.message.chat.id, "❌ Ошибка подключения к базе данных.",
                                      reply_markup=self.main_keyboard())
                return

            cursor = self.conn.cursor()
            cursor.execute("SELECT user_id FROM users_tg WHERE tg_id = %s", (tg_id,))
            user_row = cursor.fetchone()
            if not user_row:
                self.bot.send_message(call.message.chat.id, "❌ Не найден пользователь.",
                                      reply_markup=self.main_keyboard())
                return
            user_id = user_row[0]

            cursor.execute("""
                SELECT schedule_tasks.description, TO_CHAR(schedule_tasks.start_time, 'HH24:MI') as start_time
                FROM schedule_tasks
                INNER JOIN schedule_days ON schedule_tasks.day_id = schedule_days.id_day
                WHERE day_of_week = %s AND user_id = %s
                ORDER BY schedule_tasks.start_time
            """, (day_number, user_id))
            tasks = cursor.fetchall()

            if tasks:
                # Получаем название дня недели
                days = ["", "Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
                day_name = days[day_number] if day_number < len(days) else f"День {day_number}"

                response = f"📅 Расписание на {day_name.lower()}:\n\n"
                for t in tasks:
                    response += f"• {t[0]} ⏰ {t[1]}\n"
            else:
                response = f"📅 На этот день задач нет."

            self.bot.send_message(call.message.chat.id, response, reply_markup=self.logout_keyboard())
            cursor.close()
        except Exception as e:
            logger.error(f"Ошибка при получении расписания: {e}")
            self.bot.send_message(call.message.chat.id, f"❌ Ошибка при получении расписания: {str(e)}",
                                  reply_markup=self.logout_keyboard())

    # ================= КЛАВИАТУРЫ =================
    def main_keyboard(self):
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        kb.add(types.KeyboardButton("Вход"), types.KeyboardButton("Регистрация"))
        return kb

    def logout_keyboard(self):
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        kb.add(types.KeyboardButton("Посмотреть расписание"), types.KeyboardButton("Выйти"))
        return kb

    def days_inline_keyboard(self):
        kb = types.InlineKeyboardMarkup(row_width=2)
        days = [("Понедельник", 1), ("Вторник", 2), ("Среда", 3),
                ("Четверг", 4), ("Пятница", 5), ("Суббота", 6), ("Воскресенье", 7)]
        buttons = [types.InlineKeyboardButton(text=name, callback_data=str(num)) for name, num in days]
        kb.add(*buttons)
        return kb

    # ================= ПРОВЕРКА РАСПИСАНИЯ =================
    def schedule_checker(self):
        while True:
            try:
                now = datetime.now()
                current_time = now.strftime("%H:%M")
                day_number = now.isoweekday()

                if self.authorized_users and self.conn:
                    cursor = self.conn.cursor()

                    cursor.execute("""
                        SELECT tg_id, user_id 
                        FROM users_tg 
                        WHERE tg_id = ANY(%s)
                    """, (list(self.authorized_users),))
                    users = cursor.fetchall()

                    for tg_id, user_id in users:
                        cursor.execute("""
                            SELECT schedule_tasks.description, TO_CHAR(schedule_tasks.start_time, 'HH24:MI') as start_time
                            FROM schedule_tasks
                            INNER JOIN schedule_days ON schedule_tasks.day_id = schedule_days.id_day
                            WHERE day_of_week = %s 
                            AND user_id = %s
                            AND TO_CHAR(schedule_tasks.start_time, 'HH24:MI') = %s
                        """, (day_number, user_id, current_time))
                        tasks = cursor.fetchall()

                        for t in tasks:
                            try:
                                self.bot.send_message(tg_id, f"⏰ Напоминание: {t[0]} в {t[1]}")
                            except Exception as e:
                                logger.error(f"Ошибка отправки сообщения пользователю {tg_id}: {e}")

                    cursor.close()

            except Exception as e:
                logger.error(f"Ошибка при проверке расписания: {e}")

            time.sleep(60)

    # ================= УПРАВЛЕНИЕ БОТОМ =================
    def start_bot(self):
        """Запуск бота в отдельном потоке"""
        logger.info("🤖 Telegram бот запускается...")

        # Запуск проверки расписания
        threading.Thread(target=self.schedule_checker, daemon=True).start()

        # Запуск бота
        try:
            self.bot.polling(none_stop=True, interval=0, timeout=20)
        except Exception as e:
            logger.error(f"Ошибка при запуске бота: {e}")

    def stop_bot(self):
        """Остановка бота"""
        logger.info("🛑 Telegram бот останавливается...")
        try:
            self.bot.stop_polling()
        except:
            pass

    def get_status(self):
        """Получить статус бота"""
        return {
            "running": True,  # TODO: Реализовать проверку
            "authorized_users": len(self.authorized_users),
            "db_connected": self.conn is not None,
            "total_users": len(self.authorized_users)
        }


# ================= ЗАПУСК БОТА =================
if __name__ == "__main__":
    # Токен вашего бота (получите у @BotFather)
    TELEGRAM_BOT_TOKEN = "8578502705:AAEn_F_WPHBjghJKX8qMfgmg7CfRec-aJWI"  # Замените на реальный токен

    # Создаем и запускаем бота
    try:
        bot = TelegramBot(
            token=TELEGRAM_BOT_TOKEN,
            db_config=None,  # Используется DB_CONFIG по умолчанию
            on_user_authorized=lambda user_id: print(f"Пользователь {user_id} авторизовался")
        )

        print("🤖 Бот запускается...")
        print("✅ Подключение к БД настроено")
        print(f"📊 Параметры БД:")
        print(f"   Host: {DB_CONFIG['host']}")
        print(f"   Database: {DB_CONFIG['dbname']}")
        print(f"   User: {DB_CONFIG['user']}")
        print(f"   Port: {DB_CONFIG['port']}")

        bot.start_bot()

    except KeyboardInterrupt:
        print("\n🛑 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")