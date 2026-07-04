# SETUP GUIDE - API Keys and Configuration

## Quick Start - 3 Steps to Run

### Step 1: Create `.env` File
Create a file named `.env` in the project root directory (`C:\ai-knowledge-assistance\.env`) with:

```bash
# REQUIRED - Groq API key (for LLM) and provider settings
GROQ_API_KEY=your-groq-api-key-here
EMBEDDING_PROVIDER=huggingface
LLM_PROVIDER=groq

# Optional - Only change if Qdrant is not on localhost:6333
QDRANT_URL=http://localhost:6333

# Optional - Everything else has good defaults
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
LLM_MODEL=llama-3.3-70b-versatile
COLLECTION_NAME=documents
```

### Step 2: Start Qdrant
```bash
docker run -p 6333:6333 qdrant/qdrant:v1.7.0
```

### Step 3: Start Application
```bash
cd C:\ai-knowledge-assistance
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open browser: http://localhost:8000/docs

---

## Configuration Reference

### **CRITICAL** - Application Won't Work Without These

#### Groq API Key (LLM)
- **Variable**: `GROQ_API_KEY`
- **Format**: provider-specific value
- **Where to get**: from your Groq account or provider dashboard
- **Purpose**: Powers LLM calls (Groq)
- **Example**: `GROQ_API_KEY=xxxx`

#### Embeddings (HuggingFace)
- **Provider**: HuggingFace / sentence-transformers (no API key required for local models)
- **Variable**: `EMBEDDING_MODEL` (default: `BAAI/bge-small-en-v1.5`)
- **Purpose**: Generates vector embeddings for document chunks

### **Important** - Set if Not Using Defaults

#### Qdrant Connection
- **Variable**: `QDRANT_URL`
- **Default**: `http://localhost:6333`
- **When to change**: If Qdrant runs on different machine/port
- **Example**: `QDRANT_URL=http://my-qdrant-server:6333`

#### Qdrant API Key (Cloud Only)
- **Variable**: `QDRANT_API_KEY`
- **Default**: Empty (not needed for local)
- **When to set**: If using Qdrant Cloud
- **Example**: `QDRANT_API_KEY=my-cloud-api-key`

### **Optional** - Pre-configured with Good Defaults

| Variable | Default | Description | Can Change? |
|----------|---------|-------------|------------|
| `EMBEDDING_MODEL` | text-embedding-3-small | Model for document embeddings | Yes |
| `LLM_MODEL` | gpt-4o-mini | Model for answers | Yes |
| `COLLECTION_NAME` | documents | Qdrant collection name | Yes |
| `CHUNK_SIZE` | 1000 | Document chunk size (chars) | Yes |
| `CHUNK_OVERLAP` | 200 | Overlap between chunks | Yes |
| `LOG_LEVEL` | INFO | Logging verbosity | Yes |
| `ENVIRONMENT` | development | Deployment environment | Yes |

---

## How Configuration Works

### Loading Order
1. **Environment Variables** (highest priority)
   ```bash
   set GROQ_API_KEY=...
   set EMBEDDING_PROVIDER=huggingface
   ```

2. **.env File** (checked next)
   ```
   GROQ_API_KEY=...
   EMBEDDING_PROVIDER=huggingface
   ```

3. **Hard-coded Defaults** (lowest priority)
   - Only used if not set above

### Code Location
Settings are defined in: `app/core/config.py`
```python
# embedding_provider, llm_provider, groq_api_key, embedding_model, llm_model
```

---

## Setup Methods

### Method 1: .env File (RECOMMENDED for Development)
1. Create file: `C:\ai-knowledge-assistance\.env`
2. Add: `GROQ_API_KEY=...` and provider settings (see top of this guide)
3. Save and close
4. Start app (it auto-loads)

### Method 2: Environment Variables (RECOMMENDED for Production)

**Windows CMD**:
```cmd
set GROQ_API_KEY=...
set EMBEDDING_PROVIDER=huggingface
python -m uvicorn app.main:app
```

**Windows PowerShell**:
```powershell
$env:GROQ_API_KEY = "..."
$env:EMBEDDING_PROVIDER = "huggingface"
python -m uvicorn app.main:app
```

**Linux/Mac**:
```bash
export GROQ_API_KEY="..."
export EMBEDDING_PROVIDER="huggingface"
python -m uvicorn app.main:app
```

### Method 3: Python Code (Development Only)
```python
import os
os.environ['GROQ_API_KEY'] = '...'
os.environ['EMBEDDING_PROVIDER'] = 'huggingface'
from app.main import app
```

---

## Verification Steps

