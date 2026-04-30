import { createRouter, createWebHistory } from "vue-router";
import Login from "../views/Login.vue";
import Me from "../views/Me.vue";
import Team from "../views/Team.vue";
import AdminUsers from "../views/AdminUsers.vue";
import Leaves from "../views/Leaves.vue";
import Approvals from "../views/Approvals.vue";
import Notifications from "../views/Notifications.vue";
import Attendance from "../views/Attendance.vue";
import AttendanceManage from "../views/AttendanceManage.vue";
import Chat from "../views/Chat.vue";

function getRoleFromToken(token) {
  if (!token) return null;
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    return payload.role || null;
  } catch {
    return null;
  }
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", component: Login },
    { path: "/", component: Me },
    { path: "/leaves", component: Leaves },
    { path: "/attendance", component: Attendance },
    { path: "/chat", component: Chat },
    { path: "/attendance/manage", component: AttendanceManage, meta: { roles: ["leader", "admin"] } },
    { path: "/notifications", component: Notifications },
    { path: "/approvals", component: Approvals, meta: { roles: ["leader", "admin"] } },
    { path: "/team", component: Team },
    { path: "/admin/users", component: AdminUsers, meta: { roles: ["admin"] } },
  ],
});

router.beforeEach((to) => {
  const token = localStorage.getItem("token");
  if (!token && to.path !== "/login") return "/login";
  if (token && to.path === "/login") return "/";

  const requiredRoles = to.meta?.roles;
  if (requiredRoles?.length) {
    const role = getRoleFromToken(token);
    if (!requiredRoles.includes(role)) return "/";
  }
});

export default router;
