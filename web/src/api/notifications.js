import { http } from "./http";

export const listNotificationsApi = (params = {}) => http.get("/api/notifications", { params });

export const readNotificationApi = (id) => http.post(`/api/notifications/${id}/read`);

export const readAllNotificationsApi = () => http.post("/api/notifications/read-all");

export const sendNotificationApi = (payload) => http.post("/api/notifications/send", payload);
