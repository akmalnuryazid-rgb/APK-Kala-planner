from models.activity import AlarmReminder, BaseEntity, HabitRoutine, ScheduleBlock
from models.extras import FocusPlantCompanion, MoodJournal
from models.user import UserAccount
from repositories.base_repository import BaseRepository, InMemoryRepository


class PlannerService:
    """
    Kelas layanan CRUD utama untuk Jadwal (ScheduleBlock), Habit (HabitRoutine),
    Alarm (AlarmReminder), Jurnal Mood (MoodJournal), Smart Reschedule,
    deteksi bentrok waktu, dan ringkasan Dashboard.
    """

    def __init__(
        self,
        task_repo: BaseRepository[ScheduleBlock],
        habit_repo: BaseRepository[HabitRoutine],
        alarm_repo: BaseRepository[AlarmReminder],
        mood_repo: BaseRepository[MoodJournal] | None = None,
    ) -> None:
        self._tasks = task_repo
        self._habits = habit_repo
        self._alarms = alarm_repo
        self._moods = mood_repo or InMemoryRepository[MoodJournal]()

    # ---------- CRUD Jadwal (ScheduleBlock) ----------
    def create_task(self, user_id: str, data: dict) -> tuple[ScheduleBlock, list[ScheduleBlock]]:
        block = ScheduleBlock(
            user_id=user_id,
            title=data.get("title", ""),
            start_time=data.get("startTime", "09:00"),
            end_time=data.get("endTime", "10:00"),
            day=data.get("day", "Sen"),
            category=data.get("category", "Deep Work"),
            priority=data.get("priority", "Sedang"),
            completed=bool(data.get("completed", False)),
            notes=data.get("notes"),
            reminder=bool(data.get("reminder", True)),
            end_alarm=bool(data.get("endAlarm", False)),
            alarm_sound=data.get("alarmSound", "chime"),
            is_top_priority=bool(data.get("isTopPriority", False)),
        )
        conflicts = self.find_task_conflicts(user_id, block)
        self._tasks.create(block)
        return block, conflicts

    def get_tasks(
        self,
        user_id: str,
        day: str | None = None,
        query: str | None = None,
    ) -> list[ScheduleBlock]:
        q = (query or "").strip().lower()
        results = self._tasks.find_all(
            lambda t: t.user_id == user_id
            and (day is None or t.day == day)
            and (
                not q
                or q in t.title.lower()
                or q in t.category.lower()
                or (t.notes is not None and q in t.notes.lower())
            )
        )
        return sorted(results, key=lambda t: (t.day, t.start_time))

    def update_task(
        self, user_id: str, task_id: str, data: dict
    ) -> tuple[ScheduleBlock, list[ScheduleBlock]]:
        existing = self._tasks.find_by_id(task_id)
        if not existing or existing.user_id != user_id:
            raise KeyError("Jadwal tidak ditemukan.")

        updated = ScheduleBlock(
            entity_id=existing.id,
            user_id=user_id,
            title=data.get("title", existing.title),
            start_time=data.get("startTime", existing.start_time),
            end_time=data.get("endTime", existing.end_time),
            day=data.get("day", existing.day),
            category=data.get("category", existing.category),
            priority=data.get("priority", existing.priority),
            completed=bool(data.get("completed", existing.completed)),
            notes=data.get("notes", existing.notes),
            reminder=bool(data.get("reminder", existing.reminder)),
            end_alarm=bool(data.get("endAlarm", existing.end_alarm)),
            alarm_sound=data.get("alarmSound", existing.alarm_sound),
            is_top_priority=bool(data.get("isTopPriority", existing.is_top_priority)),
            created_at=existing.created_at,
        )
        conflicts = self.find_task_conflicts(user_id, updated)
        self._tasks.update(task_id, updated)
        return updated, conflicts

    def delete_task(self, user_id: str, task_id: str) -> bool:
        existing = self._tasks.find_by_id(task_id)
        if not existing or existing.user_id != user_id:
            return False
        return self._tasks.delete(task_id)

    def find_task_conflicts(
        self, user_id: str, candidate: ScheduleBlock
    ) -> list[ScheduleBlock]:
        same_day_tasks = self._tasks.find_all(
            lambda t: t.user_id == user_id and t.day == candidate.day and t.id != candidate.id
        )
        return [t for t in same_day_tasks if candidate.overlaps_with(t)]

    def smart_reschedule_task(
        self, user_id: str, task_id: str, target_day: str, min_start_minutes: int = 8 * 60
    ) -> ScheduleBlock:
        existing = self._tasks.find_by_id(task_id)
        if not existing or existing.user_id != user_id:
            raise KeyError("Jadwal tidak ditemukan.")

        duration = max(15, existing.get_duration_minutes())
        start_min = ((min_start_minutes + 14) // 15) * 15
        latest_start = 22 * 60 + 30 - duration

        for candidate_start in range(start_min, latest_start + 1, 15):
            sh, sm = divmod(candidate_start, 60)
            eh, em = divmod(candidate_start + duration, 60)
            s_str = f"{sh:02d}:{sm:02d}"
            e_str = f"{eh:02d}:{em:02d}"
            candidate = ScheduleBlock(
                entity_id=existing.id,
                user_id=user_id,
                title=existing.title,
                start_time=s_str,
                end_time=e_str,
                day=target_day,
                category=existing.category,
                priority=existing.priority,
                completed=existing.completed,
                notes=existing.notes,
                reminder=existing.reminder,
                end_alarm=existing.end_alarm,
                alarm_sound=existing.alarm_sound,
                is_top_priority=existing.is_top_priority,
                created_at=existing.created_at,
            )
            if not self.find_task_conflicts(user_id, candidate):
                return self._tasks.update(task_id, candidate)

        raise ValueError("Tidak ada slot kosong tanpa bentrok pada hari tujuan.")

    # ---------- CRUD Habit (HabitRoutine) ----------
    def create_habit(self, user_id: str, data: dict) -> HabitRoutine:
        habit = HabitRoutine(
            user_id=user_id,
            title=data.get("title", ""),
            routine_group=data.get("routineGroup", "Pagi"),
            target_time=data.get("targetTime", "07:30"),
            streak=int(data.get("streak", 0)),
            completed_today=bool(data.get("completedToday", False)),
            week_history=data.get("weekHistory"),
        )
        return self._habits.create(habit)

    def get_habits(self, user_id: str) -> list[HabitRoutine]:
        return self._habits.find_all(lambda h: h.user_id == user_id)

    def update_habit(self, user_id: str, habit_id: str, data: dict) -> HabitRoutine:
        existing = self._habits.find_by_id(habit_id)
        if not existing or existing.user_id != user_id:
            raise KeyError("Habit tidak ditemukan.")

        if data.get("toggleComplete"):
            existing.toggle_complete()
            return self._habits.update(habit_id, existing)

        updated = HabitRoutine(
            entity_id=existing.id,
            user_id=user_id,
            title=data.get("title", existing.title),
            routine_group=data.get("routineGroup", existing.routine_group),
            target_time=data.get("targetTime", existing.target_time),
            streak=int(data.get("streak", existing.streak)),
            completed_today=bool(data.get("completedToday", existing.completed)),
            week_history=data.get("weekHistory", existing.week_history),
            created_at=existing.created_at,
        )
        return self._habits.update(habit_id, updated)

    def delete_habit(self, user_id: str, habit_id: str) -> bool:
        existing = self._habits.find_by_id(habit_id)
        if not existing or existing.user_id != user_id:
            return False
        return self._habits.delete(habit_id)

    # ---------- CRUD Alarm (AlarmReminder) ----------
    def create_alarm(self, user_id: str, data: dict) -> AlarmReminder:
        alarm = AlarmReminder(
            user_id=user_id,
            label=data.get("label", ""),
            time=data.get("time", "06:00"),
            days=data.get("days", []),
            sound=data.get("sound", "aurora"),
            category=data.get("category", "Bangun Tidur"),
            enabled=bool(data.get("enabled", True)),
        )
        return self._alarms.create(alarm)

    def get_alarms(self, user_id: str) -> list[AlarmReminder]:
        return sorted(
            self._alarms.find_all(lambda a: a.user_id == user_id),
            key=lambda a: a.time,
        )

    def update_alarm(self, user_id: str, alarm_id: str, data: dict) -> AlarmReminder:
        existing = self._alarms.find_by_id(alarm_id)
        if not existing or existing.user_id != user_id:
            raise KeyError("Alarm tidak ditemukan.")

        if data.get("toggleEnabled"):
            existing.toggle_enabled()
            return self._alarms.update(alarm_id, existing)

        updated = AlarmReminder(
            entity_id=existing.id,
            user_id=user_id,
            label=data.get("label", existing.label),
            time=data.get("time", existing.time),
            days=data.get("days", existing.days),
            sound=data.get("sound", existing.sound),
            category=data.get("category", existing.category),
            enabled=bool(data.get("enabled", existing.enabled)),
            created_at=existing.created_at,
        )
        return self._alarms.update(alarm_id, updated)

    def delete_alarm(self, user_id: str, alarm_id: str) -> bool:
        existing = self._alarms.find_by_id(alarm_id)
        if not existing or existing.user_id != user_id:
            return False
        return self._alarms.delete(alarm_id)

    # ---------- CRUD Jurnal Mood (MoodJournal) ----------
    def save_mood_journal(self, user_id: str, data: dict) -> MoodJournal:
        date_key = str(data.get("dateKey", "")).strip()
        existing = self._moods.find_all(
            lambda m: m.user_id == user_id and m.date_key == date_key
        )
        if existing:
            target = existing[0]
            target.mood = data.get("mood", target.mood)
            target.note = data.get("note", target.note)
            return self._moods.update(target.id, target)

        entry = MoodJournal(
            user_id=user_id,
            day=data.get("day", "Sen"),
            date_key=date_key or "2026-01-01",
            mood=data.get("mood", "calm"),
            note=data.get("note", ""),
        )
        return self._moods.create(entry)

    def get_mood_journals(self, user_id: str) -> list[MoodJournal]:
        return self._moods.find_all(lambda m: m.user_id == user_id)

    def delete_mood_journal(self, user_id: str, entry_id: str) -> bool:
        existing = self._moods.find_by_id(entry_id)
        if not existing or existing.user_id != user_id:
            return False
        return self._moods.delete(entry_id)

    # ---------- Polymorphic Summary & Dashboard ----------
    def get_dashboard_summary(self, user: UserAccount, day: str) -> dict:
        day_tasks = self.get_tasks(user.id, day=day)
        habits = self.get_habits(user.id)
        alarms = self.get_alarms(user.id)
        moods = self.get_mood_journals(user.id)
        plant = FocusPlantCompanion(
            user_id=user.id,
            progress_pct=0,
            bloomed_count=user.bloomed_plants,
        )

        total_minutes = sum(t.get_duration_minutes() for t in day_tasks)
        completed_tasks = sum(1 for t in day_tasks if t.completed)

        # Contoh nyata Polymorphism: BaseEntity.get_summary() dipanggil seragam
        all_entities: list[BaseEntity] = [user, plant, *day_tasks, *habits, *alarms, *moods]
        summaries = [entity.get_summary() for entity in all_entities]

        return {
            "profile": user.to_dict(),
            "day": day,
            "stats": {
                "totalTasks": len(day_tasks),
                "completedTasks": completed_tasks,
                "scheduledHours": round(total_minutes / 60.0, 2),
                "habitsCompleted": sum(1 for h in habits if h.completed),
                "totalHabits": len(habits),
                "activeAlarms": sum(1 for a in alarms if a.enabled),
                "moodEntries": len(moods),
                "bloomedPlants": user.bloomed_plants,
            },
            "tasks": [t.to_dict() for t in day_tasks],
            "habits": [h.to_dict() for h in habits],
            "alarms": [a.to_dict() for a in alarms],
            "moods": [m.to_dict() for m in moods],
            "entitySummaries": summaries,
        }
