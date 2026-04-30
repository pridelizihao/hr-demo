<script setup>
import { onBeforeUnmount, onMounted, ref, watch, computed } from "vue";
import { useAuthStore } from "../stores/auth";
import { useRouter, useRoute } from "vue-router";
import { listNotificationsApi } from "../api/notifications";
import { updateMeApi } from "../api/auth";
import { chatConversationsApi } from "../api/chat";
import { AVATAR_OPTIONS, resolveAvatar } from "../utils/avatar";

const auth = useAuthStore();
const router = useRouter();
const route = useRoute();

const unreadCount = ref(0);
const chatUnreadCount = ref(0);
const menuOpen = ref(false);
const avatarPickerVisible = ref(false);
const avatarSaving = ref(false);
let unreadTimer = null;

const currentAvatar = computed(() => resolveAvatar(auth.me?.avatar, auth.me?.username));

async function refreshUnread() {
  if (!auth.me) return;
  try {
    const [noticeRes, chatRes] = await Promise.all([
      listNotificationsApi({ box: "inbox", unread_only: true }),
      chatConversationsApi(),
    ]);
    unreadCount.value = noticeRes.data.length;
    chatUnreadCount.value = (chatRes.data || []).reduce((sum, x) => sum + (x.unread_count || 0), 0);
  } catch {
    unreadCount.value = 0;
    chatUnreadCount.value = 0;
  }
}

function logout() {
  auth.logout();
  router.push("/login");
}

function onDocClick(e) {
  const target = e.target;
  if (!(target instanceof HTMLElement)) return;
  if (!target.closest(".avatar-menu-wrap") && !target.closest(".avatar-overlay")) {
    menuOpen.value = false;
  }
}

async function pickAvatar(avatar) {
  if (!auth.me || avatarSaving.value) return;

  avatarSaving.value = true;
  try {
    await updateMeApi({ avatar });
    await auth.fetchMe();
    avatarPickerVisible.value = false;
    menuOpen.value = false;
  } finally {
    avatarSaving.value = false;
  }
}

onMounted(async () => {
  document.addEventListener("click", onDocClick);

  if (!auth.me && localStorage.getItem("token")) {
    try {
      await auth.fetchMe();
    } catch {
      auth.logout();
      router.push("/login");
      return;
    }
  }
  await refreshUnread();
  unreadTimer = window.setInterval(refreshUnread, 8000);
});

onBeforeUnmount(() => {
  document.removeEventListener("click", onDocClick);
  if (unreadTimer) window.clearInterval(unreadTimer);
});

watch(
  () => route.fullPath,
  async () => {
    await refreshUnread();
  }
);
</script>

<template>
  <nav class="navbar" v-if="auth.me">
    <div class="nav-container">
      <div class="nav-brand">
        <router-link to="/" class="brand-link">HR System</router-link>
      </div>

      <div class="nav-links">
        <router-link to="/" class="nav-link">个人中心</router-link>
        <router-link to="/attendance" class="nav-link">签到</router-link>
        <router-link to="/leaves" class="nav-link">请假</router-link>
        <router-link to="/chat" class="nav-link notif-link">
          对话
          <span v-if="chatUnreadCount" class="notif-dot">{{ chatUnreadCount }}</span>
        </router-link>

        <router-link
          v-if="auth.me.role === 'leader' || auth.me.role === 'admin'"
          to="/approvals"
          class="nav-link"
        >
          审批
        </router-link>

        <router-link
          v-if="auth.me.role === 'leader' || auth.me.role === 'admin'"
          to="/attendance/manage"
          class="nav-link"
        >
          考勤
        </router-link>

        <router-link to="/team" class="nav-link">
          团队成员
        </router-link>

        <router-link
          v-if="auth.me.role === 'admin'"
          to="/admin/users"
          class="nav-link"
        >
          用户管理
        </router-link>

        <router-link to="/notifications" class="nav-link notif-link">
          消息
          <span v-if="unreadCount" class="notif-dot">{{ unreadCount }}</span>
        </router-link>
      </div>

      <div class="nav-actions">
        <span class="user-info">{{ auth.me.name || auth.me.username }}</span>
        <div class="avatar-menu-wrap">
          <button class="avatar-btn" @click.stop="menuOpen = !menuOpen" :title="auth.me.name || auth.me.username">
            <img :src="currentAvatar" alt="avatar" />
          </button>

          <div v-if="menuOpen" class="avatar-menu" @click.stop>
            <button class="ghost menu-item" @click="avatarPickerVisible = true; menuOpen = false">更换头像</button>
            <button class="ghost menu-item" @click="router.push('/notifications'); menuOpen = false">消息中心</button>
            <button class="ghost menu-item danger-text" @click="logout">退出登录</button>
          </div>
        </div>
      </div>
    </div>

    <Transition name="avatar-pop">
      <div v-if="avatarPickerVisible" class="avatar-overlay" @click.self="avatarPickerVisible = false">
        <section class="avatar-card">
          <header class="avatar-head">
            <h3>选择头像</h3>
            <p>本地静态头像（20 个），点击即可保存。</p>
          </header>

          <div class="avatar-grid">
            <button
              v-for="avatar in AVATAR_OPTIONS"
              :key="avatar"
              class="avatar-option"
              :class="{ active: avatar === currentAvatar }"
              @click="pickAvatar(avatar)"
              :disabled="avatarSaving"
            >
              <img :src="avatar" alt="avatar option" />
            </button>
          </div>

          <div class="actions" style="margin-top: 14px; justify-content: flex-end;">
            <button class="secondary" @click="avatarPickerVisible = false">取消</button>
          </div>
        </section>
      </div>
    </Transition>
  </nav>
