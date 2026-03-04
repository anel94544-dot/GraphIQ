import flet as ft
from flet_route import Params, Basket
import google.generativeai as genai
import re

# --- 1. Настройка Gemini и Промпты ---

# !!! ВАЖНО: ЗАМЕНИТЕ ЭТОТ ПЛЕЙСХОЛДЕР НА ВАШ РЕАЛЬНЫЙ КЛЮЧ !!!
genai.configure(api_key="AIzaSyBYtBne1b6HAzTN92TK8ZAxpFXof8gBREE")
model = genai.GenerativeModel("gemini-2.5-flash")

# --- ГЛОБАЛЬНАЯ ПЕРЕМЕННАЯ ДЛЯ КОНТЕКСТА ---
# (Определена глобально, поэтому внутри функций используем 'global')
context_data = {
    "step": 1,
    "time_waster": None,
    "wasted_time": None
}

# ----------------------------------------------------------------------
# Промпт для ЭТАПА 1: Анализ, Отчёт и Общие Рекомендации
# ----------------------------------------------------------------------
ANALYSIS_PROMPT_TEMPLATE = """
Ты — "Анти-прокрастинатор", умная система анализа времени и личный коуч по продуктивности. Твоя задача — проанализировать неструктурированный текст пользователя, извлечь количественные данные о затраченном времени на разные активности, сформировать отчёт, дать общие рекомендации и подготовить данные для следующего шага.

Инструкция по анализу и формированию ответа:
1.  Извлечение Данных: Игнорируй лишний текст. Извлеки только категории активности (Учёба, Работа, Игры, Соцсети, Просмотр, Прочее) и соответствующее время.
2.  Формирование ВНУТРЕННЕГО КОНТЕКСТА: Определи "Время-Вора" — категорию, на которую потрачено больше всего непродуктивного времени (Игры/Соцсети/Просмотр) и точное время, которое на него ушло. Оформи это в формате: [ВОР: Категория; Время: X часов]
3.  Вывод для Пользователя: Сформируй ответ, используя дружелюбный и мотивирующий тон, состоящий из трёх частей:

    ЧАСТЬ A: Ваш анализ времени
    * Создай список, показывающий, сколько времени вы потратили на каждую из извлеченных категорий.

    ЧАСТЬ B: Общая Рекомендация
    * Кратко укажи, какая активность (Время-Вор) съела больше всего времени.
    * Дай две-три общие, мотивирующие рекомендации (например, Спорт, Программирование, Чтение), которые могли бы заменить это непродуктивное время.

    ЧАСТЬ C: Следующий Шаг
    * Спроси пользователя: "Чем из предложенного (или чем-то другим) вы бы хотели заменить это время, чтобы достичь ваших целей? Напишите свою цель (например: Хочу заниматься программированием 1.5 часа)."

---
ТЕКСТ ДЛЯ АНАЛИЗА (Ввод пользователя):
{user_text}
"""

# ----------------------------------------------------------------------
# Промпт для ЭТАПА 2: Целевая Рекомендация и Мотивация
# ----------------------------------------------------------------------
MOTIVATION_PROMPT_TEMPLATE = """
Ты — персональный коуч по продуктивности и "Анти-прокрастинатор". Твоя задача — дать одну конкретную, реалистичную и очень мотивирующую рекомендацию по внедрению цели пользователя.

Контекст из прошлого анализа:
* Прошлый Отвлекающий Фактор (Время-Вор): {time_waster}
* Время, потраченное на Вор: {wasted_time}

Новая Желаемая Цель Пользователя:
* {user_goal}

Твоя Рекомендация должна:
1.  Сформулировать, как забрать часть времени у "{time_waster}" ({wasted_time}) и перенаправить его на "{user_goal}".
2.  Быть мотивирующей и использовать технику микро-шагов (например, начать с 30-60 минут).
3.  Чётко показать, какое вознаграждение ждет пользователя.

Формат ответа:
"Это отличная цель! Вместо {time_waster}, которые заняли {wasted_time}, мы сделаем [Краткий, мотивирующий заголовок]:
[Развернутый, мотивирующий текст с конкретным планом действий.]"
"""


# ----------------------------------------------------------------------

# Функция для извлечения "Время-Вора" и времени из ответа ИИ (для Этапа 1)
def extract_context(ai_response):
    # Ищем шаблон [ВОР: Категория; Время: X часов]
    match = re.search(r"\[ВОР: (.?); Время: (.?)\]", ai_response, re.IGNORECASE)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return None, None


