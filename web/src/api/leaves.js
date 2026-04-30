import { http } from "./http";

export const createLeaveApi = (payload) => http.post("/api/leaves", payload);
export const myLeavesApi = (status) => http.get("/api/leaves/my", { params: status ? { status } : {} });
export const cancelLeaveApi = (id) => http.post(`/api/leaves/${id}/cancel`);

export const pendingLeavesApi = () => http.get("/api/leaves/pending");
export const approveLeaveApi = (id, comment) => http.post(`/api/leaves/${id}/approve`, { comment });
export const rejectLeaveApi = (id, comment) => http.post(`/api/leaves/${id}/reject`, { comment });
