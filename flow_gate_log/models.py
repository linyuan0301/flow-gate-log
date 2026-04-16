from dataclasses import dataclass
from typing import Optional


INTERRUPT_TYPES = [
    "social_message",
    "phone_call",
    "in_person",
    "notification",
    "other",
]

INTERRUPT_TYPE_COLORS = {
    "social_message": "yellow",
    "phone_call": "red",
    "in_person": "magenta",
    "notification": "cyan",
    "other": "white",
}

INTERRUPT_TYPE_LABELS = {
    "social_message": "社交消息",
    "phone_call": "电话",
    "in_person": "当面打断",
    "notification": "通知",
    "other": "其他",
}

FLOW_DEPTH_EMOJI = {
    1: "🌊",
    2: "🌊🌊",
    3: "🌊🌊🌊",
    4: "🌊🌊🌊🌊",
    5: "🌊🌊🌊🌊🌊",
}


@dataclass
class Interruption:
    id: int
    interrupted_at: str
    flow_depth: int
    task_description: str
    interrupt_type: str
    interrupt_source: str
    recovery_minutes: Optional[int]
    notes: Optional[str]
    created_at: str
