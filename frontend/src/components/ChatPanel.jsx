import { useState } from "react";
import { ArrowUp, BrainCircuit, FileText, LoaderCircle } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function ChatPanel({
  conversation,
  messages,
  documents,
  loading,
  sending,
  selectedDocumentIds,
  onSelectedDocumentsChange,
  onSend,
  onOpenDocuments,
}) {
  const [question, setQuestion] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();
    const content = question.trim();
    if (!content || sending) return;
    setQuestion("");
    await onSend(content);
  };

  const toggleDocument = (documentId) => {
    const selected = selectedDocumentIds.includes(documentId);
    onSelectedDocumentsChange(
      selected
        ? selectedDocumentIds.filter((id) => id !== documentId)
        : [...selectedDocumentIds, documentId],
    );
  };

  return (
    <>
      <section className="chat-content" aria-live="polite">
        {loading ? (
          <div className="welcome-section">
            <LoaderCircle size={30} className="spinner" />
            <p>Loading conversation...</p>
          </div>
        ) : messages.length === 0 ? (
          <div className="welcome-section">
            <div className="welcome-icon">
              <BrainCircuit size={56} />
            </div>
            <h1>How can I help you today?</h1>
            <p>
              Ask questions about your company documents and get intelligent
              answers with source references.
            </p>
            {documents.length === 0 && (
              <button
                type="button"
                className="upload-document-btn"
                onClick={onOpenDocuments}
              >
                <FileText size={20} />
                Upload documents
              </button>
            )}
          </div>
        ) : (
          <div className="message-list">
            {conversation?.title && (
              <p className="conversation-title">{conversation.title}</p>
            )}
            {messages.map((message) => (
              <article
                className={`chat-message message-${message.role}`}
                key={message.id}
              >
                <div className="message-content">
                  {message.role === "assistant" ? (
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {message.content}
                    </ReactMarkdown>
                  ) : (
                    <p>{message.content}</p>
                  )}
                  {message.source_references?.length > 0 && (
                    <div className="source-list">
                      <strong>Sources</strong>
                      {message.source_references.map((source, index) => (
                        <span
                          className="source-reference"
                          key={`${source.document_id}-${source.chunk_index}-${index}`}
                        >
                          <FileText size={14} />
                          {source.filename}
                          {source.page_number
                            ? ` · page ${source.page_number}`
                            : ""}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </article>
            ))}
            {sending && (
              <div className="assistant-thinking">
                <LoaderCircle size={17} className="spinner" />
                Searching your documents...
              </div>
            )}
          </div>
        )}
      </section>

      <form className="chat-input-section" onSubmit={handleSubmit}>
        {documents.length > 0 && (
          <details className="document-scope">
            <summary>
              Search in documents
              <span>
                {selectedDocumentIds.length
                  ? `${selectedDocumentIds.length} selected`
                  : "All documents"}
              </span>
            </summary>
            <fieldset>
              <legend>
                Leave all unchecked to search all your completed documents.
              </legend>
              {documents
                .filter((document) => document.processing_status === "completed")
                .map((document) => (
                  <label key={document.id}>
                    <input
                      type="checkbox"
                      checked={selectedDocumentIds.includes(document.id)}
                      onChange={() => toggleDocument(document.id)}
                    />
                    <span>{document.original_filename}</span>
                  </label>
                ))}
            </fieldset>
          </details>
        )}
        <div className="chat-input-wrapper">
          <textarea
            placeholder="Ask anything about your documents..."
            rows={1}
            maxLength={10000}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            disabled={sending || loading}
            aria-label="Message"
          />
          <button
            type="submit"
            className="send-message-btn"
            aria-label="Send message"
            disabled={!question.trim() || sending || loading}
          >
            {sending ? (
              <LoaderCircle size={20} className="spinner" />
            ) : (
              <ArrowUp size={22} />
            )}
          </button>
        </div>
        <p className="chat-disclaimer">
          AI-powered answers grounded in your documents. Press Enter to send.
        </p>
      </form>
    </>
  );
}
