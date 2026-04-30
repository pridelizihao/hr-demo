<script setup>
import { onMounted, ref } from "vue";
import { useAuthStore } from "../stores/auth";
import { useRouter } from "vue-router";
import { listUsersApi, createUserApi, updateUserApi, deleteUserApi } from "../api/auth";
import { resolveAvatar } from "../utils/avatar";

const auth = useAuthStore();
const router = useRouter();

const users = ref([]);
const err = ref("");
const loading = ref(true);
const creating = ref(false);
const rowSavingId = ref(null);
const roleOptions = ["user", "leader", "admin"];

function avatarFor(user) {
  return resolveAvatar(user.avatar, user.username);
}

const form = ref({
  username: "",
  password: "123456",
  role: "user",
  team_id: 1,
  manager_id: null,
  name: "",
});

async function load() {
  const res = await listUsersApi();
  users.value = res.data;
}

onMounted(async () => {
  err.value = "";
  loading.value = true;
  try {
    if (!auth.me) await auth.fetchMe();
    if (auth.me.role !== "admin") {
      router.push("/");
      return;
    }
    await load();
  } catch {
    err.value = "加载失败，请确认权限或后端服务状态";
  } finally {
    loading.value = false;
  }
});

async function createUser() {
  if (!form.value.username || creating.value) return;

  err.value = "";
  creating.value = true;
  try {
    const payload = { ...form.value };
    if (payload.team_id === "" || payload.team_id === null) payload.team_id = null;
    await createUserApi(payload);
    form.value.username = "";
    form.value.name = "";
    form.value.password = "123456";
    form.value.role = "user";
    form.value.team_id = 1;
    form.value.manager_id = null;
    await load();
  } catch (e) {
    err.value = e?.response?.data?.detail || "创建失败，用户名可能重复";
  } finally {
    creating.value = false;
  }
}

async function saveRow(u) {
  if (rowSavingId.value === u.id) return;

  err.value = "";
  rowSavingId.value = u.id;
  try {
    const payload = {
      role: u.role,
      team_id: u.team_id === "" ? null : u.team_id,
      manager_id: u.manager_id === "" ? null : u.manager_id,
      name: u.name,
    };
    await updateUserApi(u.id, payload);
    await load();
  } catch (e) {
    const detail = e?.response?.data?.detail;
    err.value = detail ? `保存失败（用户：${u.username}）：${detail}` : `保存失败（用户：${u.username}）`;
  } finally {
    rowSavingId.value = null;
  }
}

async function removeRow(u) {
  if (!confirm(`确认删除 ${u.username} ?`)) return;

  err.value = "";
  try {
    await deleteUserApi(u.id);
    await load();
  } catch (e) {
    const detail = e?.response?.data?.detail;
    err.value = detail ? `删除失败（用户：${u.username}）：${detail}` : `删除失败（用户：${u.username}）`;
  }
}
</script>

