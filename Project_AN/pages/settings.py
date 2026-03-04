import flet as ft
from flet_route import Params, Basket


def Setting_page(page: ft.Page, params: Params, basket: Basket):
    page.title = "Тест Экрана Настроек"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.window.width = 400
    page.window.height = 700
    # page.theme_mode = ft.ThemeMode.LIGHT
    page.window.full_screen = True

    theme_switch = ft.Switch(value=False)

    return ft.View(
        route="/setting",
        controls=[
            ft.Column(
                [
                    ft.Text("Общие настройки", size=24, weight=ft.FontWeight.BOLD),
                    ft.Divider(),


                    ft.Row(
                        [
                            ft.Icon(ft.Icons.DARK_MODE),
                            ft.Text("Темная тема", size=16, weight=ft.FontWeight.NORMAL),
                            theme_switch
                        ],
                        alignment=ft.MainAxisAlignment.START,
                        width=300
                    ),

                    ft.Divider(),


                    ft.ElevatedButton(text="Начать процесс", icon=ft.Icons.PLAY_ARROW, width=300,),
                    ft.OutlinedButton(text="Просмотр логов", icon=ft.Icons.RECEIPT, width=300),
                    ft.TextButton(text="Поддержка", icon=ft.Icons.HELP, width=300),

                    ft.Container(expand=True),


                    ft.ElevatedButton(
                        text="Назад",
                        on_click=lambda _: page.go("/home"),
                        width=300
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=15,
                alignment=ft.MainAxisAlignment.START,
                expand=True
            )
        ]
    )