### 1. Check Configuration Loaded
```bash
cd C:\ai-knowledge-assistance
.\.venv\Scripts\python -c "from app.core.config import get_settings; s = get_settings(); print(f'Key set: {bool(s.openai_api_key)}'); print(f'Qdrant URL: {s.qdrant_url}')"
```

### 2. Test API Key Validity
```bash
curl https://api.openai.com/v1/models -H "Authorization: Bearer sk-..." | findstr /E "gpt-4|embedding"
```

### 3. Test Qdrant Connectivity
```bash
curl http://localhost:6333/health
# Should return: {"ok":true}
```

### 4. Test Application Health
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy"}
```

---

## Common Issues & Solutions

### Issue: "OpenAI API key is required"
**Cause**: API key not set
**Solution**:
```bash
# Check if .env exists
dir /b .env

# Check if environment variable is set
echo %OPENAI_API_KEY%

# If empty, create .env file with your key
# Then restart application
```

### Issue: "Failed to connect to Qdrant"
**Cause**: Qdrant not running
**Solution**:
```bash
# Start Qdrant
docker run -p 6333:6333 qdrant/qdrant:v1.7.0

# Verify it's running
curl http://localhost:6333/health
```

### Issue: "Invalid API key"
**Cause**: Wrong key or expired key
**Solution**:
1. Go to https://platform.openai.com/account/api-keys
2. Delete old key if expired
3. Create new key
4. Copy and paste into .env file

### Issue: ".env file not found" or "configuration error"
**Cause**: File in wrong location or format wrong
**Solution**:
```bash
# Verify file is in root directory
cd C:\ai-knowledge-assistance
dir /b .env

# Verify format (UTF-8, no quotes around values)
type .env

# Correct format:
OPENAI_API_KEY=sk-...
# Wrong format:
OPENAI_API_KEY="sk-..."
OPENAI_API_KEY='sk-...'
```

---

## Dependency Check

All dependencies are pre-installed. Verify with:

```bash
.\.venv\Scripts\pip list
```

Look for:
- ✓ langchain-openai
- ✓ qdrant-client
- ✓ fastapi
- ✓ pydantic-settings
- ✓ uvicorn

---

## Files That Use API Keys

1. **app/services/embedding_service.py**
   - Uses: `OPENAI_API_KEY`
   - Purpose: Generate embeddings for document chunks

2. **app/services/llm_service.py**
   - Uses: `OPENAI_API_KEY`
   - Purpose: Generate answers to questions

3. **app/api/dependencies.py**
   - Validates: `OPENAI_API_KEY` is set
   - Raises error if missing

---

## Production Deployment

### Recommended Configuration
```bash
# Environment variables (not .env file)
OPENAI_API_KEY=sk-...                    # Your production key
QDRANT_URL=https://your-qdrant-url       # Cloud Qdrant
QDRANT_API_KEY=your-api-key              # Cloud Qdrant credentials
ENVIRONMENT=production
LOG_LEVEL=WARNING
DEBUG=false
```

### Security Checklist
- [ ] API key has minimal required permissions
- [ ] Spending limits set on OpenAI account
- [ ] Environment variables used (not .env)
- [ ] No secrets in code or git repository
- [ ] Qdrant secured (API key + HTTPS if cloud)
- [ ] Access logs monitored
- [ ] Usage monitored for anomalies

---

## Help & Documentation

**OpenAI API Documentation**
- API Keys: https://platform.openai.com/account/api-keys
- Embeddings: https://platform.openai.com/docs/guides/embeddings
- Chat: https://platform.openai.com/docs/guides/gpt-4o-mini

**Qdrant Documentation**
- Getting Started: https://qdrant.tech/documentation/quick-start/
- API Reference: https://qdrant.tech/documentation/concepts/

**Application Documentation**
- IMPLEMENTATION_REPORT.md - Full system overview
- PHASE5_COMPLETE.md - Q&A system details
- PROJECT_COMPLETE.md - Project summary

---

## Summary Table

| Component | Key | Value | Where |
|-----------|-----|-------|-------|
| **OpenAI** | API Key | sk-... | .env or env var |
| **OpenAI** | Embedding Model | text-embedding-3-small | .env (optional) |
| **OpenAI** | LLM Model | gpt-4o-mini | .env (optional) |
| **Qdrant** | Server URL | http://localhost:6333 | .env (optional) |
| **Qdrant** | API Key | (if cloud) | .env (optional) |
| **App** | Collection Name | documents | .env (optional) |

---

## Next Steps

1. ✓ Understand where to set API key (this document)
2. → Create `.env` file with your OpenAI API key
3. → Start Qdrant server
4. → Start FastAPI application
5. → Test health endpoint
6. → Upload a document
7. → Ask a question

**Good luck! 🚀**
