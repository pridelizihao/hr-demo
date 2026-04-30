<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { teamMembersApi } from "../api/auth";
import { resolveAvatar } from "../utils/avatar";

const auth = useAuthStore();
const router = useRouter();
const members = ref([]);
const err = ref("");
const loading = ref(true);

function avatarFor(member) {
  return resolveAvatar(member.avatar, member.username);
}

onMounted(async () => {
  err.value = "";
  loading.value = true;

  try {
    if (!auth.me) await auth.fetchMe();

    const res = await teamMembersApi();
    members.value = res.data;
  } catch {
    err.value = "加载团队成员失败，请确认权限与服务状态";
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <main class="page-shell">
    <section class="page-wrap">
      <article class="panel">
        <header class="panel-head">
          <div>
            <h1 class="page-title">团队成员</h1>
            <p class="page-subtitle">查看你所在团队的成员信息；管理员可查看全员。</p>
          </div>
          <span class="badge warn">Team Scope</span>
        </header>

        <p v-if="err" class="msg error" style="margin-bottom: 14px;">{{ err }}</p>

        <div class="table-shell" v-if="members.length">
          <table>
            <thead>
              <tr>
                <th>头像</th>
                <th>ID</th>
                <th>用户名</th>
                <th>姓名</th>
                <th>角色</th>
                <th>团队</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="m in members" :key="m.id">
                <td>
                  <img class="member-avatar" :src="avatarFor(m)" :alt="`${m.username} avatar`" />
                </td>
                <td>{{ m.id }}</td>
                <td>{{ m.username }}</td>
                <td>{{ m.name || "-" }}</td>
                <td>
                  <span class="badge" :class="{ warn: m.role === 'leader', danger: m.role === 'admin', success: m.role === 'user' }">
                    {{ m.role }}
                  </span>
                </td>
                <td>{{ m.team_id ?? "-" }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <p class="empty" v-else>{{ loading ? "正在加载成员数据..." : "暂无成员数据" }}</p>

        <div class="actions" style="margin-top: 18px;">
          <router-link to="/" class="pill-link">返回我的信息</router-link>
        </div>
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

.pill-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 999px;
  padding: 10px 16px;
  border: 1px solid var(--line-soft);
  background: var(--bg-solid);
  color: var(--text-primary);
  font-weight: 600;
}

.pill-link:hover {
  color: var(--text-primary);
  border-color: var(--line-mid);
}
</style>
