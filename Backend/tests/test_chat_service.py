import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services import chat_service
from app.core.config import settings

@pytest.fixture(autouse=True)
def reset_chat_service():
    chat_service._client = None
    chat_service._conversations = {}
    yield
    chat_service._client = None
    chat_service._conversations = {}

@pytest.fixture
def mock_openai(mocker):
    # Mock the AsyncOpenAI class
    mock_client_class = mocker.patch("app.services.chat_service.AsyncOpenAI")
    mock_client_instance = MagicMock()
    mock_client_class.return_value = mock_client_instance
    
    # Mock the chat.completions.create method
    mock_create = AsyncMock()
    mock_client_instance.chat.completions.create = mock_create
    
    return mock_create

@pytest.mark.asyncio
async def test_get_or_create_conversation():
    # Test creating a new conversation
    conv = chat_service.get_or_create_conversation()
    assert conv.id is not None
    assert len(conv.messages) == 0
    
    # Test retrieving the same conversation
    conv2 = chat_service.get_or_create_conversation(conv.id)
    assert conv2.id == conv.id

@pytest.mark.asyncio
async def test_chat_completion(mock_openai):
    # Setup mock response
    mock_response = MagicMock()
    mock_response.choices = [
        MagicMock(message=MagicMock(content="Hello! I am CloudHalo AI."))
    ]
    mock_openai.return_value = mock_response
    
    # Create conversation
    conv = chat_service.get_or_create_conversation("test-id")
    conv.messages = [] # Reset history
    
    # Run completion
    response = await chat_service.chat_completion(conv, "Hi there")
    
    # Verify
    assert response == "Hello! I am CloudHalo AI."
    assert len(conv.messages) == 2 # User message + Assistant message
    assert conv.messages[0]["content"] == "Hi there"
    assert conv.messages[1]["content"] == "Hello! I am CloudHalo AI."
    assert conv.title == "Hi there" # Title auto-generated from first message

@pytest.mark.asyncio
async def test_chat_completion_stream(mock_openai):
    # Setup mock streaming response
    class MockStream:
        def __init__(self):
            self.chunks = ["Hello", "!", " I", " am", " AI."]
        
        def __aiter__(self):
            return self
            
        async def __anext__(self):
            if not self.chunks:
                raise StopAsyncIteration
            chunk_text = self.chunks.pop(0)
            mock_chunk = MagicMock()
            mock_chunk.choices = [
                MagicMock(delta=MagicMock(content=chunk_text))
            ]
            return mock_chunk
            
    mock_openai.return_value = MockStream()
    
    # Create conversation
    conv = chat_service.get_or_create_conversation("test-stream-id")
    conv.messages = [] # Reset
    
    # Run streaming completion
    collected_chunks = []
    async for chunk in chat_service.chat_completion_stream(conv, "Tell me you are AI"):
        collected_chunks.append(chunk)
        
    # Verify
    full_text = "".join(collected_chunks)
    assert full_text == "Hello! I am AI."
    assert len(conv.messages) == 2
    assert conv.messages[1]["content"] == "Hello! I am AI."
