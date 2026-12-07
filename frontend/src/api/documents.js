import api from "./axios";

export const uploadDocument = async (file) => {
  const formData = new FormData();

  formData.append("file", file);

  const response = await api.post(
    "/documents/upload",
    formData
  );

  return response.data;
};

export const getDocuments = async (offset = 0, limit = 20) => {
  const response = await api.get("/documents/", {
    params: {
      offset,
      limit,
    },
  });

  return response.data;
};

export const getDocumentById = async (documentId) => {
  const response = await api.get(
    `/documents/${documentId}`
  );

  return response.data;
};

export const getDocumentStatus = async (documentId) => {
  const response = await api.get(
    `/documents/${documentId}/status`
  );

  return response.data;
};

export const deleteDocument = async (documentId) => {
  const response = await api.delete(
    `/documents/${documentId}`
  );

  return response.data;
};