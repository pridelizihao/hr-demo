from datetime import date, datetime
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException, Header, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import (
    User,
    LeaveRequest,
    Notification,
    AttendanceRecord,
    Conversation,
    ConversationMember,
    ChatMessage,
)
from app.security import verify_password, create_token, decode_token, hash_password

app = FastAPI(title="HR Demo API")
Base.metadata.create_all(bind=engine)


LEAVE_TYPES = {"annual", "sick", "personal", "other"}
LEAVE_STATUSES = {"pending", "approved", "rejected", "cancelled"}


def now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def today_str() -> str:
    return datetime.now().date().isoformat()


def ensure_user_table_columns():
    # sqlite + create_all 不会为已有表补新列，这里做轻量自动补列
    with engine.begin() as conn:
        columns = {row[1] for row in conn.execute(text("PRAGMA table_info(users)"))}
        required = {
            "email": "TEXT",
            "phone": "TEXT",
            "avatar": "TEXT",
            "manager_id": "INTEGER",
        }
        for name, sql_type in required.items():
            if name not in columns:
                conn.execute(text(f"ALTER TABLE users ADD COLUMN {name} {sql_type}"))


ensure_user_table_columns()


def ensure_notification_table_columns():
    with engine.begin() as conn:
        columns = {row[1] for row in conn.execute(text("PRAGMA table_info(notifications)"))}
        required = {
            "sender_id": "INTEGER",
            "sender_role": "TEXT",
            "sender_name": "TEXT",
        }
        for name, sql_type in required.items():
            if name not in columns:
                conn.execute(text(f"ALTER TABLE notifications ADD COLUMN {name} {sql_type}"))


ensure_notification_table_columns()


def require_admin(user: User):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")


def get_current_user(db: Session, authorization: str | None):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    token = authorization.split(" ", 1)[1]
    payload = decode_token(token)
    uid = payload.get("sub")
    if not uid:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.id == int(uid)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def to_user_dict(user: User):
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "team_id": user.team_id,
        "manager_id": user.manager_id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "avatar": user.avatar,
    }


def to_leave_dict(leave: LeaveRequest):
    return {
        "id": leave.id,
        "applicant_id": leave.applicant_id,
        "approver_id": leave.approver_id,
        "leave_type": leave.leave_type,
        "start_date": leave.start_date,
        "end_date": leave.end_date,
        "days": leave.days,
        "reason": leave.reason,
        "status": leave.status,
        "review_comment": leave.review_comment,
        "reviewed_at": leave.reviewed_at,
        "created_at": leave.created_at,
        "updated_at": leave.updated_at,
    }


def to_notification_dict(
    n: Notification,
    sender: User | None = None,
    receiver: User | None = None,
):
    return {
        "id": n.id,
        "user_id": n.user_id,
        "receiver_username": receiver.username if receiver else None,
        "receiver_name": receiver.name if receiver else None,
        "sender_id": n.sender_id,
        "sender_username": sender.username if sender else None,
        "sender_role": n.sender_role,
        "sender_name": n.sender_name,
        "type": n.type,
        "title": n.title,
        "content": n.content,
        "is_read": bool(n.is_read),
        "created_at": n.created_at,
    }


def to_attendance_dict(a: AttendanceRecord):
    completed = bool(a.check_in_at and a.check_out_at)
    return {
        "id": a.id,
        "user_id": a.user_id,
        "day": a.day,
        "check_in_at": a.check_in_at,
        "check_out_at": a.check_out_at,
        "completed": completed,
        "created_at": a.created_at,
        "updated_at": a.updated_at,
    }


def to_chat_message_dict(m: ChatMessage, sender: User | None = None):
    return {
        "id": m.id,
        "conversation_id": m.conversation_id,
        "sender_id": m.sender_id,
        "sender_name": sender.name if sender else None,
        "sender_username": sender.username if sender else None,
        "sender_avatar": sender.avatar if sender else None,
        "content": m.content,
        "created_at": m.created_at,
    }


def is_chat_allowed(sender: User, target: User) -> bool:
    if sender.id == target.id:
        return False
    if sender.role == "admin":
        return True
    if sender.role == "leader":
        if target.role == "admin":
            return True
        return sender.team_id is not None and target.team_id == sender.team_id
    # user
    if target.role == "admin":
        return False
    if sender.manager_id and target.id == sender.manager_id:
        return True
    return sender.team_id is not None and target.team_id == sender.team_id


