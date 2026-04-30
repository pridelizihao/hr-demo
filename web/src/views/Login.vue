<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";

const username = ref("");
const password = ref("");
const err = ref("");
const loading = ref(false);

const router = useRouter();
const auth = useAuthStore();

async function onLogin() {
  if (!username.value || !password.value) {
    err.value = "请输入用户名和密码";
    return;
  }

  err.value = "";
  loading.value = true;

  try {
    await auth.login(username.value, password.value);
    router.push("/");
  } catch {
    err.value = "登录失败，请检查账号密码";
  } finally {
    loading.value = false;
  }
}

function fillDemo(user) {
  username.value = user;
  password.value = "123456";
  err.value = "";
}
</script>

<template>
  <main class="page-shell login-shell">
    <section class="page-wrap narrow">
      <article class="panel login-panel">
        <header class="panel-head login-head">
          <div>
            <p class="eyebrow">HR DEMO</p>
            <h1 class="page-title">欢迎回来</h1>
            <p class="page-subtitle">使用您的企业账号登录，继续处理团队与用户管理工作流。</p>
          </div>
          <span class="badge">Secure Sign-in</span>
        </header>

        <form class="stack" @submit.prevent="onLogin">
          <div class="field">
            <label for="username">用户名</label>
            <input
              id="username"
              v-model="username"
              autocomplete="username"
              placeholder="请输入用户名"
              :disabled="loading"
            />
          </div>

          <div class="field">
            <label for="password">密码</label>
            <input
              id="password"
              v-model="password"
              type="password"
              autocomplete="current-password"
              placeholder="请输入密码"
              :disabled="loading"
            />
          </div>

          <button type="submit" :disabled="loading">{{ loading ? "登录中..." : "登录" }}</button>

          <p v-if="err" class="msg error">{{ err }}</p>
        </form>

        <section class="demo-zone">
          <div class="toolbar">
            <h3>快速体验账号</h3>
            <span class="badge warn">默认密码 123456</span>
          </div>

          <div class="demo-grid">
            <button class="secondary demo-btn" type="button" @click="fillDemo('user1')">
              <span>普通用户</span>
              <strong>user1</strong>
            </button>
            <button class="secondary demo-btn" type="button" @click="fillDemo('leader1')">
              <span>团队主管</span>
              <strong>leader1</strong>
            </button>
            <button class="secondary demo-btn" type="button" @click="fillDemo('admin1')">
              <span>系统管理员</span>
              <strong>admin1</strong>
            </button>
          </div>
        </section>
      </article>
    </section>
  </main>
</template>

<style scoped>
.login-shell {
  display: flex;
  align-items: center;
}

.page-wrap {
  position: relative;
  z-index: 1;
}

.login-panel {
  display: grid;
  gap: 26px;
}

.login-head {
  margin-bottom: 0;
}

.eyebrow {
  color: var(--text-secondary);
  letter-spacing: 0.12em;
  font-size: 0.78rem;
  font-weight: 700;
  margin-bottom: 10px;
}

.demo-zone {
  border-top: 1px solid var(--line-soft);
  padding-top: 18px;
}

.demo-zone h3 {
  font-size: 1rem;
  letter-spacing: -0.01em;
}

.demo-grid {
  display: grid;
  gap: 10px;
}

.demo-btn {
  width: 100%;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
}

.demo-btn span {
  color: var(--text-secondary);
  font-size: 0.9rem;
}

.demo-btn strong {
  font-weight: 700;
  color: var(--text-primary);
}

@media (max-width: 560px) {
  .login-panel {
    gap: 20px;
  }

  .demo-btn {
    display: grid;
    gap: 2px;
    justify-content: flex-start;
  }
}
</style>
