<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { cancelLeaveApi, createLeaveApi, myLeavesApi, pendingLeavesApi } from "../api/leaves";

const auth = useAuthStore();
const router = useRouter();

const loading = ref(false);
const creating = ref(false);
const msg = ref("");
const err = ref("");
const pendingCount = ref(0);

const statusFilter = ref("");
const leaves = ref([]);

const form = ref({
  leave_type: "annual",
  start_date: "",
  end_date: "",
  days: 1,
  reason: "",
});
const leaveTypeOpen = ref(false);

const leaveTypeOptions = [
  { label: "annual", value: "annual" },
  { label: "sick", value: "sick" },
  { label: "personal", value: "personal" },
  { label: "other", value: "other" },
];

const canSeeApprovals = computed(() => auth.me?.role === "leader" || auth.me?.role === "admin");

function selectLeaveType(value) {
  form.value.leave_type = value;
  leaveTypeOpen.value = false;
}

function onDocClick(e) {
  const target = e.target;
  if (!(target instanceof HTMLElement)) return;
  if (!target.closest(".leave-type-picker")) leaveTypeOpen.value = false;
}

async function loadLeaves() {
  loading.value = true;
  err.value = "";
  try {
    const res = await myLeavesApi(statusFilter.value || undefined);
    leaves.value = res.data;

    if (canSeeApprovals.value) {
      const pendingRes = await pendingLeavesApi();
      pendingCount.value = pendingRes.data.length;
    }
  } catch (e) {
    err.value = e?.response?.data?.detail || "加载请假数据失败";
  } finally {
    loading.value = false;
  }
}

async function createLeave() {
  if (creating.value) return;

  creating.value = true;
  msg.value = "";
  err.value = "";
  try {
    await createLeaveApi({ ...form.value });
    msg.value = "提交成功，等待主管审批";
    form.value.end_date = form.value.start_date;
    form.value.days = 1;
    form.value.reason = "";
    await loadLeaves();
  } catch (e) {
    err.value = e?.response?.data?.detail || "提交失败";
  } finally {
    creating.value = false;
  }
}

async function cancelLeave(item) {
  if (!confirm("确认撤回这条请假申请吗？")) return;

  err.value = "";
  msg.value = "";
  try {
    await cancelLeaveApi(item.id);
    msg.value = "已撤回";
    await loadLeaves();
  } catch (e) {
    err.value = e?.response?.data?.detail || "撤回失败";
  }
}

onMounted(async () => {
  document.addEventListener("click", onDocClick);
  try {
    if (!auth.me) await auth.fetchMe();
  } catch {
    auth.logout();
    router.push("/login");
    return;
  }
  await loadLeaves();
});

onBeforeUnmount(() => {
  document.removeEventListener("click", onDocClick);
});
</script>

