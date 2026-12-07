import { useCallback, useEffect, useState } from "react";
import {
  BrainCircuit,
  Plus,
  Files,
  MessageSquare,
  LogOut,
  CircleUserRound,
  Menu,
  X,
  Trash2,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import {
  createConversation,
  deleteConversation,
  getConversation,
  getConversations,
  sendMessage,
} from "../api/chat";
import { getDocuments } from "../api/documents";
import ChatPanel from "../components/ChatPanel";
import DocumentLibrary from "../components/DocumentLibrary";
import DocumentUpload from "../components/DocumentUpload";
import { useAuth } from "../hooks/useAuth";

const errorMessage = (error, fallback) =>
  error.response?.data?.message || fallback;

export default function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [loggingOut, setLoggingOut] = useState(false);
  const [error, setError] = useState("");
  const [activeView, setActiveView] = useState("chat");
  const [documents, setDocuments] = useState([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [conversations, setConversations] = useState([]);
  const [activeConversation, setActiveConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [conversationLoading, setConversationLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [selectedDocumentIds, setSelectedDocumentIds] = useState([]);

  const refreshDocuments = useCallback(async () => {
    try {
      const response = await getDocuments(0, 100);
      setDocuments(response.data.items);
      setSelectedDocumentIds((current) =>
        current.filter((id) => response.data.items.some((item) => item.id === id)),
      );
    } catch (requestError) {
      setError(errorMessage(requestError, "Unable to load your documents."));
    } finally {
      setDocumentsLoading(false);
    }
  }, []);

  const refreshConversations = useCallback(async () => {
    try {
      const response = await getConversations(0, 100);
      setConversations(response.data.items);
    } catch (requestError) {
      setError(errorMessage(requestError, "Unable to load your chat history."));
    }
  }, []);

  useEffect(() => {
    let active = true;
    const loadInitialData = async () => {
      const results = await Promise.allSettled([
        getDocuments(0, 100),
        getConversations(0, 100),
      ]);
      if (!active) return;

      const [documentResult, conversationResult] = results;
      if (documentResult.status === "fulfilled") {
        setDocuments(documentResult.value.data.items);
      } else {
        setError(
          errorMessage(documentResult.reason, "Unable to load your documents."),
        );
      }

      if (conversationResult.status === "fulfilled") {
        setConversations(conversationResult.value.data.items);
      } else {
        setError(
          errorMessage(
            conversationResult.reason,
            "Unable to load your chat history.",
          ),
        );
      }
      setDocumentsLoading(false);
    };

    void loadInitialData().catch((requestError) => {
      if (active) {
        setError(errorMessage(requestError, "Unable to load your workspace."));
        setDocumentsLoading(false);
      }
    });

    return () => {
      active = false;
    };
  }, []);

  const closeSidebarOnMobile = () => {
    if (window.innerWidth <= 700) setSidebarOpen(false);
  };

  const openDocuments = () => {
    setActiveView("documents");
    setError("");
    closeSidebarOnMobile();
  };

  const openChat = () => {
    setActiveView("chat");
    setError("");
    closeSidebarOnMobile();
  };

  const startNewChat = () => {
    setActiveConversation(null);
    setMessages([]);
    setError("");
    openChat();
  };

  const openConversation = async (conversationId) => {
    setActiveView("chat");
    setError("");
    setConversationLoading(true);
    setMessages([]);
    closeSidebarOnMobile();
    try {
      const response = await getConversation(conversationId);
      setActiveConversation(response.data);
      setMessages(response.data.messages);
    } catch (requestError) {
      setError(errorMessage(requestError, "Unable to open this conversation."));
      await refreshConversations();
    } finally {
      setConversationLoading(false);
    }
  };

  const handleSend = async (content) => {
    setError("");
    setSending(true);
    const optimisticMessage = {
      id: `pending-${Date.now()}`,
      role: "user",
      content,
      source_references: [],
    };
    setMessages((current) => [...current, optimisticMessage]);

    let conversation = activeConversation;
    try {
      if (!conversation) {
        const created = await createConversation(content.slice(0, 80));
        conversation = created.data;
        setActiveConversation(conversation);
      }

      const response = await sendMessage(
        conversation.id,
        content,
        selectedDocumentIds,
      );
      setMessages((current) => [...current, response.data]);
      void refreshConversations();
    } catch (requestError) {
      setError(errorMessage(requestError, "Unable to send your message."));
      if (conversation?.id) {
        try {
          const current = await getConversation(conversation.id);
          setActiveConversation(current.data);
          setMessages(current.data.messages);
        } catch {
          setMessages((current) =>
            current.filter((message) => message.id !== optimisticMessage.id),
          );
        }
      } else {
        setMessages((current) =>
          current.filter((message) => message.id !== optimisticMessage.id),
        );
      }
    } finally {
      setSending(false);
    }
  };

  const handleDeleteConversation = async (event, conversationId) => {
    event.stopPropagation();
    if (!window.confirm("Delete this conversation and its messages?")) return;
    setError("");
    try {
      await deleteConversation(conversationId);
      setConversations((current) =>
        current.filter((conversation) => conversation.id !== conversationId),
      );
      if (activeConversation?.id === conversationId) {
        setActiveConversation(null);
        setMessages([]);
      }
    } catch (requestError) {
      setError(errorMessage(requestError, "Unable to delete this conversation."));
    }
  };

  const handleLogout = async () => {
    setLoggingOut(true);
    setError("");
    try {
      await logout();
    } catch (requestError) {
      setError(errorMessage(requestError, "Unable to log out."));
    } finally {
      navigate("/login", { replace: true });
      setLoggingOut(false);
    }
  };

  return (
    <div className="dashboard-layout">
      {sidebarOpen && (
        <aside className="dashboard-sidebar">
          <div className="sidebar-brand">
            <BrainCircuit size={28} />
            <h2>Document AI</h2>
            <button
              type="button"
              className="sidebar-close"
              aria-label="Close sidebar"
              onClick={() => setSidebarOpen(false)}
            >
              <X size={20} />
            </button>
          </div>

          <button type="button" className="new-chat-btn" onClick={startNewChat}>
            <Plus size={20} />
            New chat
          </button>

          <button
            type="button"
            className="sidebar-nav-btn"
            onClick={openDocuments}
          >
            <Files size={20} />
            Documents
            <span className="sidebar-count">{documents.length}</span>
          </button>

          <div className="chat-history">
            <h3>Chat history</h3>
            {conversations.length === 0 ? (
              <div className="empty-history">
                <MessageSquare size={18} />
                <span>No conversations yet</span>
              </div>
            ) : (
              <div className="conversation-list">
                {conversations.map((conversation) => (
                  <div
                    className={`conversation-entry ${
                      activeConversation?.id === conversation.id ? "active" : ""
                    }`}
                    key={conversation.id}
                  >
                    <button
                      type="button"
                      className="conversation-open-btn"
                      onClick={() => openConversation(conversation.id)}
                      title={conversation.title}
                    >
                      <MessageSquare size={16} />
                      <span>{conversation.title}</span>
                    </button>
                    <button
                      type="button"
                      className="conversation-delete-btn"
                      aria-label={`Delete ${conversation.title}`}
                      onClick={(event) =>
                        handleDeleteConversation(event, conversation.id)
                      }
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="sidebar-footer">
            <div className="user-profile">
              <CircleUserRound size={34} />
              <div className="user-details">
                <strong>{user?.name}</strong>
                <span>{user?.email}</span>
              </div>
            </div>
            <button
              type="button"
              className="logout-btn"
              onClick={handleLogout}
              disabled={loggingOut}
            >
              <LogOut size={19} />
              {loggingOut ? "Logging out..." : "Logout"}
            </button>
          </div>
        </aside>
      )}

      <main className="dashboard-main">
        <header className="dashboard-header">
          {!sidebarOpen && (
            <button
              type="button"
              className="menu-btn"
              aria-label="Open sidebar"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={24} />
            </button>
          )}
          <h2>
            {activeView === "documents"
              ? "Document Management"
              : activeConversation?.title || "AI Document Assistant"}
          </h2>
        </header>

        {error && (
          <div className="dashboard-error" role="alert">
            {error}
          </div>
        )}

        {activeView === "documents" ? (
          <section className="documents-content">
            <DocumentUpload onUploadSuccess={refreshDocuments} />
            <DocumentLibrary
              documents={documents}
              loading={documentsLoading}
              onRefresh={refreshDocuments}
              onError={setError}
            />
          </section>
        ) : (
          <ChatPanel
            conversation={activeConversation}
            messages={messages}
            documents={documents}
            loading={conversationLoading}
            sending={sending}
            selectedDocumentIds={selectedDocumentIds}
            onSelectedDocumentsChange={setSelectedDocumentIds}
            onSend={handleSend}
            onOpenDocuments={openDocuments}
          />
        )}
      </main>
    </div>
  );
}
