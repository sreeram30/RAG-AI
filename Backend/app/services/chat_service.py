"""
Chat service – manages conversations and communicates with local SLMs via Ollama or llama-cpp.
"""

from __future__ import annotations

import logging
import uuid
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncGenerator, Dict, List, Optional

from app.core.config import settings
from app.schemas.chat import ChatMessage, Role

logger = logging.getLogger(__name__)

# Import Pinecone RAG system
from rag_system_pinecone import load_knowledge_base, augment_prompt_with_rag
RAG_ENABLED = True
logger.info("Pinecone RAG system loaded successfully")
_rag_initialized = False


# ─────────────────────────────────────────────
# In-memory conversation store
# Replace with a database (Redis / Postgres) for production
# ─────────────────────────────────────────────

class Conversation:
    """Holds the message history for a single conversation."""

    def __init__(self, conversation_id: str | None = None):
        self.id = conversation_id or str(uuid.uuid4())
        self.messages: List[dict] = []
        self.title: str = "New Chat"
        self.created_at: datetime = datetime.now(timezone.utc)
        self.updated_at: datetime = self.created_at

    def add_message(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})
        self.updated_at = datetime.now(timezone.utc)

    def get_messages_for_api(self) -> List[dict]:
        """Return the full message list including the system prompt."""
        system = {"role": "system", "content": settings.LLM_SYSTEM_PROMPT}
        return [system] + self.messages


# Global store (swap for Redis / DB later)
_conversations: Dict[str, Conversation] = {}

def ensure_rag_initialized() -> None:
    """Initialize Pinecone connection without loading local sample files."""
    global _rag_initialized

    if not RAG_ENABLED or _rag_initialized:
        return

    # Just initialize the vector store connection
    from rag_system_pinecone import init_vector_store
    init_vector_store()
    _rag_initialized = True


# ─────────────────────────────────────────────
# Backend Clients Initialization
# ─────────────────────────────────────────────

_ollama_client = None
_llama_cpp_client = None


def get_ollama_client():
    global _ollama_client
    if _ollama_client is None:
        import ollama
        # Use the AsyncClient pointing to configured base URL
        _ollama_client = ollama.AsyncClient(host=settings.OLLAMA_BASE_URL)
    return _ollama_client


def get_llama_cpp_client():
    global _llama_cpp_client
    if _llama_cpp_client is None:
        from llama_cpp import Llama
        logger.info(f"Loading llama-cpp model from {settings.LLAMA_CPP_MODEL_PATH}...")
        _llama_cpp_client = Llama(
            model_path=settings.LLAMA_CPP_MODEL_PATH,
            n_ctx=4096,
            verbose=False
        )
    return _llama_cpp_client


# ─────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────

def get_or_create_conversation(conversation_id: Optional[str] = None) -> Conversation:
    """Retrieve an existing conversation or start a new one."""
    if conversation_id and conversation_id in _conversations:
        return _conversations[conversation_id]
    conv = Conversation(conversation_id)
    _conversations[conv.id] = conv
    return conv


def list_conversations() -> List[Conversation]:
    """Return all conversations, newest first."""
    return sorted(_conversations.values(), key=lambda c: c.updated_at, reverse=True)


def get_conversation(conversation_id: str) -> Optional[Conversation]:
    """Get a single conversation by ID."""
    return _conversations.get(conversation_id)


def delete_conversation(conversation_id: str) -> bool:
    """Delete a conversation. Returns True if it existed."""
    return _conversations.pop(conversation_id, None) is not None