<template>
  <main class="page-shell">
    <section class="page-wrap">
      <article class="panel">
        <header class="panel-head">
          <div>
            <h1 class="page-title">请假申请</h1>
            <p class="page-subtitle">提交请假申请并跟踪审批状态。</p>
          </div>
          <span class="badge">My Leaves</span>
        </header>

        <div class="stats-grid">
          <div class="kv-item">
            <p class="kv-label">我的申请数</p>
            <p class="kv-value">{{ leaves.length }}</p>
          </div>
          <div class="kv-item" v-if="canSeeApprovals">
            <p class="kv-label">待我审批</p>
            <p class="kv-value">{{ pendingCount }}</p>
          </div>
        </div>

        <p v-if="msg" class="msg success" style="margin-top: 12px;">{{ msg }}</p>
        <p v-if="err" class="msg error" style="margin-top: 12px;">{{ err }}</p>
      </article>

      <article class="panel">
        <header class="panel-head">
          <div>
            <h2>新建请假单</h2>
            <p class="page-subtitle">请确保天数和日期范围一致。</p>
          </div>
        </header>

        <div class="form-grid">
          <div class="field">
            <label>请假类型</label>
            <div class="leave-type-picker">
              <button type="button" class="picker-trigger" @click.stop="leaveTypeOpen = !leaveTypeOpen">
                <span>{{ form.leave_type }}</span>
                <span class="picker-arrow" :class="{ open: leaveTypeOpen }">⌄</span>
              </button>

              <Transition name="picker-pop">
                <div v-if="leaveTypeOpen" class="picker-menu" @click.stop>
                  <button
                    v-for="item in leaveTypeOptions"
                    :key="item.value"
                    type="button"
                    class="picker-item"
                    :class="{ active: form.leave_type === item.value }"
                    @click="selectLeaveType(item.value)"
                  >
                    {{ item.label }}
                  </button>
                </div>
              </Transition>
            </div>
          </div>
          <div class="field">
            <label>开始日期</label>
            <input v-model="form.start_date" type="date" />
          </div>
          <div class="field">
            <label>结束日期</label>
            <input v-model="form.end_date" type="date" />
          </div>
          <div class="field">
            <label>天数</label>
            <input v-model.number="form.days" type="number" min="0.5" step="0.5" />
          </div>
          <div class="field full">
            <label>原因</label>
            <textarea v-model="form.reason" rows="3" placeholder="请输入请假原因（可选）"></textarea>
          </div>
        </div>

        <div class="actions" style="margin-top: 16px;">
          <button :disabled="creating || !form.start_date || !form.end_date" @click="createLeave">
            {{ creating ? "提交中..." : "提交申请" }}
          </button>
        </div>
      </article>

      <article class="panel">
        <header class="panel-head">
          <div>
            <h2>我的请假记录</h2>
            <p class="page-subtitle">支持按状态筛选。</p>
          </div>
          <select class="filter" v-model="statusFilter" @change="loadLeaves">
            <option value="">全部</option>
            <option value="pending">pending</option>
            <option value="approved">approved</option>
            <option value="rejected">rejected</option>
            <option value="cancelled">cancelled</option>
          </select>
        </header>

        <div class="table-shell" v-if="leaves.length">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>类型</th>
                <th>日期</th>
                <th>天数</th>
                <th>状态</th>
                <th>备注</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in leaves" :key="item.id">
                <td>{{ item.id }}</td>
                <td>{{ item.leave_type }}</td>
                <td>{{ item.start_date }} ~ {{ item.end_date }}</td>
                <td>{{ item.days }}</td>
                <td>
                  <span class="badge" :class="{
                    warn: item.status === 'pending',
                    success: item.status === 'approved',
                    danger: item.status === 'rejected',
                  }">
                    {{ item.status }}
                  </span>
                </td>
                <td>{{ item.review_comment || '-' }}</td>
                <td>
                  <button
                    v-if="item.status === 'pending'"
                    class="secondary"
                    @click="cancelLeave(item)"
                  >
                    撤回
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="empty" v-else>{{ loading ? "正在加载..." : "暂无请假记录" }}</p>
      </article>
    </section>
  </main>
</template>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.filter {
  width: 180px;
}

.leave-type-picker {
  position: relative;
}

.picker-trigger {
  width: 100%;
  border-radius: var(--radius-md);
  border: 1px solid var(--line-soft);
  background: var(--bg-solid);
  color: var(--text-primary);
  padding: 11px 14px;
  box-shadow: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.picker-trigger:hover {
  transform: none;
  border-color: var(--line-mid);
  background: var(--bg-solid);
  box-shadow: none;
}

.picker-arrow {
  font-size: 1.2rem;
  line-height: 1;
  color: var(--text-secondary);
  transition: transform var(--ease);
}

.picker-arrow.open {
  transform: rotate(180deg);
}

.picker-menu {
  position: absolute;
  top: calc(100% + 8px);
  left: 0;
  right: 0;
  z-index: 20;
  background: #fff;
  border-radius: 14px;
  border: 1px solid var(--line-soft);
  box-shadow: var(--shadow-md);
  overflow: hidden;
  padding: 6px;
  display: grid;
  gap: 4px;
}

.picker-item {
  width: 100%;
  text-align: left;
  background: transparent;
  color: var(--text-primary);
  border-radius: 10px;
  padding: 8px 10px;
  box-shadow: none;
}

.picker-item:hover {
  transform: none;
  background: rgba(17, 18, 20, 0.06);
  box-shadow: none;
}

.picker-item.active {
  background: rgba(10, 132, 255, 0.12);
  color: var(--accent);
}

.picker-pop-enter-active,
.picker-pop-leave-active {
  transition: opacity 160ms ease, transform 160ms ease;
}

.picker-pop-enter-from,
.picker-pop-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

@media (max-width: 640px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .filter {
    width: 100%;
  }
}
</style>
