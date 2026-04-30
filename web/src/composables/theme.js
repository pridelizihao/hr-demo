import { computed, ref } from "vue";

const STORAGE_KEY = "hr-demo-theme";
const THEME_LIGHT = "light";
const THEME_DARK = "dark";

const theme = ref(resolveInitialTheme());

function resolveInitialTheme() {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved === THEME_LIGHT || saved === THEME_DARK) return saved;

  if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    return THEME_DARK;
  }
  return THEME_LIGHT;
}

function applyTheme(nextTheme) {
  document.documentElement.setAttribute("data-theme", nextTheme);
  localStorage.setItem(STORAGE_KEY, nextTheme);
}

applyTheme(theme.value);

function setTheme(nextTheme) {
  if (nextTheme !== THEME_LIGHT && nextTheme !== THEME_DARK) return;
  theme.value = nextTheme;
  applyTheme(nextTheme);
}

function toggleTheme() {
  setTheme(theme.value === THEME_DARK ? THEME_LIGHT : THEME_DARK);
}

export function useTheme() {
  return {
    theme,
    isDark: computed(() => theme.value === THEME_DARK),
    setTheme,
    toggleTheme,
  };
}
