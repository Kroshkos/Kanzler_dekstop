import flet as ft
from utils.data_storage import DataStorage

def table_page(page: ft.Page):
    data_storage = DataStorage()
    data = data_storage.get_data()

    def create_editable_cell(value):
        return ft.TextField(value=value, width=150)

    table = ft.DataTable(
        columns=[ft.DataColumn(ft.Text("Column 1")), ft.DataColumn(ft.Text("Column 2"))],
        rows=[
            ft.DataRow(
                cells=[ft.DataCell(create_editable_cell(cell)) for cell in row]
            ) for row in data
        ]
    )

    def on_save(e):
        new_data = [[cell.content.value for cell in row.cells] for row in table.rows]
        data_storage.update_data(new_data)
        page.snack_bar = ft.SnackBar(ft.Text("Данные сохранены"))
        page.snack_bar.show()

    save_button = ft.ElevatedButton(text="Сохранить", on_click=on_save)
    
    # Центрирование таблицы и кнопки
    page.add(
        ft.Container(
            content=ft.Column(
                [table, save_button],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ),
            alignment=ft.alignment.center,
            width=600,
            height=400
        )
    )
