# HR Demo

一个前后端分离的企业 HR 管理系统 Demo，涵盖考勤、请假审批、通知中心、站内聊天、团队成员管理等功能。

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Vue Router + Pinia + Axios |
| 后端 | FastAPI + SQLAlchemy + SQLite |
| 认证 | JWT (HS256) + PBKDF2-SHA256 密码哈希 |
| 工具 | concurrently (并行启动前后端) |

## 功能概览

- **登录 / 个人中心** — JWT 认证，支持修改个人资料（姓名、邮箱、手机、头像）
- **请假管理** — 提交请假申请，主管审批/驳回，申请人可撤回待审批的申请
- **考勤打卡** — 每日签到/签退，查看个人考勤记录
- **考勤管理**（主管/管理员） — 查看团队每日考勤概览，对未打卡成员发送提醒
- **通知中心** — 收件箱/已发送，支持单条已读和全部已读
- **团队成员** — 查看同组同事
- **站内聊天** — 一对一实时聊天，支持联系人列表和未读计数
- **用户管理**（管理员） — 创建、编辑、删除用户，分配角色和主管
- **角色权限** — user / leader / admin 三级权限控制

## 快速开始

```bash
# 1. 安装依赖
npm install
npm --prefix web install
./server/.venv/bin/pip install -r server/requirements.txt

# 2. 初始化演示账号
cd server && ./.venv/bin/python -m app.seed && cd ..

# 3. 启动项目（前后端同时启动）
npm run dev
```

启动后访问：
- 前端：`http://127.0.0.1:5173`
- 后端 API 文档：`http://127.0.0.1:8000/docs`

Vite 已配置 `/api` 代理到后端，前后端联调无需额外设置。

## 演示账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 普通员工 | `user1` | `123456` |
| 主管 | `leader1` | `123456` |
| 管理员 | `admin1` | `123456` |

登录页也内置了这三个快捷体验账号。

## 项目结构

```
hr-demo/
├── package.json              # 根目录脚本，concurrently 并行启动前后端
├── server/                   # FastAPI 后端
│   ├── requirements.txt      # Python 依赖
│   ├── .venv/                # Python 虚拟环境
│   ├── app/
│   │   ├── main.py           # API 入口（路由、业务逻辑）
│   │   ├── models.py         # SQLAlchemy 数据模型
│   │   ├── db.py             # 数据库引擎与会话
│   │   ├── security.py       # JWT 签发/验证、密码哈希
│   │   └── seed.py           # 演示账号初始化脚本
│   ├── dev.db                # 开发数据库（SQLite）
│   └── tests/
│       └── test_leave_workflow.py  # 集成测试（17 个用例）
└── web/                      # Vue 3 前端
    ├── src/
    │   ├── api/              # API 请求层（auth, leaves, attendance, chat, notifications）
    │   ├── router/           # 路由配置与导航守卫
    │   ├── stores/           # Pinia 状态管理（auth）
    │   ├── composables/      # 组合式函数（主题切换）
    │   ├── utils/            # 工具函数（头像）
    │   ├── components/       # 公共组件（导航栏、粒子背景）
    │   └── views/            # 页面组件
    └── public/avatars/       # 20 个预设头像
```

## 可用脚本

```bash
npm run dev          # 同时启动前后端
npm run dev:web      # 仅启动前端
npm run dev:api      # 仅启动后端
```

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `HR_DEMO_DB_URL` | 数据库连接地址 | `sqlite:///./server/dev.db` |

用法示例：

```bash
HR_DEMO_DB_URL=sqlite:///./server/test.db npm run dev:api
```

## 运行测试

```bash
./server/.venv/bin/python -m unittest server.tests.test_leave_workflow -v
```

测试覆盖：请假创建/审批/驳回/撤回、重复审批冲突、通知生成与已读、签到签退、考勤提醒、团队成员查看、聊天权限与消息收发。

## License

MIT
