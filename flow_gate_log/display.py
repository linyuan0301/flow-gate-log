from datetime import datetime
from typing import List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

from .models import (
    Interruption,
    INTERRUPT_TYPE_COLORS,
    INTERRUPT_TYPE_LABELS,
    FLOW_DEPTH_EMOJI,
)

console = Console()

THEME_PRIMARY = "bold cyan"
THEME_ACCENT = "bold deep_sky_blue1"
THEME_DIM = "dim"
THEME_HEADER = "bold blue"


def fmt_depth(depth: int) -> str:
    return FLOW_DEPTH_EMOJI.get(depth, str(depth))


def fmt_type(interrupt_type: str) -> Text:
    color = INTERRUPT_TYPE_COLORS.get(interrupt_type, "white")
    label = INTERRUPT_TYPE_LABELS.get(interrupt_type, interrupt_type)
    return Text(label, style=color)


def fmt_recovery(minutes: Optional[int]) -> Text:
    if minutes is None:
        return Text("待填写", style="dim")
    return Text(f"{minutes} min", style="green")


def fmt_time(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(iso)
        return dt.strftime("%m-%d %H:%M")
    except Exception:
        return iso


def print_interruption_table(records: List[Interruption], title: str = "打断记录") -> None:
    table = Table(
        title=title,
        box=box.ROUNDED,
        header_style=THEME_HEADER,
        border_style="steel_blue",
        show_lines=True,
    )
    table.add_column("ID", style="dim", width=4, justify="right")
    table.add_column("时间", style="cyan", width=12)
    table.add_column("任务", style="white", max_width=28)
    table.add_column("深度", justify="center", width=12)
    table.add_column("打断类型", width=10)
    table.add_column("来源", style="white", width=10)
    table.add_column("恢复时间", justify="right", width=8)

    for r in records:
        table.add_row(
            str(r.id),
            fmt_time(r.interrupted_at),
            r.task_description,
            fmt_depth(r.flow_depth),
            fmt_type(r.interrupt_type),
            r.interrupt_source,
            fmt_recovery(r.recovery_minutes),
        )

    console.print(table)


def print_stats(stats: dict) -> None:
    # ── Overview Panel ──────────────────────────────────────────────────
    top_type_label = ""
    if stats["top_type"]:
        t = stats["top_type"]["interrupt_type"]
        top_type_label = f"[{INTERRUPT_TYPE_COLORS.get(t,'white')}]{INTERRUPT_TYPE_LABELS.get(t, t)}[/]"

    avg_rec_str = (
        f"{stats['avg_recovery']:.1f} min" if stats["avg_recovery"] else "暂无数据"
    )
    avg_depth_str = (
        f"{stats['avg_depth']:.2f}" if stats["avg_depth"] else "暂无数据"
    )
    top_source = stats["top_source"]["interrupt_source"] if stats["top_source"] else "暂无数据"

    overview_text = (
        f"[bold]总打断次数[/]    [cyan]{stats['total']}[/] 次\n"
        f"[bold]平均心流深度[/]  [cyan]{avg_depth_str}[/]\n"
        f"[bold]平均恢复时间[/]  [cyan]{avg_rec_str}[/]\n"
        f"[bold]最常见打断类型[/] {top_type_label}\n"
        f"[bold]最常见打断来源[/] [cyan]{top_source}[/]"
    )
    console.print(
        Panel(
            overview_text,
            title="[bold deep_sky_blue1]🌊 心流门控概览[/]",
            border_style="steel_blue",
            padding=(1, 4),
        )
    )

    # ── Type Distribution Table ──────────────────────────────────────────
    total = stats["total"] or 1
    type_table = Table(
        title="[bold deep_sky_blue1]打断类型分布[/]",
        box=box.ROUNDED,
        header_style=THEME_HEADER,
        border_style="steel_blue",
        show_lines=True,
    )
    type_table.add_column("类型", width=12)
    type_table.add_column("次数", justify="right", width=6)
    type_table.add_column("占比", justify="right", width=8)
    type_table.add_column("平均恢复时间", justify="right", width=12)

    for row in stats["type_dist"]:
        t = row["interrupt_type"]
        color = INTERRUPT_TYPE_COLORS.get(t, "white")
        label = INTERRUPT_TYPE_LABELS.get(t, t)
        cnt = row["cnt"]
        pct = cnt / total * 100
        avg_r = row["avg_rec"]
        avg_r_str = f"{avg_r:.1f} min" if avg_r else "—"
        type_table.add_row(
            Text(label, style=color),
            str(cnt),
            f"{pct:.1f}%",
            avg_r_str,
        )

    console.print(type_table)

    # ── Flow Depth vs Recovery Bar Chart ─────────────────────────────────
    depth_rows = {r["flow_depth"]: r for r in stats["depth_recovery"]}
    max_avg = max((r["avg_rec"] for r in stats["depth_recovery"]), default=1) or 1
    bar_width = 30

    lines = []
    for d in range(1, 6):
        emoji = FLOW_DEPTH_EMOJI[d]
        if d in depth_rows:
            avg_r = depth_rows[d]["avg_rec"]
            filled = int(avg_r / max_avg * bar_width)
            bar = "█" * filled + "░" * (bar_width - filled)
            lines.append(f"深度{d} {emoji}  [cyan]{bar}[/] [bold]{avg_r:.0f} min[/]")
        else:
            bar = "░" * bar_width
            lines.append(f"深度{d} {emoji}  [dim]{bar}[/] [dim]无数据[/]")

    console.print(
        Panel(
            "\n".join(lines),
            title="[bold deep_sky_blue1]心流深度 vs 恢复时间[/]",
            border_style="steel_blue",
            padding=(1, 2),
        )
    )

    # ── Recent 10 Records ─────────────────────────────────────────────────
    print_interruption_table(stats["recent"], title="最近 10 次打断记录")

    # ── High-Risk Hours ───────────────────────────────────────────────────
    if stats["hourly_top3"]:
        risk_lines = []
        for i, row in enumerate(stats["hourly_top3"], 1):
            hour = row["hour"]
            cnt = row["cnt"]
            risk_lines.append(
                f"  [bold]{i}.[/] [cyan]{hour:02d}:00 – {hour:02d}:59[/]  ·  打断 [bold]{cnt}[/] 次"
            )
        console.print(
            Panel(
                "\n".join(risk_lines),
                title="[bold deep_sky_blue1]⚠ 高危时段 Top 3[/]",
                border_style="steel_blue",
                padding=(1, 2),
            )
        )
    else:
        console.print("[dim]暂无时段数据[/]")
