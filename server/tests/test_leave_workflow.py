import os
from pathlib import Path
import unittest

TEST_DB_PATH = Path(__file__).resolve().parents[1] / "test.db"
os.environ["HR_DEMO_DB_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import (
    LeaveRequest,
    Notification,
    User,
    AttendanceRecord,
    Conversation,
    ConversationMember,
    ChatMessage,
)
from app.security import hash_password

client = TestClient(app)
PASSWORD = "123456"


def upsert_user(username: str, role: str, manager_id=None, team_id=1, name=None):
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.username == username).first()
        if not u:
            u = User(
                username=username,
                password_hash=hash_password(PASSWORD),
                role=role,
                team_id=team_id,
                manager_id=manager_id,
                name=name or username,
            )
            db.add(u)
            db.commit()
            db.refresh(u)
        else:
            u.password_hash = hash_password(PASSWORD)
            u.role = role
            u.team_id = team_id
            u.manager_id = manager_id
            u.name = name or username
            db.commit()
            db.refresh(u)
        return u.id
    finally:
        db.close()


def login_header(username: str):
    resp = client.post("/api/auth/login", json={"username": username, "password": PASSWORD})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_pending_leave(user_header):
    resp = client.post(
        "/api/leaves",
        headers=user_header,
        json={
            "leave_type": "annual",
            "start_date": "2026-02-10",
            "end_date": "2026-02-11",
            "days": 2,
            "reason": "test leave",
        },
    )
    assert resp.status_code == 200
    return resp.json()["id"]


