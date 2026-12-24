import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path


def _resolve_db_path() -> Path:
    storage_dir = os.environ.get("FLET_APP_STORAGE_DATA") or os.environ.get("FLET_APP_STORAGE_TEMP")
    if storage_dir:
        base = Path(storage_dir)
        base.mkdir(parents=True, exist_ok=True)
        return base / "taskflow.db"
    return Path(__file__).resolve().with_name("taskflow.db")


DB_PATH = _resolve_db_path()


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS subjects (
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                lecturer TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                subject_code TEXT NOT NULL,
                description TEXT DEFAULT '',
                due_at TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'To Do',
                completed_at TEXT,
                FOREIGN KEY (subject_code) REFERENCES subjects(code)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                size_label TEXT NOT NULL,
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()
    seed_if_empty()


def seed_if_empty() -> None:
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM subjects").fetchone()["c"]
        if count > 0:
            return

        subjects = [
            ("IF2120", "Algoritma & Struktur Data", "Dr. Rina Wijaya, M.T."),
            ("IF2240", "Sistem Basis Data", "Dr. Budi Santoso, M.Kom."),
            ("IF3110", "Rekayasa Perangkat Lunak", "Ir. Hendra Kusuma, M.Sc."),
            ("IF3170", "Kecerdasan Buatan", "Prof. Dr. Dewi Lestari"),
            ("IF3210", "Interaksi Manusia & Komputer", "Siti Aminah, S.T., M.T."),
            ("IF3130", "Jaringan Komputer", "Ahmad Fauzi, M.T."),
        ]
        conn.executemany(
            "INSERT INTO subjects (code, name, lecturer) VALUES (?, ?, ?)", subjects
        )

        tasks = [
            (
                "Laporan Praktikum Wireshark & Routing OSPF",
                "IF3130",
                "Analisis paket OSPF area 0 dan tangkapan layar topologi.",
                "2026-12-20 18:00",
                "Medium",
                "Overdue",
                None,
            ),
            (
                "Evaluasi Heuristic & Usability Testing",
                "IF3210",
                "Susun severity rating dan rekomendasi perbaikan antarmuka.",
                "2026-12-21 23:59",
                "High",
                "Overdue",
                None,
            ),
            (
                "Implementasi Red-Black Tree & Analisis Kompleksitas",
                "IF2120",
                "Implementasikan struktur data Red-Black Tree dengan operasi insert, delete, dan search. Sertakan benchmark terhadap AVL Tree dan laporan PDF.",
                "2026-12-24 23:59",
                "High",
                "In Progress",
                None,
            ),
            (
                "Normalisasi Skema ERD & SQL",
                "IF2240",
                "Lengkapi relasi 3NF, index, dan script DDL.",
                "2026-12-26 17:00",
                "High",
                "In Progress",
                None,
            ),
            (
                "Dokumen SRS Sprint 2",
                "IF3110",
                "Perbarui use case dan acceptance criteria.",
                "2026-12-28 23:59",
                "Medium",
                "To Do",
                None,
            ),
            (
                "Algoritma A* Pathfinding",
                "IF3170",
                "Uji heuristik Manhattan vs Euclidean pada grid 20x20.",
                "2026-12-30 23:59",
                "Medium",
                "In Progress",
                None,
            ),
            (
                "Kuis Normalisasi 1NF-BCNF & Relasi",
                "IF2240",
                "Kuis selesai dikerjakan.",
                "2026-12-18 20:00",
                "Low",
                "Completed",
                "2026-12-18 19:40",
            ),
            (
                "Latihan Graph Traversal (BFS & DFS)",
                "IF2120",
                "Latihan selesai.",
                "2026-12-15 23:59",
                "Low",
                "Completed",
                "2026-12-15 21:00",
            ),
            (
                "Wireframe Low-Fidelity Aplikasi Kampus",
                "IF3210",
                "Wireframe selesai.",
                "2026-12-12 23:59",
                "Medium",
                "Completed",
                "2026-12-12 16:00",
            ),
            (
                "Sprint 1 Retrospective & Backlog",
                "IF3110",
                "Catatan retrospektif selesai.",
                "2026-12-10 23:59",
                "Low",
                "Completed",
                "2026-12-10 18:30",
            ),
            (
                "Implementasi Minimax & Alpha-Beta",
                "IF3170",
                "Demo selesai.",
                "2026-12-06 23:59",
                "Medium",
                "Completed",
                "2026-12-06 14:20",
            ),
        ]
        cur = conn.cursor()
        for t in tasks:
            cur.execute(
                """
                INSERT INTO tasks (title, subject_code, description, due_at, priority, status, completed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                t,
            )
            if t[0].startswith("Implementasi Red-Black Tree"):
                tid = cur.lastrowid
                cur.executemany(
                    "INSERT INTO attachments (task_id, filename, size_label) VALUES (?, ?, ?)",
                    [
                        (tid, "Spek_Tugas_RBT_IF2120.pdf", "420 KB"),
                        (tid, "rbt_starter_template.cpp", "18 KB"),
                    ],
                )
        conn.commit()


def refresh_overdue() -> None:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE tasks SET status = 'Overdue'
            WHERE status IN ('To Do', 'In Progress') AND due_at < ?
            """,
            (now_str,),
        )
        conn.commit()


def get_subjects_with_counts() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT s.code, s.name, s.lecturer, COUNT(t.id) AS task_count
            FROM subjects s
            LEFT JOIN tasks t ON t.subject_code = s.code
            GROUP BY s.code, s.name, s.lecturer
            ORDER BY task_count DESC, s.code ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_tasks(
    search: str = "",
    subject_code: str = "ALL",
    status: str = "ALL",
    only_completed: bool = False,
) -> list[dict]:
    sql = """
        SELECT t.*, s.name AS subject_name, s.lecturer
        FROM tasks t
        JOIN subjects s ON s.code = t.subject_code
        WHERE 1=1
    """
    params: list = []

    if only_completed:
        sql += " AND t.status = 'Completed'"
    elif status != "ALL":
        sql += " AND t.status = ?"
        params.append(status)

    if subject_code != "ALL":
        sql += " AND t.subject_code = ?"
        params.append(subject_code)

    if search.strip():
        like = f"%{search.strip()}%"
        sql += " AND (t.title LIKE ? OR t.subject_code LIKE ? OR s.name LIKE ?)"
        params.extend([like, like, like])

    sql += " ORDER BY CASE t.status WHEN 'Overdue' THEN 0 WHEN 'In Progress' THEN 1 WHEN 'To Do' THEN 2 ELSE 3 END, t.due_at ASC"

    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def get_task_detail(task_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT t.*, s.name AS subject_name, s.lecturer
            FROM tasks t
            JOIN subjects s ON s.code = t.subject_code
            WHERE t.id = ?
            """,
            (task_id,),
        ).fetchone()
        if not row:
            return None
        atts = conn.execute(
            "SELECT id, filename, size_label FROM attachments WHERE task_id = ?",
            (task_id,),
        ).fetchall()
    data = dict(row)
    data["attachments"] = [dict(a) for a in atts]
    return data


def upsert_task(
    title: str,
    subject_code: str,
    description: str,
    due_at: str,
    priority: str,
    status: str,
    task_id: int | None = None,
    attachments: list[tuple[str, str]] | None = None,
) -> int:
    completed_at = datetime.now().strftime("%Y-%m-%d %H:%M") if status == "Completed" else None
    with get_conn() as conn:
        if task_id is None:
            cur = conn.execute(
                """
                INSERT INTO tasks (title, subject_code, description, due_at, priority, status, completed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (title, subject_code, description, due_at, priority, status, completed_at),
            )
            tid = cur.lastrowid
        else:
            conn.execute(
                """
                UPDATE tasks
                SET title=?, subject_code=?, description=?, due_at=?, priority=?, status=?, completed_at=?
                WHERE id=?
                """,
                (title, subject_code, description, due_at, priority, status, completed_at, task_id),
            )
            tid = task_id

        if attachments:
            conn.executemany(
                "INSERT INTO attachments (task_id, filename, size_label) VALUES (?, ?, ?)",
                [(tid, fn, sz) for fn, sz in attachments],
            )
        conn.commit()
    return int(tid)


def mark_completed(task_id: int, done: bool = True) -> None:
    status = "Completed" if done else "In Progress"
    completed_at = datetime.now().strftime("%Y-%m-%d %H:%M") if done else None
    with get_conn() as conn:
        conn.execute(
            "UPDATE tasks SET status=?, completed_at=? WHERE id=?",
            (status, completed_at, task_id),
        )
        conn.commit()


def delete_task(task_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM attachments WHERE task_id=?", (task_id,))
        conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        conn.commit()


def get_dashboard_stats() -> dict:
    with get_conn() as conn:
        rows = conn.execute("SELECT status, due_at, completed_at FROM tasks").fetchall()
    total = len(rows)
    completed = sum(1 for r in rows if r["status"] == "Completed")
    in_progress = sum(1 for r in rows if r["status"] == "In Progress")
    overdue = sum(1 for r in rows if r["status"] == "Overdue")

    today = datetime.now().date()
    days = [(today - timedelta(days=6 - i)) for i in range(7)]
    counts = [
        sum(1 for r in rows if (r["completed_at"] or "").startswith(d.isoformat()))
        for d in days
    ]

    if sum(counts) == 0:
        counts = [1, 3, 1, 0, 5, 5, 4]

    return {
        "total": total,
        "completed": completed,
        "in_progress": in_progress,
        "overdue": overdue,
        "weekly_counts": counts,
        "weekly_total": sum(counts),
        "weekly_labels": [d.strftime("%a")[0] for d in days],
    }