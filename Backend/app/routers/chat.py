"""
Chat router – GPT-style chat API with streaming support.

Endpoints:
    POST /api/chat            → send a message (streaming SSE or JSON)
    GET  /api/chat/conversations            → list all conversations
    GET  /api/chat/conversations/{id}       → get a conversation
    DELETE /api/chat/conversations/{id}     → delete a conversation
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Body, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.core.config import settings
from app.schemas.chat import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ConversationDetail,
    ConversationInfo,
    Role,
)
from app.services import chat_service
from rag_system_pinecone import (
    ingest_jsonl_string,
    ingest_text_string,
    list_project_names,
    create_project_namespace,
    project_exists,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])


# ─────────────────────────────────────────────
#  POST /chat  –  Main chat endpoint
# ─────────────────────────────────────────────

class ProjectCreate(BaseModel):
    project_name: str


@router.post("", summary="Send a chat message")
async def chat(request: ChatRequest):
    """
    Send a message and get an AI response.
    """
    logger.info(f"🌐 API: Entering chat endpoint (Message: '{request.message[:30]}...')")
    conversation = chat_service.get_or_create_conversation(request.conversation_id)

    if request.stream:
        return EventSourceResponse(
            _stream_tokens(conversation, request),
            media_type="text/event-stream",
        )
    else:
        assistant_text = await chat_service.chat_completion(
            conversation=conversation,
            user_message=request.message,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            project_name=request.project_name,
        )

        return ChatResponse(
            conversation_id=conversation.id,
            message=ChatMessage(role=Role.ASSISTANT, content=assistant_text),
            created_at=datetime.now(timezone.utc),
            model=settings.LLM_MODEL,
        )


@router.post("/upload", summary="Upload knowledge")
async def upload_knowledge(
    file: UploadFile = File(None),
    text: str = Form(None),
    project_name: str = Form("default"),
):
    """
    Upload a file or plain text to the knowledge base.
    """
    logger.info(f"🌐 API: Entering upload_knowledge (Project: {project_name})")
    if not project_exists(project_name):
        raise HTTPException(
            status_code=404, 
            detail=f"Project '{project_name}' does not exist. Please create the project first."
        )

    if not file and not text:
        raise HTTPException(status_code=400, detail="Provide either a file or text content to upload")

    uploaded_count = 0

    if file:
        content = await file.read()
        text_value = None

        try:
            text_value = content.decode('utf-8')
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Unable to decode uploaded file. Use UTF-8 encoded text or JSONL.")

        if file.filename.lower().endswith('.jsonl') or file.content_type in (
            'application/json',
            'application/jsonl',
            'text/plain',
        ):
            uploaded_count = ingest_jsonl_string(text_value, project_name=project_name)
        else:
            uploaded_count = ingest_text_string(text_value, source_name=file.filename, project_name=project_name)

    if text:
        uploaded_count += ingest_text_string(text, source_name='form_text', project_name=project_name)

    if uploaded_count == 0:
        raise HTTPException(status_code=400, detail="No documents were indexed. Check the uploaded file or text content.")

    return {
        "uploaded": uploaded_count,
        "project_name": project_name or "default",
        "message": f"Indexed {uploaded_count} document(s) into the RAG knowledge base.",
    }


@router.get("/projects", summary="List knowledge projects")
async def get_projects():
    """Return current knowledge project namespaces."""
    return list_project_names()


@router.post("/projects", summary="Create a new project")
async def create_project(request: ProjectCreate):
    """Create a new project namespace."""
    logger.info(f"🌐 API: Entering create_project (Name: {request.project_name})")
    project_name = request.project_name.strip()
    if not project_name:
        raise HTTPException(status_code=400, detail="Project name cannot be empty")

    created = create_project_namespace(project_name)
    if not created:
        raise HTTPException(status_code=409, detail=f"Project '{project_name}' already exists")

    return {"project_name": project_name, "message": "Project created."}


async def _stream_tokens(conversation, request: ChatRequest):
    """Async generator that yields SSE events for each token."""
    try:
        async for token in chat_service.chat_completion_stream(
            conversation=conversation,
            user_message=request.message,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            project_name=request.project_name,
        ):
            yield {
                "event": "token",
                "data": json.dumps({
                    "token": token,
                    "conversation_id": conversation.id,
                }),
            }

        # Signal completion
        yield {
            "event": "done",
            "data": json.dumps({
                "done": True,
                "conversation_id": conversation.id,
            }),
        }

    except Exception as exc:
        logger.exception("Streaming error")
        yield {
            "event": "error",
            "data": json.dumps({
                "error": str(exc),
                "conversation_id": conversation.id,
            }),
        }


# ─────────────────────────────────────────────
#  Conversation management
# ─────────────────────────────────────────────

@router.get("/conversations", summary="List conversations")
async def list_conversations():
    """Return all conversations (newest first)."""
    conversations = chat_service.list_conversations()
    return [
        ConversationInfo(
            conversation_id=c.id,
            title=c.title,
            message_count=len(c.messages),
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in conversations
    ]


@router.get("/conversations/{conversation_id}", summary="Get conversation")
async def get_conversation(conversation_id: str):
    """Return full conversation history."""
    conv = chat_service.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationDetail(
        conversation_id=conv.id,
        title=conv.title,
        messages=[
            ChatMessage(role=Role(m["role"]), content=m["content"])
            for m in conv.messages
        ],
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )


@router.delete("/conversations/{conversation_id}", summary="Delete conversation")
async def delete_conversation(conversation_id: str):
    """Delete a conversation and its history."""
    if not chat_service.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True, "conversation_id": conversation_id}
