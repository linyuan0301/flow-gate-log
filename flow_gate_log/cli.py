from datetime import datetime
from typing import Optional

import typer
from rich.console import Console
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.text import Text
from rich.panel import Panel
from rich import box
from rich.table import Table

from . import db
from .models import INTERRUPT_TYPES, INTERRUPT_TYPE_LABELS, INTERRUPT_TYPE_COLORS, FLOW_DEPTH_EMOJI
from .display import console, print_interruption_table, fmt_depth, fmt_type, fmt_recovery, fmt_time, print_stats

app = typer.Typer(
    name="flow-gate-log",
    help="🌊 心流门控日志 — 记录和分析你的心流打断",
    add_completion=False,
)


@app.command()
def log():
    """交互式记录一次心流打断"""
    db.init_db()

    console.print(
        Panel(
            "[bold cyan]记录一次心流打断[/]",
            border_style="steel_blue",
            padding=(0, 2),
        )
    )

    task = Prompt.ask("[cyan]你当时在做什么任务[/]")

    console.print("[cyan]心流深度（1=刚开始专注，5=深度心流）：[/]")
    for d in range(1, 6):
        console.print(f"  [bold]{d}[/] — {FLOW_DEPTH_EMOJI[d]}")
    while True:
        depth = IntPrompt.ask("[cyan]请输入深度[/]", default=3)
        if 1 <= depth <= 5:
            break
        console.print("[red]请输入 1-5 之间的数字[/]")

    console.print("[cyan]打断类型：[/]")
    for i, t in enumerate(INTERRUPT_TYPES, 1):
        color = INTERRUPT_TYPE_COLORS[t]
        label = INTERRUPT_TYPE_LABELS[t]
        console.print(f"  [bold]{i}[/] — [{color}]{label}[/]")
    while True:
        type_idx = IntPrompt.ask("[cyan]请选择打断类型（输入序号）[/]", default=1)
        if 1 <= type_idx <= len(INTERRUPT_TYPES):
            interrupt_type = INTERRUPT_TYPES[type_idx - 1]
            break
        console.print(f"[red]请输入 1-{len(INTERRUPT_TYPES)} 之间的数字[/]")

    source = Prompt.ask("[cyan]打断来源（如：微信群、同事、家人）[/]")

    notes = Prompt.ask("[cyan]备注（可选，直接回车跳过）[/]", default="")
    notes = notes.strip() or None

    interrupted_at = datetime.now().isoformat()
    row_id = db.insert_interruption(
        interrupted_at=interrupted_at,
        flow_depth=depth,
        task_description=task,
        interrupt_type=interrupt_type,
        interrupt_source=source,
        notes=notes,
    )

    console.print(
        Panel(
            f"[bold green]✓ 已记录[/]  ID=[bold]{row_id}[/]\n"
            f"任务：[white]{task}[/]\n"
            f"深度：{fmt_depth(depth)}\n"
            f"来源：{source}  类型：{INTERRUPT_TYPE_LABELS[interrupt_type]}\n\n"
            f"[dim]恢复后记得用 [bold]recover[/bold] 命令补填恢复时间：\n"
            f"  python main.py recover {row_id}[/]",
            border_style="green",
            padding=(1, 2),
        )
    )


@app.command()
def recover(record_id: Optional[int] = typer.Argument(None, help="要补填的记录 ID")):
    """补填某条记录的恢复时间"""
    db.init_db()

    if record_id is None:
        pending = db.list_without_recovery(limit=5)
        if not pending:
            console.print("[green]所有记录都已填写恢复时间 ✓[/]")
            raise typer.Exit()

        table = Table(
            title="[bold cyan]待补填恢复时间的记录[/]",
            box=box.ROUNDED,
            header_style="bold blue",
            border_style="steel_blue",
        )
        table.add_column("ID", style="dim", width=4, justify="right")
        table.add_column("时间", style="cyan", width=12)
        table.add_column("任务", max_width=30)
        table.add_column("深度", justify="center", width=12)
        table.add_column("来源", width=12)

        for r in pending:
            table.add_row(
                str(r.id),
                fmt_time(r.interrupted_at),
                r.task_description,
                fmt_depth(r.flow_depth),
                r.interrupt_source,
            )

        console.print(table)
        record_id = IntPrompt.ask("[cyan]请输入要补填的记录 ID[/]")

    record = db.get_interruption(record_id)
    if record is None:
        console.print(f"[red]找不到 ID={record_id} 的记录[/]")
        raise typer.Exit(1)

    console.print(
        f"任务：[white]{record.task_description}[/]  "
        f"深度：{fmt_depth(record.flow_depth)}  "
        f"来源：[white]{record.interrupt_source}[/]"
    )

    minutes = IntPrompt.ask("[cyan]恢复心流花了多少分钟[/]")
    if minutes < 0:
        console.print("[red]请输入非负整数[/]")
        raise typer.Exit(1)

    ok = db.update_recovery(record_id, minutes)
    if ok:
        console.print(f"[green]✓ 已更新：ID={record_id} 恢复时间 = {minutes} min[/]")
    else:
        console.print(f"[red]更新失败，请检查 ID 是否正确[/]")


@app.command()
def stats():
    """展示心流打断统计分析"""
    db.init_db()
    data = db.get_stats()
    if data["total"] == 0:
        console.print("[dim]暂无记录，先用 log 命令记录一次吧[/]")
        return
    print_stats(data)


@app.command("list")
def list_records(limit: int = typer.Option(20, "--limit", "-n", help="显示条数")):
    """列出历史打断记录"""
    db.init_db()
    records = db.list_interruptions(limit=limit)
    if not records:
        console.print("[dim]暂无记录[/]")
        return
    print_interruption_table(records, title=f"最近 {limit} 条打断记录")


@app.command()
def delete(record_id: int = typer.Argument(..., help="要删除的记录 ID")):
    """删除一条打断记录"""
    db.init_db()
    record = db.get_interruption(record_id)
    if record is None:
        console.print(f"[red]找不到 ID={record_id} 的记录[/]")
        raise typer.Exit(1)

    console.print(
        f"将删除：[white]{record.task_description}[/]  "
        f"时间：[cyan]{fmt_time(record.interrupted_at)}[/]  "
        f"深度：{fmt_depth(record.flow_depth)}"
    )
    confirmed = Confirm.ask("[red]确认删除？[/]", default=False)
    if not confirmed:
        console.print("[dim]已取消[/]")
        return

    ok = db.delete_interruption(record_id)
    if ok:
        console.print(f"[green]✓ 已删除 ID={record_id}[/]")
    else:
        console.print(f"[red]删除失败[/]")
