import flet as ft

CR_GREEN = "#1E8E3E"
CR_GREEN_DARK = "#137333"
CR_GREEN_SOFT = "#E6F4EA"
CR_BLUE = "#1A73E8"
CR_BLUE_SOFT = "#E8F0FE"
CR_BG = "#F8F9FA"
CR_SURFACE = "#FFFFFF"
CR_BORDER = "#DADCE0"
CR_TEXT = "#202124"
CR_MUTED = "#5F6368"

STATUS_TONES = {
    "To Do": ("#F1F3F4", "#3C4043"),
    "In Progress": ("#E8F0FE", "#1967D2"),
    "Overdue": ("#FCE8E6", "#C5221F"),
    "Completed": ("#E6F4EA", "#137333"),
}

PRIORITY_TONES = {
    "High": "#C5221F",
    "Medium": "#B06000",
    "Low": "#5F6368",
}


def border_all(width: float = 1, color: str = CR_BORDER) -> ft.Border:
    s = ft.BorderSide(width, color)
    return ft.Border(left=s, top=s, right=s, bottom=s)


def border_bottom(width: float = 1, color: str = CR_BORDER) -> ft.Border:
    return ft.Border(bottom=ft.BorderSide(width, color))


def border_top(width: float = 1, color: str = CR_BORDER) -> ft.Border:
    return ft.Border(top=ft.BorderSide(width, color))


def status_pill(status: str) -> ft.Container:
    bg, fg = STATUS_TONES.get(status, ("#F1F3F4", "#3C4043"))
    return ft.Container(
        bgcolor=bg,
        border_radius=999,
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        content=ft.Text(status, size=11.5, weight=ft.FontWeight.W_600, color=fg),
    )


def cr_card(content: ft.Control, padding: int = 16, radius: int = 12, on_click=None) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=CR_SURFACE,
        border=border_all(1, CR_BORDER),
        border_radius=radius,
        padding=padding,
        on_click=on_click,
    )