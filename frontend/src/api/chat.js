import api from "./axios";

export const getConversations = async (offset = 0, limit = 100) => {
  const response = await api.get("/chat/conversations", {
    params: { offset, limit },
  });
  return response.data;
};

export const createConversation = async (title) => {
  const response = await api.post("/chat/conversations", { title });
  return response.data;
};

export const getConversation = async (conversationId) => {
  const response = await api.get(`/chat/conversations/${conversationId}`);
  return response.data;
};

export const deleteConversation = async (conversationId) => {
  const response = await api.delete(`/chat/conversations/${conversationId}`);
  return response.data;
};

export const sendMessage = async (conversationId, content, documentIds = []) => {
  const response = await api.post(
    `/chat/conversations/${conversationId}/messages`,
    {
      content,
      ...(documentIds.length > 0 ? { document_ids: documentIds } : {}),
    },
  );
  return response.data;
};
