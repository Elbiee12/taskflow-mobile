import asyncio
import calendar
from datetime import datetime
import flet as ft

from db import (
    delete_task,
    get_dashboard_stats,
    get_subjects_with_counts,
    get_task_detail,
    get_tasks,
    init_db,
    mark_completed,
    refresh_overdue,
    upsert_task,
)
from theme import (
    CR_BG,
    CR_BLUE,
    CR_BLUE_SOFT,
    CR_BORDER,
    CR_GREEN,
    CR_GREEN_DARK,
    CR_GREEN_SOFT,
    CR_MUTED,
    CR_SURFACE,
    CR_TEXT,
    PRIORITY_TONES,
    border_all,
    border_bottom,
    border_top,
    cr_card,
    status_pill,
)

CLASS_BANNERS = [
    ("#1E8E3E", "#137333"),
    ("#1A73E8", "#1557B0"),
    ("#0F9D58", "#0B8043"),
    ("#5F6368", "#3C4043"),
    ("#188038", "#0D652D"),
    ("#1967D2", "#174EA6"),
]


def fmt_due(due_at: str) -> str:
    try:
        dt = datetime.strptime(due_at, "%Y-%m-%d %H:%M")
        return dt.strftime("%d %b · %H:%M")
    except ValueError:
        return due_at


def fmt_short_date(due_at: str) -> str:
    try:
        dt = datetime.strptime(due_at, "%Y-%m-%d %H:%M")
        return dt.strftime("Due %d %b")
    except ValueError:
        return due_at


def safe_dropdown(*, label: str | None = None, value: str | None = None, options: list) -> ft.Dropdown:
    kwargs = {"value": value, "options": options}
    if label is not None:
        kwargs["label"] = label
    return ft.Dropdown(**kwargs)


