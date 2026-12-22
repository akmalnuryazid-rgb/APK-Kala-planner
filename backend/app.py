import os
import secrets
from functools import wraps
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request, send_from_directory

from models.activity import AlarmReminder, HabitRoutine, ScheduleBlock
from models.extras import MoodJournal
from models.user import UserAccount
from repositories.base_repository import InMemoryRepository, MySQLRepository
from repositories.mysql_config import (
    alarm_to_columns,
    create_mysql_connection_factory,
    habit_to_columns,
    is_mysql_enabled,
    mood_to_columns,
    row_to_alarm,
    row_to_habit,
    row_to_mood,
    row_to_task,
    row_to_user,
    task_to_columns,
    user_to_columns,
)
from services.auth_service import AuthService
from services.planner_service import PlannerService


def _resolve_frontend_dir() -> Path:
    root = Path(__file__).resolve().parent.parent
    for candidate in ("dist", "ui-build"):
        folder = root / candidate
        if (folder / "index.html").exists():
            return folder
    return root / "dist"


def create_app(use_mysql: bool | None = None) -> Flask:
    load_dotenv(Path(__file__).resolve().parent / ".env")
    dist_dir = _resolve_frontend_dir()
    app = Flask(__name__, static_folder=str(dist_dir), static_url_path="")
    app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)

    mysql_active = is_mysql_enabled() if use_mysql is None else use_mysql
    db_mode = "in-memory"

    if mysql_active:
        connect_mysql = create_mysql_connection_factory()
        conn = connect_mysql()
        conn.close()
        user_repo = MySQLRepository[UserAccount]("users", connect_mysql, row_to_user, user_to_columns)
        task_repo = MySQLRepository[ScheduleBlock]("schedule_tasks", connect_mysql, row_to_task, task_to_columns)
        habit_repo = MySQLRepository[HabitRoutine]("habits", connect_mysql, row_to_habit, habit_to_columns)
        alarm_repo = MySQLRepository[AlarmReminder]("alarms", connect_mysql, row_to_alarm, alarm_to_columns)
        mood_repo = MySQLRepository[MoodJournal]("mood_journals", connect_mysql, row_to_mood, mood_to_columns)
        db_mode = "mysql"
    else:
        user_repo = InMemoryRepository[UserAccount]()
        task_repo = InMemoryRepository[ScheduleBlock]()
        habit_repo = InMemoryRepository[HabitRoutine]()
        alarm_repo = InMemoryRepository[AlarmReminder]()
        mood_repo = InMemoryRepository[MoodJournal]()

    auth_service = AuthService(user_repo)
    planner_service = PlannerService(task_repo, habit_repo, alarm_repo, mood_repo)

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "database": db_mode,
            "frontendLoaded": (dist_dir / "index.html").exists(),
        }), 200

    def extract_bearer_token() -> str | None:
        header = request.headers.get("Authorization", "")
        if header.startswith("Bearer "):
            return header[7:].strip()
        return None

    def require_auth(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            token = extract_bearer_token()
            user = auth_service.get_user_by_token(token)
            if not user:
                return jsonify({"error": "Sesi tidak valid atau belum login."}), 401
            g.current_user = user
            g.auth_token = token
            return fn(*args, **kwargs)

        return wrapper

    # ---------------- Auth Routes (Registrasi, Login, Logout) ----------------
    @app.post("/api/auth/register")
    def register():
        body = request.get_json(silent=True) or {}
        try:
            user, token = auth_service.register(
                username=body.get("username", ""),
                password=body.get("password", ""),
                avatar=body.get("avatar", "ali-thinking"),
                daily_target_hours=float(body.get("dailyTargetHours", 6.5)),
            )
            return jsonify({"user": user.to_dict(), "token": token}), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.post("/api/auth/login")
    def login():
        body = request.get_json(silent=True) or {}
        try:
            user, token = auth_service.login(
                username=body.get("username", ""),
                password=body.get("password", ""),
            )
            return jsonify({"user": user.to_dict(), "token": token}), 200
        except PermissionError as exc:
            return jsonify({"error": str(exc)}), 401

    @app.post("/api/auth/logout")
    @require_auth
    def logout():
        auth_service.logout(g.auth_token)
        return jsonify({"message": "Logout berhasil."}), 200

    # ---------------- Profil Routes ----------------
    @app.get("/api/profile")
    @require_auth
    def get_profile():
        return jsonify({"profile": g.current_user.to_dict()}), 200

    @app.put("/api/profile")
    @require_auth
    def update_profile():
        body = request.get_json(silent=True) or {}
        try:
            updated = auth_service.update_profile(
                user_id=g.current_user.id,
                username=body.get("username"),
                avatar=body.get("avatar"),
                daily_target_hours=body.get("dailyTargetHours"),
                active_vibe=body.get("activeVibe"),
            )
            return jsonify({"profile": updated.to_dict()}), 200
        except (ValueError, KeyError) as exc:
            return jsonify({"error": str(exc)}), 400

    # ---------------- Dashboard Route ----------------
    @app.get("/api/dashboard")
    @require_auth
    def dashboard():
        day = request.args.get("day", "Sen")
        return jsonify(planner_service.get_dashboard_summary(g.current_user, day)), 200

    # ---------------- CRUD Jadwal Routes ----------------
    @app.get("/api/tasks")
    @require_auth
    def list_tasks():
        day = request.args.get("day")
        query = request.args.get("q")
        items = planner_service.get_tasks(g.current_user.id, day=day, query=query)
        return jsonify({"tasks": [t.to_dict() for t in items]}), 200

    @app.post("/api/tasks")
    @require_auth
    def create_task():
        body = request.get_json(silent=True) or {}
        try:
            block, conflicts = planner_service.create_task(g.current_user.id, body)
            return jsonify(
                {
                    "task": block.to_dict(),
                    "conflicts": [c.to_dict() for c in conflicts],
                }
            ), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.put("/api/tasks/<task_id>")
    @require_auth
    def update_task(task_id: str):
        body = request.get_json(silent=True) or {}
        try:
            block, conflicts = planner_service.update_task(g.current_user.id, task_id, body)
            return jsonify(
                {
                    "task": block.to_dict(),
                    "conflicts": [c.to_dict() for c in conflicts],
                }
            ), 200
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.delete("/api/tasks/<task_id>")
    @require_auth
    def delete_task(task_id: str):
        deleted = planner_service.delete_task(g.current_user.id, task_id)
        if not deleted:
            return jsonify({"error": "Jadwal tidak ditemukan."}), 404
        return jsonify({"deleted": True}), 200

    @app.post("/api/tasks/<task_id>/reschedule")
    @require_auth
    def smart_reschedule_task(task_id: str):
        body = request.get_json(silent=True) or {}
        target_day = body.get("targetDay", "Sen")
        min_start = int(body.get("minStartMinutes", 8 * 60))
        try:
            moved = planner_service.smart_reschedule_task(
                g.current_user.id, task_id, target_day, min_start
            )
            return jsonify({"task": moved.to_dict()}), 200
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    # ---------------- CRUD Habit Routes ----------------
    @app.get("/api/habits")
    @require_auth
    def list_habits():
        items = planner_service.get_habits(g.current_user.id)
        return jsonify({"habits": [h.to_dict() for h in items]}), 200

    @app.post("/api/habits")
    @require_auth
    def create_habit():
        body = request.get_json(silent=True) or {}
        try:
            habit = planner_service.create_habit(g.current_user.id, body)
            return jsonify({"habit": habit.to_dict()}), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.put("/api/habits/<habit_id>")
    @require_auth
    def update_habit(habit_id: str):
        body = request.get_json(silent=True) or {}
        try:
            habit = planner_service.update_habit(g.current_user.id, habit_id, body)
            return jsonify({"habit": habit.to_dict()}), 200
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.delete("/api/habits/<habit_id>")
    @require_auth
    def delete_habit(habit_id: str):
        deleted = planner_service.delete_habit(g.current_user.id, habit_id)
        if not deleted:
            return jsonify({"error": "Habit tidak ditemukan."}), 404
        return jsonify({"deleted": True}), 200

    # ---------------- CRUD Alarm Routes ----------------
    @app.get("/api/alarms")
    @require_auth
    def list_alarms():
        items = planner_service.get_alarms(g.current_user.id)
        return jsonify({"alarms": [a.to_dict() for a in items]}), 200

    @app.post("/api/alarms")
    @require_auth
    def create_alarm():
        body = request.get_json(silent=True) or {}
        try:
            alarm = planner_service.create_alarm(g.current_user.id, body)
            return jsonify({"alarm": alarm.to_dict()}), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.put("/api/alarms/<alarm_id>")
    @require_auth
    def update_alarm(alarm_id: str):
        body = request.get_json(silent=True) or {}
        try:
            alarm = planner_service.update_alarm(g.current_user.id, alarm_id, body)
            return jsonify({"alarm": alarm.to_dict()}), 200
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.delete("/api/alarms/<alarm_id>")
    @require_auth
    def delete_alarm(alarm_id: str):
        deleted = planner_service.delete_alarm(g.current_user.id, alarm_id)
        if not deleted:
            return jsonify({"error": "Alarm tidak ditemukan."}), 404
        return jsonify({"deleted": True}), 200

    # ---------------- CRUD Jurnal Mood Routes ----------------
    @app.get("/api/moods")
    @require_auth
    def list_moods():
        items = planner_service.get_mood_journals(g.current_user.id)
        return jsonify({"moods": [m.to_dict() for m in items]}), 200

    @app.post("/api/moods")
    @require_auth
    def save_mood():
        body = request.get_json(silent=True) or {}
        try:
            entry = planner_service.save_mood_journal(g.current_user.id, body)
            return jsonify({"mood": entry.to_dict()}), 201
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.delete("/api/moods/<entry_id>")
    @require_auth
    def delete_mood(entry_id: str):
        deleted = planner_service.delete_mood_journal(g.current_user.id, entry_id)
        if not deleted:
            return jsonify({"error": "Refleksi tidak ditemukan."}), 404
        return jsonify({"deleted": True}), 200

    # ---------------- SPA Fallback untuk Frontend ----------------
    @app.get("/")
    @app.get("/<path:path>")
    def serve_frontend(path: str = ""):
        if dist_dir.exists():
            candidate = (dist_dir / path).resolve()
            if path and str(candidate).startswith(str(dist_dir) + os.sep) and candidate.is_file():
                return send_from_directory(dist_dir, path)
            index_file = dist_dir / "index.html"
            if index_file.exists():
                return send_from_directory(dist_dir, "index.html")
        return jsonify({"status": "Kala Flask API siap", "database": db_mode})

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
