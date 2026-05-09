"""
Script to load and store ollama_training_data_sample.jsonl into Pinecone
Run this after setting up Pinecone to populate the vector database
"""

import json
import os
import sys
from pathlib import Path
from typing import List, Tuple

# Check if sentence-transformers and pinecone are installed
try:
    from sentence_transformers import SentenceTransformer
    print("✅ sentence-transformers imported")
except ImportError:
    print("❌ sentence-transformers not installed. Install with: pip install sentence-transformers")
    sys.exit(1)

try:
    from pinecone import Pinecone
    print("✅ pinecone imported")
except ImportError:
    print("❌ pinecone not installed. Install with: pip install pinecone")
    sys.exit(1)

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "cloudhalo-knowledge")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
DATA_FILE = Path(__file__).parent / "ollama_training_data_sample.jsonl"

# Verify configuration
if not PINECONE_API_KEY:
    print("❌ PINECONE_API_KEY not found in .env")
    print(f"Current directory: {Path.cwd()}")
    print(f".env path: {Path(__file__).parent / '.env'}")
    sys.exit(1)

print(f"""
🚀 Pinecone Data Upload Script
================================
API Key: {PINECONE_API_KEY[:20]}...
Index Name: {PINECONE_INDEX_NAME}
Embedding Model: {EMBEDDING_MODEL_NAME}
Data File: {DATA_FILE}
""")

if not DATA_FILE.exists():
    print(f"❌ Data file not found: {DATA_FILE}")
    sys.exit(1)

print(f"✅ Data file found: {DATA_FILE}")

# Initialize Pinecone
print("\n📦 Initializing Pinecone...")
try:
    pc = Pinecone(api_key=PINECONE_API_KEY)
    print("✅ Pinecone connected")
except Exception as e:
    print(f"❌ Failed to connect to Pinecone: {e}")
    sys.exit(1)

# Check/create index
print(f"\n🔍 Checking index: {PINECONE_INDEX_NAME}")
try:
    indexes = pc.list_indexes()
    index_names = [idx.get('name') for idx in indexes.get('indexes', [])]
    
    if PINECONE_INDEX_NAME in index_names:
        print(f"✅ Index exists: {PINECONE_INDEX_NAME}")
    else:
        print(f"⏳ Creating index: {PINECONE_INDEX_NAME}")
        pc.create_index(
            name=PINECONE_INDEX_NAME,
            dimension=384,  # For all-MiniLM-L6-v2
            metric="cosine",
            spec={
                "serverless": {
                    "cloud": "aws",
                    "region": "us-east-1"
                }
            }
        )
        print(f"✅ Index created: {PINECONE_INDEX_NAME}")
except Exception as e:
    print(f"❌ Index error: {e}")
    sys.exit(1)

# Get index
try:
    index = pc.Index(PINECONE_INDEX_NAME)
    print(f"✅ Connected to index")
except Exception as e:
    print(f"❌ Failed to connect to index: {e}")
    sys.exit(1)

# Load embedding model
print(f"\n🧠 Loading embedding model: {EMBEDDING_MODEL_NAME}")
try:
    model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    print("✅ Embedding model loaded")
except Exception as e:
    print(f"❌ Failed to load embedding model: {e}")
    sys.exit(1)

# Load and process training data
print(f"\n📚 Loading training data from {DATA_FILE.name}")
documents: List[Tuple[str, List[float], dict]] = []

try:
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            if line.strip():
                try:
                    item = json.loads(line.strip())
                    prompt = item.get('prompt', '')
                    completion = item.get('completion', '')
                    
                    # Create combined text for embedding
                    combined_text = f"Q: {prompt}\nA: {completion}"
                    
                    # Generate embedding
                    embedding = model.encode(combined_text).tolist()
                    
                    # Create metadata
                    metadata = {
                        "text": combined_text,
                        "prompt": prompt[:500],  # Truncate for metadata
                        "completion": completion[:500],
                        "type": "training_example"
                    }
                    
                    doc_id = f"doc_{idx}"
                    documents.append((doc_id, embedding, metadata))
                    
                    print(f"  [{idx+1}] ✅ Processed: {prompt[:60]}...")
                    
                except json.JSONDecodeError as e:
                    print(f"  [{idx+1}] ❌ JSON parse error: {e}")
                except Exception as e:
                    print(f"  [{idx+1}] ❌ Error: {e}")

except Exception as e:
    print(f"❌ Failed to read data file: {e}")
    sys.exit(1)

print(f"\n✅ Loaded {len(documents)} documents")

# Upload to Pinecone
if documents:
    print(f"\n⬆️  Uploading {len(documents)} vectors to Pinecone...")
    try:
        # Upsert in batches
        batch_size = 100
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i+batch_size]
            index.upsert(vectors=batch)
            print(f"  Uploaded {min(i+batch_size, len(documents))}/{len(documents)} vectors")
        
        print(f"✅ Successfully uploaded {len(documents)} vectors to Pinecone!")
        
    except Exception as e:
        print(f"❌ Upload failed: {e}")
        sys.exit(1)
else:
    print("⚠️  No documents to upload")
    sys.exit(1)

# Verify upload
print(f"\n🔍 Verifying upload...")
try:
    stats = index.describe_index_stats()
    total_vectors = stats.get('total_vector_count', 0)
    print(f"✅ Index now contains {total_vectors} vectors")
except Exception as e:
    print(f"⚠️  Could not verify: {e}")

# Test search
print(f"\n🧪 Testing semantic search...")
try:
    test_query = "Write a welcome message"
    test_embedding = model.encode(test_query).tolist()
    
    results = index.query(
        vector=test_embedding,
        top_k=2,
        include_metadata=True
    )
    
    print(f"Test query: '{test_query}'")
    print(f"Found {len(results.get('matches', []))} results:")
    
    for i, match in enumerate(results.get('matches', []), 1):
        score = match.get('score', 0)
        text = match.get('metadata', {}).get('text', '')[:100]
        print(f"  [{i}] Score: {score:.3f} | {text}...")
        
except Exception as e:
    print(f"⚠️  Search test failed: {e}")

print(f"""
================================
✅ Upload Complete!
================================
Your training data is now stored in Pinecone.
Ready to use with the CloudHalo RAG system!

Next: Run the backend with: python run.py
""")
