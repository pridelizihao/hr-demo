<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import {
  chatContactsApi,
  chatConversationsApi,
  chatMessagesApi,
  chatReadApi,
  chatSendApi,
  chatStartConversationApi,
} from "../api/chat";
import { sendNotificationApi } from "../api/notifications";
import { resolveAvatar } from "../utils/avatar";

const auth = useAuthStore();
const router = useRouter();

const loading = ref(true);
const err = ref("");
const conversations = ref([]);
const contacts = ref([]);
const selectedPeer = ref(null);
const selectedConversationId = ref(null);
const messages = ref([]);
const input = ref("");
const sending = ref(false);
const messageListRef = ref(null);
let pollTimer = null;

function avatarFor(u) {
  return resolveAvatar(u?.avatar, u?.username);
}

function formatTime(iso) {
  if (!iso) return "";
  return String(iso).replace("T", " ").replace("Z", "");
}

const contactCards = computed(() => {
  const convByPeer = new Map();
  for (const c of conversations.value) {
    if (c?.peer?.id) convByPeer.set(c.peer.id, c);
  }

  const rows = contacts.value.map((u) => {
    const conv = convByPeer.get(u.id) || null;
    return {
      peer: u,
      conv,
      unread: conv?.unread_count || 0,
      lastMessage: conv?.last_message || "",
      sortTime: conv?.last_message_at || "",
    };
  });

  rows.sort((a, b) => {
    if (a.sortTime && b.sortTime) return b.sortTime.localeCompare(a.sortTime);
    if (a.sortTime) return -1;
    if (b.sortTime) return 1;
    return (a.peer.name || a.peer.username || "").localeCompare(b.peer.name || b.peer.username || "");
  });
  return rows;
});

async function loadBase() {
  loading.value = true;
  err.value = "";
  try {
    const [c1, c2] = await Promise.all([chatConversationsApi(), chatContactsApi()]);
    conversations.value = c1.data;
    contacts.value = c2.data;
  } catch (e) {
    err.value = e?.response?.data?.detail || "加载会话失败";
  } finally {
    loading.value = false;
  }
}

async function loadMessages(conversationId, markRead = true) {
  if (!conversationId) return;
  const res = await chatMessagesApi(conversationId);
  messages.value = res.data;
  if (markRead) await chatReadApi(conversationId);
  await scrollToBottom();
}

async function openWithPeer(peer) {
  selectedPeer.value = peer;
  err.value = "";

  const existed = conversations.value.find((x) => x.peer?.id === peer.id);
  if (existed) {
    selectedConversationId.value = existed.conversation_id;
    await loadMessages(existed.conversation_id, true);
    existed.unread_count = 0;
    return;
  }

  try {
    const res = await chatStartConversationApi(peer.id);
    await loadBase();
    const created = conversations.value.find((x) => x.conversation_id === res.data.conversation_id);
    selectedConversationId.value = created?.conversation_id || res.data.conversation_id;
    await loadMessages(selectedConversationId.value, true);
  } catch (e) {
    err.value = e?.response?.data?.detail || "发起会话失败";
  }
}

async function sendMessage(content) {
  if (!selectedConversationId.value || sending.value) return;
  const text = String(content ?? input.value).trim();
  if (!text) return;

  sending.value = true;
  err.value = "";
  try {
    const res = await chatSendApi(selectedConversationId.value, text);
    messages.value.push(res.data);
    input.value = "";
    await loadBase();
    await scrollToBottom();
  } catch (e) {
    err.value = e?.response?.data?.detail || "发送失败";
  } finally {
    sending.value = false;
  }
}

async function sendQuick(kind) {
  if (!selectedPeer.value) return;

  const map = {
    attendance: {
      text: "请及时完成今日签到与签退。",
      type: "attendance_reminder",
      title: "考勤提醒",
    },
    approval: {
      text: "请尽快处理待审批事项。",
      type: "approval_reminder",
      title: "审批提醒",
    },
    reply: {
      text: "收到请回复。",
      type: "chat_reminder",
      title: "消息提醒",
    },
  };
  const cfg = map[kind];
  if (!cfg) return;

  await sendMessage(cfg.text);
  try {
    await sendNotificationApi({
      user_id: selectedPeer.value.id,
      type: cfg.type,
      title: cfg.title,
      content: cfg.text,
    });
  } catch {
    // 保持聊天发送成功，不阻断主流程
  }
}

async function scrollToBottom() {
  await nextTick();
  const el = messageListRef.value;
  if (el) el.scrollTop = el.scrollHeight;
}

async function pollUpdates() {
  if (!auth.me) return;
  try {
    const res = await chatConversationsApi();
    conversations.value = res.data;
    if (!selectedPeer.value) return;

    const active = conversations.value.find((x) => x.peer?.id === selectedPeer.value.id);
    if (!active) return;

    selectedConversationId.value = active.conversation_id;
    await loadMessages(active.conversation_id, true);
    active.unread_count = 0;
  } catch {
    // silent polling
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

  await loadBase();
  const first = contactCards.value[0]?.peer;
  if (first) await openWithPeer(first);

  pollTimer = window.setInterval(pollUpdates, 6000);
});

onBeforeUnmount(() => {
  if (pollTimer) window.clearInterval(pollTimer);
});
</script>

