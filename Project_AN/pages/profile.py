import flet as ft
from flet_route import Params, Basket


def Profile_page(page: ft.Page, params: Params, basket: Basket):
    page.title = "Экрана Профиля"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.window.full_screen = True
    page.theme_mode = ft.ThemeMode.LIGHT


    txt_profile_name = ft.TextField(label="Имя", width=300, autofocus=True)
    txt_profile_last_name = ft.TextField(label="Фамилия", width=300)
    schedule_btn = ft.Button(text="График", width=300, on_click=lambda _: page.go("/schedule"))

    return ft.View(
        route="/profile",
        controls=[
            ft.Column(
                [
                    ft.Column(
                        [
                            ft.Text("Профиль", size=24, weight=ft.FontWeight.BOLD),

                            ft.Divider(),
                            txt_profile_name,
                            txt_profile_last_name,
                            schedule_btn,


                            ft.Container(expand=True),

                            ft.ElevatedButton(
                                "Назад",
                                on_click=lambda _: page.go("/home"),
                                width=300
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=15,
                        alignment=ft.MainAxisAlignment.START,
                        expand=True
                    )
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True
            )

        ]
    )