async def chat_completion(
    conversation: Conversation,
    user_message: str,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    project_name: Optional[str] = None,
) -> str:
    """Non-streaming chat completion – returns the full text at once."""
    logger.info(f"🚀 Entering chat_completion (Project: {project_name})")
    conversation.add_message("user", user_message)

    messages = conversation.get_messages_for_api()
    temp = temperature or settings.LLM_TEMPERATURE
    max_toks = max_tokens or settings.LLM_MAX_TOKENS

    assistant_text = ""

    if settings.LLM_BACKEND == "ollama":
        client = get_ollama_client()
        options = {
            "temperature": temp,
            "num_ctx": 2048  # Limit context window to prevent OOM
        }
        if max_toks:
            options["num_predict"] = max_toks

        # Use RAG to augment the prompt if available
        if RAG_ENABLED:
            ensure_rag_initialized()
            from rag_system_pinecone import get_relevant_context
            context = get_relevant_context(user_message, project_name=project_name)
            
            if context:
                logger.info(f"🔍 RAG: Found relevant context for project '{project_name}'")
                logger.info(f"Retrieved Context: {context[:500]}...")
                augmented_prompt = (
                    f"{settings.LLM_SYSTEM_PROMPT}\n\n"
                    f"Use the following pieces of retrieved context to answer the user's question.\n"
                    f"Context:\n{context}\n\n"
                    f"User Question: {user_message}"
                )
            else:
                logger.info(f"ℹ️ RAG: No relevant context found for '{user_message}' in project '{project_name}'")
                augmented_prompt = f"{settings.LLM_SYSTEM_PROMPT}\n\nUser: {user_message}"
            
            messages = [{"role": "user", "content": augmented_prompt}]
        else:
            messages = conversation.get_messages_for_api()

        response = await client.chat(
            model=settings.LLM_MODEL,
            messages=messages,
            stream=False,
            options=options
        )
        assistant_text = response["message"]["content"]

    elif settings.LLM_BACKEND == "llama-cpp":
        client = get_llama_cpp_client()
        
        def _run_llama():
            return client.create_chat_completion(
                messages=messages,
                temperature=temp,
                max_tokens=max_toks,
                stream=False
            )
        
        # Run in a separate thread so we don't block the async event loop
        response = await asyncio.to_thread(_run_llama)
        assistant_text = response["choices"][0]["message"]["content"]
    
    else:
        raise ValueError(f"Unknown LLM_BACKEND: {settings.LLM_BACKEND}")

    conversation.add_message("assistant", assistant_text)

    # Auto-generate title from first exchange
    if len(conversation.messages) == 2:
        conversation.title = user_message[:60] + ("…" if len(user_message) > 60 else "")

    return assistant_text


async def chat_completion_stream(
    conversation: Conversation,
    user_message: str,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    project_name: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Streaming chat completion – yields token-by-token chunks."""
    logger.info(f"🚀 Entering chat_completion_stream (Project: {project_name})")
    conversation.add_message("user", user_message)

    messages = conversation.get_messages_for_api()
    temp = temperature or settings.LLM_TEMPERATURE
    max_toks = max_tokens or settings.LLM_MAX_TOKENS

    full_response = ""

    if settings.LLM_BACKEND == "ollama":
        client = get_ollama_client()
        options = {
            "temperature": temp,
            "num_ctx": 2048  # Limit context window to prevent OOM
        }
        if max_toks:
            options["num_predict"] = max_toks

        # Use RAG to augment the prompt if available
        if RAG_ENABLED:
            ensure_rag_initialized()
            from rag_system_pinecone import get_relevant_context
            context = get_relevant_context(user_message, project_name=project_name)
            
            if context:
                logger.info(f"🔍 RAG (Stream): Found context for project '{project_name}'")
                logger.info(f"Retrieved Context: {context[:500]}...")
                augmented_prompt = (
                    f"{settings.LLM_SYSTEM_PROMPT}\n\n"
                    f"Use the following context to answer.\n"
                    f"Context:\n{context}\n\n"
                    f"User: {user_message}"
                )
            else:
                logger.info(f"ℹ️ RAG (Stream): No context found for project '{project_name}'")
                augmented_prompt = f"{settings.LLM_SYSTEM_PROMPT}\n\nUser: {user_message}"
            
            messages = [{"role": "user", "content": augmented_prompt}]
        else:
            messages = conversation.get_messages_for_api()

        stream = await client.chat(
            model=settings.LLM_MODEL,
            messages=messages,
            stream=True,
            options=options
        )
        
        async for chunk in stream:
            content = chunk.get("message", {}).get("content", "")
            if content:
                full_response += content
                yield content

    elif settings.LLM_BACKEND == "llama-cpp":
        client = get_llama_cpp_client()
        
        # Llama cpp streams synchronously. We need to yield it async without fully blocking.
        # Simple approach: generator in a thread is tricky. Let's run blocking next() loop in threads.
        def _get_stream():
            return client.create_chat_completion(
                messages=messages,
                temperature=temp,
                max_tokens=max_toks,
                stream=True
            )
        
        stream_iter = await asyncio.to_thread(_get_stream)
        
        # Pull chunks off the synchronous iterator using async to_thread
        # This keeps the main event loop free.
        def _get_next_chunk():
            try:
                return next(stream_iter)
            except StopIteration:
                return None
                
        while True:
            chunk = await asyncio.to_thread(_get_next_chunk)
            if chunk is None:
                break
            
            delta = chunk["choices"][0].get("delta", {})
            content = delta.get("content", "")
            if content:
                full_response += content
                yield content

    else:
        raise ValueError(f"Unknown LLM_BACKEND: {settings.LLM_BACKEND}")

    # Persist the full assistant response in history
    conversation.add_message("assistant", full_response)

    # Auto-generate title from first exchange
    if len(conversation.messages) == 2:
        conversation.title = user_message[:60] + ("…" if len(user_message) > 60 else "")
