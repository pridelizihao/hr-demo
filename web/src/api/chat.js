import { http } from "./http";

export const chatContactsApi = () => http.get("/api/chat/contacts");
export const chatStartConversationApi = (target_user_id) => http.post("/api/chat/conversations", { target_user_id });
export const chatConversationsApi = () => http.get("/api/chat/conversations");
export const chatMessagesApi = (conversationId) => http.get(`/api/chat/conversations/${conversationId}/messages`);
export const chatSendApi = (conversationId, content) =>
  http.post(`/api/chat/conversations/${conversationId}/messages`, { content });
export const chatReadApi = (conversationId) => http.post(`/api/chat/conversations/${conversationId}/read`);
