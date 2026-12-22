from abc import abstractmethod
from .base_entity import BaseEntity

VALID_DAYS = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")


def parse_hhmm_to_minutes(hhmm: str) -> int:
    parts = (hhmm or "00:00").split(":")
    if len(parts) != 2:
        raise ValueError(f"Format waktu harus HH:MM, diterima: {hhmm}")
    hour, minute = int(parts[0]), int(parts[1])
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        raise ValueError(f"Jam atau menit tidak valid: {hhmm}")
    return hour * 60 + minute


class ActivityItem(BaseEntity):
    """
    Pilar OOP: Abstraction + Inheritance (turunan BaseEntity, induk bagi ScheduleBlock & HabitRoutine).
    Mengenkapsulasi atribut umum aktivitas harian (user_id, title, day, completed).
    """

    def __init__(
        self,
        user_id: str,
        title: str,
        day: str = "Sen",
        completed: bool = False,
        entity_id: str | None = None,
        created_at: str | None = None,
    ) -> None:
        super().__init__(entity_id=entity_id, created_at=created_at)
        self._user_id: str = user_id
        self.__title: str = ""
        self._day: str = "Sen"
        self._completed: bool = bool(completed)

        self.title = title
        self.day = day

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def title(self) -> str:
        return self.__title

    @title.setter
    def title(self, value: str) -> None:
        clean = (value or "").strip()
        if not clean:
            raise ValueError("Judul aktivitas wajib diisi.")
        self.__title = clean

    @property
    def day(self) -> str:
        return self._day

    @day.setter
    def day(self, value: str) -> None:
        if value not in VALID_DAYS:
            raise ValueError(f"Hari harus salah satu dari {VALID_DAYS}.")
        self._day = value

    @property
    def completed(self) -> bool:
        return self._completed

    def toggle_complete(self) -> bool:
        self._completed = not self._completed
        return self._completed

    @abstractmethod
    def get_duration_minutes(self) -> int:
        """Method abstrak durasi; diimplementasikan berbeda oleh tiap kelas anak (Polymorphism)."""
        raise NotImplementedError


class ScheduleBlock(ActivityItem):
    """
    Pilar OOP: Inheritance (dari ActivityItem -> BaseEntity) & Polymorphism.
    Mewakili satu blok jadwal dengan jam mulai, jam selesai, deteksi bentrok, dan alarm selesai.
    """

    def __init__(
        self,
        user_id: str,
        title: str,
        start_time: str,
        end_time: str,
        day: str = "Sen",
        category: str = "Deep Work",
        priority: str = "Sedang",
        completed: bool = False,
        notes: str | None = None,
        reminder: bool = True,
        end_alarm: bool = False,
        alarm_sound: str = "chime",
        is_top_priority: bool = False,
        entity_id: str | None = None,
        created_at: str | None = None,
    ) -> None:
        super().__init__(
            user_id=user_id,
            title=title,
            day=day,
            completed=completed,
            entity_id=entity_id,
            created_at=created_at,
        )
        self.__start_time = start_time
        self.__end_time = end_time
        self.category = category
        self.priority = priority
        self.notes = notes
        self.reminder = bool(reminder)
        self.end_alarm = bool(end_alarm)
        self.alarm_sound = alarm_sound
        self.is_top_priority = bool(is_top_priority)
        self.validate()

    @property
    def start_time(self) -> str:
        return self.__start_time

    @start_time.setter
    def start_time(self, value: str) -> None:
        parse_hhmm_to_minutes(value)
        self.__start_time = value

    @property
    def end_time(self) -> str:
        return self.__end_time

    @end_time.setter
    def end_time(self, value: str) -> None:
        parse_hhmm_to_minutes(value)
        self.__end_time = value

    def get_time_range_minutes(self) -> tuple[int, int]:
        start = parse_hhmm_to_minutes(self.__start_time)
        end = parse_hhmm_to_minutes(self.__end_time)
        if end < start:
            end += 24 * 60
        if end == start:
            end = start + 1
        return start, end

    def overlaps_with(self, other: "ScheduleBlock") -> bool:
        """Deteksi tabrakan waktu antar jadwal pada hari yang sama."""
        if self.day != other.day or self.id == other.id:
            return False
        s1, e1 = self.get_time_range_minutes()
        s2, e2 = other.get_time_range_minutes()
        return s1 < e2 and s2 < e1

    # --- Polymorphism ---
    def get_duration_minutes(self) -> int:
        start, end = self.get_time_range_minutes()
        return max(1, end - start)

    def validate(self) -> None:
        parse_hhmm_to_minutes(self.__start_time)
        parse_hhmm_to_minutes(self.__end_time)

    def get_summary(self) -> str:
        status = "Selesai" if self.completed else "Terjadwal"
        return (
            f"[{self.day}] {self.title} ({self.__start_time}-{self.__end_time}, "
            f"{self.get_duration_minutes()} menit) · {status}"
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self.user_id,
            "title": self.title,
            "startTime": self.__start_time,
            "endTime": self.__end_time,
            "category": self.category,
            "priority": self.priority,
            "completed": self.completed,
            "day": self.day,
            "notes": self.notes,
            "reminder": self.reminder,
            "endAlarm": self.end_alarm,
            "alarmSound": self.alarm_sound,
            "isTopPriority": self.is_top_priority,
            "durationMinutes": self.get_duration_minutes(),
        }