class LeaveWorkflowTestCase(unittest.TestCase):
    def setUp(self):
        leader_id = upsert_user("t_leader", "leader", manager_id=None, team_id=1)
        upsert_user("t_admin", "admin", manager_id=None, team_id=None)
        upsert_user("t_user", "user", manager_id=leader_id, team_id=1)
        upsert_user("t_user2", "user", manager_id=leader_id, team_id=1)
        upsert_user("t_nomgr", "user", manager_id=None, team_id=1)

        db = SessionLocal()
        try:
            ids = [
                db.query(User).filter(User.username == "t_leader").first().id,
                db.query(User).filter(User.username == "t_admin").first().id,
                db.query(User).filter(User.username == "t_user").first().id,
                db.query(User).filter(User.username == "t_user2").first().id,
                db.query(User).filter(User.username == "t_nomgr").first().id,
            ]
            db.query(Notification).filter(Notification.user_id.in_(ids)).delete(synchronize_session=False)
            db.query(AttendanceRecord).filter(AttendanceRecord.user_id.in_(ids)).delete(synchronize_session=False)
            conv_ids = [x[0] for x in db.query(Conversation.id).all()]
            if conv_ids:
                db.query(ChatMessage).filter(ChatMessage.conversation_id.in_(conv_ids)).delete(synchronize_session=False)
                db.query(ConversationMember).filter(ConversationMember.conversation_id.in_(conv_ids)).delete(
                    synchronize_session=False
                )
                db.query(Conversation).filter(Conversation.id.in_(conv_ids)).delete(synchronize_session=False)
            db.query(LeaveRequest).filter(
                (LeaveRequest.applicant_id.in_(ids)) | (LeaveRequest.approver_id.in_(ids))
            ).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()

    def test_01_create_leave_success(self):
        user_header = login_header("t_user")
        resp = client.post(
            "/api/leaves",
            headers=user_header,
            json={
                "leave_type": "annual",
                "start_date": "2026-02-10",
                "end_date": "2026-02-11",
                "days": 2,
                "reason": "family",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "pending")

    def test_02_create_leave_fail_without_manager(self):
        no_mgr_header = login_header("t_nomgr")
        resp = client.post(
            "/api/leaves",
            headers=no_mgr_header,
            json={
                "leave_type": "annual",
                "start_date": "2026-02-10",
                "end_date": "2026-02-11",
                "days": 2,
                "reason": "family",
            },
        )
        self.assertEqual(resp.status_code, 400)

    def test_03_cancel_by_non_owner_forbidden(self):
        leave_id = create_pending_leave(login_header("t_user"))
        resp = client.post(f"/api/leaves/{leave_id}/cancel", headers=login_header("t_user2"))
        self.assertEqual(resp.status_code, 403)

    def test_04_leader_can_approve_leave(self):
        leave_id = create_pending_leave(login_header("t_user"))
        resp = client.post(
            f"/api/leaves/{leave_id}/approve",
            headers=login_header("t_leader"),
            json={"comment": "ok"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "approved")

    def test_05_non_approver_cannot_approve(self):
        leave_id = create_pending_leave(login_header("t_user"))
        resp = client.post(
            f"/api/leaves/{leave_id}/approve",
            headers=login_header("t_user2"),
            json={"comment": "hack"},
        )
        self.assertEqual(resp.status_code, 403)

    def test_06_second_approval_conflict(self):
        leave_id = create_pending_leave(login_header("t_user"))
        leader_header = login_header("t_leader")

        first = client.post(f"/api/leaves/{leave_id}/approve", headers=leader_header, json={"comment": "ok"})
        self.assertEqual(first.status_code, 200)

        second = client.post(f"/api/leaves/{leave_id}/approve", headers=leader_header, json={"comment": "again"})
        self.assertEqual(second.status_code, 409)

    def test_07_approval_creates_notification(self):
        leave_id = create_pending_leave(login_header("t_user"))

        approve = client.post(
            f"/api/leaves/{leave_id}/approve",
            headers=login_header("t_leader"),
            json={"comment": "approved"},
        )
        self.assertEqual(approve.status_code, 200)

        notifs = client.get("/api/notifications", headers=login_header("t_user"), params={"unread_only": True})
        self.assertEqual(notifs.status_code, 200)
        self.assertGreaterEqual(len(notifs.json()), 1)

    def test_08_read_one_and_read_all_notifications(self):
        user_header = login_header("t_user")
        leader_header = login_header("t_leader")

        leave_id_1 = create_pending_leave(user_header)
        r1 = client.post(f"/api/leaves/{leave_id_1}/approve", headers=leader_header, json={"comment": "ok"})
        self.assertEqual(r1.status_code, 200)

        leave_id_2 = create_pending_leave(user_header)
        r2 = client.post(f"/api/leaves/{leave_id_2}/reject", headers=leader_header, json={"comment": "not enough"})
        self.assertEqual(r2.status_code, 200)

        unread = client.get("/api/notifications", headers=user_header, params={"unread_only": True})
        self.assertEqual(unread.status_code, 200)
        unread_items = unread.json()
        self.assertGreaterEqual(len(unread_items), 2)

        one = client.post(f"/api/notifications/{unread_items[0]['id']}/read", headers=user_header)
        self.assertEqual(one.status_code, 200)
        self.assertTrue(one.json()["is_read"])

        all_read = client.post("/api/notifications/read-all", headers=user_header)
        self.assertEqual(all_read.status_code, 200)

        unread_after = client.get("/api/notifications", headers=user_header, params={"unread_only": True})
        self.assertEqual(unread_after.status_code, 200)
        self.assertEqual(len(unread_after.json()), 0)

    def test_09_approver_gets_pending_notification_on_create(self):
        user_header = login_header("t_user")
        leader_header = login_header("t_leader")

        resp = client.post(
            "/api/leaves",
            headers=user_header,
            json={
                "leave_type": "annual",
                "start_date": "2026-02-12",
                "end_date": "2026-02-13",
                "days": 2,
                "reason": "new request",
            },
        )
        self.assertEqual(resp.status_code, 200)

        leader_unread = client.get("/api/notifications", headers=leader_header, params={"unread_only": True})
        self.assertEqual(leader_unread.status_code, 200)
        data = leader_unread.json()
        self.assertTrue(any(x["type"] == "leave_pending_approval" for x in data))

    def test_10_attendance_check_in_and_out(self):
        user_header = login_header("t_user")

        check_in = client.post("/api/attendance/check-in", headers=user_header)
        self.assertEqual(check_in.status_code, 200)
        self.assertTrue(check_in.json()["check_in_at"])

        check_out = client.post("/api/attendance/check-out", headers=user_header)
        self.assertEqual(check_out.status_code, 200)
        self.assertTrue(check_out.json()["check_out_at"])
        self.assertTrue(check_out.json()["completed"])

    def test_11_attendance_once_per_day(self):
        user_header = login_header("t_user")
        first = client.post("/api/attendance/check-in", headers=user_header)
        self.assertEqual(first.status_code, 200)

        second = client.post("/api/attendance/check-in", headers=user_header)
        self.assertEqual(second.status_code, 409)

    def test_12_leader_can_remind_for_attendance(self):
        leader_header = login_header("t_leader")
        db = SessionLocal()
        try:
            target = db.query(User).filter(User.username == "t_user").first()
            uid = target.id
        finally:
            db.close()

        remind = client.post(
            "/api/attendance/remind",
            headers=leader_header,
            json={"user_id": uid, "message": "请完成今日签到签退"},
        )
        self.assertEqual(remind.status_code, 200)

        unread = client.get("/api/notifications", headers=login_header("t_user"), params={"unread_only": True})
        self.assertEqual(unread.status_code, 200)
        self.assertTrue(any(x["type"] == "attendance_reminder" for x in unread.json()))

    def test_13_sent_box_contains_sender_actions(self):
        user_header = login_header("t_user")
        leader_header = login_header("t_leader")

        leave_id = create_pending_leave(user_header)
        approve = client.post(f"/api/leaves/{leave_id}/approve", headers=leader_header, json={"comment": "ok"})
        self.assertEqual(approve.status_code, 200)

        sent = client.get("/api/notifications", headers=leader_header, params={"box": "sent"})
        self.assertEqual(sent.status_code, 200)
        sent_data = sent.json()
        self.assertTrue(any(x["type"] == "leave_status_changed" for x in sent_data))

    def test_14_user_can_view_own_team_members(self):
        user_header = login_header("t_user")
        team_resp = client.get("/api/team/members", headers=user_header)
        self.assertEqual(team_resp.status_code, 200)
        data = team_resp.json()
        usernames = {x["username"] for x in data}
        self.assertIn("t_user", usernames)
        self.assertIn("t_user2", usernames)
        self.assertIn("t_leader", usernames)

    def test_15_user_cannot_chat_admin(self):
        user_header = login_header("t_user")
        db = SessionLocal()
        try:
            admin = db.query(User).filter(User.username == "t_admin").first()
            admin_id = admin.id
        finally:
            db.close()

        resp = client.post("/api/chat/conversations", headers=user_header, json={"target_user_id": admin_id})
        self.assertEqual(resp.status_code, 403)

    def test_16_user_can_chat_leader_and_send_message(self):
        user_header = login_header("t_user")
        leader_header = login_header("t_leader")

        db = SessionLocal()
        try:
            leader = db.query(User).filter(User.username == "t_leader").first()
            leader_id = leader.id
        finally:
            db.close()

        conv_resp = client.post("/api/chat/conversations", headers=user_header, json={"target_user_id": leader_id})
        self.assertEqual(conv_resp.status_code, 200)
        conv_id = conv_resp.json()["conversation_id"]

        send = client.post(
            f"/api/chat/conversations/{conv_id}/messages",
            headers=user_header,
            json={"content": "你好，提醒审批"},
        )
        self.assertEqual(send.status_code, 200)

        msgs = client.get(f"/api/chat/conversations/{conv_id}/messages", headers=leader_header)
        self.assertEqual(msgs.status_code, 200)
        self.assertTrue(any(m["content"] == "你好，提醒审批" for m in msgs.json()))

    def test_17_send_notification_and_who_to_who_fields(self):
        user_header = login_header("t_user")
        leader_header = login_header("t_leader")

        db = SessionLocal()
        try:
            leader = db.query(User).filter(User.username == "t_leader").first()
            user = db.query(User).filter(User.username == "t_user").first()
            leader_id = leader.id
            user_name = user.name
        finally:
            db.close()

        send = client.post(
            "/api/notifications/send",
            headers=user_header,
            json={
                "user_id": leader_id,
                "type": "approval_reminder",
                "title": "审批提醒",
                "content": "请尽快处理待审批事项。",
            },
        )
        self.assertEqual(send.status_code, 200)

        inbox = client.get("/api/notifications", headers=leader_header, params={"unread_only": True})
        self.assertEqual(inbox.status_code, 200)
        inbox_data = inbox.json()
        self.assertTrue(any(x["type"] == "approval_reminder" and x["sender_name"] == user_name for x in inbox_data))

        sent = client.get("/api/notifications", headers=user_header, params={"box": "sent"})
        self.assertEqual(sent.status_code, 200)
        sent_data = sent.json()
        self.assertTrue(any(x["type"] == "approval_reminder" and x["receiver_username"] == "t_leader" for x in sent_data))


if __name__ == "__main__":
    unittest.main()
