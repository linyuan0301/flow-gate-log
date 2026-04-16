# flow-gate-log

🌊 心流门控日志 — 记录并分析你被打断心流的每一次代价。

## 安装

```bash
pip install -r requirements.txt
```

数据库自动创建在 `~/.flow_gate_log/data.db`，首次运行自动写入3条示例数据。

## 命令

### `log` — 记录一次打断

```bash
python main.py log
```

交互式依次填写：任务描述、心流深度（1-5）、打断类型、打断来源、备注（可选）。

### `recover [id]` — 补填恢复时间

```bash
python main.py recover       # 显示最近5条待补填记录，选择后填写
python main.py recover 3     # 直接补填 ID=3 的记录
```

### `stats` — 统计分析

```bash
python main.py stats
```

显示：心流门控概览、打断类型分布、心流深度 vs 恢复时间图、最近10条记录、高危时段 Top 3。

### `list` — 查看历史记录

```bash
python main.py list           # 默认显示最近20条
python main.py list --limit 50
```

### `delete [id]` — 删除记录

```bash
python main.py delete 5
```

需要确认后才删除。

## 打断类型

| 类型 | 说明 |
|------|------|
| `social_message` | 微信/短信等社交消息 |
| `phone_call` | 电话 |
| `in_person` | 有人当面打断 |
| `notification` | App 通知 |
| `other` | 其他 |

## 心流深度

1 🌊 = 刚开始专注 → 5 🌊🌊🌊🌊🌊 = 深度心流
