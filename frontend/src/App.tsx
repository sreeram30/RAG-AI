import { useState, useRef, useEffect } from 'react';
import { Plus, MessageSquare, Send, Info, Sparkles, Trash2, UploadCloud } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import './App.css';
import ChatMessage from './components/ChatMessage';
import { useChat } from './hooks/useChat';

function App() {
  const {
    messages,
    conversations,
    projects,
    selectedProject,
    setSelectedProject,
    currentConversationId,
    isLoading,
    sendMessage,
    uploadKnowledge,
    createProject,
    loadConversation,
    deleteConversation,
    startNewChat,
    fetchConversations,
  } = useChat();

  const [input, setInput] = useState('');
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [projectMenuOpen, setProjectMenuOpen] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');
  const [projectError, setProjectError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetchConversations();
  }, [fetchConversations]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSend = () => {
    if (!input.trim() || isLoading) return;
    sendMessage(input);
    setInput('');
    // Auto-resize textarea back to original
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    // Auto-resize logic
    e.target.style.height = 'auto';
    e.target.style.height = `${e.target.scrollHeight}px`;
  };

  const handleFileUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploadStatus('Uploading knowledge file...');
    try {
      const result = await uploadKnowledge(file, selectedProject);
      setUploadStatus(`Success: ${result.uploaded} document(s) indexed into '${selectedProject}'.`);
      fetchConversations();
    } catch (error: any) {
      setUploadStatus(error?.message || 'Upload failed');
    } finally {
      event.target.value = '';
    }
  };

  const handleCreateProject = async () => {
    if (!newProjectName.trim()) {
      setProjectError('Enter a valid project name.');
      return;
    }

    try {
      setProjectError(null);
      await createProject(newProjectName.trim());
      setSelectedProject(newProjectName.trim());
      setNewProjectName('');
      setUploadStatus(`Project '${newProjectName.trim()}' created.`);
    } catch (error: any) {
      setProjectError(error?.message || 'Unable to create project');
    }
  };

  return (
    <div className="app-container">
      {/* Sidebar */}
      <aside className="sidebar glass">
        <motion.button
          className="new-chat-btn"
          onClick={startNewChat}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
        >
          <Plus size={20} />
          <span>New Chat</span>
        </motion.button>

        <div className="project-dropdown" style={{ marginTop: '1rem' }}>
          <button
            type="button"
            className="new-chat-btn"
            onClick={() => setProjectMenuOpen((prev) => !prev)}
            style={{ justifyContent: 'space-between', width: '100%' }}
          >
            <span>Project: {selectedProject || 'default'}</span>
            <span style={{ transform: projectMenuOpen ? 'rotate(180deg)' : 'rotate(0deg)', transition: 'transform 0.2s' }}>
              ▼
            </span>
          </button>
          {projectMenuOpen ? (
            <div className="project-dropdown-menu" style={{ marginTop: '0.75rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <label style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', color: '#e5e7eb' }}>
                <span>Select project</span>
                <select
                  className="project-select"
                  value={selectedProject}
                  onChange={(event) => setSelectedProject(event.target.value)}
                  style={{ padding: '0.75rem', borderRadius: '12px', border: '1px solid var(--border-color)', background: 'var(--surface)' }}
                >
                  {projects.length > 0 ? (
                    projects.map((project) => (
                      <option key={project} value={project}>{project}</option>
                    ))
                  ) : (
                    <option value="default">default</option>
                  )}
                </select>
              </label>

              <div style={{ display: 'grid', gap: '0.75rem' }}>
                <div>
                  <input
                    type="text"
                    value={newProjectName}
                    onChange={(event) => setNewProjectName(event.target.value)}
                    placeholder="New project name"
                    className="project-input"
                    style={{ width: '100%', padding: '0.75rem', borderRadius: '12px', border: '1px solid var(--border-color)', background: 'var(--surface)' }}
                  />
                  <button
                    type="button"
                    className="new-chat-btn"
                    onClick={handleCreateProject}
                    style={{ marginTop: '0.5rem', width: '100%' }}
                  >
                    Create Project
                  </button>
                  {projectError ? (
                    <div style={{ color: '#f87171', fontSize: '0.85rem', marginTop: '0.5rem' }}>
                      {projectError}
                    </div>
                  ) : null}
                </div>

                <button
                  type="button"
                  className="new-chat-btn"
                  onClick={handleFileUploadClick}
                  style={{ justifyContent: 'flex-start', gap: '0.5rem', width: '100%' }}
                >
                  <UploadCloud size={16} />
                  <span>Upload Knowledge</span>
                </button>
                <div style={{ color: '#d1d5db', fontSize: '0.85rem', marginTop: '0.5rem' }}>
                  Accepts JSONL files (.jsonl)
                </div>
              </div>
            </div>
          ) : null}
        </div>

        <div className="conversations-list">
          <AnimatePresence initial={false}>
            {conversations.map((conv) => (
              <motion.div
                key={conv.conversation_id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                className={`conv-item ${currentConversationId === conv.conversation_id ? 'active' : ''}`}
                onClick={() => loadConversation(conv.conversation_id)}
                whileHover={{ x: 5 }}
              >
                <div className="conv-item-content">
                  <MessageSquare size={16} />
                  <span>{conv.title}</span>
                </div>
                <motion.button
                  className="delete-chat-btn"
                  type="button"
                  onClick={(event) => {
                    event.stopPropagation();
                    deleteConversation(conv.conversation_id);
                  }}
                  whileHover={{ scale: 1.05 }}
                >
                  <Trash2 size={14} />
                </motion.button>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>

        <div style={{ marginTop: 'auto', padding: '15px 0', borderTop: '1px solid var(--border-color)' }}>
          <div className="conv-item" style={{ opacity: 0.6, cursor: 'default' }}>
            <Info size={16} />
            <span>CloudHalo v1.0.0</span>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="chat-main">
        <header className="chat-header">
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            style={{ display: 'flex', alignItems: 'center', gap: '10px' }}
          >
            <Sparkles size={18} className="text-indigo-400" />
            <h3>{currentConversationId ? conversations.find(c => c.conversation_id === currentConversationId)?.title : 'New Chat'}</h3>
          </motion.div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div className="status-badge" style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              Active
            </div>
          </div>
        </header>
        <input
          ref={fileInputRef}
          type="file"
          accept=".jsonl,text/plain,application/json"
          style={{ display: 'none' }}
          onChange={handleFileChange}
        />
        {uploadStatus ? (
          <div style={{ padding: '0.75rem 1rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
            {uploadStatus}
          </div>
        ) : null}

        <div className="chat-messages">
          {messages.length === 0 ? (
            <AnimatePresence>
              <motion.div
                className="empty-state"
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.5, ease: "easeOut" }}
              >
                <div className="animate-float" style={{ fontSize: '4rem', marginBottom: '1rem' }}>☁️</div>
                <h1>CloudHalo AI</h1>
                <p>Welcome to the next generation of intelligent conversation. How can I assist you today?</p>
              </motion.div>
            </AnimatePresence>
          ) : (
            messages.map((msg, idx) => (
              <ChatMessage key={idx} message={msg} />
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="chat-input-wrapper">
          <motion.div
            className="input-container glass"
            layout
          >
            <textarea
              ref={inputRef}
              className="chat-input"
              rows={1}
              placeholder="Ask anything..."
              value={input}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
            />
            <motion.button
              className="send-btn"
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
            >
              {isLoading ? (
                <div className="shimmer" style={{ width: '100%', height: '100%', borderRadius: '50%' }} />
              ) : (
                <Send size={18} />
              )}
            </motion.button>
          </motion.div>
          <div style={{ position: 'absolute', bottom: '8px', fontSize: '0.7rem', color: 'var(--text-muted)' }}>
            CloudHalo can make mistakes. Check important info.
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
