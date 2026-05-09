"""
RAG (Retrieval Augmented Generation) for CloudHalo Chatbot with Pinecone

This enhanced version uses:
1. Sentence-transformers for semantic embeddings (not just word counts)
2. Pinecone for scalable vector database (production-ready)
3. Fallback to in-memory store if Pinecone unavailable

Features:
- Semantic similarity search
- Metadata filtering
- Auto-initialization and sync
- Error handling and graceful fallback
"""

import os
import json
import uuid
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

from app.core.config import settings

# Setup logging
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Embedding Model (Sentence Transformers)
# ─────────────────────────────────────────────

try:
    from sentence_transformers import SentenceTransformer
    EMBEDDING_AVAILABLE = True
except ImportError:
    EMBEDDING_AVAILABLE = False
    logger.warning("sentence-transformers not installed. Using fallback embeddings.")


# ─────────────────────────────────────────────
# Pinecone Integration
# ─────────────────────────────────────────────

PINECONE_AVAILABLE = False
pinecone_index = None

try:
    from pinecone import Pinecone
    PINECONE_AVAILABLE = True
except ImportError:
    logger.warning("pinecone-client not installed. Will use in-memory fallback.")


# ─────────────────────────────────────────────
# Simple Fallback Vector Store
# ─────────────────────────────────────────────

class SimpleVectorStore:
    """Fallback in-memory vector store."""
    
    def __init__(self):
        self.documents = []
        self.embeddings = []

    def add_document(self, text: str, metadata: Dict[str, Any] = None):
        """Add a document to the vector store."""
        embedding = self._simple_embed(text)
        self.documents.append({"text": text, "metadata": metadata or {}})
        self.embeddings.append(embedding)

    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        query_embedding = self._simple_embed(query)
        similarities = []

        for i, doc_embedding in enumerate(self.embeddings):
            similarity = self._cosine_similarity(query_embedding, doc_embedding)
            similarities.append((similarity, i))

        similarities.sort(reverse=True, key=lambda x: x[0])

        results = []
        for similarity, idx in similarities[:top_k]:
            results.append({
                "text": self.documents[idx]["text"],
                "metadata": self.documents[idx]["metadata"],
                "score": similarity
            })

        return results

    def _simple_embed(self, text: str) -> List[float]:
        """Simple word-based embedding for demo purposes."""
        words = text.lower().split()
        embedding = []
        common_words = ["the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by"]
        for word in common_words:
            embedding.append(words.count(word) / len(words) if words else 0)
        return embedding

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x ** 2 for x in a) ** 0.5
        norm_b = sum(x ** 2 for x in b) ** 0.5
        return dot_product / (norm_a * norm_b) if norm_a and norm_b else 0


# ─────────────────────────────────────────────
# Global State
# ─────────────────────────────────────────────

embedding_model = None
vector_store = None
vector_stores: Dict[str, SimpleVectorStore] = {}
project_namespaces: set[str] = set()
is_using_pinecone = False

# Configuration from environment
USE_PINECONE = settings.USE_PINECONE
PINECONE_API_KEY = settings.PINECONE_API_KEY
PINECONE_ENVIRONMENT = settings.PINECONE_ENVIRONMENT
PINECONE_INDEX_NAME = settings.PINECONE_INDEX_NAME
EMBEDDING_MODEL_NAME = settings.EMBEDDING_MODEL


# ─────────────────────────────────────────────
# Initialization Functions
# ─────────────────────────────────────────────

def init_embedding_model():
    """Initialize the embedding model."""
    global embedding_model
    
    if embedding_model is not None:
        return
    
    if not EMBEDDING_AVAILABLE:
        logger.warning("Sentence-transformers not available. Install with: pip install sentence-transformers")
        return
    
    try:
        logger.info(f"Loading embedding model: {EMBEDDING_MODEL_NAME}")
        embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        logger.info("✅ Embedding model loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load embedding model: {e}")
        embedding_model = None


