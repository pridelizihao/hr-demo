from app.db import Base, engine, SessionLocal
from app.models import User
from app.security import hash_password

# 通用的插入或更新用户函数
def upsert(db, username, password, role, team_id, name, manager_id=None):
    u = db.query(User).filter(User.username == username).first()
    if not u:
        db.add(User(
            username=username,
            password_hash=hash_password(password),
            role=role,
            team_id=team_id,
            manager_id=manager_id,
            name=name,
        ))
    else:
        u.password_hash = hash_password(password)
        u.role = role
        u.team_id = team_id
        u.manager_id = manager_id
        u.name = name

# 主函数：创建表并插入初始数据
def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    upsert(db, "leader1", "123456", "leader", 1, "组长A")
    db.flush()
    leader = db.query(User).filter(User.username == "leader1").first()

    upsert(db, "user1", "123456", "user", 1, "普通员工A", manager_id=leader.id if leader else None)
    upsert(db, "admin1", "123456", "admin", None, "管理员A")
    db.commit()
    db.close()
    print("seed done")

if __name__ == "__main__":
    main()
