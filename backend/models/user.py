import hashlib
import hmac
import secrets
from .base_entity import BaseEntity


class UserAccount(BaseEntity):
    """
    Pilar OOP: Inheritance (turunan BaseEntity), Encapsulation, & Polymorphism.
    Menyimpan data akun registrasi, login, profil, dan target harian pengguna.
    """

    def __init__(
        self,
        username: str,
        password_hash: str,
        avatar: str = "ali-thinking",
        daily_target_hours: float = 6.5,
        active_vibe: str = "Chill Focus",
        xp: int = 0,
        avatar_frame: str = "default",
        bloomed_plants: int = 0,
        entity_id: str | None = None,
        created_at: str | None = None,
    ) -> None:
        super().__init__(entity_id=entity_id, created_at=created_at)
        self.__username: str = ""
        self.__password_hash: str = password_hash
        self.__avatar: str = avatar
        self.__daily_target_hours: float = 6.5
        self._active_vibe: str = active_vibe
        self.__xp: int = max(0, int(xp))
        self.__avatar_frame: str = avatar_frame
        self.__bloomed_plants: int = max(0, int(bloomed_plants))

        self.username = username
        self.daily_target_hours = daily_target_hours
        self.avatar_frame = avatar_frame
        self.validate()

    # --- Encapsulation: Getter & Setter dengan validasi ---
    @property
    def username(self) -> str:
        return self.__username

    @username.setter
    def username(self, value: str) -> None:
        clean = (value or "").strip()
        if len(clean) < 2:
            raise ValueError("Username minimal 2 karakter.")
        self.__username = clean

    @property
    def avatar(self) -> str:
        return self.__avatar

    @avatar.setter
    def avatar(self, value: str) -> None:
        allowed = {
            "ali-thinking",
            "ali-happy",
            "ali-focus",
            "ali-laugh",
            "ali-sleepy",
            "ali-cool",
            "yaya-smile",
            "yaya-happy",
            "yaya-laugh",
            "yaya-sleepy",
            "yaya-cool",
            "headphones",
            "beanie",
            "glasses",
            "cat",
            "cap",
            "boba",
            "astronaut",
            "shiba",
        }
        if value not in allowed:
            raise ValueError("Gaya avatar tidak valid.")
        self.__avatar = value

    @property
    def daily_target_hours(self) -> float:
        return self.__daily_target_hours

    @daily_target_hours.setter
    def daily_target_hours(self, hours: float) -> None:
        val = float(hours)
        if val < 1.0 or val > 24.0:
            raise ValueError("Target jam harian harus antara 1 sampai 24 jam.")
        self.__daily_target_hours = round(val, 2)

    @property
    def active_vibe(self) -> str:
        return self._active_vibe

    @property
    def password_hash(self) -> str:
        return self.__password_hash

    @property
    def xp(self) -> int:
        return self.__xp

    @property
    def level(self) -> int:
        if self.__xp >= 900:
            return 5
        if self.__xp >= 500:
            return 4
        if self.__xp >= 250:
            return 3
        if self.__xp >= 100:
            return 2
        return 1

    @property
    def avatar_frame(self) -> str:
        return self.__avatar_frame

    @avatar_frame.setter
    def avatar_frame(self, value: str) -> None:
        allowed_frames = {"default", "teal-glow", "aurora", "gold-crown", "cosmic"}
        if value not in allowed_frames:
            raise ValueError("Bingkai avatar tidak valid.")
        self.__avatar_frame = value

    @property
    def bloomed_plants(self) -> int:
        return self.__bloomed_plants

    def add_xp(self, amount: int) -> int:
        self.__xp = max(0, self.__xp + int(amount))
        return self.__xp

    def increment_bloomed_plants(self) -> int:
        self.__bloomed_plants += 1
        return self.__bloomed_plants

    @staticmethod
    def hash_password(raw_password: str) -> str:
        if len(raw_password or "") < 4:
            raise ValueError("Password minimal 4 karakter.")
        salt = secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            raw_password.encode("utf-8"),
            salt.encode("utf-8"),
            120_000,
        ).hex()
        return f"pbkdf2_sha256${salt}${digest}"

    def verify_password(self, raw_password: str) -> bool:
        try:
            scheme, salt, stored_hex = self.__password_hash.split("$", 2)
            if scheme != "pbkdf2_sha256":
                return False
            candidate_hex = hashlib.pbkdf2_hmac(
                "sha256",
                (raw_password or "").encode("utf-8"),
                salt.encode("utf-8"),
                120_000,
            ).hex()
            return hmac.compare_digest(candidate_hex, stored_hex)
        except ValueError:
            return False

    def update_profile(
        self,
        username: str | None = None,
        avatar: str | None = None,
        daily_target_hours: float | None = None,
        active_vibe: str | None = None,
    ) -> None:
        if username is not None:
            self.username = username
        if avatar is not None:
            self.avatar = avatar
        if daily_target_hours is not None:
            self.daily_target_hours = daily_target_hours
        if active_vibe is not None and active_vibe.strip():
            self._active_vibe = active_vibe.strip()

    # --- Polymorphism: Override method abstrak dari BaseEntity ---
    def validate(self) -> None:
        if not self.__username:
            raise ValueError("Username tidak boleh kosong.")
        if not self.__password_hash:
            raise ValueError("Password hash wajib ada.")

    def get_summary(self) -> str:
        return (
            f"Profil {self.__username} · Lv.{self.level} ({self.__xp} XP) · "
            f"Target {self.__daily_target_hours} jam/hari ({self._active_vibe})"
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.__username,
            "avatar": self.__avatar,
            "dailyTargetHours": self.__daily_target_hours,
            "activeVibe": self._active_vibe,
            "xp": self.__xp,
            "level": self.level,
            "avatarFrame": self.__avatar_frame,
            "bloomedPlants": self.__bloomed_plants,
            "createdAt": self.created_at,
        }