<template>
  <main class="page-shell">
    <section class="page-wrap">
      <article class="panel">
        <header class="panel-head">
          <div>
            <h1 class="page-title">用户管理</h1>
            <p class="page-subtitle">管理员可新增用户、调整角色及团队归属，所有操作实时生效。</p>
          </div>
          <span class="badge danger">Admin Only</span>
        </header>

        <p v-if="err" class="msg error" style="margin-bottom: 14px;">{{ err }}</p>

        <div class="stack">
          <section class="panel section-panel">
            <header class="toolbar">
              <h2>新增用户</h2>
              <span class="badge">默认密码 123456</span>
            </header>

            <div class="form-grid">
              <div class="field">
                <label for="create-username">用户名</label>
                <input id="create-username" v-model="form.username" placeholder="请输入用户名" />
              </div>
              <div class="field">
                <label for="create-password">密码</label>
                <input id="create-password" v-model="form.password" placeholder="请输入初始密码" />
              </div>
              <div class="field">
                <label for="create-name">姓名</label>
                <input id="create-name" v-model="form.name" placeholder="请输入姓名" />
              </div>
              <div class="field">
                <label for="create-role">角色</label>
                <div id="create-role" class="role-picker">
                  <button
                    v-for="r in roleOptions"
                    :key="`create-${r}`"
                    type="button"
                    class="role-chip"
                    :class="{ active: form.role === r }"
                    @click="form.role = r"
                  >
                    {{ r }}
                  </button>
                </div>
              </div>
              <div class="field full">
                <label for="create-team">团队 ID（可空）</label>
                <input id="create-team" v-model.number="form.team_id" placeholder="例如：1" />
              </div>
              <div class="field full">
                <label for="create-manager">直属主管 ID（可空）</label>
                <input id="create-manager" v-model.number="form.manager_id" placeholder="例如：2" />
              </div>
            </div>

            <div class="actions" style="margin-top: 18px;">
              <button @click="createUser" :disabled="!form.username || creating">
                {{ creating ? "创建中..." : "创建用户" }}
              </button>
            </div>
          </section>

          <section class="panel section-panel">
            <header class="toolbar">
              <h2>用户列表</h2>
              <span class="badge warn">可直接编辑后保存</span>
            </header>

            <div class="table-shell" v-if="users.length">
              <table>
                <thead>
                  <tr>
                    <th>头像</th>
                    <th>ID</th>
                    <th>用户名</th>
                    <th>姓名</th>
                    <th>角色</th>
                    <th>团队</th>
                    <th>直属主管</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="u in users" :key="u.id">
                    <td>
                      <img class="user-avatar" :src="avatarFor(u)" :alt="`${u.username} avatar`" />
                    </td>
                    <td>{{ u.id }}</td>
                    <td>{{ u.username }}</td>
                    <td><input v-model="u.name" placeholder="姓名" /></td>
                    <td>
                      <div class="role-picker compact">
                        <button
                          v-for="r in roleOptions"
                          :key="`${u.id}-${r}`"
                          type="button"
                          class="role-chip"
                          :class="{ active: u.role === r }"
                          @click="u.role = r"
                        >
                          {{ r }}
                        </button>
                      </div>
                    </td>
                    <td><input v-model.number="u.team_id" placeholder="team_id" /></td>
                    <td><input v-model.number="u.manager_id" placeholder="manager_id" /></td>
                    <td>
                      <div class="row-actions">
                        <button class="secondary" @click="saveRow(u)" :disabled="rowSavingId === u.id">
                          {{ rowSavingId === u.id ? "保存中..." : "保存" }}
                        </button>
                        <button class="danger" @click="removeRow(u)" :disabled="u.username === 'admin1'">删除</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p class="empty" v-else>{{ loading ? "正在加载用户数据..." : "暂无用户数据" }}</p>

            <div class="actions" style="margin-top: 18px;">
              <router-link to="/" class="pill-link">返回我的信息</router-link>
            </div>
          </section>
        </div>
      </article>
    </section>
  </main>
</template>

<style scoped>
.section-panel {
  padding: 18px;
  border-radius: 18px;
  border: 1px solid var(--line-soft);
  background: var(--bg-layer);
}

.user-avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid var(--line-soft);
  background: var(--bg-solid);
}

.table-shell {
  border: 1px solid var(--line-soft);
  border-radius: 18px;
  overflow: hidden;
  background: var(--bg-solid);
}

thead tr {
  background: var(--bg-soft);
}

tbody tr {
  transition: background var(--ease);
}

tbody tr:hover {
  background: var(--accent-soft-weak);
}

td {
  vertical-align: middle;
}

.row-actions {
  display: flex;
  gap: 10px;
}

.row-actions .secondary,
.row-actions .danger {
  min-width: 88px;
}

.role-picker {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.role-picker.compact {
  gap: 4px;
  flex-wrap: nowrap;
  overflow-x: auto;
  scrollbar-width: none;
}

.role-picker.compact::-webkit-scrollbar {
  display: none;
}

.role-chip {
  padding: 8px 12px;
  border-radius: 999px;
  border: 1px solid var(--line-mid);
  background: var(--bg-solid);
  color: var(--text-secondary);
  box-shadow: none;
  min-width: 72px;
  text-align: center;
}

.role-chip:hover {
  transform: none;
  background: var(--hover-plain);
  color: var(--text-primary);
  box-shadow: none;
}

.role-chip.active {
  border-color: var(--accent-soft-strong);
  background: var(--accent-soft);
  color: var(--accent);
}

.role-picker.compact .role-chip {
  min-width: 0;
  padding: 6px 10px;
  font-size: 0.86rem;
  white-space: nowrap;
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

@media (max-width: 1080px) {
  .row-actions {
    flex-direction: column;
  }
}
</style>
