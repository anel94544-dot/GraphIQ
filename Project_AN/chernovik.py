import flet as ft
import time
import threading

# Список иконок, представляющих фазы бега
RUNNING_FRAMES = [
    ft.Icons.DIRECTIONS_RUN,  # Человечек бежит
    ft.Icons.DIRECTIONS_WALK,  # Человечек идет (используем как следующую фазу)
]

ANIMATION_SPEED = 0.1  # Скорость смены кадров в секундах (100 мс)


def main(page: ft.Page):
    page.title = "Flet Running Man Animation"
    page.vertical_alignment = ft.CrossAxisAlignment.CENTER

    # Виджет, который будет анимирован
    running_man = ft.Icon(
        name=RUNNING_FRAMES[0],
        size=80,
        color=ft.Colors.DEEP_ORANGE_ACCENT_700,
    )

    is_running = False

    # Функция, которая меняет кадры
    def animate_run():
        nonlocal is_running
        current_frame_index = 0

        # Цикл, который выполняется, пока анимация активна
        while is_running:
            # Вычисляем индекс следующего кадра
            current_frame_index = (current_frame_index + 1) % len(RUNNING_FRAMES)

            # Обновляем иконку
            running_man.name = RUNNING_FRAMES[current_frame_index]

            # Обновляем UI
            # page.update() не может быть вызван из другого потока напрямую,
            # поэтому используем page.run_thread()
            page.run_thread(target=page.update)

            # Задержка для контроля скорости анимации
            time.sleep(ANIMATION_SPEED)

    # Функция для запуска анимации
    def start_animation(e):
        nonlocal is_running
        if not is_running:
            is_running = True
            e.control.text = "Остановить Бег"
            # Запускаем анимацию в отдельном потоке, чтобы не блокировать UI
            threading.Thread(target=animate_run, daemon=True).start()
        else:
            is_running = False
            e.control.text = "Запустить Бег"
        page.update()

    page.add(
        ft.Row(
            [running_man],
            alignment=ft.MainAxisAlignment.CENTER
        ),
        ft.Container(height=30),
        ft.Row(
            [
                ft.ElevatedButton(
                    "Запустить Бег",
                    on_click=start_animation
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER
        )
    )


if __name__ == "__main__":
    ft.app(target=main)