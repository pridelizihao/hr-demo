<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import {
  listNotificationsApi,
  readAllNotificationsApi,
  readNotificationApi,
} from "../api/notifications";

const auth = useAuthStore();
const router = useRouter();

const loading = ref(true);
const err = ref("");
const msg = ref("");
const unreadOnly = ref(false);
const box = ref("inbox");
const items = ref([]);

async function load() {
  loading.value = true;
  err.value = "";
  try {
    const params = { box: box.value };
    if (box.value === "inbox" && unreadOnly.value) params.unread_only = true;
    const res = await listNotificationsApi(params);
    items.value = res.data;
  } catch (e) {
    err.value = e?.response?.data?.detail || "加载消息失败";
  } finally {
    loading.value = false;
  }
}

async function readOne(item) {
  if (item.is_read) return;

  try {
    await readNotificationApi(item.id);
    item.is_read = true;
  } catch (e) {
    err.value = e?.response?.data?.detail || "标记已读失败";
  }
}

async function openMessage(item) {
  if (box.value === "inbox") {
    await readOne(item);
  }
  if (item.type === "leave_pending_approval") {
    router.push("/approvals");
    return;
  }
  if (item.type === "leave_status_changed") {
    router.push("/leaves");
    return;
  }
  if (item.type === "attendance_reminder") {
    router.push("/attendance");
    return;
  }
  if (item.type === "approval_reminder") {
    router.push("/approvals");
    return;
  }
  if (item.type === "chat_reminder") {
    router.push("/chat");
  }
}

function senderLabel(item) {
  if (!item.sender_id) return "系统";
  const role = item.sender_role ? `（${item.sender_role}）` : "";
  return `${item.sender_name || item.sender_username || `用户#${item.sender_id}`}${role}`;
}

function receiverLabel(item) {
  return item.receiver_name || item.receiver_username || `用户#${item.user_id}`;
}

function whoToWho(item) {
  return `${senderLabel(item)} -> ${receiverLabel(item)}`;
}

async function readAll() {
  try {
    await readAllNotificationsApi();
    msg.value = "已全部标记为已读";
    await load();
  } catch (e) {
    err.value = e?.response?.data?.detail || "操作失败";
  }
}

onMounted(async () => {
  try {
    if (!auth.me) await auth.fetchMe();
  } catch {
    auth.logout();
    router.push("/login");
    return;
  }
  await load();
});
</script>

<template>
  <main class="page-shell">
    <section class="page-wrap">
      <article class="panel">
        <header class="panel-head">
          <div>
            <h1 class="page-title">消息中心</h1>
            <p class="page-subtitle">查看收件箱与已发送消息。</p>
          </div>
          <span class="badge">{{ items.filter((i) => !i.is_read).length }} Unread</span>
        </header>

        <div class="actions" style="margin-bottom: 12px;">
          <button
            class="secondary"
            :class="{ active: box === 'inbox' }"
            @click="box = 'inbox'; unreadOnly = false; load()"
          >
            收件箱
          </button>
          <button
            class="secondary"
            :class="{ active: box === 'sent' }"
            @click="box = 'sent'; unreadOnly = false; load()"
          >
            已发送
          </button>
        </div>

        <div class="actions" style="margin-bottom: 12px;">
          <label class="checkbox" v-if="box === 'inbox'">
            <input type="checkbox" v-model="unreadOnly" @change="load" />
            仅看未读
          </label>
          <button class="secondary" v-if="box === 'inbox'" @click="readAll">全部已读</button>
        </div>

        <p v-if="msg" class="msg success" style="margin-bottom: 10px;">{{ msg }}</p>
        <p v-if="err" class="msg error" style="margin-bottom: 10px;">{{ err }}</p>

        <div class="stack" v-if="items.length">
          <article
            v-for="item in items"
            :key="item.id"
            class="msg-item"
            :class="{ unread: !item.is_read }"
            @click="openMessage(item)"
          >
            <div class="row">
              <h3>{{ item.title }}</h3>
              <span class="badge" :class="item.is_read ? '' : 'warn'">{{ item.is_read ? "已读" : "未读" }}</span>
            </div>
            <p class="meta">{{ whoToWho(item) }}</p>
            <p class="content">{{ item.content }}</p>
            <p class="time">{{ item.created_at }}</p>
          </article>
        </div>

        <p class="empty" v-else>{{ loading ? "加载中..." : "暂无消息" }}</p>
      </article>
    </section>
  </main>
</template>

<style scoped>
.checkbox {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.checkbox input {
  width: auto;
  min-width: auto;
  flex: 0 0 auto;
}

.secondary.active {
  border-color: var(--accent-soft-strong);
  background: var(--accent-soft);
  color: var(--accent);
}

.msg-item {
  border: 1px solid var(--line-soft);
  border-radius: 14px;
  padding: 14px;
  background: var(--bg-solid);
  cursor: pointer;
}

.msg-item.unread {
  border-color: var(--accent-soft-strong);
  box-shadow: 0 0 0 1px var(--accent-ring);
}

.row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.content {
  margin-top: 8px;
  color: var(--text-secondary);
}

.meta {
  margin-top: 6px;
  color: var(--text-tertiary);
  font-size: 0.86rem;
}

.time {
  margin-top: 8px;
  color: var(--text-tertiary);
  font-size: 0.85rem;
}
</style>
