"""
Konfigurasi koneksi MySQL (siap untuk XAMPP lokal) dan mapper row <-> OOP entity.
"""
from datetime import datetime
import json
import os
from typing import Any, Callable

from models.activity import AlarmReminder, HabitRoutine, ScheduleBlock
from models.extras import MoodJournal
from models.user import UserAccount


def is_mysql_enabled() -> bool:
    return os.environ.get("USE_MYSQL", "false").strip().lower() in {"1", "true", "yes", "on"}


def _to_mysql_datetime(value: str | datetime | None) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, str) and value.strip():
        clean = value.strip().replace("Z", "")
        try:
            return datetime.fromisoformat(clean).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            if len(clean) >= 19 and clean[10] == " ":
                return clean[:19]
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _from_mysql_datetime(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _parse_json_list(value: Any, fallback: list) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8", errors="ignore")
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return parsed
        except (ValueError, TypeError):
            pass
    return list(fallback)


def create_mysql_connection_factory() -> Callable[[], Any]:
    """Mengembalikan fungsi pembuat koneksi mysql-connector-python berdasarkan env vars."""
    import mysql.connector

    config = {
        "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
        "port": int(os.environ.get("MYSQL_PORT", "3306")),
        "user": os.environ.get("MYSQL_USER", "root"),
        "password": os.environ.get("MYSQL_PASSWORD", ""),
        "database": os.environ.get("MYSQL_DATABASE", "kala_planner"),
        "charset": "utf8mb4",
    }

    def _connect():
        return mysql.connector.connect(**config)

    return _connect


# ---------------- Entity <-> MySQL Column Mappers ----------------

def user_to_columns(user: UserAccount) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "password_hash": user.password_hash,
        "avatar": user.avatar,
        "avatar_frame": user.avatar_frame,
        "xp": int(user.xp),
        "bloomed_plants": int(user.bloomed_plants),
        "daily_target_hours": float(user.daily_target_hours),
        "active_vibe": user.active_vibe,
        "created_at": _to_mysql_datetime(user.created_at),
    }


def row_to_user(row: dict) -> UserAccount:
    return UserAccount(
        entity_id=row["id"],
        username=row["username"],
        password_hash=row["password_hash"],
        avatar=row.get("avatar") or "ali-thinking",
        avatar_frame=row.get("avatar_frame") or "default",
        xp=int(row.get("xp") or 0),
        bloomed_plants=int(row.get("bloomed_plants") or 0),
        daily_target_hours=float(row.get("daily_target_hours") or 6.5),
        active_vibe=row.get("active_vibe") or "Chill Focus",
        created_at=_from_mysql_datetime(row.get("created_at")),
    )


def task_to_columns(task: ScheduleBlock) -> dict:
    return {
        "id": task.id,
        "user_id": task.user_id,
        "title": task.title,
        "start_time": task.start_time,
        "end_time": task.end_time,
        "category": task.category,
        "priority": task.priority,
        "completed": 1 if task.completed else 0,
        "is_top_priority": 1 if task.is_top_priority else 0,
        "day_key": task.day,
        "notes": task.notes,
        "reminder": 1 if task.reminder else 0,
        "end_alarm": 1 if task.end_alarm else 0,
        "alarm_sound": task.alarm_sound,
        "created_at": _to_mysql_datetime(task.created_at),
    }


def row_to_task(row: dict) -> ScheduleBlock:
    return ScheduleBlock(
        entity_id=row["id"],
        user_id=row["user_id"],
        title=row["title"],
        start_time=row["start_time"],
        end_time=row["end_time"],
        category=row.get("category") or "Deep Work",
        priority=row.get("priority") or "Sedang",
        completed=bool(row.get("completed")),
        is_top_priority=bool(row.get("is_top_priority")),
        day=row.get("day_key") or "Sen",
        notes=row.get("notes"),
        reminder=bool(row.get("reminder", 1)),
        end_alarm=bool(row.get("end_alarm", 0)),
        alarm_sound=row.get("alarm_sound") or "chime",
        created_at=_from_mysql_datetime(row.get("created_at")),
    )


def habit_to_columns(habit: HabitRoutine) -> dict:
    return {
        "id": habit.id,
        "user_id": habit.user_id,
        "title": habit.title,
        "routine_group": habit.routine_group,
        "target_time": habit.target_time,
        "streak": int(habit.streak),
        "completed_today": 1 if habit.completed else 0,
        "week_history": json.dumps([bool(x) for x in habit.week_history]),
        "created_at": _to_mysql_datetime(habit.created_at),
    }


def row_to_habit(row: dict) -> HabitRoutine:
    raw_history = _parse_json_list(
        row.get("week_history"),
        [False, False, False, False, False, False, False],
    )
    return HabitRoutine(
        entity_id=row["id"],
        user_id=row["user_id"],
        title=row["title"],
        routine_group=row.get("routine_group") or "Pagi",
        target_time=row.get("target_time") or "07:30",
        streak=int(row.get("streak") or 0),
        completed_today=bool(row.get("completed_today")),
        week_history=[bool(x) for x in raw_history],
        created_at=_from_mysql_datetime(row.get("created_at")),
    )


def alarm_to_columns(alarm: AlarmReminder) -> dict:
    return {
        "id": alarm.id,
        "user_id": alarm.user_id,
        "label": alarm.label,
        "alarm_time": alarm.time,
        "days": json.dumps(list(alarm.days)),
        "sound": alarm.sound,
        "category": alarm.category,
        "enabled": 1 if alarm.enabled else 0,
        "created_at": _to_mysql_datetime(alarm.created_at),
    }


def row_to_alarm(row: dict) -> AlarmReminder:
    raw_days = _parse_json_list(row.get("days"), [])
    return AlarmReminder(
        entity_id=row["id"],
        user_id=row["user_id"],
        label=row["label"],
        time=row["alarm_time"],
        days=[str(d) for d in raw_days],
        sound=row.get("sound") or "aurora",
        category=row.get("category") or "Bangun Tidur",
        enabled=bool(row.get("enabled", 1)),
        created_at=_from_mysql_datetime(row.get("created_at")),
    )


def mood_to_columns(entry: MoodJournal) -> dict:
    return {
        "id": entry.id,
        "user_id": entry.user_id,
        "day_key": entry.day,
        "date_key": entry.date_key,
        "mood": entry.mood,
        "note": entry.note,
        "created_at": _to_mysql_datetime(entry.created_at),
    }


def row_to_mood(row: dict) -> MoodJournal:
    return MoodJournal(
        entity_id=row["id"],
        user_id=row["user_id"],
        day=row.get("day_key") or "Sen",
        date_key=row.get("date_key") or "",
        mood=row.get("mood") or "calm",
        note=row.get("note") or "",
        created_at=_from_mysql_datetime(row.get("created_at")),
    )