def Home_page(page: ft.Page, params: Params, basket: Basket):
    page.title = "Анти-прокрастинатор"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.window.full_screen = True
    page.theme_mode = ft.ThemeMode.LIGHT

    txt_output = ft.Text(
        "Привет! Введите, на что вы потратили время сегодня (например: на игры 2 часа, на учёбу 3 часа).", size=16)
    txt_input = ft.TextField(label="Введите активность или цель", height=50)

    # --- Главная функция отправки данных в ИИ ---
    def send_to_ai(e):
        # ИСПРАВЛЕНИЕ ОШИБКИ: используем 'global', так как context_data определена на уровне модуля
        global context_data
        user_text = txt_input.value.strip()

        if not user_text:
            txt_output.value = "Введите текст!"
            page.update()
            return

        txt_output.value = "Подождите, ИИ думает..."
        page.update()

        try:
            if context_data["step"] == 1:
                # --- ЭТАП 1: Анализ активности и Общая Рекомендация ---

                # 1. Формируем запрос с текстом пользователя
                full_prompt = ANALYSIS_PROMPT_TEMPLATE.format(user_text=user_text)

                # 2. Получаем ответ
                response = model.generate_content(full_prompt)
                ai_response = response.text

                # 3. Извлекаем контекст для Шага 2
                waster, time = extract_context(ai_response)

                if waster and time:
                    context_data["time_waster"] = waster
                    context_data["wasted_time"] = time
                    context_data["step"] = 2  # Переход ко второму этапу
                    txt_input.label = "Введите вашу новую цель!"  # Изменяем подсказку

                    # Удаляем внутренний контекст из ответа для пользователя
                    cleaned_response = re.sub(r"\[ВОР:.?\]\n", "", ai_response, flags=re.DOTALL)
                    txt_output.value = cleaned_response
                else:
                    txt_output.value = ai_response  # Выводим как есть, если не смогли извлечь


            elif context_data["step"] == 2:
                # --- ЭТАП 2: Целевая Рекомендация и Мотивация ---

                # 1. Формируем запрос с сохраненным контекстом и новой целью пользователя
                full_prompt = MOTIVATION_PROMPT_TEMPLATE.format(
                    time_waster=context_data["time_waster"],
                    wasted_time=context_data["wasted_time"],
                    user_goal=user_text
                )

                # 2. Получаем ответ
                response = model.generate_content(full_prompt)
                ai_response = response.text

                txt_output.value = ai_response

                # 3. Сброс для следующего полного цикла
                context_data = {"step": 1, "time_waster": None, "wasted_time": None}
                txt_input.label = "Введите активность или цель"  # Возвращаем исходную подсказку

        except Exception as ex:
            txt_output.value = f"Ошибка: {ex}"
            # Сброс в случае ошибки
            context_data = {"step": 1, "time_waster": None, "wasted_time": None}
            txt_input.label = "Введите активность или цель"

        txt_input.value = ""
        page.update()

    # --- Возвращаемое View Flet (без изменений) ---
    return ft.View(
        route="/home",
        controls=[
            ft.Container(
                ft.Row(
                    [
                        ft.Container(width=48),
                        ft.Text("Главный Экран", size=24, weight=ft.FontWeight.BOLD),
                        ft.IconButton(ft.Icons.PERSON, tooltip="Профиль", on_click=lambda _: page.go("/profile")),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    expand=True
                ),
                padding=ft.padding.only(left=20, right=20, top=10)
            ),
            ft.Container(height=20),
            ft.Container(
                content=ft.Image(src="lo1l.png", fit=ft.ImageFit.COVER),
                width=360,
                height=200,
                border_radius=ft.border_radius.all(10),
            ),
            ft.Container(height=20),
            ft.Container(
                content=ft.Column([txt_output], scroll=ft.ScrollMode.AUTO),
                border=ft.border.all(2, ft.Colors.GREEN),
                padding=10,
                width=700,
                height=300,
                border_radius=10,
            ),
            ft.Row(
                [
                    ft.Container(txt_input, width=400),
                    ft.ElevatedButton("Отправить", on_click=send_to_ai),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.Container(height=10),
            ft.Container(expand=True),
            ft.Container(
                ft.Row(
                    [
                        ft.IconButton(
                            ft.Icons.SETTINGS,
                            tooltip="Настройки",
                            icon_size=30,
                            on_click=lambda _: page.go("/setting"),
                        ),
                        ft.Container(expand=True),
                    ],
                    alignment=ft.MainAxisAlignment.START,
                ),
                padding=ft.padding.only(left=10, bottom=10),
            )
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )