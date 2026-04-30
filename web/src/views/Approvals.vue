<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { approveLeaveApi, pendingLeavesApi, rejectLeaveApi } from "../api/leaves";
import { teamMembersApi } from "../api/auth";

const auth = useAuthStore();
const router = useRouter();

const loading = ref(true);
const err = ref("");
const msg = ref("");
const items = ref([]);
const userMap = ref({});
const reviewingId = ref(null);

function applicantLabel(id) {
  return userMap.value[id]?.name || userMap.value[id]?.username || `用户#${id}`;
}

async function load() {
  loading.value = true;
  err.value = "";
  try {
    const [pendingRes, usersRes] = await Promise.all([pendingLeavesApi(), teamMembersApi()]);
    items.value = pendingRes.data;
    userMap.value = Object.fromEntries(usersRes.data.map((u) => [u.id, u]));
  } catch (e) {
    err.value = e?.response?.data?.detail || "加载待审批失败";
  } finally {
    loading.value = false;
  }
}

async function approve(item) {
  if (reviewingId.value) return;

  reviewingId.value = item.id;
  err.value = "";
  msg.value = "";
  try {
    await approveLeaveApi(item.id, "已通过");
    msg.value = `已通过申请 #${item.id}`;
    await load();
  } catch (e) {
    err.value = e?.response?.data?.detail || "审批失败";
  } finally {
    reviewingId.value = null;
  }
}

async function reject(item) {
  const comment = prompt("请输入驳回原因：");
  if (comment === null) return;

  reviewingId.value = item.id;
  err.value = "";
  msg.value = "";
  try {
    await rejectLeaveApi(item.id, comment);
    msg.value = `已驳回申请 #${item.id}`;
    await load();
  } catch (e) {
    err.value = e?.response?.data?.detail || "驳回失败";
  } finally {
    reviewingId.value = null;
  }
}

onMounted(async () => {
  try {
    if (!auth.me) await auth.fetchMe();

    if (!(auth.me.role === "leader" || auth.me.role === "admin")) {
      router.push("/");
      return;
    }

    await load();
  } catch {
    auth.logout();
    router.push("/login");
  }
});
</script>

<template>
  <main class="page-shell">
    <section class="page-wrap">
      <article class="panel">
        <header class="panel-head">
          <div>
            <h1 class="page-title">审批台</h1>
            <p class="page-subtitle">处理团队成员请假申请。</p>
          </div>
          <span class="badge warn">Pending {{ items.length }}</span>
        </header>

        <p v-if="msg" class="msg success" style="margin-bottom: 12px;">{{ msg }}</p>
        <p v-if="err" class="msg error" style="margin-bottom: 12px;">{{ err }}</p>

        <div class="table-shell" v-if="items.length">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>申请人</th>
                <th>类型</th>
                <th>日期</th>
                <th>天数</th>
                <th>理由</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.id">
                <td>{{ item.id }}</td>
                <td>{{ applicantLabel(item.applicant_id) }}</td>
                <td>{{ item.leave_type }}</td>
                <td>{{ item.start_date }} ~ {{ item.end_date }}</td>
                <td>{{ item.days }}</td>
                <td>{{ item.reason || '-' }}</td>
                <td>
                  <div class="row-actions">
                    <button class="secondary" :disabled="reviewingId === item.id" @click="approve(item)">
                      通过
                    </button>
                    <button class="danger" :disabled="reviewingId === item.id" @click="reject(item)">
                      驳回
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <p class="empty" v-else>{{ loading ? "正在加载待审批数据..." : "暂无待审批申请" }}</p>
      </article>
    </section>
  </main>
</template>
