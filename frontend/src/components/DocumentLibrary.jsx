import { useState } from "react";
import { FileText, LoaderCircle, RefreshCw, Trash2 } from "lucide-react";

import { deleteDocument } from "../api/documents";

const formatFileSize = (bytes) => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

const formatDate = (value) => new Date(value).toLocaleDateString();

export default function DocumentLibrary({
  documents,
  loading,
  onRefresh,
  onError,
}) {
  const [deletingId, setDeletingId] = useState(null);

  const handleDelete = async (document) => {
    if (!window.confirm(`Delete "${document.original_filename}"?`)) return;

    setDeletingId(document.id);
    onError("");
    try {
      await deleteDocument(document.id);
      await onRefresh();
    } catch (error) {
      onError(
        error.response?.data?.message ||
          "Unable to delete this document. Please try again.",
      );
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <section className="document-library" aria-labelledby="document-library-title">
      <div className="document-library-header">
        <div>
          <h2 id="document-library-title">Your documents</h2>
          <p>Documents in your private knowledge base.</p>
        </div>
        <button
          type="button"
          className="library-refresh-btn"
          onClick={onRefresh}
          disabled={loading}
          aria-label="Refresh documents"
        >
          {loading ? (
            <LoaderCircle size={18} className="spinner" />
          ) : (
            <RefreshCw size={18} />
          )}
        </button>
      </div>

      {loading ? (
        <p className="library-empty">Loading documents...</p>
      ) : documents.length === 0 ? (
        <p className="library-empty">No documents uploaded yet.</p>
      ) : (
        <div className="document-list">
          {documents.map((document) => (
            <article className="document-card" key={document.id}>
              <FileText size={23} aria-hidden="true" />
              <div className="document-card-details">
                <strong title={document.original_filename}>
                  {document.original_filename}
                </strong>
                <span>
                  {formatFileSize(document.file_size)} · {formatDate(document.created_at)}
                </span>
                <span className={`document-status status-${document.processing_status}`}>
                  {document.processing_status}
                  {document.total_chunks > 0
                    ? ` · ${document.total_chunks} chunks`
                    : ""}
                  {document.error_message ? ` · ${document.error_message}` : ""}
                </span>
              </div>
              <button
                type="button"
                className="document-delete-btn"
                onClick={() => handleDelete(document)}
                disabled={deletingId === document.id}
                aria-label={`Delete ${document.original_filename}`}
              >
                {deletingId === document.id ? (
                  <LoaderCircle size={18} className="spinner" />
                ) : (
                  <Trash2 size={18} />
                )}
              </button>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
