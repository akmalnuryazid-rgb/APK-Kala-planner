from abc import ABC, abstractmethod
from datetime import datetime
import uuid


class BaseEntity(ABC):
    """
    Pilar OOP: Abstraction & Encapsulation.
    Kelas induk abstrak untuk seluruh entitas di aplikasi Kala
    (UserAccount, ScheduleBlock, HabitRoutine, AlarmReminder).
    """

    def __init__(self, entity_id: str | None = None, created_at: str | None = None) -> None:
        # Atribut privat (__id) dan terproteksi (_created_at) -> Encapsulation
        self.__id: str = entity_id.strip() if entity_id and entity_id.strip() else str(uuid.uuid4())
        self._created_at: str = created_at or datetime.utcnow().isoformat()

    @property
    def id(self) -> str:
        """Getter publik untuk ID entitas (read-only dari luar)."""
        return self.__id

    @property
    def created_at(self) -> str:
        return self._created_at

    @abstractmethod
    def validate(self) -> None:
        """Kontrak abstrak: setiap turunan wajib memvalidasi datanya sendiri."""
        raise NotImplementedError

    @abstractmethod
    def get_summary(self) -> str:
        """Kontrak abstrak untuk ringkasan teks (di-override secara Polymorphism)."""
        raise NotImplementedError

    @abstractmethod
    def to_dict(self) -> dict:
        """Kontrak abstrak serialisasi JSON (di-override secara Polymorphism)."""
        raise NotImplementedError
