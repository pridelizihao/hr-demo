<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useAuthStore } from "../stores/auth";
import { useRouter } from "vue-router";
import { surpriseApi, updateMeApi } from "../api/auth";

const auth = useAuthStore();
const router = useRouter();

const form = ref({ name: "", email: "", phone: "" });
const msg = ref("");
const saving = ref(false);

const surpriseVisible = ref(false);
const surpriseMessage = ref("");
const surpriseLoading = ref(false);

const roleLabel = computed(() => {
  const role = auth.me?.role;
  if (role === "admin") return "系统管理员";
  if (role === "leader") return "团队主管";
  if (role === "user") return "普通用户";
  return "未识别角色";
});

onMounted(async () => {
  try {
    if (!auth.me) await auth.fetchMe();
  } catch {
    auth.logout();
    router.push("/login");
  }
});

watch(
  () => auth.me,
  (me) => {
    if (!me) return;
    form.value = {
      name: me.name || "",
      email: me.email || "",
      phone: me.phone || "",
    };
  },
  { immediate: true }
);

async function saveMe() {
  if (!auth.me || saving.value) return;

  msg.value = "";
  saving.value = true;
  try {
    await updateMeApi({ ...form.value });
    await auth.fetchMe();
    msg.value = "保存成功";
  } catch {
    msg.value = "保存失败，请稍后重试";
  } finally {
    saving.value = false;
  }
}

async function triggerSurprise() {
  if (surpriseLoading.value) return;

  surpriseLoading.value = true;
  try {
    const res = await surpriseApi();
    surpriseMessage.value = res.data?.message || "今天也要保持好心情。";
  } catch {
    surpriseMessage.value = "惊喜开小差了，再点一次试试。";
  } finally {
    surpriseLoading.value = false;
    surpriseVisible.value = true;
  }
}

function closeSurprise() {
  surpriseVisible.value = false;
}
</script>

<template>
  <main class="page-shell">
    <section class="page-wrap">
      <article class="panel" v-if="auth.me">
        <header class="panel-head">
          <div>
            <h1 class="page-title">我的信息</h1>
            <p class="page-subtitle">管理个人资料、设置头像并快速跳转到当前角色可访问的模块。</p>
          </div>

          <span class="badge" :class="{ success: auth.me.role === 'user', warn: auth.me.role === 'leader' }">
            {{ roleLabel }}
          </span>
        </header>

        <div class="kv-grid">
          <div class="kv-item">
            <p class="kv-label">用户名</p>
            <p class="kv-value">{{ auth.me.username }}</p>
          </div>
          <div class="kv-item">
            <p class="kv-label">姓名</p>
            <p class="kv-value">{{ auth.me.name || "未填写" }}</p>
          </div>
          <div class="kv-item">
            <p class="kv-label">邮箱</p>
            <p class="kv-value">{{ auth.me.email || "未填写" }}</p>
          </div>
          <div class="kv-item">
            <p class="kv-label">电话</p>
            <p class="kv-value">{{ auth.me.phone || "未填写" }}</p>
          </div>
        </div>
      </article>

      <article class="panel" v-if="auth.me">
        <header class="panel-head">
          <div>
            <h2>编辑资料</h2>
            <p class="page-subtitle">变更会立即同步到当前账号。</p>
          </div>
        </header>

        <div class="form-grid">
          <div class="field">
            <label for="name">姓名</label>
            <input id="name" v-model="form.name" placeholder="请输入姓名" />
          </div>
          <div class="field">
            <label for="email">邮箱</label>
            <input id="email" v-model="form.email" type="email" placeholder="name@company.com" />
          </div>
          <div class="field full">
            <label for="phone">电话</label>
            <input id="phone" v-model="form.phone" placeholder="请输入联系电话" />
          </div>
        </div>

        <div class="actions" style="margin-top: 18px;">
          <button @click="saveMe" :disabled="saving">{{ saving ? "保存中..." : "保存资料" }}</button>
          <p v-if="msg" class="msg" :class="msg === '保存成功' ? 'success' : 'error'">{{ msg }}</p>
        </div>
      </article>

      <article class="panel" v-if="auth.me">
        <header class="panel-head">
          <div>
            <h2>快捷入口</h2>
            <p class="page-subtitle">根据当前权限展示可访问页面。</p>
          </div>
        </header>

        <div class="actions">
          <router-link to="/" class="pill-link">我的信息</router-link>
          <router-link to="/attendance" class="pill-link">签到打卡</router-link>
          <router-link to="/leaves" class="pill-link">我的请假</router-link>
          <router-link to="/chat" class="pill-link">团队对话</router-link>
          <router-link to="/notifications" class="pill-link">消息中心</router-link>
          <router-link v-if="auth.me.role === 'leader' || auth.me.role === 'admin'" to="/approvals" class="pill-link">
            待审批
          </router-link>
          <router-link v-if="auth.me.role === 'leader' || auth.me.role === 'admin'" to="/attendance/manage" class="pill-link">
            考勤管理
          </router-link>
          <router-link to="/team" class="pill-link">
            团队成员
          </router-link>
          <router-link v-if="auth.me.role === 'admin'" to="/admin/users" class="pill-link">用户管理</router-link>
          
        </div>
      </article>

      <article class="panel" v-else>
        <p class="empty">正在加载账号信息...</p>
      </article>
    </section>

    <button class="surprise-trigger" @click="triggerSurprise" :disabled="surpriseLoading">
      {{ surpriseLoading ? "..." : "🎁" }}
    </button>

    <Transition name="surprise-pop">
      <div v-if="surpriseVisible" class="surprise-overlay" @click.self="closeSurprise">
        <section class="surprise-card">
          <div class="burst burst-a"></div>
          <div class="burst burst-b"></div>
          <p class="surprise-tag">隐藏彩蛋已触发</p>
          <h3>Surprise</h3>
          <p class="surprise-text">{{ surpriseMessage }}</p>
          <button class="secondary" @click="closeSurprise">太棒了</button>
        </section>
      </div>
    </Transition>
  </main>