def assert_conversation_member(db: Session, conversation_id: int, user_id: int):
    member = (
        db.query(ConversationMember)
        .filter(
            ConversationMember.conversation_id == conversation_id,
            ConversationMember.user_id == user_id,
        )
        .first()
    )
    if not member:
        raise HTTPException(status_code=403, detail="Forbidden")
    return member


def validate_leave_dates(start_date: str, end_date: str):
    try:
        sd = date.fromisoformat(start_date)
        ed = date.fromisoformat(end_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")
    if sd > ed:
        raise HTTPException(status_code=400, detail="开始日期不能晚于结束日期")


def create_leave_notification(
    db: Session,
    user_id: int,
    title: str,
    content: str,
    notification_type: str = "leave_status_changed",
    sender_id: int | None = None,
    sender_role: str | None = None,
    sender_name: str | None = None,
):
    n = Notification(
        user_id=user_id,
        sender_id=sender_id,
        sender_role=sender_role,
        sender_name=sender_name,
        type=notification_type,
        title=title,
        content=content,
        is_read=False,
        created_at=now_iso(),
    )
    db.add(n)


@app.get("/api/hello")
def hello():
    return {"message": "hello from fastapi"}


@app.get("/api/surprise")
def surpirise():
    return {"message": "🎉 Surprise! You've found the hidden endpoint! 🎉"}


class LoginReq(BaseModel):
    username: str
    password: str


class UserCreateReq(BaseModel):
    username: str
    password: str
    role: Literal["user", "leader", "admin"] = "user"
    team_id: int | None = None
    manager_id: int | None = None
    name: str | None = None


class UserUpdateReq(BaseModel):
    role: Literal["user", "leader", "admin"] | None = None
    team_id: int | None = None
    manager_id: int | None = None
    name: str | None = None


class MeUpdateReq(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None


class LeaveCreateReq(BaseModel):
    leave_type: Literal["annual", "sick", "personal", "other"]
    start_date: str
    end_date: str
    days: float = Field(gt=0)
    reason: str | None = Field(default=None, max_length=400)


class LeaveReviewReq(BaseModel):
    comment: str | None = Field(default=None, max_length=400)


class AttendanceRemindReq(BaseModel):
    user_id: int
    message: str | None = Field(default=None, max_length=300)


class NotificationSendReq(BaseModel):
    user_id: int
    type: Literal["attendance_reminder", "approval_reminder", "chat_reminder"] = "chat_reminder"
    title: str = Field(min_length=1, max_length=80)
    content: str = Field(min_length=1, max_length=300)


class ChatStartReq(BaseModel):
    target_user_id: int


class ChatSendReq(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


@app.post("/api/auth/login")
def login(body: LoginReq, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(user.id, user.role)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/api/me")
def me(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)
    return to_user_dict(user)


@app.patch("/api/me")
def update_me(
    body: MeUpdateReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)
    fields = body.model_fields_set

    if "name" in fields:
        user.name = body.name
    if "email" in fields:
        user.email = body.email
    if "phone" in fields:
        user.phone = body.phone
    if "avatar" in fields:
        user.avatar = body.avatar

    db.commit()
    db.refresh(user)
    return to_user_dict(user)


@app.get("/api/team/members")
def team_members(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    if user.role not in ["user", "leader", "admin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    q = db.query(User)
    if user.role in ["user", "leader"]:
        if user.team_id is None:
            return []
        q = q.filter(User.team_id == user.team_id)

    members = q.order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "role": u.role,
            "team_id": u.team_id,
            "manager_id": u.manager_id,
            "name": u.name,
            "avatar": u.avatar,
        }
        for u in members
    ]


@app.get("/api/users")
def list_users(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    require_admin(me)

    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "role": u.role,
            "team_id": u.team_id,
            "manager_id": u.manager_id,
            "name": u.name,
            "avatar": u.avatar,
        }
        for u in users
    ]


@app.post("/api/users")
def create_user(
    body: UserCreateReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    require_admin(me)

    existed = db.query(User).filter(User.username == body.username).first()
    if existed:
        raise HTTPException(status_code=400, detail="username already exists")

    if body.manager_id is not None:
        manager = db.query(User).filter(User.id == body.manager_id).first()
        if not manager:
            raise HTTPException(status_code=400, detail="manager not found")

    u = User(
        username=body.username,
        password_hash=hash_password(body.password),
        role=body.role,
        team_id=body.team_id,
        manager_id=body.manager_id,
        name=body.name,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return {"id": u.id}


@app.patch("/api/users/{user_id}")
def update_user(
    user_id: int,
    body: UserUpdateReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    require_admin(me)
    fields = body.model_fields_set

    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="user not found")

    if "manager_id" in fields and body.manager_id is not None:
        manager = db.query(User).filter(User.id == body.manager_id).first()
        if not manager:
            raise HTTPException(status_code=400, detail="manager not found")

    if "role" in fields:
        u.role = body.role
    if "team_id" in fields:
        u.team_id = body.team_id
    if "manager_id" in fields:
        u.manager_id = body.manager_id
    if "name" in fields:
        u.name = body.name

    db.commit()
    return {"ok": True}


@app.delete("/api/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    require_admin(me)

    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="user not found")

    db.delete(u)
    db.commit()
    return {"ok": True}


@app.post("/api/leaves")
def create_leave(
    body: LeaveCreateReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    if body.leave_type not in LEAVE_TYPES:
        raise HTTPException(status_code=400, detail="leave_type invalid")

    validate_leave_dates(body.start_date, body.end_date)

    if not user.manager_id:
        raise HTTPException(status_code=400, detail="请先联系管理员配置直属主管")

    approver = db.query(User).filter(User.id == user.manager_id).first()
    if not approver:
        raise HTTPException(status_code=400, detail="直属主管不存在，请联系管理员")

    ts = now_iso()
    leave = LeaveRequest(
        applicant_id=user.id,
        approver_id=user.manager_id,
        leave_type=body.leave_type,
        start_date=body.start_date,
        end_date=body.end_date,
        days=body.days,
        reason=body.reason,
        status="pending",
        review_comment=None,
        reviewed_at=None,
        created_at=ts,
        updated_at=ts,
    )
    db.add(leave)

    create_leave_notification(
        db,
        user.manager_id,
        "有新的请假申请待处理",
        f"{user.name or user.username} 提交了请假申请（{body.start_date} ~ {body.end_date}）。",
        notification_type="leave_pending_approval",
        sender_id=user.id,
        sender_role=user.role,
        sender_name=user.name or user.username,
    )

    db.commit()
    db.refresh(leave)

    return to_leave_dict(leave)


@app.get("/api/leaves/my")
def my_leaves(
    status: Literal["pending", "approved", "rejected", "cancelled"] | None = Query(default=None),
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    q = db.query(LeaveRequest).filter(LeaveRequest.applicant_id == user.id)
    if status:
        if status not in LEAVE_STATUSES:
            raise HTTPException(status_code=400, detail="status invalid")
        q = q.filter(LeaveRequest.status == status)

    rows = q.order_by(LeaveRequest.created_at.desc(), LeaveRequest.id.desc()).all()
    return [to_leave_dict(row) for row in rows]


@app.post("/api/leaves/{leave_id}/cancel")
def cancel_leave(
    leave_id: int,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    leave = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="leave not found")
    if leave.applicant_id != user.id:
        raise HTTPException(status_code=403, detail="仅申请人可撤回")
    if leave.status != "pending":
        raise HTTPException(status_code=409, detail="仅待审批状态可撤回")

    leave.status = "cancelled"
    leave.updated_at = now_iso()
    db.commit()
    db.refresh(leave)
    return to_leave_dict(leave)


@app.get("/api/leaves/pending")
def pending_leaves(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)
    if user.role not in ["leader", "admin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    q = db.query(LeaveRequest).filter(LeaveRequest.status == "pending")
    if user.role != "admin":
        q = q.filter(LeaveRequest.approver_id == user.id)

    rows = q.order_by(LeaveRequest.created_at.asc(), LeaveRequest.id.asc()).all()
    return [to_leave_dict(row) for row in rows]


@app.post("/api/leaves/{leave_id}/approve")
def approve_leave(
    leave_id: int,
    body: LeaveReviewReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    leave = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="leave not found")

    if user.role != "admin" and leave.approver_id != user.id:
        raise HTTPException(status_code=403, detail="无审批权限")

    if leave.status != "pending":
        raise HTTPException(status_code=409, detail="当前状态不可审批")

    leave.status = "approved"
    leave.review_comment = body.comment
    leave.reviewed_at = now_iso()
    leave.updated_at = leave.reviewed_at

    create_leave_notification(
        db,
        leave.applicant_id,
        "请假审批结果：已通过",
        f"你的请假申请（{leave.start_date} ~ {leave.end_date}）已通过。",
        sender_id=user.id,
        sender_role=user.role,
        sender_name=user.name or user.username,
    )

    db.commit()
    db.refresh(leave)
    return to_leave_dict(leave)


@app.post("/api/leaves/{leave_id}/reject")
def reject_leave(
    leave_id: int,
    body: LeaveReviewReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    leave = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="leave not found")

    if user.role != "admin" and leave.approver_id != user.id:
        raise HTTPException(status_code=403, detail="无审批权限")

    if leave.status != "pending":
        raise HTTPException(status_code=409, detail="当前状态不可审批")

    if not body.comment or not body.comment.strip():
        raise HTTPException(status_code=400, detail="驳回时必须填写备注")

    leave.status = "rejected"
    leave.review_comment = body.comment.strip()
    leave.reviewed_at = now_iso()
    leave.updated_at = leave.reviewed_at

    create_leave_notification(
        db,
        leave.applicant_id,
        "请假审批结果：已驳回",
        f"你的请假申请（{leave.start_date} ~ {leave.end_date}）被驳回：{leave.review_comment}",
        sender_id=user.id,
        sender_role=user.role,
        sender_name=user.name or user.username,
    )

    db.commit()
    db.refresh(leave)
    return to_leave_dict(leave)


@app.get("/api/notifications")
def list_notifications(
    box: Literal["inbox", "sent"] = Query(default="inbox"),
    unread_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    if box == "sent":
        q = db.query(Notification).filter(Notification.sender_id == user.id)
    else:
        q = db.query(Notification).filter(Notification.user_id == user.id)

    if unread_only and box == "inbox":
        q = q.filter(Notification.is_read == False)  # noqa: E712

    rows = q.order_by(Notification.created_at.desc(), Notification.id.desc()).all()

    sender_ids = list({n.sender_id for n in rows if n.sender_id})
    receiver_ids = list({n.user_id for n in rows if n.user_id})
    uid_set = set(sender_ids + receiver_ids)
    users_map = (
        {u.id: u for u in db.query(User).filter(User.id.in_(list(uid_set))).all()}
        if uid_set
        else {}
    )
    return [to_notification_dict(n, users_map.get(n.sender_id), users_map.get(n.user_id)) for n in rows]


@app.post("/api/notifications/send")
def send_notification(
    body: NotificationSendReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    sender = get_current_user(db, authorization)
    target = db.query(User).filter(User.id == body.user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="target user not found")
    if not is_chat_allowed(sender, target):
        raise HTTPException(status_code=403, detail="当前权限不允许向该用户发送提醒")

    create_leave_notification(
        db,
        target.id,
        body.title.strip(),
        body.content.strip(),
        notification_type=body.type,
        sender_id=sender.id,
        sender_role=sender.role,
        sender_name=sender.name or sender.username,
    )
    db.commit()
    return {"ok": True}


@app.post("/api/notifications/read-all")
def read_all_notifications(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    rows = db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read == False).all()  # noqa: E712
    for n in rows:
        n.is_read = True

    db.commit()
    return {"ok": True, "count": len(rows)}


@app.post("/api/notifications/{notification_id}/read")
def read_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)

    n = db.query(Notification).filter(Notification.id == notification_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="notification not found")
    if n.user_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")

    n.is_read = True
    db.commit()
    db.refresh(n)
    sender = db.query(User).filter(User.id == n.sender_id).first() if n.sender_id else None
    receiver = db.query(User).filter(User.id == n.user_id).first()
    return to_notification_dict(n, sender, receiver)


@app.get("/api/attendance/today")
def attendance_today(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)
    d = today_str()
    row = db.query(AttendanceRecord).filter(AttendanceRecord.user_id == user.id, AttendanceRecord.day == d).first()
    return {
        "day": d,
        "checked_in": bool(row and row.check_in_at),
        "checked_out": bool(row and row.check_out_at),
        "record": to_attendance_dict(row) if row else None,
    }


@app.post("/api/attendance/check-in")
def attendance_check_in(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)
    d = today_str()
    ts = now_iso()
    row = db.query(AttendanceRecord).filter(AttendanceRecord.user_id == user.id, AttendanceRecord.day == d).first()

    if row and row.check_in_at:
        raise HTTPException(status_code=409, detail="今日已签到")

    if not row:
        row = AttendanceRecord(
            user_id=user.id,
            day=d,
            check_in_at=ts,
            check_out_at=None,
            created_at=ts,
            updated_at=ts,
        )
        db.add(row)
    else:
        row.check_in_at = ts
        row.updated_at = ts

    db.commit()
    db.refresh(row)
    return to_attendance_dict(row)


@app.post("/api/attendance/check-out")
def attendance_check_out(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)
    d = today_str()
    ts = now_iso()
    row = db.query(AttendanceRecord).filter(AttendanceRecord.user_id == user.id, AttendanceRecord.day == d).first()

    if not row or not row.check_in_at:
        raise HTTPException(status_code=409, detail="请先签到")
    if row.check_out_at:
        raise HTTPException(status_code=409, detail="今日已签退")

    row.check_out_at = ts
    row.updated_at = ts
    db.commit()
    db.refresh(row)
    return to_attendance_dict(row)


@app.get("/api/attendance/my")
def attendance_my(
    limit: int = Query(default=30, ge=1, le=120),
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    user = get_current_user(db, authorization)
    rows = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.user_id == user.id)
        .order_by(AttendanceRecord.day.desc(), AttendanceRecord.id.desc())
        .limit(limit)
        .all()
    )
    return [to_attendance_dict(x) for x in rows]


@app.get("/api/attendance/overview")
def attendance_overview(
    day: str | None = Query(default=None),
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    if me.role not in ["leader", "admin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    target_day = day or today_str()
    try:
        date.fromisoformat(target_day)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD")

    q = db.query(User)
    if me.role == "leader":
        if me.team_id is None:
            return []
        q = q.filter(User.team_id == me.team_id)

    users = q.order_by(User.id.asc()).all()
    user_ids = [u.id for u in users]
    records = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.day == target_day, AttendanceRecord.user_id.in_(user_ids))
        .all()
        if user_ids
        else []
    )
    record_map = {r.user_id: r for r in records}

    result = []
    for u in users:
        r = record_map.get(u.id)
        result.append(
            {
                "user_id": u.id,
                "username": u.username,
                "name": u.name,
                "avatar": u.avatar,
                "team_id": u.team_id,
                "day": target_day,
                "checked_in": bool(r and r.check_in_at),
                "checked_out": bool(r and r.check_out_at),
                "completed": bool(r and r.check_in_at and r.check_out_at),
                "check_in_at": r.check_in_at if r else None,
                "check_out_at": r.check_out_at if r else None,
            }
        )
    return result


@app.post("/api/attendance/remind")
def attendance_remind(
    body: AttendanceRemindReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    if me.role not in ["leader", "admin"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    target = db.query(User).filter(User.id == body.user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="user not found")

    if me.role == "leader":
        if me.team_id is None or target.team_id != me.team_id:
            raise HTTPException(status_code=403, detail="只能提醒本团队成员")

    msg = (body.message or "").strip() or "请及时完成今日签到与签退。"
    create_leave_notification(
        db,
        target.id,
        "考勤提醒",
        msg,
        notification_type="attendance_reminder",
        sender_id=me.id,
        sender_role=me.role,
        sender_name=me.name or me.username,
    )
    db.commit()
    return {"ok": True}


@app.get("/api/chat/contacts")
def chat_contacts(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    users = db.query(User).order_by(User.id.asc()).all()
    result = []
    for u in users:
        if is_chat_allowed(me, u):
            result.append(
                {
                    "id": u.id,
                    "username": u.username,
                    "name": u.name,
                    "role": u.role,
                    "team_id": u.team_id,
                    "avatar": u.avatar,
                }
            )
    return result


@app.post("/api/chat/conversations")
def start_conversation(
    body: ChatStartReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    target = db.query(User).filter(User.id == body.target_user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="target user not found")
    if not is_chat_allowed(me, target):
        raise HTTPException(status_code=403, detail="当前权限不允许与该用户对话")

    my_conv_ids = {
        x[0]
        for x in db.query(ConversationMember.conversation_id)
        .filter(ConversationMember.user_id == me.id)
        .all()
    }
    target_conv_ids = {
        x[0]
        for x in db.query(ConversationMember.conversation_id)
        .filter(ConversationMember.user_id == target.id)
        .all()
    }
    shared_ids = my_conv_ids.intersection(target_conv_ids)
    if shared_ids:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id.in_(list(shared_ids)), Conversation.type == "direct")
            .order_by(Conversation.id.asc())
            .first()
        )
        if conv:
            return {"conversation_id": conv.id}

    ts = now_iso()
    conv = Conversation(type="direct", created_at=ts, updated_at=ts)
    db.add(conv)
    db.flush()
    db.add(
        ConversationMember(
            conversation_id=conv.id,
            user_id=me.id,
            last_read_at=ts,
            created_at=ts,
            updated_at=ts,
        )
    )
    db.add(
        ConversationMember(
            conversation_id=conv.id,
            user_id=target.id,
            last_read_at=None,
            created_at=ts,
            updated_at=ts,
        )
    )
    db.commit()
    return {"conversation_id": conv.id}


@app.get("/api/chat/conversations")
def list_conversations(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)

    members = db.query(ConversationMember).filter(ConversationMember.user_id == me.id).all()
    if not members:
        return []

    conversation_ids = [m.conversation_id for m in members]
    conv_map = {
        c.id: c
        for c in db.query(Conversation)
        .filter(Conversation.id.in_(conversation_ids))
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .all()
    }
    member_map = {m.conversation_id: m for m in members}

    other_members = (
        db.query(ConversationMember)
        .filter(
            ConversationMember.conversation_id.in_(conversation_ids),
            ConversationMember.user_id != me.id,
        )
        .all()
    )
    other_user_ids = [x.user_id for x in other_members]
    users_map = {
        u.id: u for u in db.query(User).filter(User.id.in_(other_user_ids)).all()
    } if other_user_ids else {}
    other_map = {x.conversation_id: x for x in other_members}

    rows = []
    for cid in conversation_ids:
        conv = conv_map.get(cid)
        me_member = member_map.get(cid)
        if not conv or not me_member:
            continue

        last_msg = (
            db.query(ChatMessage)
            .filter(ChatMessage.conversation_id == cid)
            .order_by(ChatMessage.id.desc())
            .first()
        )
        q_unread = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == cid,
            ChatMessage.sender_id != me.id,
        )
        if me_member.last_read_at:
            q_unread = q_unread.filter(ChatMessage.created_at > me_member.last_read_at)
        unread = q_unread.count()

        other = other_map.get(cid)
        other_user = users_map.get(other.user_id) if other else None
        rows.append(
            {
                "conversation_id": cid,
                "type": conv.type,
                "updated_at": conv.updated_at,
                "last_message": last_msg.content if last_msg else "",
                "last_message_at": last_msg.created_at if last_msg else conv.updated_at,
                "unread_count": unread,
                "peer": {
                    "id": other_user.id if other_user else None,
                    "username": other_user.username if other_user else None,
                    "name": other_user.name if other_user else None,
                    "role": other_user.role if other_user else None,
                    "avatar": other_user.avatar if other_user else None,
                },
            }
        )
    rows.sort(key=lambda x: (x["last_message_at"], x["conversation_id"]), reverse=True)
    return rows


@app.get("/api/chat/conversations/{conversation_id}/messages")
def list_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    member = assert_conversation_member(db, conversation_id, me.id)

    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.id.asc())
        .all()
    )
    sender_ids = list({m.sender_id for m in msgs})
    users_map = {
        u.id: u for u in db.query(User).filter(User.id.in_(sender_ids)).all()
    } if sender_ids else {}

    now = now_iso()
    member.last_read_at = now
    member.updated_at = now
    db.commit()

    return [to_chat_message_dict(m, users_map.get(m.sender_id)) for m in msgs]


@app.post("/api/chat/conversations/{conversation_id}/messages")
def send_message(
    conversation_id: int,
    body: ChatSendReq,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    me_member = assert_conversation_member(db, conversation_id, me.id)

    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="conversation not found")

    content = body.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    ts = now_iso()
    msg = ChatMessage(
        conversation_id=conversation_id,
        sender_id=me.id,
        content=content,
        created_at=ts,
    )
    db.add(msg)
    conv.updated_at = ts
    me_member.last_read_at = ts
    me_member.updated_at = ts
    db.commit()
    db.refresh(msg)
    return to_chat_message_dict(msg, me)


@app.post("/api/chat/conversations/{conversation_id}/read")
def mark_conversation_read(
    conversation_id: int,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
):
    me = get_current_user(db, authorization)
    member = assert_conversation_member(db, conversation_id, me.id)
    ts = now_iso()
    member.last_read_at = ts
    member.updated_at = ts
    db.commit()
    return {"ok": True}
