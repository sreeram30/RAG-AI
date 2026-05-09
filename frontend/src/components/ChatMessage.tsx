import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { User, Bot } from 'lucide-react';
import { motion } from 'framer-motion';
import type { Message } from '../hooks/useChat';

interface ChatMessageProps {
  message: Message;
}

const ChatMessage: React.FC<ChatMessageProps> = ({ message }) => {
  const isUser = message.role === 'user';

  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
      className={`message-container ${isUser ? 'user' : 'assistant'}`}
    >
      <div className="message-content">
        <motion.div 
          className="message-icon"
          whileHover={{ rotate: 10, scale: 1.1 }}
        >
          {isUser ? <User size={20} /> : <Bot size={20} />}
        </motion.div>
        <div className="message-text">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
        </div>
      </div>
    </motion.div>
  );
};

export default ChatMessage;
