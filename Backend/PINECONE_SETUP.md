# Pinecone Setup Guide for CloudHalo RAG

## Overview
The RAG system is now configured to use **Pinecone** for production-grade vector database storage with semantic embeddings.

## What Changed
- ✅ **Semantic Embeddings**: Uses `sentence-transformers` (all-MiniLM-L6-v2) instead of word-count
- ✅ **Pinecone Vector DB**: Scalable cloud-hosted vector database
- ✅ **Auto Fallback**: Falls back to in-memory store if Pinecone unavailable
- ✅ **Better RAG**: More accurate context retrieval for the LLM

---

## Quick Setup

### 1. Install Dependencies
```powershell
cd Backend
pip install -r requirements.txt
```

This installs:
- `pinecone-client==3.0.1` - Pinecone SDK
- `sentence-transformers==2.2.2` - For semantic embeddings
- `numpy` - Numerical operations

### 2. Verify .env Configuration
Your `.env` file already has the Pinecone settings:

```env
USE_PINECONE=true
PINECONE_API_KEY=pcsk_3QrQcD_65CVtS6B5MS3fDxsdfHKVAC5T5GQ1aSpa31QeNwGMyQqTXTpQYYAGwHtFYZ55iN
PINECONE_INDEX_NAME=cloudhalo-knowledge
PINECONE_ENVIRONMENT=us-east-1-aws
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

✅ **Already configured! No changes needed.**

### 3. Test the RAG System

```powershell
cd Backend
.\venv\Scripts\Activate.ps1
python rag_system_pinecone.py
```

**Expected Output:**
```
🚀 CloudHalo RAG System with Pinecone

Using Pinecone: True
Embedding Model: all-MiniLM-L6-v2
Pinecone Index: cloudhalo-knowledge

✅ Loaded 5 knowledge items

🔍 Query: Write a welcome message
📚 Context found: Yes
✅ RAG augmentation successful

🔍 Query: How to handle support requests
📚 Context found: Yes
✅ RAG augmentation successful

🔍 Query: Create a business email
📚 Context found: Yes
✅ RAG augmentation successful
```

---

## How It Works

### Architecture
```
User Query
    ↓
Embedding Model (sentence-transformers)
    ↓
Vector Embedding (384 dimensions)
    ↓
Pinecone Search (semantic similarity)
    ↓
Relevant Documents Retrieved
    ↓
Augmented Prompt
    ↓
AI Model (Ollama/llama-cpp)
    ↓
Response
```

### Key Improvements

| Feature | Old System | New System |
|---------|-----------|-----------|
| **Embedding** | Word count (basic) | Semantic (384-dim) |
| **Storage** | In-memory only | Pinecone cloud |
| **Similarity** | Bag-of-words | Cosine on embeddings |
| **Scalability** | Limited | Enterprise-grade |
| **Persistence** | None | Permanent |
| **Search Speed** | O(n) | O(1) approximate |

---

## Running Your App

### Start Backend with Pinecone RAG
```powershell
cd Backend
.\venv\Scripts\Activate.ps1
python run.py
```

### Start Frontend
```powershell
# In a new terminal
cd frontend
npm run dev
```

### Access
- **Backend API**: http://localhost:8002
- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8002/docs

---

## Monitoring & Debugging

### Check Pinecone Connection
```powershell
python rag_system_pinecone.py
```

### Check Logs
The system logs RAG initialization at startup:
```
✅ Embedding model loaded successfully
✅ Connected to Pinecone index: cloudhalo-knowledge
✅ Loaded 5 knowledge items
```

### Fallback Behavior
If Pinecone unavailable:
- ⚠️ System automatically falls back to in-memory SimpleVectorStore
- Performance reduced but functionality maintained
- Check logs for specific errors

---

## Configuration Options

### .env Variables
```env
# Enable/disable Pinecone
USE_PINECONE=true

# Your Pinecone API key (keep secret!)
PINECONE_API_KEY=your_api_key_here

# Index name (auto-created if doesn't exist)
PINECONE_INDEX_NAME=cloudhalo-knowledge

# Embedding model (from Hugging Face)
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### Available Embedding Models
You can change `EMBEDDING_MODEL` to any Hugging Face model:
- `all-MiniLM-L6-v2` (current - 384 dims) - fastest
- `all-mpnet-base-v2` (768 dims) - better quality
- `paraphrase-multilingual-mpnet-base-v2` (768 dims) - multilingual

Just change in `.env` and restart!

---

## Troubleshooting

### Issue: "pinecone-client not installed"
**Solution:**
```powershell
pip install pinecone-client==3.0.1
```

### Issue: "sentence-transformers not installed"
**Solution:**
```powershell
pip install sentence-transformers==2.2.2
```

### Issue: Connection fails to Pinecone
**Check:**
1. API key is correct in `.env`
2. Internet connection is active
3. Check Pinecone dashboard for API key validity

### Issue: "Using in-memory vector store (SimpleVectorStore)"
**This is OK!** The system automatically falls back. To use Pinecone:
1. Verify API key
2. Check `USE_PINECONE=true` in `.env`
3. Restart the application

---

## Next Steps

1. ✅ Install dependencies: `pip install -r requirements.txt`
2. ✅ Test RAG: `python rag_system_pinecone.py`
3. ✅ Start backend: `python run.py`
4. ✅ Start frontend: `npm run dev`
5. ✅ Test in browser: http://localhost:5173

---

## Support

For issues:
1. Check logs for errors
2. Verify `.env` configuration
3. Test Pinecone connection with: `python rag_system_pinecone.py`
4. Review Pinecone dashboard: https://app.pinecone.io

---

**Status**: ✅ Pinecone RAG System Ready!
