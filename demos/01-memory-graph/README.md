# Demo 01: Memory Graph with Graphiti

## 🎯 Overview

This demo shows how **Graphiti enables episodic memory** for conversational AI agents. Using FalkorDB as the graph backend, agents can:

- Remember facts across conversations
- Search semantically for relevant context
- Extract entities and relationships automatically
- Maintain user-isolated memory spaces
- Track temporal context

**Use Case:** Personal assistant that remembers your preferences, past conversations, and context over time.

---

## 🚀 Quick Start

### 1. Start FalkorDB

```bash
# Using Docker Compose (recommended)
docker-compose up -d

# Or directly with Docker
docker run -p 6379:6379 -p 3000:3000 falkordb/falkordb:latest
```

### 2. Install Dependencies

```bash
cd demos/01-memory-graph
pip install -r requirements.txt
```

### 3. Set OpenAI API Key

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 4. Start the Server

```bash
python server.py
```

Server will start on `http://localhost:8000`

### 5. Run Interactive CLI

```bash
# In a new terminal
python demo.py
```

Try:
- "My name is Alice and I love hiking"
- "What's my favorite hobby?"
- "I work as a software engineer at Acme Corp"
- "Where do I work?"

### 6. Or Query via HTTP

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "My name is Alice"}],
    "user_id": "user123"
  }'
```

Visit `http://localhost:8000/docs` for interactive API documentation.

---

## 📂 Files

```
01-memory-graph/
├── server.py              # FastAPI server with Agent
├── tools/
│   ├── __init__.py       # Tool exports
│   └── memory_tools.py   # search_memory, save_memory
├── demo.py               # Interactive CLI client
├── docker-compose.yml    # FalkorDB service
├── requirements.txt      # Dependencies (openai-agents, graphiti-core)
└── .env.example          # Environment variables template
```

---

## 🔧 How It Works

### 1. Graphiti with FalkorDB Backend

```python
from graphiti_core import Graphiti
from graphiti_core.driver.falkordb_driver import FalkorDriver

# Initialize driver
driver = FalkorDriver(
    host="localhost",
    port=6379,
    username=None,
    password=None
)

# Create Graphiti instance
graphiti = Graphiti(graph_driver=driver)
```

### 2. Agent with Memory Tools

The agent has access to two tools:

**search_memory(query: str) -> str**
- Searches Graphiti for relevant facts using semantic similarity
- Returns top 5 matching facts/relationships
- Also retrieves most similar entity (node)
- User-isolated using `group_ids=[user_id]`

**save_memory(user_message: str, key_information: str) -> str**
- Stores important information as Graphiti episodes
- Creates episodes with temporal context
- Uses locks to prevent concurrent writes
- Graphiti automatically extracts entities and relationships

### 3. Episode-Based Memory

Graphiti uses **episodes** (events with temporal context):

```python
await graphiti.add_episode(
    name=f"conversation_{timestamp}",
    episode_body="User: My name is Alice\nAssistant: I'll remember that...",
    source=EpisodeType.message,
    source_description=f"Chat with {user_id}",
    reference_time=datetime.now(timezone.utc),
    group_id=user_id  # Isolate memory per user
)
```

Graphiti automatically:
- Extracts entities (Alice, hiking, Acme Corp)
- Creates relationships (Alice LIKES hiking, Alice WORKS_AT Acme Corp)
- Builds a searchable temporal graph

### 4. Async Operations with Locking

To prevent race conditions when multiple messages arrive:

```python
from contextvars import ContextVar
import asyncio

current_user_id: ContextVar[str] = ContextVar('current_user_id', default='default_user')
user_locks: Dict[str, asyncio.Lock] = {}

# Get or create lock for user
if user_id not in user_locks:
    user_locks[user_id] = asyncio.Lock()

async with user_locks[user_id]:
    await graphiti.add_episode(...)
```

### 5. Agent Workflow

```
User: "My name is Alice and I love hiking"
  ↓
Agent: Decides to call save_memory tool
  ↓
save_memory("My name is Alice...", "User's name is Alice, loves hiking")
  ↓
Graphiti creates episode → extracts entities → builds graph
  ↓
Agent: "I'll remember that you're Alice and you love hiking!"

---

User: "What's my favorite hobby?"
  ↓
Agent: Calls search_memory("favorite hobby")
  ↓
search_memory returns: ["User loves hiking"]
  ↓
Agent: "Your favorite hobby is hiking!"
```

---

## 🎓 Key Concepts

### Episodic Memory
- Each conversation turn becomes an episode
- Episodes have timestamps and context
- Graphiti connects episodes through extracted entities

### Semantic Search
- Find relevant facts by meaning, not keywords
- Embedding-based similarity matching
- Returns facts ranked by relevance

### Entity Extraction
- Automatic identification of people, places, concepts
- Relationship inference (LIKES, WORKS_AT, etc.)
- Graph structure emerges from conversations

### User Isolation
- Each user has their own memory space (`group_id`)
- No cross-contamination between users
- ContextVar ensures thread-safe user tracking

---

## 💡 Why Graphiti + FalkorDB?

| Feature | Traditional Vector DB | Graphiti + FalkorDB |
|---------|----------------------|---------------------|
| **Search** | Semantic similarity | Semantic + Graph traversal |
| **Relationships** | None | Automatic extraction |
| **Temporal** | Timestamp only | Full temporal graph |
| **Entities** | Embedded in text | Explicit nodes |
| **Reasoning** | Retrieval only | Graph queries + LLM |

**Advantages:**
- ✅ Relationships between facts (not just isolated snippets)
- ✅ Entity-aware memory (knows "Alice" across conversations)
- ✅ Temporal context (when things happened)
- ✅ Graph reasoning (find connected facts)

---

## 🛠️ Customization

### Change Memory Behavior

Edit `tools/memory_tools.py`:

```python
# Adjust number of results
results = await graphiti_instance.search(query, ...)
for result in results[:10]:  # Get top 10 instead of 5
    ...

# Change search configuration
node_config = NODE_HYBRID_SEARCH_RRF.model_copy(deep=True)
node_config.limit = 5  # More nodes
```

### Adjust Agent Behavior

Edit `server.py`:

```python
agent_instance = Agent(
    model=MODEL_NAME,
    instructions="""You are a helpful assistant with memory.
    
    IMPORTANT: Always search memory first before answering questions about the user.
    When you learn new information, save it using save_memory.
    Combine multiple facts into a single save_memory call.
    """,
    tools=[search_memory, save_memory]
)
```

---

## 🔗 Next Steps

In **Demo 2: Knowledge Graph**, you'll see how to:
- Encode structured domain knowledge
- Use Cypher queries for deterministic reasoning
- Combine knowledge graphs with memory graphs

---

## 📚 Further Reading

- [Graphiti Documentation](https://github.com/getzep/graphiti)
- [FalkorDB Documentation](https://docs.falkordb.com/)
- [Episodic Memory in AI](https://arxiv.org/abs/2304.03442)
- [Graph-Based Memory Systems](https://arxiv.org/abs/2308.08155)

---

**Start chatting: `python demo.py`** 🚀