</template>

<style scoped>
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
  transition: transform var(--ease), border-color var(--ease), box-shadow var(--ease);
}

.pill-link:hover {
  color: var(--text-primary);
  transform: translateY(-1px);
  border-color: var(--line-mid);
  box-shadow: var(--shadow-sm);
}

.surprise-trigger {
  position: fixed;
  right: clamp(14px, 3vw, 28px);
  bottom: clamp(14px, 3vw, 28px);
  width: 58px;
  height: 58px;
  border-radius: 50%;
  font-size: 1.3rem;
  padding: 0;
  z-index: 2000;
  background: linear-gradient(135deg, #ff8a00 0%, #ff5167 100%);
  color: #fff;
  border: 2px solid rgba(255, 255, 255, 0.9);
  box-shadow: 0 14px 30px rgba(255, 81, 103, 0.34);
}

.surprise-trigger:hover:not(:disabled) {
  box-shadow: 0 18px 36px rgba(255, 81, 103, 0.4);
}

.surprise-overlay {
  position: fixed;
  inset: 0;
  background: rgba(10, 12, 16, 0.36);
  backdrop-filter: blur(3px);
  -webkit-backdrop-filter: blur(3px);
  display: grid;
  place-items: center;
  z-index: 30;
  padding: 18px;
}

.surprise-card {
  width: min(460px, 92vw);
  border-radius: 24px;
  background:
    radial-gradient(circle at 84% 12%, rgba(255, 255, 255, 0.4) 0%, transparent 35%),
    linear-gradient(145deg, #fff6ec 0%, #ffffff 100%);
  border: 1px solid rgba(255, 255, 255, 0.88);
  box-shadow: 0 24px 60px rgba(17, 18, 20, 0.2);
  padding: clamp(18px, 4vw, 28px);
  text-align: center;
  position: relative;
  overflow: hidden;
}

.surprise-tag {
  color: #ff5167;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  font-size: 0.75rem;
  margin-bottom: 8px;
}

.surprise-card h3 {
  font-size: clamp(1.7rem, 4vw, 2.2rem);
  letter-spacing: -0.03em;
}

.surprise-text {
  margin: 14px 0 20px;
  color: var(--text-secondary);
  font-size: 1.02rem;
  line-height: 1.55;
}

.burst {
  position: absolute;
  width: 130px;
  height: 130px;
  border-radius: 50%;
  pointer-events: none;
  filter: blur(1px);
}

.burst-a {
  background: radial-gradient(circle, rgba(255, 159, 10, 0.38) 0%, transparent 68%);
  top: -32px;
  left: -22px;
}

.burst-b {
  background: radial-gradient(circle, rgba(10, 132, 255, 0.28) 0%, transparent 68%);
  right: -24px;
  bottom: -36px;
}

.surprise-pop-enter-active {
  animation: fade-in 220ms ease-out;
}

.surprise-pop-leave-active {
  animation: fade-out 180ms ease-in;
}

.surprise-pop-enter-active .surprise-card {
  animation: card-bounce 480ms cubic-bezier(0.19, 1.12, 0.34, 1);
}

.surprise-pop-leave-active .surprise-card {
  animation: card-down 180ms ease-in forwards;
}

.surprise-inline {
  white-space: nowrap;
}

@keyframes fade-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes fade-out {
  from {
    opacity: 1;
  }
  to {
    opacity: 0;
  }
}

@keyframes card-bounce {
  0% {
    transform: translateY(20px) scale(0.75);
    opacity: 0;
  }
  70% {
    transform: translateY(-6px) scale(1.03);
    opacity: 1;
  }
  100% {
    transform: translateY(0) scale(1);
  }
}

@keyframes card-down {
  to {
    transform: translateY(12px) scale(0.95);
    opacity: 0;
  }
}

@media (max-width: 640px) {
  .pill-link {
    width: 100%;
  }
}
</style>
