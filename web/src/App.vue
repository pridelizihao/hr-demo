<!-- <script setup>
import HelloWorld from './components/HelloWorld.vue'
</script>

<template>
  <div>
    <a href="https://vite.dev" target="_blank">
      <img src="/vite.svg" class="logo" alt="Vite logo" />
    </a>
    <a href="https://vuejs.org/" target="_blank">
      <img src="./assets/vue.svg" class="logo vue" alt="Vue logo" />
    </a>
  </div>
  <HelloWorld msg="Vite + Vue" />
</template>

<style scoped>
.logo {
  height: 6em;
  padding: 1.5em;
  will-change: filter;
  transition: filter 300ms;
}
.logo:hover {
  filter: drop-shadow(0 0 2em #646cffaa);
}
.logo.vue:hover {
  filter: drop-shadow(0 0 2em #42b883aa);
}
</style> -->
<!-- <script setup>
import { ref, onMounted } from "vue";

const msg = ref("loading...");

onMounted(async () => {
  const res = await fetch("/api/hello");
  const data = await res.json();
  msg.value = data.message;
});
</script>

<template>
  <h1>{{ msg }}</h1>
</template> -->
<script setup>
import { useRoute } from "vue-router";
import { computed } from "vue";
import NavBar from "./components/NavBar.vue";
import ParticleBackground from "./components/ParticleBackground.vue";
import { useTheme } from "./composables/theme";

const route = useRoute();
const { isDark, toggleTheme } = useTheme();
const avoidMeSurprise = computed(() => route.path === "/");
</script>

<template>
  <div class="app-shell">
    <ParticleBackground />

    <div class="app-content">
      <NavBar v-if="route.path !== '/login'" />
      <router-view />
    </div>

    <button
      class="theme-toggle secondary"
      :class="{ 'theme-toggle--avoid-surprise': avoidMeSurprise }"
      type="button"
      :aria-label="isDark ? '切换亮色模式' : '切换暗色模式'"
      @click="toggleTheme"
    >
      {{ isDark ? "Light" : "Dark" }}
    </button>
  </div>
</template>

<style scoped>
.app-shell {
  position: relative;
  min-height: 100vh;
}

.app-content {
  position: relative;
  z-index: 1;
}

.theme-toggle {
  position: fixed;
  right: clamp(12px, 2vw, 20px);
  bottom: clamp(12px, 2vw, 20px);
  z-index: 12;
  width: auto;
  min-width: 80px;
}

.theme-toggle--avoid-surprise {
  bottom: clamp(88px, 12vh, 124px);
}
</style>
