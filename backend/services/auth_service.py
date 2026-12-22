import secrets
from models.user import UserAccount
from repositories.base_repository import BaseRepository


class AuthService:
    """
    Kelas layanan autentikasi & profil pengguna:
    - register() -> Registrasi akun baru
    - login() -> Verifikasi kredensial & buat Bearer session token
    - logout() -> Hapus token sesi aktif
    - get_user_by_token() -> Validasi sesi terproteksi
    - update_profile() -> Perbarui data profil (nama, avatar, target jam)
    """

    def __init__(self, user_repo: BaseRepository[UserAccount]) -> None:
        self._users = user_repo
        self._active_sessions: dict[str, str] = {}

    def register(
        self,
        username: str,
        password: str,
        avatar: str = "ali-thinking",
        daily_target_hours: float = 6.5,
    ) -> tuple[UserAccount, str]:
        clean_name = (username or "").strip()
        existing = self._users.find_all(
            lambda u: u.username.lower() == clean_name.lower()
        )
        if existing:
            raise ValueError("Username sudah terdaftar. Silakan login.")

        password_hash = UserAccount.hash_password(password)
        user = UserAccount(
            username=clean_name,
            password_hash=password_hash,
            avatar=avatar,
            daily_target_hours=daily_target_hours,
        )
        self._users.create(user)
        token = self._create_session(user.id)
        return user, token

    def login(self, username: str, password: str) -> tuple[UserAccount, str]:
        clean_name = (username or "").strip()
        matched = self._users.find_all(
            lambda u: u.username.lower() == clean_name.lower()
        )
        if not matched:
            raise PermissionError("Username atau password salah.")

        user = matched[0]
        if not user.verify_password(password):
            raise PermissionError("Username atau password salah.")

        token = self._create_session(user.id)
        return user, token

    def logout(self, token: str) -> bool:
        return self._active_sessions.pop(token, None) is not None

    def get_user_by_token(self, token: str | None) -> UserAccount | None:
        if not token:
            return None
        user_id = self._active_sessions.get(token)
        if not user_id:
            return None
        return self._users.find_by_id(user_id)

    def update_profile(
        self,
        user_id: str,
        username: str | None = None,
        avatar: str | None = None,
        daily_target_hours: float | None = None,
        active_vibe: str | None = None,
    ) -> UserAccount:
        user = self._users.find_by_id(user_id)
        if not user:
            raise KeyError("Profil pengguna tidak ditemukan.")

        if username is not None and username.strip().lower() != user.username.lower():
            duplicate = self._users.find_all(
                lambda u: u.id != user_id and u.username.lower() == username.strip().lower()
            )
            if duplicate:
                raise ValueError("Username sudah digunakan akun lain.")

        user.update_profile(
            username=username,
            avatar=avatar,
            daily_target_hours=daily_target_hours,
            active_vibe=active_vibe,
        )
        return self._users.update(user_id, user)

    def _create_session(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        self._active_sessions[token] = user_id
        return token