def init_pinecone():
    """Initialize Pinecone connection."""
    global pinecone_index, is_using_pinecone
    
    if not USE_PINECONE or not PINECONE_AVAILABLE or not PINECONE_API_KEY:
        logger.info("Pinecone not configured. Using in-memory fallback.")
        return False
    
    try:
        logger.info("Connecting to Pinecone...")
        pinecone_kwargs = {"api_key": PINECONE_API_KEY}
        if os.getenv("PINECONE_ENVIRONMENT"):
            pinecone_kwargs["environment"] = os.getenv("PINECONE_ENVIRONMENT")
        elif PINECONE_ENVIRONMENT:
            pinecone_kwargs["environment"] = PINECONE_ENVIRONMENT

        pc = Pinecone(**pinecone_kwargs)
        
        # Check if index exists, create if needed
        indexes = pc.list_indexes()
        if isinstance(indexes, dict):
            index_names = [idx.get('name') for idx in indexes.get('indexes', [])]
        elif isinstance(indexes, list):
            index_names = indexes
        else:
            index_names = []
        
        if PINECONE_INDEX_NAME not in index_names:
            logger.info(f"Creating Pinecone index: {PINECONE_INDEX_NAME}")
            try:
                pc.create_index(
                    name=PINECONE_INDEX_NAME,
                    dimension=384,  # For all-MiniLM-L6-v2 model
                    metric="cosine",
                    spec={
                        "serverless": {
                            "cloud": "aws",
                            "region": "us-east-1"
                        }
                    }
                )
                logger.info(f"✅ Created Pinecone index: {PINECONE_INDEX_NAME}")
            except Exception as create_exc:
                # Check if it's a 409 (already exists) error
                if hasattr(create_exc, 'status') and create_exc.status == 409:
                    logger.info(f"Pinecone index '{PINECONE_INDEX_NAME}' already exists, continuing...")
                else:
                    logger.error(f"Failed to create Pinecone index: {create_exc}")
                    raise
        
        pinecone_index = pc.Index(PINECONE_INDEX_NAME)
        is_using_pinecone = True
        logger.info(f"✅ Connected to Pinecone index: {PINECONE_INDEX_NAME}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize Pinecone: {e}")
        logger.info("Falling back to in-memory vector store")
        is_using_pinecone = False
        return False


def _normalize_namespace(project_name: Optional[str]) -> str:
    normalized = (project_name or "default").strip()
    return normalized if normalized else "default"


def list_project_names() -> List[str]:
    """Return all known project names, syncing with Pinecone if available."""
    sync_project_namespaces()
    return sorted(list(project_namespaces))


def sync_project_namespaces():
    """Fetch existing namespaces from Pinecone and merge with local projects."""
    global project_namespaces
    
    # Ensure RAG system is initialized (connects to Pinecone)
    init_vector_store()
    
    if not is_using_pinecone or pinecone_index is None:
        return

    try:
        # describe_index_stats returns a dict with 'namespaces' key
        stats = pinecone_index.describe_index_stats()
        if 'namespaces' in stats:
            for ns in stats['namespaces'].keys():
                if ns:  # Ignore empty string if any
                    project_namespaces.add(ns)
        logger.debug(f"Synced namespaces from Pinecone: {project_namespaces}")
    except Exception as e:
        logger.error(f"Failed to sync namespaces from Pinecone: {e}")


def project_exists(project_name: str) -> bool:
    """Check if a project namespace exists."""
    if not project_name:
        return False
    namespace = _normalize_namespace(project_name)
    return namespace in project_namespaces


def create_project_namespace(project_name: str) -> bool:
    namespace = _normalize_namespace(project_name)
    if namespace in project_namespaces:
        return False

    project_namespaces.add(namespace)
    if namespace not in vector_stores:
        vector_stores[namespace] = SimpleVectorStore()

    init_vector_store()
    if is_using_pinecone and pinecone_index is not None:
        _create_pinecone_namespace_placeholder(namespace)
    else:
        logger.warning(f"Pinecone unavailable when creating namespace '{namespace}'. Uploaded documents may not be stored in Pinecone.")

    return True


