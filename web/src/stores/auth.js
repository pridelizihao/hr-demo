import { defineStore } from "pinia";
import { loginApi, meApi } from "../api/auth";

export const useAuthStore = defineStore("auth", {
  state: () => ({
    me: null,
  }),
  actions: {
    async login(username, password) {
      const res = await loginApi(username, password);
      localStorage.setItem("token", res.data.access_token);
      await this.fetchMe();
    },
    async fetchMe() {
      const res = await meApi();
      this.me = res.data;
    },
    logout() {
      localStorage.removeItem("token");
      this.me = null;
    },
  },
});
