from abc import ABC, abstractmethod
from typing import Callable, Generic, TypeVar

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    """
    Pilar OOP: Abstraction & Polymorphism untuk penyimpanan data (CRUD).
    Bisa ditukar antara InMemoryRepository (sementara sebelum DB) dan MySQLRepository.
    """

    @abstractmethod
    def create(self, item: T) -> T:
        raise NotImplementedError

    @abstractmethod
    def find_all(self, predicate: Callable[[T], bool] | None = None) -> list[T]:
        raise NotImplementedError

    @abstractmethod
    def find_by_id(self, entity_id: str) -> T | None:
        raise NotImplementedError

    @abstractmethod
    def update(self, entity_id: str, item: T) -> T:
        raise NotImplementedError

    @abstractmethod
    def delete(self, entity_id: str) -> bool:
        raise NotImplementedError


class InMemoryRepository(BaseRepository[T]):
    """Implementasi sementara di memori sebelum MySQL diaktifkan."""

    def __init__(self) -> None:
        self._items: dict[str, T] = {}

    def create(self, item: T) -> T:
        entity_id = getattr(item, "id")
        self._items[entity_id] = item
        return item

    def find_all(self, predicate: Callable[[T], bool] | None = None) -> list[T]:
        values = list(self._items.values())
        return [x for x in values if predicate(x)] if predicate else values

    def find_by_id(self, entity_id: str) -> T | None:
        return self._items.get(entity_id)

    def update(self, entity_id: str, item: T) -> T:
        if entity_id not in self._items:
            raise KeyError(f"Data dengan id '{entity_id}' tidak ditemukan.")
        self._items[entity_id] = item
        return item

    def delete(self, entity_id: str) -> bool:
        return self._items.pop(entity_id, None) is not None


class MySQLRepository(BaseRepository[T]):
    """
    Implementasi CRUD berbasis MySQL (mysql-connector-python) menggunakan parameterized queries.
    Siap dipakai saat konfigurasi database MySQL diaktifkan nanti.
    """

    ALLOWED_TABLES = {"users", "schedule_tasks", "habits", "alarms", "mood_journals"}

    def __init__(
        self,
        table_name: str,
        connection_factory: Callable,
        row_to_entity: Callable[[dict], T],
        entity_to_columns: Callable[[T], dict],
    ) -> None:
        if table_name not in self.ALLOWED_TABLES:
            raise ValueError(f"Nama tabel '{table_name}' tidak diizinkan.")
        self._table = table_name
        self._connect = connection_factory
        self._row_to_entity = row_to_entity
        self._entity_to_columns = entity_to_columns

    def create(self, item: T) -> T:
        cols = self._entity_to_columns(item)
        col_names = ", ".join(cols.keys())
        placeholders = ", ".join(["%s"] * len(cols))
        sql = f"INSERT INTO {self._table} ({col_names}) VALUES ({placeholders})"
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(sql, tuple(cols.values()))
            conn.commit()
            return item
        finally:
            conn.close()

    def find_all(self, predicate: Callable[[T], bool] | None = None) -> list[T]:
        sql = f"SELECT * FROM {self._table}"
        conn = self._connect()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute(sql)
            entities = [self._row_to_entity(row) for row in cur.fetchall()]
            return [e for e in entities if predicate(e)] if predicate else entities
        finally:
            conn.close()

    def find_by_id(self, entity_id: str) -> T | None:
        sql = f"SELECT * FROM {self._table} WHERE id = %s LIMIT 1"
        conn = self._connect()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute(sql, (entity_id,))
            row = cur.fetchone()
            return self._row_to_entity(row) if row else None
        finally:
            conn.close()

    def update(self, entity_id: str, item: T) -> T:
        cols = self._entity_to_columns(item)
        cols.pop("id", None)
        assignments = ", ".join(f"{k} = %s" for k in cols.keys())
        sql = f"UPDATE {self._table} SET {assignments} WHERE id = %s"
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(sql, (*cols.values(), entity_id))
            if cur.rowcount == 0:
                raise KeyError(f"Data dengan id '{entity_id}' tidak ditemukan.")
            conn.commit()
            return item
        finally:
            conn.close()

    def delete(self, entity_id: str) -> bool:
        sql = f"DELETE FROM {self._table} WHERE id = %s"
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(sql, (entity_id,))
            deleted = cur.rowcount > 0
            conn.commit()
            return deleted
        finally:
            conn.close()