def get_vector_store(namespace: Optional[str] = None) -> SimpleVectorStore:
    ns = _normalize_namespace(namespace)
    if ns not in vector_stores:
        vector_stores[ns] = SimpleVectorStore()
    return vector_stores[ns]


def _create_pinecone_namespace_placeholder(namespace: str) -> None:
    if not is_using_pinecone or pinecone_index is None:
        return

    try:
        placeholder_vector = get_embedding(f"namespace placeholder {namespace}")
        if not placeholder_vector:
            logger.warning(f"Unable to create namespace placeholder embedding for '{namespace}'")
            return

        pinecone_index.upsert(
            vectors=[(
                f"namespace_placeholder_{namespace}",
                placeholder_vector,
                {"type": "namespace_placeholder", "project_name": namespace},
            )],
            namespace=namespace,
        )
        logger.info(f"Created Pinecone namespace placeholder for '{namespace}'")
    except Exception as exc:
        logger.error(f"Failed to create Pinecone namespace placeholder for '{namespace}': {exc}")


import threading

_init_lock = threading.Lock()
_is_initializing = False

def init_vector_store():
    """Initialize vector store (Pinecone or fallback). Thread-safe."""
    global vector_store, _is_initializing
    logger.info("🔍 Entering init_vector_store")
    
    if vector_store is not None:
        return
        
    with _init_lock:
        if vector_store is not None or _is_initializing:
            return
        
        _is_initializing = True
        try:
            init_embedding_model()
            
            if init_pinecone():
                # Set vector_store to True to indicate Pinecone is ready
                vector_store = True  
                # sync_project_namespaces also calls init_vector_store, 
                # but our lock/flag will prevent recursion.
                sync_project_namespaces()
            else:
                logger.info("Using in-memory vector store (SimpleVectorStore)")
                vector_store = SimpleVectorStore()
                if not project_namespaces:
                    project_namespaces.add("default")
                vector_stores["default"] = vector_store
        except Exception as e:
            logger.error(f"Error during vector store initialization: {e}")
            raise
        finally:
            _is_initializing = False


# ─────────────────────────────────────────────
# Embedding Functions
# ─────────────────────────────────────────────

def get_embedding(text: str) -> List[float]:
    """Generate embedding for text using sentence-transformers or fallback."""
    if embedding_model is not None:
        try:
            embedding = embedding_model.encode(text, convert_to_numpy=False)
            return embedding.tolist() if hasattr(embedding, 'tolist') else list(embedding)
        except Exception as e:
            logger.error(f"Embedding error: {e}")
            return None
    else:
        # Fallback: use simple vector store embedding
        if hasattr(vector_store, '_simple_embed'):
            return vector_store._simple_embed(text)
        return None


def _generate_doc_id(prefix: str = 'doc') -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def ingest_document(
    text: str,
    metadata: Optional[Dict[str, Any]] = None,
    doc_id: Optional[str] = None,
    project_name: Optional[str] = None,
) -> bool:
    """Index a single document into Pinecone or the fallback vector store."""
    logger.info(f"📤 Entering ingest_document (Length: {len(text)})")
    if not text or not text.strip():
        return False

    init_vector_store()
    namespace = _normalize_namespace(project_name)
    project_namespaces.add(namespace)

    metadata = metadata or {}
    metadata.setdefault("source", "uploaded_document")
    metadata["project_name"] = namespace
    # IMPORTANT: Ensure the text itself is stored in metadata so we can retrieve it later!
    metadata["text"] = text

    if is_using_pinecone and pinecone_index is not None:
        embedding = get_embedding(text)
        if embedding is None:
            logger.error("Failed to create embedding for uploaded document")
            return False

        pinecone_index.upsert(
            vectors=[(
                doc_id or _generate_doc_id("upload"),
                embedding,
                metadata,
            )],
            namespace=namespace,
        )
        return True

    store = get_vector_store(namespace)
    store.add_document(text, metadata)
    return True