def main(page: ft.Page) -> None:
    init_db()
    refresh_overdue()

    page.title = "ClassFlow"
    page.bgcolor = CR_BG
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    try:
        page.window.width = 412
        page.window.height = 915
    except Exception:
        pass

    state = {
        "tab": 0,
        "route": "main",  # main | detail | form
        "selected_task_id": None,
        "edit_task_id": None,
        "search_tasks": "",
        "filter_subject": "ALL",
        "filter_status": "ALL",
        "search_done": "",
        "selected_day": datetime.now().strftime("%Y-%m-%d"),
    }

    def toast(msg: str) -> None:
        try:
            page.show_dialog(ft.SnackBar(ft.Text(msg)))
        except Exception:
            sb = ft.SnackBar(ft.Text(msg))
            sb.open = True
            page.overlay.append(sb)
            page.update()

    async def attach_files(task_id: int) -> None:
        picker = ft.FilePicker()
        try:
            files = await picker.pick_files(allow_multiple=True)
        except Exception:
            toast("Pemilih file belum aktif di preview ini.")
            return
        if not files:
            return
        atts = [(f.name, f"{max(1, (getattr(f, 'size', None) or 1024) // 1024)} KB") for f in files]
        detail = get_task_detail(task_id)
        if detail:
            upsert_task(
                detail["title"],
                detail["subject_code"],
                detail["description"],
                detail["due_at"],
                detail["priority"],
                detail["status"],
                task_id=detail["id"],
                attachments=atts,
            )
            render()

    def open_detail(task_id: int) -> None:
        state["selected_task_id"] = task_id
        state["route"] = "detail"
        render()

    def open_form(task_id: int | None = None) -> None:
        state["edit_task_id"] = task_id
        state["route"] = "form"
        render()

    def go_main(tab_idx: int | None = None) -> None:
        if tab_idx is not None:
            state["tab"] = tab_idx
        state["route"] = "main"
        render()

    def app_header(
        title: str,
        right: ft.Control | None = None,
        show_back: bool = False,
        on_back=None,
    ) -> ft.Container:
        back_btn = (
            ft.IconButton(
                icon=ft.Icons.ARROW_BACK,
                icon_color=CR_TEXT,
                tooltip="Kembali ke Home",
                on_click=on_back or (lambda e: go_main(0)),
            )
            if show_back
            else ft.Container()
        )
        return ft.Container(
            bgcolor=CR_SURFACE,
            border=border_bottom(1, CR_BORDER),
            padding=ft.Padding.symmetric(horizontal=10 if show_back else 16, vertical=8 if show_back else 12),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=6 if show_back else 10,
                        controls=[
                            back_btn,
                            ft.Container(
                                width=34,
                                height=34,
                                bgcolor=CR_GREEN,
                                border_radius=8,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(ft.Icons.SCHOOL_OUTLINED, color="#FFFFFF", size=19),
                            ),
                            ft.Text(title, size=19, weight=ft.FontWeight.W_600, color=CR_TEXT),
                        ],
                    ),
                    right or ft.Container(),
                ],
            ),
        )

    def add_btn() -> ft.Button:
        return ft.Button(
            "+ Tugas",
            bgcolor=CR_GREEN,
            color="#FFFFFF",
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=999),
                padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            ),
            on_click=lambda e: open_form(None),
        )

    # ---------------- HOME (STREAM ALA CLASSROOM) ----------------
    def view_home() -> ft.Control:
        stats = get_dashboard_stats()
        tasks = get_tasks()
        upcoming = [t for t in tasks if t["status"] != "Completed"][:3]

        banner = ft.Container(
            border_radius=12,
            padding=18,
            bgcolor=CR_GREEN,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("Informatika · Semester 5", size=12, weight=ft.FontWeight.W_500, color="#E6F4EA"),
                            ft.Container(
                                bgcolor="#FFFFFF",
                                border_radius=999,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                                content=ft.Text("MH", size=11.5, weight=ft.FontWeight.BOLD, color=CR_GREEN_DARK),
                            ),
                        ],
                    ),
                    ft.Text("Halo, Lastiar", size=22, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    ft.Text(
                        f"{datetime.now().strftime('%a, %d %b %Y')} · {stats['in_progress']} tugas aktif",
                        size=12.5,
                        color="#E6F4EA",
                    ),
                ],
            ),
        )

        def metric_box(label: str, value: int, color: str) -> ft.Container:
            return cr_card(
                padding=12,
                radius=12,
                content=ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(label, size=11.5, color=CR_MUTED),
                        ft.Text(str(value), size=22, weight=ft.FontWeight.BOLD, color=color),
                    ],
                ),
            )

        metrics = ft.Row(
            spacing=8,
            controls=[
                ft.Container(expand=True, content=metric_box("Total", stats["total"], CR_TEXT)),
                ft.Container(expand=True, content=metric_box("Aktif", stats["in_progress"], CR_BLUE)),
                ft.Container(expand=True, content=metric_box("Telat", stats["overdue"], "#C5221F")),
                ft.Container(expand=True, content=metric_box("Selesai", stats["completed"], CR_GREEN_DARK)),
            ],
        )

        counts = stats["weekly_counts"]
        max_c = max(counts + [1])
        bars = []
        for idx, (c, lbl) in enumerate(zip(counts, stats["weekly_labels"])):
            is_recent = idx >= 4
            h = 6 if c == 0 else max(16, int((c / max_c) * 80))
            bars.append(
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=5,
                    controls=[
                        ft.Container(
                            width=28,
                            height=88,
                            alignment=ft.Alignment.BOTTOM_CENTER,
                            content=ft.Container(
                                width=28,
                                height=h,
                                bgcolor=CR_GREEN if is_recent else "#E8EAED",
                                border_radius=6,
                            ),
                        ),
                        ft.Text(
                            lbl,
                            size=11.5,
                            weight=ft.FontWeight.W_600 if is_recent else ft.FontWeight.NORMAL,
                            color=CR_TEXT if is_recent else CR_MUTED,
                        ),
                    ],
                )
            )

        weekly = cr_card(
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Aktivitas Mingguan", size=15, weight=ft.FontWeight.W_600, color=CR_TEXT),
                            ft.Container(
                                bgcolor=CR_GREEN_SOFT,
                                border_radius=999,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                content=ft.Text(f"{stats['weekly_total']} tugas", size=11.5, weight=ft.FontWeight.W_600, color=CR_GREEN_DARK),
                            ),
                        ],
                    ),
                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=bars),
                ],
            )
        )

        stream_cards = []
        for t in upcoming:
            stream_cards.append(
                cr_card(
                    padding=14,
                    radius=12,
                    on_click=lambda e, tid=t["id"]: open_detail(tid),
                    content=ft.Row(
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        controls=[
                            ft.Container(
                                width=38,
                                height=38,
                                border_radius=999,
                                bgcolor=CR_GREEN_SOFT if t["status"] != "Overdue" else "#FCE8E6",
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(
                                    ft.Icons.ASSIGNMENT_OUTLINED,
                                    size=20,
                                    color=CR_GREEN_DARK if t["status"] != "Overdue" else "#C5221F",
                                ),
                            ),
                            ft.Column(
                                spacing=3,
                                expand=True,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Text(t["subject_code"], size=11.5, weight=ft.FontWeight.W_600, color=CR_GREEN_DARK),
                                            status_pill(t["status"]),
                                        ],
                                    ),
                                    ft.Text(t["title"], size=14.5, weight=ft.FontWeight.W_600, color=CR_TEXT),
                                    ft.Text(fmt_short_date(t["due_at"]), size=12, color=CR_MUTED),
                                ],
                            ),
                        ],
                    ),
                )
            )

        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                app_header("ClassFlow", add_btn(), show_back=False),
                ft.ListView(
                    expand=True,
                    padding=14,
                    spacing=12,
                    controls=[
                        banner,
                        metrics,
                        weekly,
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("Stream Tugas Mendatang", size=15, weight=ft.FontWeight.W_600, color=CR_TEXT),
                                ft.TextButton("Semua", on_click=lambda e: go_main(1)),
                            ],
                        ),
                        *stream_cards,
                    ],
                ),
            ],
        )

    # ---------------- TASKS (CLASSWORK) ----------------
    def view_tasks() -> ft.Control:
        subjects = get_subjects_with_counts()
        search_tf = ft.TextField(
            value=state["search_tasks"],
            hint_text="Cari tugas atau mata kuliah...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor=CR_SURFACE,
            border_radius=10,
            border_color=CR_BORDER,
        )

        status_chips = []
        for st in ["ALL", "Overdue", "In Progress", "To Do"]:
            active = state["filter_status"] == st
            status_chips.append(
                ft.Container(
                    bgcolor=CR_GREEN_SOFT if active else CR_SURFACE,
                    border=border_all(1, CR_GREEN if active else CR_BORDER),
                    border_radius=999,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                    on_click=lambda e, s=st: (state.update({"filter_status": s}), render()),
                    content=ft.Text("Semua" if st == "ALL" else st, size=12, weight=ft.FontWeight.W_600, color=CR_GREEN_DARK if active else CR_TEXT),
                )
            )

        subj_chips = [
            ft.Container(
                bgcolor=CR_BLUE_SOFT if state["filter_subject"] == "ALL" else CR_SURFACE,
                border=border_all(1, CR_BLUE if state["filter_subject"] == "ALL" else CR_BORDER),
                border_radius=999,
                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                on_click=lambda e: (state.update({"filter_subject": "ALL"}), render()),
                content=ft.Text("Semua Matkul", size=11.5, color=CR_BLUE if state["filter_subject"] == "ALL" else CR_MUTED),
            )
        ]
        for s in subjects:
            active = state["filter_subject"] == s["code"]
            subj_chips.append(
                ft.Container(
                    bgcolor=CR_BLUE_SOFT if active else CR_SURFACE,
                    border=border_all(1, CR_BLUE if active else CR_BORDER),
                    border_radius=999,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                    on_click=lambda e, c=s["code"]: (state.update({"filter_subject": c}), render()),
                    content=ft.Text(s["code"], size=11.5, color=CR_BLUE if active else CR_MUTED),
                )
            )

        items = get_tasks(
            search=state["search_tasks"],
            subject_code=state["filter_subject"],
            status=state["filter_status"],
            only_completed=False,
        )

        cards = [
            cr_card(
                padding=14,
                radius=12,
                on_click=lambda e, tid=t["id"]: open_detail(tid),
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(f"{t['subject_code']} · {t['subject_name']}", size=12, color=CR_MUTED),
                                status_pill(t["status"]),
                            ],
                        ),
                        ft.Text(t["title"], size=15, weight=ft.FontWeight.W_600, color=CR_TEXT),
                        ft.Divider(height=1, color=CR_BORDER),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(f"{t['priority']} Priority", size=12, weight=ft.FontWeight.W_600, color=PRIORITY_TONES.get(t["priority"], CR_MUTED)),
                                ft.Text(fmt_due(t["due_at"]), size=12, color=CR_MUTED),
                            ],
                        ),
                    ],
                ),
            )
            for t in items
        ]

        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                app_header("Classwork", add_btn(), show_back=True),
                ft.ListView(
                    expand=True,
                    padding=14,
                    spacing=10,
                    controls=[
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Container(expand=True, content=search_tf),
                                ft.Button(
                                    "Cari",
                                    bgcolor=CR_GREEN,
                                    color="#FFFFFF",
                                    on_click=lambda e: (state.update({"search_tasks": search_tf.value or ""}), render()),
                                ),
                            ],
                        ),
                        ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8, controls=status_chips),
                        ft.Row(scroll=ft.ScrollMode.AUTO, spacing=6, controls=subj_chips),
                        ft.Text(f"{len(items)} tugas", size=12, color=CR_MUTED),
                        *cards,
                    ],
                ),
            ],
        )

    # ---------------- CALENDAR ----------------
    def view_calendar() -> ft.Control:
        tasks = get_tasks()
        by_day: dict[str, list[dict]] = {}
        for t in tasks:
            by_day.setdefault((t["due_at"] or "")[:10], []).append(t)

        now = datetime.now()
        grid = calendar.monthcalendar(now.year, now.month)
        hdr = ft.Container(
            bgcolor="#F1F3F4",
            padding=ft.Padding.symmetric(vertical=8),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                controls=[ft.Text(d, size=12, weight=ft.FontWeight.W_600, color=CR_MUTED) for d in ["M", "T", "W", "T", "F", "S", "S"]],
            ),
        )
        rows = [hdr]
        for week in grid:
            cells = []
            for d in week:
                if d == 0:
                    cells.append(ft.Container(expand=True, height=52, border=border_all(0.5, CR_BORDER)))
                    continue
                ds = f"{now.year:04d}-{now.month:02d}-{d:02d}"
                is_today = d == now.day
                is_sel = ds == state["selected_day"]
                day_tasks = by_day.get(ds, [])
                dot = None
                if day_tasks:
                    st = day_tasks[0]["status"]
                    dot = "#C5221F" if st == "Overdue" else (CR_GREEN if st == "Completed" else CR_BLUE)
                cells.append(
                    ft.Container(
                        expand=True,
                        height=52,
                        bgcolor=CR_GREEN_SOFT if is_sel else CR_SURFACE,
                        border=border_all(1.5 if is_sel else 0.5, CR_GREEN if is_sel else CR_BORDER),
                        on_click=lambda e, k=ds: (state.update({"selected_day": k}), render()),
                        content=ft.Column(
                            alignment=ft.MainAxisAlignment.CENTER,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=3,
                            controls=[
                                ft.Container(
                                    width=26,
                                    height=26,
                                    border_radius=999,
                                    bgcolor=CR_GREEN if is_today else None,
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Text(
                                        str(d),
                                        size=12.5,
                                        weight=ft.FontWeight.BOLD if is_today or is_sel else ft.FontWeight.NORMAL,
                                        color="#FFFFFF" if is_today else CR_TEXT,
                                    ),
                                ),
                                ft.Container(width=6, height=6, border_radius=999, bgcolor=dot) if dot else ft.Container(height=6),
                            ],
                        ),
                    )
                )
            rows.append(ft.Row(spacing=0, controls=cells))

        sel_tasks = by_day.get(state["selected_day"], [])
        sel_label = datetime.strptime(state["selected_day"], "%Y-%m-%d").strftime("%d %b %Y")
        day_rows = [
            ft.Container(
                bgcolor=CR_BG,
                border_radius=10,
                padding=12,
                border=border_all(1, CR_BORDER),
                on_click=lambda e, tid=t["id"]: open_detail(tid),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text(f"{t['subject_code']} · {t['due_at'][11:]} WIB", size=11.5, color=CR_MUTED),
                                ft.Text(t["title"], size=14, weight=ft.FontWeight.W_600, color=CR_TEXT),
                            ],
                        ),
                        status_pill(t["status"]),
                    ],
                ),
            )
            for t in sel_tasks
        ] or [ft.Text("Tidak ada tenggat pada tanggal ini.", size=13, color=CR_MUTED)]

        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                app_header(now.strftime("%B %Y"), show_back=True),
                ft.ListView(
                    expand=True,
                    padding=14,
                    spacing=12,
                    controls=[
                        ft.Container(
                            bgcolor=CR_SURFACE,
                            border=border_all(1, CR_BORDER),
                            border_radius=12,
                            clip_behavior=ft.ClipBehavior.HARD_EDGE,
                            content=ft.Column(spacing=0, controls=rows),
                        ),
                        cr_card(
                            content=ft.Column(
                                spacing=10,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Text(sel_label, size=15, weight=ft.FontWeight.W_600, color=CR_TEXT),
                                            ft.Text(f"{len(sel_tasks)} tugas", size=12, color=CR_MUTED),
                                        ],
                                    ),
                                    ft.Divider(height=1, color=CR_BORDER),
                                    *day_rows,
                                ],
                            )
                        ),
                    ],
                ),
            ],
        )

    # ---------------- SUBJECTS (KELAS ALA CLASSROOM) ----------------
    def view_subjects() -> ft.Control:
        subjects = get_subjects_with_counts()
        cards = []
        for idx, s in enumerate(subjects):
            bg_top, _ = CLASS_BANNERS[idx % len(CLASS_BANNERS)]
            cards.append(
                ft.Container(
                    border_radius=12,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    border=border_all(1, CR_BORDER),
                    bgcolor=CR_SURFACE,
                    on_click=lambda e, code=s["code"]: (state.update({"filter_subject": code, "tab": 1}), render()),
                    content=ft.Column(
                        spacing=0,
                        controls=[
                            ft.Container(
                                bgcolor=bg_top,
                                padding=14,
                                content=ft.Column(
                                    spacing=2,
                                    controls=[
                                        ft.Row(
                                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                            controls=[
                                                ft.Text(s["code"], size=11.5, weight=ft.FontWeight.W_600, color="#FFFFFF"),
                                                ft.Text(f"{s['task_count']} tugas", size=11.5, color="#FFFFFF"),
                                            ],
                                        ),
                                        ft.Text(s["name"], size=16.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                    ],
                                ),
                            ),
                            ft.Container(
                                padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(s["lecturer"], size=13, color=CR_MUTED),
                                        ft.Icon(ft.Icons.CHEVRON_RIGHT, size=18, color=CR_MUTED),
                                    ],
                                ),
                            ),
                        ],
                    ),
                )
            )
        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                app_header("Kelas", ft.Text(f"{len(subjects)} kelas", size=12.5, color=CR_MUTED), show_back=True),
                ft.ListView(expand=True, padding=14, spacing=12, controls=cards),
            ],
        )

    # ---------------- DONE ----------------
    def view_done() -> ft.Control:
        box = ft.TextField(
            value=state["search_done"],
            hint_text="Cari tugas selesai...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor=CR_SURFACE,
            border_radius=10,
            border_color=CR_BORDER,
        )
        items = get_tasks(search=state["search_done"], only_completed=True)
        rows = []
        for i, t in enumerate(items):
            rows.append(
                ft.ListTile(
                    leading=ft.Container(
                        width=32,
                        height=32,
                        bgcolor=CR_GREEN_SOFT,
                        border_radius=999,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.CHECK, color=CR_GREEN_DARK, size=18),
                    ),
                    title=ft.Text(t["title"], size=14.5, weight=ft.FontWeight.W_600, color=CR_TEXT),
                    subtitle=ft.Text(f"{t['subject_code']} · {fmt_due(t['completed_at'] or t['due_at'])}", size=12, color=CR_MUTED),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT, color=CR_MUTED),
                    on_click=lambda e, tid=t["id"]: open_detail(tid),
                )
            )
            if i < len(items) - 1:
                rows.append(ft.Divider(height=1, color=CR_BORDER))
        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                app_header("Selesai", status_pill(f"{len(items)} done"), show_back=True),
                ft.ListView(
                    expand=True,
                    padding=14,
                    spacing=10,
                    controls=[
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Container(expand=True, content=box),
                                ft.Button(
                                    "Cari",
                                    bgcolor=CR_GREEN,
                                    color="#FFFFFF",
                                    on_click=lambda e: (state.update({"search_done": box.value or ""}), render()),
                                ),
                            ],
                        ),
                        cr_card(padding=4, radius=12, content=ft.Column(spacing=0, controls=rows)),
                    ],
                ),
            ],
        )

    # ---------------- DETAIL ----------------
    def view_detail() -> ft.Control:
        t = get_task_detail(state["selected_task_id"] or -1)
        if not t:
            return ft.Container(padding=20, content=ft.Text("Tugas tidak ditemukan."))
        is_done = t["status"] == "Completed"
        atts = [
            ft.Container(
                border=border_all(1, CR_BORDER),
                border_radius=10,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[ft.Text(a["filename"], size=13), ft.Text(a["size_label"], size=12, color=CR_MUTED)],
                ),
            )
            for a in t["attachments"]
        ]
        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.Container(
                    bgcolor=CR_SURFACE,
                    border=border_bottom(1, CR_BORDER),
                    padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.IconButton(icon=ft.Icons.ARROW_BACK, tooltip="Kembali", on_click=lambda e: go_main()),
                            ft.Text("Detail Tugas", size=16.5, weight=ft.FontWeight.W_600),
                            ft.Row(
                                spacing=2,
                                controls=[
                                    ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, on_click=lambda e, tid=t["id"]: open_form(tid)),
                                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="#C5221F", on_click=lambda e, tid=t["id"]: (delete_task(tid), go_main(1))),
                                ],
                            ),
                        ],
                    ),
                ),
                ft.ListView(
                    expand=True,
                    padding=14,
                    controls=[
                        cr_card(
                            radius=12,
                            content=ft.Column(
                                spacing=12,
                                controls=[
                                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"{t['subject_code']} · {t['subject_name']}", size=12, weight=ft.FontWeight.W_600, color=CR_GREEN_DARK), status_pill(t["status"])]),
                                    ft.Text(t["title"], size=20, weight=ft.FontWeight.BOLD, color=CR_TEXT),
                                    ft.Divider(height=1, color=CR_BORDER),
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Column(spacing=2, controls=[ft.Text("Tenggat", size=11.5, color=CR_MUTED), ft.Text(fmt_due(t["due_at"]), size=13.5, weight=ft.FontWeight.W_600)]),
                                            ft.Column(spacing=2, controls=[ft.Text("Prioritas", size=11.5, color=CR_MUTED), ft.Text(f"{t['priority']} Priority", size=13.5, weight=ft.FontWeight.W_600, color=PRIORITY_TONES.get(t["priority"], CR_TEXT))]),
                                        ],
                                    ),
                                    ft.Text("Instruksi / Catatan", size=13.5, weight=ft.FontWeight.W_600),
                                    ft.Text(t["description"] or "-", size=13.5, color=CR_MUTED),
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Text(f"Lampiran ({len(atts)})", size=13.5, weight=ft.FontWeight.W_600),
                                            ft.TextButton("+ Lampirkan", on_click=lambda e, tid=t["id"]: asyncio.create_task(attach_files(tid))),
                                        ],
                                    ),
                                    *atts,
                                ],
                            ),
                        )
                    ],
                ),
                ft.Container(
                    bgcolor=CR_SURFACE,
                    border=border_top(1, CR_BORDER),
                    padding=14,
                    content=ft.Button(
                        "Buka Kembali Tugas" if is_done else "Tandai Selesai",
                        bgcolor="#5F6368" if is_done else CR_GREEN,
                        color="#FFFFFF",
                        height=46,
                        on_click=lambda e, tid=t["id"], d=not is_done: (mark_completed(tid, d), render()),
                    ),
                ),
            ],
        )

    # ---------------- FORM ----------------
    def view_form() -> ft.Control:
        existing = get_task_detail(state["edit_task_id"]) if state["edit_task_id"] else None
        subjects = get_subjects_with_counts()

        title_tf = ft.TextField(label="Judul Tugas", value=existing["title"] if existing else "")
        subj_dd = safe_dropdown(
            label="Kelas / Mata Kuliah",
            value=existing["subject_code"] if existing else (subjects[0]["code"] if subjects else "IF2120"),
            options=[ft.dropdown.Option(s["code"], f"{s['code']} · {s['name']}") for s in subjects],
        )
        desc_tf = ft.TextField(label="Deskripsi", value=existing["description"] if existing else "", multiline=True, min_lines=3, max_lines=5)
        due_tf = ft.TextField(label="Deadline (YYYY-MM-DD HH:MM)", value=existing["due_at"] if existing else "2026-12-29 23:59")
        prio_dd = safe_dropdown(label="Prioritas", value=existing["priority"] if existing else "Medium", options=[ft.dropdown.Option(x) for x in ["Low", "Medium", "High"]])
        status_dd = safe_dropdown(label="Status", value=existing["status"] if existing else "To Do", options=[ft.dropdown.Option(x) for x in ["To Do", "In Progress", "Overdue", "Completed"]])

        def save(e):
            title = (title_tf.value or "").strip()
            if not title:
                toast("Judul tugas wajib diisi.")
                return
            tid = upsert_task(
                title=title,
                subject_code=subj_dd.value or "IF2120",
                description=(desc_tf.value or "").strip(),
                due_at=(due_tf.value or "2026-12-30 23:59").strip(),
                priority=prio_dd.value or "Medium",
                status=status_dd.value or "To Do",
                task_id=existing["id"] if existing else None,
            )
            open_detail(tid)

        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.Container(
                    bgcolor=CR_SURFACE,
                    border=border_bottom(1, CR_BORDER),
                    padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.IconButton(icon=ft.Icons.ARROW_BACK, tooltip="Batal", on_click=lambda e: go_main()),
                            ft.Text("Edit Tugas" if existing else "Tugas Baru", size=16.5, weight=ft.FontWeight.W_600),
                            ft.Container(width=48),
                        ],
                    ),
                ),
                ft.ListView(
                    expand=True,
                    padding=14,
                    controls=[
                        cr_card(
                            radius=12,
                            content=ft.Column(
                                spacing=12,
                                controls=[
                                    title_tf,
                                    subj_dd,
                                    desc_tf,
                                    due_tf,
                                    ft.Row(spacing=10, controls=[ft.Container(expand=True, content=prio_dd), ft.Container(expand=True, content=status_dd)]),
                                    ft.Row(
                                        spacing=10,
                                        controls=[
                                            ft.OutlinedButton("Batal", expand=True, on_click=lambda e: go_main()),
                                            ft.Button("Simpan", expand=True, bgcolor=CR_GREEN, color="#FFFFFF", on_click=save),
                                        ],
                                    ),
                                ],
                            ),
                        )
                    ],
                ),
            ],
        )

    # ---------------- BOTTOM NAV ----------------
    def bottom_nav() -> ft.Container:
        tabs = [
            (0, "Home", ft.Icons.HOME_OUTLINED, ft.Icons.HOME),
            (1, "Tasks", ft.Icons.ASSIGNMENT_OUTLINED, ft.Icons.ASSIGNMENT),
            (2, "Calendar", ft.Icons.CALENDAR_TODAY_OUTLINED, ft.Icons.CALENDAR_MONTH),
            (3, "Kelas", ft.Icons.SCHOOL_OUTLINED, ft.Icons.SCHOOL),
            (4, "Done", ft.Icons.CHECK_CIRCLE_OUTLINE, ft.Icons.CHECK_CIRCLE),
        ]
        items = []
        for idx, lbl, ic_off, ic_on in tabs:
            active = state["tab"] == idx
            items.append(
                ft.Container(
                    expand=True,
                    padding=ft.Padding.symmetric(vertical=8),
                    bgcolor=CR_GREEN_SOFT if active else None,
                    on_click=lambda e, i=idx: go_main(i),
                    content=ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=2,
                        controls=[
                            ft.Icon(ic_on if active else ic_off, size=20, color=CR_GREEN_DARK if active else CR_MUTED),
                            ft.Text(lbl, size=10.5, weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL, color=CR_GREEN_DARK if active else CR_MUTED),
                        ],
                    ),
                )
            )
        return ft.Container(
            bgcolor=CR_SURFACE,
            border=border_top(1, CR_BORDER),
            content=ft.Row(spacing=0, controls=items),
        )

    def on_keyboard(e: ft.KeyboardEvent) -> None:
        if e.key == "Escape":
            if state["route"] in ("detail", "form"):
                go_main()
            elif state["tab"] != 0:
                go_main(0)

    page.on_keyboard_event = on_keyboard

    def render() -> None:
        page.overlay.clear()
        page.controls.clear()
        if state["route"] == "detail":
            page.add(view_detail())
        elif state["route"] == "form":
            page.add(view_form())
        else:
            views = [view_home, view_tasks, view_calendar, view_subjects, view_done]
            page.add(ft.Column(expand=True, spacing=0, controls=[views[state["tab"]](), bottom_nav()]))
        page.update()

    render()


if __name__ == "__main__":
    ft.run(main)
