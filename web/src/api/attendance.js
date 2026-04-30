import { http } from "./http";

export const attendanceTodayApi = () => http.get("/api/attendance/today");
export const attendanceCheckInApi = () => http.post("/api/attendance/check-in");
export const attendanceCheckOutApi = () => http.post("/api/attendance/check-out");
export const attendanceMyApi = (limit = 30) => http.get("/api/attendance/my", { params: { limit } });

export const attendanceOverviewApi = (day) =>
  http.get("/api/attendance/overview", { params: day ? { day } : {} });

export const attendanceRemindApi = (user_id, message) =>
  http.post("/api/attendance/remind", { user_id, message });
