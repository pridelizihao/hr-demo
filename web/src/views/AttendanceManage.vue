<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { attendanceOverviewApi, attendanceRemindApi } from "../api/attendance";
import { resolveAvatar } from "../utils/avatar";

const auth = useAuthStore();
const router = useRouter();

const day = ref(new Date().toISOString().slice(0, 10));
const loading = ref(true);
const remindingId = ref(null);
const err = ref("");
const msg = ref("");
const rows = ref([]);

function avatarFor(row) {
  return resolveAvatar(row.avatar, row.username);
}

async function load() {
  loading.value = true;
  err.value = "";
  try {
    const res = await attendanceOverviewApi(day.value);
    rows.value = res.data;
  } catch (e) {
    err.value = e?.response?.data?.detail || "加载考勤信息失败";
  } finally {
    loading.value = false;
  }
}

async function remind(row) {
  if (remindingId.value) return;
  remindingId.value = row.user_id;
  err.value = "";
  msg.value = "";
  try {
    await attendanceRemindApi(row.user_id, "请及时完成今日签到与签退。")
    msg.value = `已提醒 ${row.name || row.username}`;
  } catch (e) {
    err.value = e?.response?.data?.detail || "提醒失败";
  } finally {
    remindingId.value = null;
  }
}

onMounted(async () => {
  try {
    if (!auth.me) await auth.fetchMe();
    if (!(auth.me.role === "leader" || auth.me.role === "admin")) {
      router.push("/");
      return;
    }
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
            <h1 class="page-title">考勤管理</h1>
            <p class="page-subtitle">查看团队签到状态并提醒未完成成员。</p>
          </div>
          <span class="badge warn">Leader/Admin</span>
        </header>

        <div class="actions" style="margin-bottom: 12px;">
          <input type="date" v-model="day" style="max-width: 200px;" />
          <button class="secondary" @click="load">刷新</button>
        </div>

        <p v-if="msg" class="msg success" style="margin-bottom: 10px;">{{ msg }}</p>
        <p v-if="err" class="msg error" style="margin-bottom: 10px;">{{ err }}</p>

        <div class="table-shell" v-if="rows.length">
          <table>
            <thead>
              <tr>
                <th>头像</th>
                <th>姓名</th>
                <th>用户名</th>
                <th>团队</th>
                <th>签到</th>
                <th>签退</th>
                <th>状态</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in rows" :key="r.user_id">
                <td>
                  <img class="member-avatar" :src="avatarFor(r)" :alt="`${r.username} avatar`" />
                </td>
                <td>
                  <div class="name-cell">
                    <span>{{ r.name || "-" }}</span>
                  </div>
                </td>
                <td>{{ r.username }}</td>
                <td>{{ r.team_id ?? "-" }}</td>
                <td>{{ r.check_in_at || "-" }}</td>
                <td>{{ r.check_out_at || "-" }}</td>
                <td>
                  <span class="badge" :class="r.completed ? 'success' : 'warn'">
                    {{ r.completed ? "完成" : "未完成" }}
                  </span>
                </td>
                <td>
                  <button
                    class="secondary"
                    :disabled="r.completed || remindingId === r.user_id"
                    @click="remind(r)"
                  >
                    {{ remindingId === r.user_id ? "提醒中..." : "提醒" }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <p class="empty" v-else>{{ loading ? "加载中..." : "暂无数据" }}</p>
      </article>
    </section>
  </main>
</template>

<style scoped>
.member-avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid var(--line-soft);
  background: #fff;
}

.name-cell {
  display: inline-flex;
  align-items: center;
}
</style>
