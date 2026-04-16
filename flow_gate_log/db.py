import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List
from .models import Interruption

DB_DIR = Path.home() / ".flow_gate_log"
DB_PATH = DB_DIR / "data.db"


def get_connection() -> sqlite3.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS interruptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                interrupted_at TEXT NOT NULL,
                flow_depth INTEGER NOT NULL,
                task_description TEXT NOT NULL,
                interrupt_type TEXT NOT NULL,
                interrupt_source TEXT NOT NULL,
                recovery_minutes INTEGER,
                notes TEXT,
                created_at TEXT NOT NULL
            )
        """)

        count = conn.execute("SELECT COUNT(*) FROM interruptions").fetchone()[0]
        if count == 0:
            _insert_sample_data(conn)

    conn.close()


def _insert_sample_data(conn: sqlite3.Connection) -> None:
    now = datetime.now()
    samples = [
        (
            (now - timedelta(days=2, hours=3)).isoformat(),
            4,
            "撰写季度报告核心章节",
            "social_message",
            "微信群",
            22,
            "刚进入深度写作状态就被群消息拉出来了",
            (now - timedelta(days=2, hours=3)).isoformat(),
        ),
        (
            (now - timedelta(days=1, hours=1, minutes=30)).isoformat(),
            3,
            "调试分布式系统并发 bug",
            "in_person",
            "同事",
            35,
            "同事来问一个本可以发消息的问题",
            (now - timedelta(days=1, hours=1, minutes=30)).isoformat(),
        ),
        (
            (now - timedelta(hours=5)).isoformat(),
            5,
            "设计新模块架构，思路刚打通",
            "phone_call",
            "家人",
            None,
            None,
            (now - timedelta(hours=5)).isoformat(),
        ),
    ]
    conn.executemany(
        """
        INSERT INTO interruptions
        (interrupted_at, flow_depth, task_description, interrupt_type,
         interrupt_source, recovery_minutes, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        samples,
    )


def insert_interruption(
    interrupted_at: str,
    flow_depth: int,
    task_description: str,
    interrupt_type: str,
    interrupt_source: str,
    notes: Optional[str] = None,
) -> int:
    conn = get_connection()
    created_at = datetime.now().isoformat()
    with conn:
        cur = conn.execute(
            """
            INSERT INTO interruptions
            (interrupted_at, flow_depth, task_description, interrupt_type,
             interrupt_source, recovery_minutes, notes, created_at)
            VALUES (?, ?, ?, ?, ?, NULL, ?, ?)
            """,
            (interrupted_at, flow_depth, task_description, interrupt_type,
             interrupt_source, notes, created_at),
        )
        row_id = cur.lastrowid
    conn.close()
    return row_id


def update_recovery(record_id: int, recovery_minutes: int) -> bool:
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "UPDATE interruptions SET recovery_minutes = ? WHERE id = ?",
            (recovery_minutes, record_id),
        )
        updated = cur.rowcount > 0
    conn.close()
    return updated


def delete_interruption(record_id: int) -> bool:
    conn = get_connection()
    with conn:
        cur = conn.execute("DELETE FROM interruptions WHERE id = ?", (record_id,))
        deleted = cur.rowcount > 0
    conn.close()
    return deleted


def get_interruption(record_id: int) -> Optional[Interruption]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM interruptions WHERE id = ?", (record_id,)
    ).fetchone()
    conn.close()
    if row is None:
        return None
    return _row_to_model(row)


def list_interruptions(limit: int = 20) -> List[Interruption]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM interruptions ORDER BY interrupted_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [_row_to_model(r) for r in rows]


def list_without_recovery(limit: int = 5) -> List[Interruption]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT * FROM interruptions
        WHERE recovery_minutes IS NULL
        ORDER BY interrupted_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [_row_to_model(r) for r in rows]


def get_stats() -> dict:
    conn = get_connection()

    total = conn.execute("SELECT COUNT(*) FROM interruptions").fetchone()[0]
    avg_depth = conn.execute(
        "SELECT AVG(flow_depth) FROM interruptions"
    ).fetchone()[0]
    avg_recovery = conn.execute(
        "SELECT AVG(recovery_minutes) FROM interruptions WHERE recovery_minutes IS NOT NULL"
    ).fetchone()[0]

    top_type = conn.execute(
        """
        SELECT interrupt_type, COUNT(*) as cnt
        FROM interruptions GROUP BY interrupt_type ORDER BY cnt DESC LIMIT 1
        """
    ).fetchone()

    top_source = conn.execute(
        """
        SELECT interrupt_source, COUNT(*) as cnt
        FROM interruptions GROUP BY interrupt_source ORDER BY cnt DESC LIMIT 1
        """
    ).fetchone()

    type_dist = conn.execute(
        """
        SELECT interrupt_type,
               COUNT(*) as cnt,
               AVG(recovery_minutes) as avg_rec
        FROM interruptions
        GROUP BY interrupt_type
        ORDER BY cnt DESC
        """
    ).fetchall()

    depth_recovery = conn.execute(
        """
        SELECT flow_depth, AVG(recovery_minutes) as avg_rec, COUNT(*) as cnt
        FROM interruptions
        WHERE recovery_minutes IS NOT NULL
        GROUP BY flow_depth
        ORDER BY flow_depth
        """
    ).fetchall()

    recent = conn.execute(
        "SELECT * FROM interruptions ORDER BY interrupted_at DESC LIMIT 10"
    ).fetchall()

    hourly = conn.execute(
        """
        SELECT CAST(strftime('%H', interrupted_at) AS INTEGER) as hour,
               COUNT(*) as cnt
        FROM interruptions
        GROUP BY hour
        ORDER BY cnt DESC
        LIMIT 3
        """
    ).fetchall()

    conn.close()

    return {
        "total": total,
        "avg_depth": avg_depth,
        "avg_recovery": avg_recovery,
        "top_type": dict(top_type) if top_type else None,
        "top_source": dict(top_source) if top_source else None,
        "type_dist": [dict(r) for r in type_dist],
        "depth_recovery": [dict(r) for r in depth_recovery],
        "recent": [_row_to_model(r) for r in recent],
        "hourly_top3": [dict(r) for r in hourly],
    }


def _row_to_model(row: sqlite3.Row) -> Interruption:
    return Interruption(
        id=row["id"],
        interrupted_at=row["interrupted_at"],
        flow_depth=row["flow_depth"],
        task_description=row["task_description"],
        interrupt_type=row["interrupt_type"],
        interrupt_source=row["interrupt_source"],
        recovery_minutes=row["recovery_minutes"],
        notes=row["notes"],
        created_at=row["created_at"],
    )