</template>

<style scoped>
.navbar {
  background: var(--nav-bg);
  backdrop-filter: saturate(180%) blur(20px);
  border-bottom: 1px solid var(--line-soft);
  position: sticky;
  top: 0;
  z-index: 1000;
  box-shadow: var(--shadow-sm);
}

.nav-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 62px;
  gap: 14px;
}

.nav-brand {
  font-size: 1.2rem;
  font-weight: 700;
}

.brand-link {
  color: var(--text-primary);
}

.nav-links {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.nav-link {
  color: var(--text-secondary);
  font-size: 0.9rem;
  font-weight: 600;
  padding: 6px 10px;
  border-radius: 10px;
  transition: all var(--ease);
}

.nav-link:hover {
  color: var(--text-primary);
  background: var(--hover-plain);
}

.nav-link.router-link-active {
  color: var(--accent);
  background: var(--accent-soft);
}

.notif-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.notif-dot {
  min-width: 18px;
  height: 18px;
  border-radius: 999px;
  background: var(--danger);
  color: #fff;
  font-size: 0.74rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 5px;
}

.nav-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-info {
  color: var(--text-secondary);
  font-size: 0.9rem;
}

.avatar-menu-wrap {
  position: relative;
}

.avatar-btn {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  padding: 0;
  border: 2px solid var(--panel-border);
  background: var(--bg-solid);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
}

.avatar-btn img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.avatar-menu {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  min-width: 138px;
  border-radius: 12px;
  border: 1px solid var(--line-soft);
  background: var(--bg-layer);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  box-shadow: var(--shadow-md);
  padding: 8px;
  display: grid;
  gap: 6px;
  z-index: 40;
}

.menu-item {
  color: var(--text-primary);
  justify-content: flex-start;
  border-radius: 10px;
  border: 1px solid transparent;
  width: 100%;
}

.menu-item:hover:not(:disabled) {
  background: var(--bg-soft);
}

.danger-text {
  color: var(--danger);
}

.avatar-overlay {
  position: fixed;
  inset: 0;
  background: rgba(10, 12, 16, 0.36);
  backdrop-filter: blur(3px);
  -webkit-backdrop-filter: blur(3px);
  display: grid;
  place-items: center;
  z-index: 1200;
  padding: 18px;
}

.avatar-card {
  width: min(680px, 94vw);
  border-radius: 20px;
  background: #fff;
  border: 1px solid rgba(255, 255, 255, 0.88);
  box-shadow: 0 24px 60px rgba(17, 18, 20, 0.2);
  padding: clamp(16px, 4vw, 24px);
}

.avatar-head h3 {
  font-size: 1.35rem;
}

.avatar-head p {
  color: var(--text-secondary);
  margin-top: 6px;
}

.avatar-grid {
  margin-top: 14px;
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
}

.avatar-option {
  width: 100%;
  aspect-ratio: 1 / 1;
  border-radius: 14px;
  padding: 4px;
  background: #fff;
  border: 1px solid var(--line-soft);
  box-shadow: none;
}

.avatar-option img {
  width: 100%;
  height: 100%;
  border-radius: 10px;
  object-fit: cover;
}

.avatar-option.active {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px rgba(10, 132, 255, 0.16);
}

.avatar-option:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: var(--shadow-sm);
}

.avatar-pop-enter-active,
.avatar-pop-leave-active {
  animation: fade-in 180ms ease;
}

.avatar-pop-enter-active .avatar-card {
  animation: card-bounce 320ms cubic-bezier(0.19, 1.12, 0.34, 1);
}

@keyframes fade-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes card-bounce {
  0% {
    transform: translateY(18px) scale(0.95);
    opacity: 0;
  }
  100% {
    transform: translateY(0) scale(1);
    opacity: 1;
  }
}

@media (max-width: 920px) {
  .nav-container {
    align-items: flex-start;
    padding-top: 10px;
    padding-bottom: 10px;
    flex-direction: column;
  }

  .nav-actions {
    width: 100%;
    justify-content: space-between;
  }
}

@media (max-width: 720px) {
  .avatar-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
  .avatar-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
</style>