def _format_financial_context(fin_meta: Dict[str, Any]) -> str:
    """Dynamically transforms any metadata dictionary into a searchable text summary."""
    parts = []
    # Sort keys for deterministic output, prioritizing ticker if it exists
    sorted_keys = sorted(fin_meta.keys())
    if "ticker" in fin_meta:
        sorted_keys.remove("ticker")
        sorted_keys.insert(0, "ticker")

    for key in sorted_keys:
        value = fin_meta[key]
        if value is None or key in ["id", "values", "sparse_values", "project_name"]:
            continue
            
        # Create a clean label (e.g., "revenue_usd" -> "Revenue Usd")
        label = key.replace("_", " ").title()
        
        # Smart formatting based on key name and value type
        if isinstance(value, (int, float)):
            if "usd" in key.lower() or "price" in key.lower():
                parts.append(f"{label}: ${value:,.2f}")
            elif "pct" in key.lower() or "margin" in key.lower():
                parts.append(f"{label}: {value}%")
            elif "revenue" in key.lower():
                 parts.append(f"{label}: ${value:,.0f}")
            else:
                parts.append(f"{label}: {value}")
        else:
            parts.append(f"{label}: {value}")
            
    return ". ".join(parts)


def ingest_jsonl_string(text: str, project_name: Optional[str] = None) -> int:
    """Index JSONL content. Supports training pairs, simple text, and structured financial data."""
    logger.info(f"📂 Entering ingest_jsonl_string (Project: {project_name})")
    init_vector_store()
    count = 0

    for line in text.splitlines():
        if not line.strip():
            continue

        try:
            item = json.loads(line.strip())
        except json.JSONDecodeError:
            logger.warning("Skipping invalid JSONL line during upload")
            continue

        document_text = ""
        metadata = {"project_name": project_name or "default"}

        # Case 1: Structured Financial Data (Dynamic Formatter)
        if "id" in item and "metadata" in item:
            fin_meta = item.get("metadata", {})
            document_text = _format_financial_context(fin_meta)
            # Store all original metadata fields in Pinecone
            metadata.update(fin_meta)
            metadata["type"] = "financial_data"

        # Case 2: Q&A Pairs (Training format)
        elif ("prompt" in item and "completion" in item) or ("question" in item and "answer" in item):
            prompt = item.get("prompt") or item.get("question")
            completion = item.get("completion") or item.get("answer")
            document_text = f"Question: {prompt}\nAnswer: {completion}"
            metadata.update({"type": "qa_pair", "prompt": prompt[:500]})

        # Case 3: Simple Text
        else:
            document_text = item.get("text") or item.get("content") or json.dumps(item)
            metadata["type"] = "generic_jsonl"

        if document_text and ingest_document(document_text, metadata, project_name=project_name):
            count += 1

    logger.info(f"Indexed {count} documents from uploaded JSONL content")
    return count


def ingest_text_string(text: str, source_name: Optional[str] = None, project_name: Optional[str] = None) -> int:
    """Index plain text content as a single document."""
    if ingest_document(
        text,
        {"type": "uploaded_text", "source_name": source_name or "text_upload"},
        project_name=project_name,
    ):
        return 1
    return 0


# ─────────────────────────────────────────────
# Knowledge Base Loading
# ─────────────────────────────────────────────

def load_knowledge_base(jsonl_path: str) -> int:
    """Load knowledge base from JSONL file and store in vector DB."""
    init_vector_store()
    
    if not os.path.exists(jsonl_path):
        logger.warning(f"Knowledge base file not found: {jsonl_path}")
        return 0
    
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        text = f.read()

    count = ingest_jsonl_string(text)
    logger.info(f"✅ Loaded {count} knowledge items")
    return count


