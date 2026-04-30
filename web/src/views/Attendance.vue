<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import {
  attendanceTodayApi,
  attendanceCheckInApi,
  attendanceCheckOutApi,
  attendanceMyApi,
} from "../api/attendance";

const auth = useAuthStore();
const router = useRouter();

const loading = ref(true);
const actionLoading = ref(false);
const err = ref("");
const msg = ref("");
const today = ref({ day: "", checked_in: false, checked_out: false, record: null });
const records = ref([]);

async function load() {
  loading.value = true;
  err.value = "";
  try {
    const [todayRes, myRes] = await Promise.all([attendanceTodayApi(), attendanceMyApi(30)]);
    today.value = todayRes.data;
    records.value = myRes.data;
  } catch (e) {
    err.value = e?.response?.data?.detail || "加载考勤失败";
  } finally {
    loading.value = false;
  }
}

async function checkIn() {
  if (actionLoading.value) return;
  actionLoading.value = true;
  err.value = "";
  msg.value = "";
  try {
    await attendanceCheckInApi();
    msg.value = "签到成功";
    await load();
  } catch (e) {
    err.value = e?.response?.data?.detail || "签到失败";
  } finally {
    actionLoading.value = false;
  }
}

async function checkOut() {
  if (actionLoading.value) return;
  actionLoading.value = true;
  err.value = "";
  msg.value = "";
  try {
    await attendanceCheckOutApi();
    msg.value = "签退成功，今日考勤完成";
    await load();
  } catch (e) {
    err.value = e?.response?.data?.detail || "签退失败";
  } finally {
    actionLoading.value = false;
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
            <h1 class="page-title">签到打卡</h1>
            <p class="page-subtitle">每天一次签到 + 一次签退，完成当日考勤。</p>
          </div>
          <span class="badge" :class="today.checked_out ? 'success' : 'warn'">
            {{ today.checked_out ? "已完成" : "进行中" }}
          </span>
        </header>

        <div class="kv-grid">
          <div class="kv-item">
            <p class="kv-label">日期</p>
            <p class="kv-value">{{ today.day || "-" }}</p>
          </div>
          <div class="kv-item">
            <p class="kv-label">签到</p>
            <p class="kv-value">{{ today.checked_in ? "已签到" : "未签到" }}</p>
          </div>
          <div class="kv-item">
            <p class="kv-label">签退</p>
            <p class="kv-value">{{ today.checked_out ? "已签退" : "未签退" }}</p>
          </div>
        </div>

        <div class="actions" style="margin-top: 14px;">
          <button class="secondary" :disabled="today.checked_in || actionLoading" @click="checkIn">签到</button>
          <button :disabled="!today.checked_in || today.checked_out || actionLoading" @click="checkOut">签退</button>
        </div>

        <p v-if="msg" class="msg success" style="margin-top: 12px;">{{ msg }}</p>
        <p v-if="err" class="msg error" style="margin-top: 12px;">{{ err }}</p>
      </article>

      <article class="panel">
        <header class="panel-head">
          <div>
            <h2>我的考勤记录</h2>
            <p class="page-subtitle">最近 30 天记录。</p>
          </div>
        </header>

        <div class="table-shell" v-if="records.length">
          <table>
            <thead>
              <tr>
                <th>日期</th>
                <th>签到时间</th>
                <th>签退时间</th>
                <th>状态</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in records" :key="r.id">
                <td>{{ r.day }}</td>
                <td>{{ r.check_in_at || "-" }}</td>
                <td>{{ r.check_out_at || "-" }}</td>
                <td>
                  <span class="badge" :class="r.completed ? 'success' : 'warn'">
                    {{ r.completed ? "完成" : "未完成" }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="empty" v-else>{{ loading ? "加载中..." : "暂无考勤记录" }}</p>
      </article>
    </section>
  </main>
</template>
