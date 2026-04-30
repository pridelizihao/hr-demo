import { http } from "./http";

export const loginApi = (username, password) =>
  http.post("/api/auth/login", { username, password });

export const meApi = () => http.get("/api/me");

export const teamMembersApi = () => http.get("/api/team/members");


export const listUsersApi = () => http.get("/api/users");
export const createUserApi = (payload) => http.post("/api/users", payload);
export const updateUserApi = (id, payload) => http.patch(`/api/users/${id}`, payload);
export const deleteUserApi = (id) => http.delete(`/api/users/${id}`);


export const updateMeApi = (payload) => http.patch("/api/me", payload);

export const surpriseApi = () => http.get("/api/surprise");