# ─────────────────────────────────────────────
# Retrieval Functions
# ─────────────────────────────────────────────

def get_relevant_context(query: str, top_k: int = 2, project_name: Optional[str] = None) -> str:
    """Get relevant context for a query from vector database."""
    logger.info(f"🔍 Entering get_relevant_context (Query: '{query[:50]}...', Project: {project_name})")
    init_vector_store()
    namespace = _normalize_namespace(project_name)
    
    try:
        if is_using_pinecone and pinecone_index:
            query_embedding = get_embedding(query)
            if not query_embedding:
                return ""
            
            results = pinecone_index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                namespace=namespace,
            )

            if not results.get('matches'):
                stats = pinecone_index.describe_index_stats()
                available = list(stats.get('namespaces', {}).keys())
                logger.warning(f"ℹ️ RAG: No matches in '{namespace}'. Available namespaces in Pinecone: {available}")
                return ""
            
            context_parts = []
            for match in results.get('matches', []):
                score = match.get('score', 0)
                if score > 0.2:
                    metadata = match.get('metadata', {})
                    text = metadata.get('text') or metadata.get('content') or ''
                    
                    # If text field is missing (old data), reconstruct from metadata
                    if not text and metadata:
                        text = _format_financial_context(metadata)
                        logger.info(f"🔄 RAG: Reconstructed text from metadata (Score: {score:.4f})")
                    
                    if text:
                        context_parts.append(text)
                        logger.info(f"🎯 RAG Match found! Score: {score:.4f}, Text: {text[:100]}...")
                    else:
                        logger.warning(f"⚠️ RAG: Match with score {score:.4f} but no retrievable text")
                else:
                    logger.info(f"⚠️ RAG match too low: {score:.4f} (Threshold: 0.2)")
            
            return "\n\n".join(context_parts)
        
        else:
            # Use simple vector store per namespace
            store = get_vector_store(namespace)
            results = store.search(query, top_k=top_k)
            
            context_parts = []
            for result in results:
                if result["score"] > 0.1:
                    context_parts.append(result["text"])
            
            return "\n\n".join(context_parts)
            
    except Exception as e:
        logger.error(f"Error retrieving context: {e}")
        return ""


def augment_prompt_with_rag(user_message: str, system_prompt: str, project_name: Optional[str] = None) -> str:
    """Augment the prompt with relevant context from knowledge base."""
    relevant_context = get_relevant_context(user_message, project_name=project_name)
    
    if relevant_context:
        augmented_prompt = (
            f"{system_prompt}\n\n"
            f"Relevant knowledge:\n{relevant_context}\n\n"
            f"User: {user_message}\n"
            f"Assistant:"
        )
    else:
        augmented_prompt = f"{system_prompt}\n\nUser: {user_message}\nAssistant:"
    
    return augmented_prompt


# ─────────────────────────────────────────────
# Test & Debugging
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🚀 CloudHalo RAG System with Pinecone\n")
    print(f"Using Pinecone: {is_using_pinecone}")
    print(f"Embedding Model: {EMBEDDING_MODEL_NAME}")
    print(f"Pinecone Index: {PINECONE_INDEX_NAME}\n")
    
    # Load knowledge base
    knowledge_base_path = Path(__file__).parent / "ollama_training_data_sample.jsonl"
    count = load_knowledge_base(str(knowledge_base_path))
    
    # Test queries
    test_queries = [
        "Write a welcome message",
        "How to handle support requests",
        "Create a business email"
    ]
    
    for query in test_queries:
        print(f"\n🔍 Query: {query}")
        context = get_relevant_context(query)
        print(f"📚 Context found: {'Yes' if context else 'No'}")
        if context:
            print(f"Context preview: {context[:200]}...")
        
        system_prompt = "You are CloudHalo AI, a helpful assistant."
        augmented = augment_prompt_with_rag(query, system_prompt)
        print(f"✅ RAG augmentation successful")
