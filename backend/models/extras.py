from .base_entity import BaseEntity

VALID_MOODS = ("amazing", "happy", "calm", "tired", "stressed")
VALID_DAYS = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")


class MoodJournal(BaseEntity):
    """
    Pilar OOP: Inheritance (turunan BaseEntity), Encapsulation, & Polymorphism.
    Menyimpan refleksi mood harian dan catatan singkat pengguna.
    """

    def __init__(
        self,
        user_id: str,
        day: str,
        date_key: str,
        mood: str,
        note: str = "",
        entity_id: str | None = None,
        created_at: str | None = None,
    ) -> None:
        super().__init__(entity_id=entity_id, created_at=created_at)
        self._user_id = user_id
        self.day = day
        self.date_key = date_key
        self.__mood = "calm"
        self.__note = ""

        self.mood = mood
        self.note = note
        self.validate()

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def mood(self) -> str:
        return self.__mood

    @mood.setter
    def mood(self, value: str) -> None:
        if value not in VALID_MOODS:
            raise ValueError(f"Mood harus salah satu dari {VALID_MOODS}.")
        self.__mood = value

    @property
    def note(self) -> str:
        return self.__note

    @note.setter
    def note(self, value: str) -> None:
        self.__note = (value or "").strip()[:180]

    def validate(self) -> None:
        if self.day not in VALID_DAYS:
            raise ValueError(f"Hari refleksi tidak valid: {self.day}")
        if self.__mood not in VALID_MOODS:
            raise ValueError("Mood tidak valid.")

    def get_summary(self) -> str:
        text = self.__note if self.__note else "Tanpa catatan"
        return f"Refleksi {self.day} ({self.__mood}): {text}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self._user_id,
            "day": self.day,
            "dateKey": self.date_key,
            "mood": self.__mood,
            "note": self.__note,
            "createdAt": self.created_at,
        }


class FocusPlantCompanion(BaseEntity):
    """
    Pilar OOP: Inheritance (turunan BaseEntity), Encapsulation, & Polymorphism.
    Melacak pertumbuhan tanaman virtual saat sesi Focus Timer berlangsung.
    """

    def __init__(
        self,
        user_id: str,
        progress_pct: float = 0.0,
        wilted: bool = False,
        bloomed_count: int = 0,
        entity_id: str | None = None,
        created_at: str | None = None,
    ) -> None:
        super().__init__(entity_id=entity_id, created_at=created_at)
        self._user_id = user_id
        self.__progress_pct = min(100.0, max(0.0, float(progress_pct)))
        self.wilted = bool(wilted)
        self.__bloomed_count = max(0, int(bloomed_count))
        self.validate()

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def bloomed_count(self) -> int:
        return self.__bloomed_count

    def get_growth_stage(self) -> int:
        if self.__progress_pct >= 98:
            return 4
        if self.__progress_pct >= 65:
            return 3
        if self.__progress_pct >= 30:
            return 2
        if self.__progress_pct >= 5:
            return 1
        return 0

    def bloom(self) -> int:
        self.wilted = False
        self.__progress_pct = 100.0
        self.__bloomed_count += 1
        return self.__bloomed_count

    def wilt(self) -> None:
        self.wilted = True

    def validate(self) -> None:
        if self.__progress_pct < 0 or self.__progress_pct > 100:
            raise ValueError("Progress tanaman harus antara 0 sampai 100.")

    def get_summary(self) -> str:
        status = "Layu" if self.wilted else f"Tahap {self.get_growth_stage()}/4"
        return f"Focus Plant ({status}) · {self.__bloomed_count} tanaman mekar"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self._user_id,
            "stage": self.get_growth_stage(),
            "progressPct": self.__progress_pct,
            "wilted": self.wilted,
            "bloomedCount": self.__bloomed_count,
        }
