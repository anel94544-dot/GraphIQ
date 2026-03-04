# import flet as ft
# import psycopg2
# from flet_route import Params, Basket
#
# # --- Настройки подключения: ПОДСТАВЬ СВОИ ДАННЫЕ ---
# DB_CONFIG = {
#     "host": "your_host",
#     "dbname": "your_dbname",
#     "user": "your_user",
#     "password": "your_password",
#     "port": your_port
# }
# # ---------------------------------------------------
#
# def Schedule_page(page: ft.Page, params: Params, basket: Basket):
#     page.title = "Еженедельный график"
#     page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
#     page.vertical_alignment = ft.MainAxisAlignment.START
#     page.theme_mode = ft.ThemeMode.DARK
#     page.window_full_screen = True
#     page.padding = 15
#
#     days = [
#         "Понедельник", "Вторник", "Среда",
#         "Четверг", "Пятница", "Суббота", "Воскресенье"
#     ]
#
#     # Будем хранить информацию о блоках: каждый элемент = {"day": str, "tasks": Column, "listview": ListView}
#     week_blocks = []
#
#     # --- Создание строки задачи ---
#     def create_task_row(time_value: str = "", activity_value: str = "") -> ft.Row:
#         return ft.Row(
#             controls=[
#                 ft.TextField(value=time_value, hint_text="Время", width=80, text_align=ft.TextAlign.CENTER, text_size=12),
#                 ft.TextField(value=activity_value, hint_text="Активность", expand=True, text_size=12),
#             ],
#             spacing=10
#         )
#
#     # --- Создание дневного блока с внутренней прокруткой (ListView) ---
#     def create_day_block(day_name: str):
#         tasks_column = ft.Column(
#             controls=[create_task_row()],
#             spacing=10,
#         )
#
#         def add_task(e):
#             tasks_column.controls.append(create_task_row())
#             # Пример: прокрутить в самый низ (ListView автоматически)
#             block_listview.update()
#             page.update()
#
#         # ListView содержит весь контент внутри блока и обеспечивает прокрутку
#         block_listview = ft.ListView(
#             controls=[
#                 ft.Text(day_name, size=18, weight=ft.FontWeight.BOLD),
#                 ft.Divider(),
#                 ft.Row(
#                     [
#                         ft.Text("Время", size=12),
#                         ft.Text("Действие", size=12),
#                     ],
#                     spacing=40,
#                 ),
#                 ft.Divider(),
#                 tasks_column,
#                 ft.ElevatedButton("Добавить активность", icon=ft.Icons.ADD, on_click=add_task)
#             ],
#             spacing=8,
#             padding=10,
#             expand=True,
#         )
#
#         container = ft.Container(
#             content=block_listview,
#             padding=12,
#             width=330,
#             height=380,  # фиксированная высота, внутри которой ListView прокручивается
#             border_radius=ft.border_radius.all(12),
#             bgcolor=ft.Colors.BLUE_GREY_800,
#         )
#
#         # сохраняем ссылку на tasks_column и listview для последующего чтения/записи
#         week_blocks.append({
#             "day": day_name,
#             "tasks": tasks_column,
#             "listview": block_listview,
#             "container": container
#         })
#
#         return container
#
#     # --- Создаем все дневные блоки ---
#     week_layout = ft.Row(
#         controls=[create_day_block(day) for day in days],
#         wrap=True,
#         spacing=20,
#         alignment=ft.MainAxisAlignment.CENTER,
#     )
#
#     # --- DB: вспомогательная функция соединения ---
#     def get_conn():
#         return psycopg2.connect(
#             host=DB_CONFIG["host"],
#             dbname=DB_CONFIG["dbname"],
#             user=DB_CONFIG["user"],
#             password=DB_CONFIG["password"],
#             port=DB_CONFIG.get("port", 5432)
#         )
#
#     # --- Сохранение графика в БД ---
#     def save_schedule(e):
#         user_id = basket.user_data.get("user_id")
#         if not user_id:
#             page.snack_bar = ft.SnackBar(ft.Text("Ошибка: пользователь не авторизован (нет user_id)."))
#             page.snack_bar.open = True
#             page.update()
#             return
#
#         try:
#             conn = get_conn()
#             cur = conn.cursor()
#
#             # удаляем старые дни/задачи этого пользователя (ON DELETE CASCADE удалит задачи)
#             cur.execute("DELETE FROM schedule_days WHERE user_id = %s", (user_id,))
#
#             # вставляем новые данные
#             for wb in week_blocks:
#                 day_name = wb["day"]
#                 cur.execute(
#                     "INSERT INTO schedule_days (user_id, day_name) VALUES (%s, %s) RETURNING id",
#                     (user_id, day_name)
#                 )
#                 day_id = cur.fetchone()[0]
#
#                 tasks_col = wb["tasks"]
#                 # Перебираем только те контролы, которые похожи на строки (Row с двумя TextField)
#                 for row in tasks_col.controls:
#                     # защитимся: ожидаем объект Row с .controls длиной >=2
#                     try:
#                         t_field = row.controls[0]
#                         a_field = row.controls[1]
#                         time_val = getattr(t_field, "value", None) or ""
#                         act_val = getattr(a_field, "value", None) or ""
#                     except Exception:
#                         # если формат неожидан, пропустить
#                         continue
#
#                     # вставляем задачу
#                     cur.execute(
#                         "INSERT INTO schedule_tasks (day_id, time_text, activity_text) VALUES (%s, %s, %s)",
#                         (day_id, time_val, act_val)
#                     )
#
#             conn.commit()
#             cur.close()
#             conn.close()
#
#             page.snack_bar = ft.SnackBar(ft.Text("График сохранён в базе данных ✅"))
#             page.snack_bar.open = True
#             page.update()
#
#         except Exception as ex:
#             # отлавливаем ошибку и показываем в SnackBar
#             page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка при сохранении: {ex}"))
#             page.snack_bar.open = True
#             page.update()
#
#     # --- Загрузка графика из БД при открытии страницы ---
#     def load_schedule():
#         user_id = basket.user_data.get("user_id")
#         if not user_id:
#             # нет пользователя — оставляем пустую (по умолчанию) структуру
#             return
#
#         try:
#             conn = get_conn()
#             cur = conn.cursor()
#
#             # получаем все дни пользователя
#             cur.execute("SELECT id, day_name FROM schedule_days WHERE user_id = %s", (user_id,))
#             days_rows = cur.fetchall()  # (id, day_name)
#
#             # создаем отображение day_name -> tasks_column
#             day_map = {wb["day"]: wb["tasks"] for wb in week_blocks}
#
#             for day_id, day_name in days_rows:
#                 tasks_column = day_map.get(day_name)
#                 if tasks_column is None:
#                     continue  # неожиданный день — пропускаем
#
#                 # очищаем
#                 tasks_column.controls.clear()
#
#                 # получаем задачи для дня
#                 cur.execute("SELECT time_text, activity_text FROM schedule_tasks WHERE day_id = %s ORDER BY id", (day_id,))
#                 tasks = cur.fetchall()
#                 if not tasks:
#                     # если задач нет — добавляем одну пустую строку
#                     tasks_column.controls.append(create_task_row())
#                 else:
#                     for time_val, act_val in tasks:
#                         tasks_column.controls.append(create_task_row(time_value=time_val or "", activity_value=act_val or ""))
#
#                 # обновляем визуально
#                 # обновим listview/column
#                 # (ListView автоматически отобразит новую колонку при page.update())
#                 # блок = [wb for wb in week_blocks if wb["day"] == day_name][0]
#                 # block["listview"].update()
#
#             cur.close()
#             conn.close()
#             page.update()
#
#         except Exception as ex:
#             page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка при загрузке: {ex}"))
#             page.snack_bar.open = True
#             page.update()
#
#     # --- Доп. кнопки: Очистить день (удаляет все строки и добавляет одну пустую) ---
#     def clear_day(day_name):
#         for wb in week_blocks:
#             if wb["day"] == day_name:
#                 wb["tasks"].controls.clear()
#                 wb["tasks"].controls.append(create_task_row())
#                 wb["listview"].update()
#                 page.update()
#                 return
#
#     # --- Интерфейс: кнопка Сохранить и Загрузить вручную ---
#     btn_save = ft.ElevatedButton("💾 Сохранить график", on_click=save_schedule, width=200)
#     btn_load = ft.ElevatedButton("🔄 Загрузить график", on_click=lambda e: load_schedule(), width=200)
#
#     # Кнопки "Очистить день" для демонстрации (маленькая группа)
#     clear_buttons_row = ft.Row(
#         controls=[ft.ElevatedButton(f"Очистить {d[:3]}", on_click=lambda e, d=d: clear_day(d), height=36) for d in days],
#         spacing=6,
#         wrap=True
#     )
#
#     # --- Основная View (прокручиваемая) ---
#     main_column = ft.Column(
#         [
#             ft.Text("🗓 Еженедельный график", size=32, weight=ft.FontWeight.BOLD),
#             ft.Divider(),
#             week_layout,
#             ft.Row([btn_save, btn_load], alignment=ft.MainAxisAlignment.CENTER, spacing=20),
#             ft.Divider(),
#             ft.Text("Очистить день:"),
#             clear_buttons_row,
#             ft.Container(expand=True),  # чтобы кнопки были внизу
#             ft.ElevatedButton("Готово", on_click=lambda _: page.go("/home"), width=300)
#         ],
#         horizontal_alignment=ft.CrossAxisAlignment.CENTER,
#         spacing=20,
#         expand=True,
#         scroll=ft.ScrollMode.AUTO  # прокрутка всей страницы
#     )
#
#     view = ft.View(route="/schedule", controls=[main_column])
#
#     # --- Перед возвратом: попробуем загрузить расписание (если user_id в basket) ---
#     # Загрузка вызовем при первом рендере — в Flet можно повесить page.on_view_pop или просто вызвать прямо:
#     # но так как week_blocks уже созданы, можно безопасно вызвать load_schedule()
#     load_schedule()
#
#     return view
