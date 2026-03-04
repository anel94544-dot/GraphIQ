import flet as ft
import datetime


def main(page: ft.Page):
    # --- 1. Настройки Страницы ---
    page.title = "Проект Анти-Прокрастинатор: Еженедельный График"
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 20

    # Добавляем градиент на фон страницы
    page.bgcolor = ft.Colors.BLACK
    main_container = ft.Container(
        expand=True,
        content=ft.Column([], alignment=ft.MainAxisAlignment.START, scroll=ft.ScrollMode.ADAPTIVE),
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_center,
            end=ft.alignment.bottom_center,
            colors=[ft.Colors.BLUE_GREY_900, ft.Colors.BLUE_GREY_800],
            rotation=0.5
        )
    )
    page.add(main_container)
    page.update()

    days_of_week = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]

    # --- 2. Функция для создания новой строки "Активности" ---
    def create_task_row():
        """Создает строку с двумя полями ввода: Время начала/продолжительность и Описание активности."""
        return ft.Row(
            controls=[
                # Поле для времени (Начало или Продолжительность)
                ft.TextField(
                    hint_text="Время",  # Пример формата: время начала - время окончания
                    width=90,
                    text_align=ft.TextAlign.CENTER,
                    text_size=12,
                    border_color=ft.Colors.BLUE_GREY_600,
                    content_padding=5,
                ),
                # Поле для описания Активности/Задачи
                ft.TextField(
                    hint_text="Активность",
                    expand=True,
                    text_size=12,
                    border_color=ft.Colors.BLUE_GREY_600,
                    content_padding=5,
                ),
            ],
            spacing=5,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    # --- 3. Функция для создания Дневного Блока ---
    def create_day_container(day_name):
        # Столбец, который будет динамически заполняться задачами
        tasks_column = ft.Column(
            controls=[
                # Начальная строка
                create_task_row()
            ],
            spacing=10,
            expand=True,
        )

        def add_time_thief(e):
            """Добавляет новую строку в tasks_column и обновляет страницу."""
            tasks_column.controls.append(create_task_row())
            tasks_column.update()
            e.control.page.update()

        # Основной контент дня
        day_content = ft.Container(
            content=ft.Column(
                [
                    # Заголовок дня
                    ft.Text(
                        day_name,
                        weight=ft.FontWeight.BOLD,
                        size=18,
                        color=ft.Colors.CYAN_ACCENT_100,
                    ),
                    ft.Divider(height=5, color=ft.Colors.BLUE_GREY_500),

                    # Заголовки столбцов (Исправлено)
                    ft.Row(
                        [
                            ft.Text("Продолжительность Времини;", size=11, color=ft.Colors.BLUE_GREY_400,
                                    weight=ft.FontWeight.BOLD),
                            ft.Text("Активность", size=11, color=ft.Colors.BLUE_GREY_400, weight=ft.FontWeight.BOLD),
                        ],
                        spacing=8,
                        alignment=ft.MainAxisAlignment.START
                    ),
                    ft.Divider(height=2, color=ft.Colors.BLUE_GREY_600),

                    # Столбец с задачами
                    tasks_column,

                    # Кнопка добавления новой строки (Исправлено)
                    ft.Container(
                        ft.ElevatedButton(
                            "➕ Добавить Активность",  # Обновленный текст кнопки
                            on_click=add_time_thief,
                            icon_color=ft.Colors.CYAN_400,
                            style=ft.ButtonStyle(
                                padding=ft.padding.all(5),
                                bgcolor=ft.Colors.BLUE_GREY_700,
                                color=ft.Colors.CYAN_ACCENT_100
                            )
                        ),
                        alignment=ft.alignment.center_right,
                        padding=ft.padding.only(top=10)
                    )
                ],
                horizontal_alignment=ft.CrossAxisAlignment.START,
                scroll=ft.ScrollMode.AUTO
            ),
            width=300,
            height=400,
            padding=ft.padding.all(15),
            alignment=ft.alignment.top_left,

            # Стилизация
            bgcolor=ft.Colors.BLUE_GREY_800,
            border_radius=ft.border_radius.all(10),
        )

        return ft.Card(
            content=day_content,
            elevation=10,
        )

    # --- 4. Компоновка Страницы ---

    schedule_blocks = [create_day_container(day) for day in days_of_week]

    weekly_schedule = ft.Row(
        schedule_blocks,
        wrap=True,
        scroll=ft.ScrollMode.ADAPTIVE,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.START,
        spacing=20
    )

    # Заголовок
    header = ft.Container(
        content=ft.Text(
            "🗓 Еженедельный График Активностей",  # Обновленный заголовок
            size=40,
            weight=ft.FontWeight.W_900,
            color=ft.Colors.CYAN_ACCENT_400
        ),
        padding=ft.padding.only(top=30, bottom=20)
    )

    # Добавляем элементы на страницу в основной столбец
    main_container.content.controls.extend([
        header,
        weekly_schedule
    ])
    page.update()


ft.app(target=main)