from sqlalchemy import Column, Integer, String, Float, Boolean
from app.db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default="user")   # user/leader/admin
    team_id = Column(Integer, nullable=True)
    manager_id = Column(Integer, nullable=True) # 直系主管
    name = Column(String, nullable=True) # 姓名


    # 新增
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    avatar = Column(String, nullable=True)


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id = Column(Integer, primary_key=True, index=True)  # 申请ID
    applicant_id = Column(Integer, nullable=False, index=True)  # 申请人ID
    approver_id = Column(Integer, nullable=False, index=True)  # 审批人ID
    leave_type = Column(String, nullable=False)
    start_date = Column(String, nullable=False)
    end_date = Column(String, nullable=False)
    days = Column(Float, nullable=False)
    reason = Column(String, nullable=True)
    status = Column(String, nullable=False, default="pending")  # pending/approved/rejected/cancelled
    review_comment = Column(String, nullable=True)
    reviewed_at = Column(String, nullable=True)
    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)  # 消息ID
    user_id = Column(Integer, nullable=False, index=True)  # 用户ID
    sender_id = Column(Integer, nullable=True, index=True)  # 发送人ID（可空，系统消息）
    sender_role = Column(String, nullable=True)  # 发送人角色
    sender_name = Column(String, nullable=True)  # 发送人名称
    type = Column(String, nullable=False)  # 消息类型
    title = Column(String, nullable=False)  # 标题
    content = Column(String, nullable=False)  # 内容
    is_read = Column(Boolean, nullable=False, default=False)  # 是否已读
    created_at = Column(String, nullable=False)


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    day = Column(String, nullable=False, index=True)  # YYYY-MM-DD
    check_in_at = Column(String, nullable=True)
    check_out_at = Column(String, nullable=True)
    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, nullable=False, default="direct")  # direct
    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)


class ConversationMember(Base):
    __tablename__ = "conversation_members"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    last_read_at = Column(String, nullable=True)
    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, nullable=False, index=True)
    sender_id = Column(Integer, nullable=False, index=True)
    content = Column(String, nullable=False)
    created_at = Column(String, nullable=False)
