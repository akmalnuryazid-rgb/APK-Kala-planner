import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.base_entity import BaseEntity
from models.user import UserAccount
from models.activity import ActivityItem, AlarmReminder, HabitRoutine, ScheduleBlock
from repositories.base_repository import InMemoryRepository
from services.auth_service import AuthService
from services.planner_service import PlannerService


class TestKalaOOPAndCRUD(unittest.TestCase):
    def setUp(self) -> None:
        self.user_repo = InMemoryRepository[UserAccount]()
        self.task_repo = InMemoryRepository[ScheduleBlock]()
        self.habit_repo = InMemoryRepository[HabitRoutine]()
        self.alarm_repo = InMemoryRepository[AlarmReminder]()
        self.auth = AuthService(self.user_repo)
        self.planner = PlannerService(self.task_repo, self.habit_repo, self.alarm_repo)

    def test_abstraction_cannot_instantiate_base_classes(self) -> None:
        with self.assertRaises(TypeError):
            BaseEntity()  # type: ignore[abstract]
        with self.assertRaises(TypeError):
            ActivityItem("u1", "Ngaji")  # type: ignore[abstract]

    def test_encapsulation_validation_and_private_fields(self) -> None:
        user, _ = self.auth.register("Akmal", "rahasia123")
        with self.assertRaises(ValueError):
            user.daily_target_hours = 30.0
        with self.assertRaises(ValueError):
            user.username = "a"
        self.assertTrue(user.verify_password("rahasia123"))
        self.assertFalse(user.verify_password("salah"))

    def test_inheritance_and_polymorphism(self) -> None:
        user, _ = self.auth.register("Akmal", "1234")
        task, _ = self.planner.create_task(
            user.id,
            {"title": "Ngaji", "startTime": "20:00", "endTime": "20:45", "day": "Rab"},
        )
        habit = self.planner.create_habit(
            user.id, {"title": "Minum Air", "routineGroup": "Pagi", "targetTime": "07:00"}
        )
        alarm = self.planner.create_alarm(
            user.id, {"label": "Subuh", "time": "04:30", "sound": "aurora"}
        )

        entities: list[BaseEntity] = [user, task, habit, alarm]
        summaries = [item.get_summary() for item in entities]
        self.assertEqual(len(summaries), 4)
        self.assertIn("Profil Akmal", summaries[0])
        self.assertIn("45 menit", summaries[1])
        self.assertIn("Streak 0 hari", summaries[2])
        self.assertIn("Alarm Subuh", summaries[3])

        # Polymorphic get_duration_minutes()
        self.assertEqual(task.get_duration_minutes(), 45)
        self.assertEqual(habit.get_duration_minutes(), 15)

    def test_auth_profile_and_full_crud(self) -> None:
        # Registrasi
        user, token = self.auth.register("Sinta", "pass1234")
        self.assertIsNotNone(self.auth.get_user_by_token(token))

        # Logout & Login
        self.assertTrue(self.auth.logout(token))
        self.assertIsNone(self.auth.get_user_by_token(token))
        logged_user, token2 = self.auth.login("Sinta", "pass1234")
        self.assertEqual(logged_user.id, user.id)

        # Profil Update
        updated_user = self.auth.update_profile(
            user.id, username="Sinta Putri", daily_target_hours=8.0
        )
        self.assertEqual(updated_user.username, "Sinta Putri")
        self.assertEqual(updated_user.daily_target_hours, 8.0)

        # Create + Conflict Detection
        t1, c1 = self.planner.create_task(
            user.id,
            {"title": "Kuliah", "startTime": "09:00", "endTime": "11:00", "day": "Sen"},
        )
        self.assertEqual(c1, [])
        t2, c2 = self.planner.create_task(
            user.id,
            {"title": "Belajar", "startTime": "10:00", "endTime": "11:30", "day": "Sen"},
        )
        self.assertEqual(len(c2), 1)
        self.assertEqual(c2[0].id, t1.id)

        # Read & Search
        found = self.planner.get_tasks(user.id, day="Sen", query="kul")
        self.assertEqual(len(found), 1)

        # Update
        t2_updated, _ = self.planner.update_task(
            user.id, t2.id, {"title": "Belajar Mandiri", "completed": True}
        )
        self.assertEqual(t2_updated.title, "Belajar Mandiri")
        self.assertTrue(t2_updated.completed)

        # Delete
        self.assertTrue(self.planner.delete_task(user.id, t2.id))
        self.assertEqual(len(self.planner.get_tasks(user.id, day="Sen")), 1)

        # Habit CRUD + Toggle
        h = self.planner.create_habit(user.id, {"title": "Baca Buku"})
        self.planner.update_habit(user.id, h.id, {"toggleComplete": True})
        self.assertEqual(self.planner.get_habits(user.id)[0].streak, 1)
        self.assertTrue(self.planner.delete_habit(user.id, h.id))

        # Alarm CRUD
        a = self.planner.create_alarm(user.id, {"label": "Bangun", "time": "05:30"})
        self.planner.update_alarm(user.id, a.id, {"toggleEnabled": True})
        self.assertFalse(self.planner.get_alarms(user.id)[0].enabled)
        self.assertTrue(self.planner.delete_alarm(user.id, a.id))

        # Dashboard summary
        dash = self.planner.get_dashboard_summary(updated_user, "Sen")
        self.assertEqual(dash["stats"]["totalTasks"], 1)

    def test_gamification_mood_plant_and_smart_reschedule(self) -> None:
        from models.extras import FocusPlantCompanion, MoodJournal

        user, _ = self.auth.register("Raka", "pass1234")
        user.add_xp(260)
        self.assertEqual(user.level, 3)
        user.avatar_frame = "aurora"
        self.assertEqual(user.avatar_frame, "aurora")

        plant = FocusPlantCompanion(user.id, progress_pct=70)
        self.assertEqual(plant.get_growth_stage(), 3)
        self.assertEqual(plant.bloom(), 1)
        self.assertEqual(plant.get_growth_stage(), 4)

        mood = self.planner.save_mood_journal(
            user.id,
            {"day": "Sen", "dateKey": "2026-12-15", "mood": "happy", "note": "Fokus lancar!"},
        )
        self.assertIsInstance(mood, MoodJournal)
        self.assertEqual(len(self.planner.get_mood_journals(user.id)), 1)

        # Smart reschedule avoids existing block 08:00-10:00
        self.planner.create_task(
            user.id,
            {"title": "Blok Pagi", "startTime": "08:00", "endTime": "10:00", "day": "Sel"},
        )
        late_task, _ = self.planner.create_task(
            user.id,
            {"title": "Tugas Terlewat", "startTime": "07:00", "endTime": "08:00", "day": "Sen"},
        )
        moved = self.planner.smart_reschedule_task(user.id, late_task.id, "Sel", 8 * 60)
        self.assertEqual(moved.day, "Sel")
        self.assertEqual(moved.startTime if hasattr(moved, "startTime") else moved.start_time, "10:00")


if __name__ == "__main__":
    unittest.main()
