import { useState, useCallback, useRef, useEffect } from 'react';

export type Role = 'system' | 'user' | 'assistant';

export interface Message {
  role: Role;
  content: string;
}

export interface Conversation {
  conversation_id: string;
  title: string;
  messages: Message[];
  created_at: string;
  updated_at: string;
}

const resolveDefaultBaseUrl = () => {
  const configuredBaseUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
  if (configuredBaseUrl) {
    return configuredBaseUrl.replace(/\/$/, '');
  }

  if (typeof window !== 'undefined') {
    const { protocol, hostname, port } = window.location;
    const isLocalFrontend = ['localhost', '127.0.0.1'].includes(hostname) && ['5173', '4173'].includes(port);

    // In local Vite dev/preview, talk directly to FastAPI so the app does not depend on proxy setup.
    if (isLocalFrontend) {
      return `${protocol}//${hostname}:8002/api`;
    }
  }

  return '/api';
};

const defaultBaseUrl = resolveDefaultBaseUrl();

export const useChat = (baseUrl: string = defaultBaseUrl) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversations, setConversations] = useState<any[]>([]);
  const [projects, setProjects] = useState<string[]>([]);
  const [selectedProject, setSelectedProject] = useState<string>('default');
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const abortControllerRef = useRef<AbortController | null>(null);

  const fetchConversations = useCallback(async () => {
    try {
      const response = await fetch(`${baseUrl}/chat/conversations`);
      const data = await response.json();
      setConversations(data);
    } catch (err) {
      console.error('Failed to fetch conversations:', err);
    }
  }, [baseUrl]);

  const fetchProjects = useCallback(async () => {
    try {
      const response = await fetch(`${baseUrl}/chat/projects`);
      if (!response.ok) {
        throw new Error('Failed to load projects');
      }
      const data = await response.json();
      setProjects(data);
      if (!data.includes(selectedProject)) {
        setSelectedProject(data[0] || 'default');
      }
    } catch (err) {
      console.error('Failed to fetch projects:', err);
    }
  }, [baseUrl, selectedProject]);

  const createProject = useCallback(async (projectName: string) => {
    const response = await fetch(`${baseUrl}/chat/projects`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_name: projectName }),
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => null);
      const detail = errorBody?.detail || errorBody?.message || response.statusText || 'Failed to create project';
      throw new Error(`${response.status} ${detail}`);
    }

    const data = await response.json();
    await fetchProjects();
    return data;
  }, [baseUrl, fetchProjects]);

  const loadConversation = useCallback(async (id: string) => {
    try {
      setIsLoading(true);
      const response = await fetch(`${baseUrl}/chat/conversations/${id}`);
      const data = await response.json();
      setMessages(data.messages);
      setCurrentConversationId(id);
    } catch (err) {
      setError('Failed to load conversation');
    } finally {
      setIsLoading(false);
    }
  }, [baseUrl]);

  const deleteConversation = useCallback(async (conversationId: string) => {
    if (!window.confirm('Delete this chat? This cannot be undone.')) {
      return;
    }

    try {
      setIsLoading(true);
      const response = await fetch(`${baseUrl}/chat/conversations/${conversationId}`, {
        method: 'DELETE',
      });
      if (!response.ok) {
        throw new Error('Failed to delete conversation');
      }
      setConversations(prev => prev.filter(conv => conv.conversation_id !== conversationId));
      if (currentConversationId === conversationId) {
        setCurrentConversationId(null);
        setMessages([]);
      }
    } catch (err: any) {
      setError(err.message || 'Unable to delete conversation');
    } finally {
      setIsLoading(false);
      fetchConversations();
    }
  }, [baseUrl, currentConversationId, fetchConversations]);

  const uploadKnowledge = useCallback(async (file: File, projectName: string) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('project_name', projectName);

    const response = await fetch(`${baseUrl}/chat/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => null);
      const detail = errorBody?.detail || errorBody?.message || response.statusText || 'Failed to upload knowledge file';
      throw new Error(`${response.status} ${detail}`);
    }

    return await response.json();
  }, [baseUrl]);

  const sendMessage = async (content: string) => {
    if (!content.trim()) return;

    // Reset abort controller
    if (abortControllerRef.current) abortControllerRef.current.abort();
    abortControllerRef.current = new AbortController();

    const userMessage: Message = { role: 'user', content };
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);

    // Placeholder for assistant message
    const assistantMessage: Message = { role: 'assistant', content: '' };
    setMessages(prev => [...prev, assistantMessage]);

    try {
      const response = await fetch(`${baseUrl}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: content,
          conversation_id: currentConversationId,
          project_name: selectedProject,
          stream: true
        }),
        signal: abortControllerRef.current.signal
      });

      if (!response.ok) throw new Error('Failed to send message');

      const reader = response.body?.getReader();
      if (!reader) throw new Error('No response body');

      const decoder = new TextDecoder();
      let accumulatedContent = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const jsonStr = line.replace('data: ', '').trim();
              if (!jsonStr) continue;
              
              const payload = JSON.parse(jsonStr);

              if (payload.token) {
                accumulatedContent += payload.token;
                setMessages(prev => {
                  const newMessages = [...prev];
                  newMessages[newMessages.length - 1].content = accumulatedContent;
                  return newMessages;
                });
              }

              if (payload.conversation_id && !currentConversationId) {
                setCurrentConversationId(payload.conversation_id);
              }
            } catch (e) {
              // Ignore partial JSON or comments
            }
          }
        }
      }
      
      // Refresh conversation list after message completes
      fetchConversations();
    } catch (err: any) {
      if (err.name === 'AbortError') return;
      setError(err.message || 'Something went wrong');
    } finally {
      setIsLoading(false);
    }
  };

  const startNewChat = () => {
    setMessages([]);
    setCurrentConversationId(null);
  };

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  return {
    messages,
    conversations,
    projects,
    selectedProject,
    setSelectedProject,
    currentConversationId,
    isLoading,
    error,
    sendMessage,
    uploadKnowledge,
    createProject,
    loadConversation,
    deleteConversation,
    startNewChat,
    fetchConversations,
    fetchProjects,
  };
};