<template>
  <main class="page-shell">
    <section class="page-wrap">
      <article class="panel chat-panel">
        <header class="panel-head" style="margin-bottom: 14px;">
          <div>
            <h1 class="page-title">团队对话</h1>
            <p class="page-subtitle">每位成员一个会话入口，像聊天软件一样直接沟通。</p>
          </div>
          <span class="badge">Chat</span>
        </header>

        <p v-if="err" class="msg error" style="margin-bottom: 10px;">{{ err }}</p>

        <div class="chat-layout">
          <aside class="chat-sidebar">
            <h3 class="section-title">成员会话</h3>
            <div class="stack member-list" v-if="contactCards.length">
              <button
                v-for="item in contactCards"
                :key="item.peer.id"
                class="member-item"
                :class="{ active: selectedPeer?.id === item.peer.id }"
                @click="openWithPeer(item.peer)"
              >
                <img class="avatar" :src="avatarFor(item.peer)" :alt="`${item.peer.username} avatar`" />
                <div class="member-main">
                  <div class="member-top">
                    <strong>{{ item.peer.name || item.peer.username }}</strong>
                    <span v-if="item.unread" class="badge danger">{{ item.unread }}</span>
                  </div>
                  <p class="meta">{{ item.peer.username }} · {{ item.peer.role }}</p>
                  <p class="conv-last">{{ item.lastMessage || "点击开始对话" }}</p>
                </div>
              </button>
            </div>
            <p class="empty" v-else>{{ loading ? "加载中..." : "暂无可联系成员" }}</p>
          </aside>

          <section class="chat-main">
            <div class="chat-head" v-if="selectedPeer">
              <img class="avatar" :src="avatarFor(selectedPeer)" :alt="`${selectedPeer.username} avatar`" />
              <div>
                <strong>{{ selectedPeer.name || selectedPeer.username }}</strong>
                <p class="meta">{{ selectedPeer.username }} · {{ selectedPeer.role }}</p>
              </div>
            </div>

            <div class="message-list" ref="messageListRef" v-if="selectedPeer">
              <article
                v-for="m in messages"
                :key="m.id"
                class="bubble-row"
                :class="{ mine: m.sender_id === auth.me?.id }"
              >
                <img
                  class="avatar msg-avatar"
                  :src="m.sender_id === auth.me?.id ? avatarFor(auth.me) : avatarFor({ avatar: m.sender_avatar, username: m.sender_username })"
                  :alt="`${m.sender_username} avatar`"
                />
                <div class="bubble">
                  <p>{{ m.content }}</p>
                  <small>{{ m.sender_name || m.sender_username }} · {{ formatTime(m.created_at) }}</small>
                </div>
              </article>
            </div>
            <p class="empty" v-else>请选择左侧成员开始聊天。</p>

            <div class="quick-actions" v-if="selectedPeer">
              <button class="secondary" @click="sendQuick('attendance')">催签到</button>
              <button class="secondary" @click="sendQuick('approval')">催审批</button>
              <button class="secondary" @click="sendQuick('reply')">请回复</button>
            </div>

            <div class="compose" v-if="selectedPeer">
              <input v-model="input" placeholder="输入消息..." @keyup.enter="sendMessage()" />
              <button :disabled="sending || !input.trim()" @click="sendMessage()">
                {{ sending ? "发送中..." : "发送" }}
              </button>
            </div>
          </section>
        </div>
      </article>
    </section>
  </main>
</template>

<style scoped>
.chat-panel {
  padding: 20px;
}

.chat-layout {
  display: grid;
  grid-template-columns: 340px 1fr;
  gap: 14px;
  min-height: 700px;
}

.chat-sidebar,
.chat-main {
  border: 1px solid var(--line-soft);
  border-radius: 16px;
  background: var(--bg-solid);
  padding: 12px;
}

.chat-sidebar {
  display: flex;
  flex-direction: column;
  min-height: 700px;
}

.chat-main {
  display: flex;
  flex-direction: column;
  min-height: 700px;
}

.section-title {
  font-size: 0.92rem;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.member-list {
  overflow: auto;
  min-height: 0;
}

.member-item {
  width: 100%;
  border-radius: 12px;
  border: 1px solid var(--line-soft);
  background: var(--bg-solid);
  box-shadow: none;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  text-align: left;
}

.member-item:hover {
  transform: none;
  box-shadow: none;
  border-color: var(--line-mid);
  background: var(--bg-soft);
}

.member-item.active {
  border-color: var(--accent-soft-strong);
  background: var(--accent-soft-weak);
}

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid var(--line-soft);
  background: var(--bg-solid);
}

.member-main {
  min-width: 0;
  flex: 1;
}

.member-top {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: center;
}

.conv-last,
.meta {
  color: var(--text-tertiary);
  font-size: 0.82rem;
  margin-top: 3px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.chat-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--line-soft);
}

.message-list {
  flex: 1;
  overflow: auto;
  padding: 14px 6px 8px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.bubble-row {
  display: flex;
  align-items: flex-end;
  gap: 8px;
}

.bubble-row.mine {
  justify-content: flex-end;
}

.bubble-row.mine .msg-avatar {
  order: 2;
}

.bubble-row.mine .bubble {
  order: 1;
  background: var(--accent-soft);
  border-color: var(--accent-soft-strong);
}

.msg-avatar {
  width: 34px;
  height: 34px;
}

.bubble {
  max-width: min(72%, 760px);
  border-radius: 16px;
  border: 1px solid var(--line-soft);
  background: var(--bg-soft);
  padding: 10px 12px;
  line-height: 1.5;
}

.bubble p {
  word-break: break-word;
}

.bubble small {
  display: block;
  color: var(--text-tertiary);
  margin-top: 3px;
  font-size: 0.78rem;
}

.quick-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.compose {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 8px;
  margin-top: 10px;
}

@media (max-width: 980px) {
  .chat-layout {
    grid-template-columns: 1fr;
    min-height: auto;
  }

  .chat-sidebar,
  .chat-main {
    min-height: auto;
  }

  .message-list {
    min-height: 360px;
  }
}
</style>