class HabitRoutine(ActivityItem):
    """
    Pilar OOP: Inheritance (dari ActivityItem) & Polymorphism.
    Mewakili rutinitas harian dengan streak & riwayat mingguan 7 hari.
    """

    def __init__(
        self,
        user_id: str,
        title: str,
        routine_group: str = "Pagi",
        target_time: str = "07:30",
        streak: int = 0,
        completed_today: bool = False,
        week_history: list[bool] | None = None,
        day: str = "Sen",
        entity_id: str | None = None,
        created_at: str | None = None,
    ) -> None:
        super().__init__(
            user_id=user_id,
            title=title,
            day=day,
            completed=completed_today,
            entity_id=entity_id,
            created_at=created_at,
        )
        self.routine_group = routine_group
        self.target_time = target_time
        self.streak = max(0, int(streak))
        self.week_history = (
            list(week_history)[:7]
            if week_history
            else [False, False, False, False, False, False, False]
        )
        while len(self.week_history) < 7:
            self.week_history.append(False)
        self.validate()

    # --- Polymorphism: Override toggle_complete untuk hitung streak ---
    def toggle_complete(self) -> bool:
        next_done = super().toggle_complete()
        self.week_history[-1] = next_done
        self.streak = self.streak + 1 if next_done else max(0, self.streak - 1)
        return next_done

    def get_duration_minutes(self) -> int:
        return 15  # Estimasi default blok rutinitas singkat

    def validate(self) -> None:
        if self.routine_group not in ("Pagi", "Siang", "Malam"):
            raise ValueError("Grup rutinitas harus Pagi, Siang, atau Malam.")
        parse_hhmm_to_minutes(self.target_time)

    def get_summary(self) -> str:
        return (
            f"Habit {self.title} ({self.routine_group} · {self.target_time}) "
            f"· Streak {self.streak} hari"
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self.user_id,
            "title": self.title,
            "routineGroup": self.routine_group,
            "targetTime": self.target_time,
            "streak": self.streak,
            "completedToday": self.completed,
            "weekHistory": self.week_history,
        }


class AlarmReminder(BaseEntity):
    """
    Pilar OOP: Inheritance (dari BaseEntity), Encapsulation, & Polymorphism.
    Mewakili alarm pengingat terjadwal dengan pilihan nada dan pengulangan hari.
    """

    def __init__(
        self,
        user_id: str,
        label: str,
        time: str,
        days: list[str] | None = None,
        sound: str = "aurora",
        category: str = "Bangun Tidur",
        enabled: bool = True,
        entity_id: str | None = None,
        created_at: str | None = None,
    ) -> None:
        super().__init__(entity_id=entity_id, created_at=created_at)
        self._user_id = user_id
        self.__label = ""
        self.__time = time
        self.days = list(days or [])
        self.sound = sound
        self.category = category
        self.enabled = bool(enabled)

        self.label = label
        self.validate()

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def label(self) -> str:
        return self.__label

    @label.setter
    def label(self, value: str) -> None:
        clean = (value or "").strip()
        if not clean:
            raise ValueError("Label alarm wajib diisi.")
        self.__label = clean

    @property
    def time(self) -> str:
        return self.__time

    @time.setter
    def time(self, value: str) -> None:
        parse_hhmm_to_minutes(value)
        self.__time = value

    def toggle_enabled(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled

    def validate(self) -> None:
        parse_hhmm_to_minutes(self.__time)
        for d in self.days:
            if d not in VALID_DAYS:
                raise ValueError(f"Hari alarm tidak valid: {d}")

    def get_summary(self) -> str:
        state = "Aktif" if self.enabled else "Nonaktif"
        return f"Alarm {self.__label} pukul {self.__time} ({self.sound}) · {state}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self._user_id,
            "label": self.__label,
            "time": self.__time,
            "days": self.days,
            "sound": self.sound,
            "category": self.category,
            "enabled": self.enabled,
        }
