# Demo 01: Follow-Up AI Agent (Memory-Based)

## 🎯 Overview

This demo shows **Follow-Up AI for bureaucratic interactions** - an agent that tracks ongoing cases with external organizations using **Graphiti + FalkorDB**. The agent:

- Learns organization structure dynamically (no predefined ontology)
- Tracks state across multiple parallel cases
- Remembers promises, deadlines, and requirements
- Connects related interactions over time
- Builds a memory graph from conversations

**Use Case:** Managing bureaucratic follow-up with Israeli government agencies and service providers (tax authority, insurance, healthcare, utilities, etc.).

**Key Insight:** Plain chat history can't track multiple ongoing cases. The graph provides structured state that persists across conversations.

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

Try example interactions:
- "I opened a tax refund case with רשות המסים last week, case #12345"
- "What's the status of my tax refund?"
- "They said they need my salary slip and ID copy by December 15th"
- "I need to send a reminder about my Clalit appointment request"

### 6. Or Query via HTTP

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "I opened case #789 with Bezeq about internet issues"}],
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

### 1. Dynamic Domain Learning

**No predefined ontology** - The graph structure emerges from conversations:

```
As users report interactions, Graphiti automatically discovers:

ENTITIES (nodes):
├─ Organizations: "Tax Authority", "Clalit", "Bezeq"
├─ Departments: "Claims Department", "Customer Support"
├─ People: "Dr. Cohen", "Agent Sarah", "Tax Inspector Levi"
├─ Cases: "Case #12345", "Refund Request #789"
├─ Messages: "Email from 05/12", "WhatsApp reply"
├─ Requirements: "Need salary slip", "Missing ID copy"
└─ Deadlines: "Response by 15/12", "Appointment on 20/12"

RELATIONSHIPS (edges) - learned from interaction language:
├─ OPENED: "I opened a case with..."
├─ REPLIED: "They replied saying..."
├─ REQUESTED: "They asked for..."
├─ PROMISED: "They said they'll respond by..."
├─ WAITING_FOR: "Still waiting for..."
├─ REMINDED: "I sent a reminder about..."
└─ REQUIRES: "They need document X"
```

### 2. Agent with Bureaucratic Memory Tools

The agent has access to two tools specialized for follow-up tracking:

**search_memory(query: str) -> str**
- Searches the graph for cases, status, promises, and deadlines
- Example queries:
  - "Tax Authority status" → finds all open tax cases
  - "What am I waiting for from Clalit?" → finds pending health interactions
  - "Bezeq deadline" → finds promised response dates
- Returns top 5 matching facts + most similar entity
- User-isolated using `group_ids=[user_id]`

**save_memory(user_message: str, key_information: str) -> str**
- Records interactions as episodes with bureaucratic context
- Example saves:
  - "Opened case #12345 with Tax Authority - Status: Waiting for documents"
  - "Clalit promised appointment by 15/12 - Contact: Dr. Cohen ext 456"
  - "Bezeq engineer coming 20/12 - Agent #789 confirmed"
- Uses locks to prevent concurrent writes
- Graphiti automatically extracts entities and relationships from natural language

### 3. Episode-Based Memory for Bureaucratic Tracking

Each interaction creates an episode with temporal context:

```python
await graphiti.add_episode(
    name=f"interaction_{timestamp}",
    episode_body="User: I called Bezeq support about internet issues\n"
                 "Agent: Case #789 opened, engineer coming 20/12, Agent #456",
    source=EpisodeType.message,
    source_description=f"Bureaucratic interaction with {user_id}",
    reference_time=datetime.now(timezone.utc),
    group_id=user_id
)
```

Graphiti automatically:
- Extracts entities: "Bezeq", "Case #789", "Agent #456", "Engineer", "20/12"
- Creates relationships: User OPENED Case #789, Bezeq PROMISED engineer by 20/12
- Maintains temporal order for tracking progress
- Builds a searchable temporal graph that grows over time

---

## 💬 Example Conversation (Israeli Bureaucracy)

This example shows the agent learning about bureaucratic interactions dynamically:

### Day 1: Opening Cases

**User:** היי, פתחתי תיק החזר מס ברשות המסים לפני שבוע. מספר תיק 2024-12345.

**Agent:** 
*[calls save_memory]*
Thanks for telling me. I've recorded that you opened tax refund case #2024-12345 with the Tax Authority (רשות המסים) last week. What's the current status?

**User:** They said I need to send a salary slip and ID copy by December 15th.

**Agent:**
*[calls save_memory]*
Got it - I've noted that Case #2024-12345 requires:
- Salary slip
- ID copy
- Deadline: December 15th

I'll help you track this. Let me know when you send the documents or if you need a reminder.

---

### Day 5: New Case + Status Check

**User:** I also opened a claim with Clalit (כללית) about dental treatment reimbursement. Case #DR-789. And what's happening with the tax thing?

**Agent:**
*[calls save_memory for Clalit case]*
*[calls search_memory("tax refund status")]*

I've recorded your new Clalit dental claim (Case #DR-789). 

Regarding your tax refund: Case #2024-12345 with the Tax Authority is still pending. You need to send:
- Salary slip
- ID copy
- **Deadline: December 15th (in 10 days!)**

Have you sent these documents yet?

**User:** Not yet, I'll do it today. For Clalit, they said someone from Claims Department will call me.

**Agent:**
*[calls save_memory]*
Perfect - I've updated:
- Tax case: Documents being sent today
- Clalit case: Claims Department will call you

When did they say they'd call?

---

### Day 10: Multiple Follow-Ups

**User:** What am I waiting for right now?

**Agent:**
*[calls search_memory("pending cases waiting for response")]*

You have 2 active cases:

**1. Tax Authority (רשות המסים) - Case #2024-12345**
- Status: Documents sent on Day 5 (salary slip + ID copy)
- Waiting for their response
- No deadline mentioned for their reply

**2. Clalit - Case #DR-789 (dental reimbursement)**
- Status: Waiting for Claims Department to call
- No specific deadline given

Would you like me to help draft a follow-up for either organization?

**User:** Yeah, I want to send a reminder to the tax authority. It's been 5 days since I sent the documents.

**Agent:**
*[calls search_memory("tax authority case details")]*

I can help you draft a reminder. Here's what I know:
- Case #2024-12345 opened ~15 days ago
- Documents (salary slip + ID) sent 5 days ago
- You submitted everything by their December 15th deadline

Would you like to email, call, or use their online system?

---

### Why the Graph Matters (Demonstration)

**Without the graph (plain chat history):**
```
User: "What's happening with my tax refund?"
Agent: "I don't see any information about a tax refund. Can you tell me about it?"
❌ Lost all context after the conversation
```

**With the graph:**
```
User: "What's happening with my tax refund?"
Agent: [searches graph]
✅ Finds: Case #2024-12345, Tax Authority, documents sent 5 days ago, deadline met
✅ Provides accurate status update
✅ Suggests next action (send reminder)
```

**If you delete the FalkorDB database:**
- All case tracking is lost
- Agent can't answer "what am I waiting for?"
- Can't remember which documents were sent where
- No awareness of deadlines or promises

**This proves the graph is not just "nice to have" - it's essential for tracking state.**

---

## 🧪 Testing the Demo

### 1. Test Memory Persistence

```bash
# Terminal 1: Start server
python server.py

# Terminal 2: First conversation
python demo.py
> I opened case #123 with the Tax Authority
> ^C (exit)

# Terminal 2: New conversation (same user_id)
python demo.py
> What cases do I have open?
# Agent should remember case #123!
```

### 2. Test Multi-Case Tracking

```bash
python demo.py
> I have 3 cases: Tax Authority #123, Clalit #456, Bezeq #789
> What's the status of my tax case?
> What am I waiting for from Clalit?
> Show me all my open cases
```

### 3. Test Graph Deletion Impact

```bash
# Check current cases
python demo.py
> List all my cases
# (Agent shows 3 cases)

# Delete the graph
docker exec -it falkordb-demo redis-cli
> SELECT 0
> FLUSHDB
> exit

# Try again
python demo.py
> List all my cases
# Agent can't find anything - proving the graph is essential
```

### 4. Test Learning Domain Structure

```bash
python demo.py
> I called Bezeq support and spoke to Agent #456
> (Agent saves: Bezeq organization, Agent #456 contact)

> Agent #456 said engineer coming Tuesday
> (Agent connects: Agent #456 PROMISED engineer visit)

> What did Agent 456 promise?
# Agent retrieves the promise from graph connections
```

---

## 🎓 Key Concepts

### Dynamic Domain Learning (No Fixed Ontology)
- **No predefined schema** - The graph structure emerges from conversations
- Graphiti automatically discovers:
  - Organizations: "Tax Authority", "Clalit", "Bezeq"
  - People: "Dr. Cohen", "Agent Sarah", "Inspector Levi"
  - Cases: "Case #12345", "Refund Request #789"
  - Actions: OPENED, REPLIED, REQUESTED, PROMISED, WAITING_FOR
- **Why this matters:** Same system works for ANY bureaucracy (not hardcoded for Israeli government)

### Episodic Memory for Interactions
- Each interaction becomes an episode with temporal context
- Episodes are linked through shared entities (organization, case, person)
- Enables tracking: "What happened after I sent the documents?"

### State vs. History
- **Chat history** = chronological text log (loses structure)
- **Memory graph** = structured state with relationships (maintains context)
- Example:
  - History: "Called Bezeq... sent email... got reply..."
  - Graph: `User ─OPENED→ Case#789 ─HANDLED_BY→ Agent#456 ─PROMISED→ Engineer visit by 20/12`

### Semantic Search with Graph Context
- Search by meaning: "What am I waiting for?" → finds all cases with WAITING_FOR status
- Returns connected facts: "Tax case requires documents by Dec 15" + "Documents: salary slip, ID copy"
- Entity-aware: Knows "Tax Authority" and "רשות המסים" refer to same organization

### User Isolation
- Each user has their own memory graph (`group_id`)
- No cross-contamination between users
- ContextVar + asyncio.Lock for thread-safe concurrency

---

## 💡 Why Graph Memory for Bureaucracy?

| Requirement | Plain Chat History | Graphiti + FalkorDB |
|-------------|-------------------|---------------------|
| **Multiple parallel cases** | Lost in text | Separate nodes tracked |
| **Status of each case** | Must re-read entire history | Direct graph query |
| **What was promised when** | Scattered across messages | PROMISED relationships with timestamps |
| **Which documents sent where** | Hard to find | Document nodes linked to cases |
| **Organizational structure** | Mentioned but not connected | Graph of departments, people, roles |
| **Temporal tracking** | Timestamp only | Full temporal graph with event ordering |

**Key Advantages:**
- ✅ Handles multiple ongoing cases without confusion
- ✅ Provides structured state (not just text logs)
- ✅ Learns domain from interactions (no hardcoding)
- ✅ Connects related information across time
- ✅ Enables proactive tracking (deadlines, pending items)

---

## 🛠️ Customization

### Adapt to Different Bureaucratic Contexts

Edit `server.py` agent instructions for different use cases:

**Healthcare Follow-Up:**
```python
instructions=(
    "You track medical appointments, test results, referrals, and prescriptions. "
    "Focus on: doctors, clinics, appointments, test dates, medication refills."
)
```

**Legal Case Management:**
```python
instructions=(
    "You track legal cases, court dates, document submissions, and attorney communications. "
    "Focus on: case numbers, court names, filing deadlines, opposing parties."
)
```

**Customer Support Tracking:**
```python
instructions=(
    "You track support tickets across vendors and service providers. "
    "Focus on: ticket numbers, vendors, product issues, escalations, SLAs."
)
```

### Adjust Memory Search Scope

Edit `tools/memory_tools.py`:

```python
# More results for complex cases
results = await graphiti_instance.search(query, ...)
for result in results[:10]:  # Get top 10 instead of 5
    ...

# Different search configuration
node_config = NODE_HYBRID_SEARCH_RRF.model_copy(deep=True)
node_config.limit = 10  # More entity matches
```

### Add Domain-Specific Episode Naming

```python
# In save_memory function
timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
episode_name = f"case_update_{timestamp}"  # More descriptive than generic timestamp
```

---

## 🌍 Real-World Applications

This pattern works for any domain with:
- ✅ Multiple ongoing processes (cases, requests, applications)
- ✅ External parties (organizations, departments, people)
- ✅ State tracking (open, pending, resolved)
- ✅ Temporal requirements (deadlines, promises, follow-ups)

**Example domains:**
- 🏛️ Government interactions (tax, immigration, permits)
- 🏥 Healthcare coordination (appointments, referrals, prescriptions)
- 📦 Order tracking (multiple vendors, shipments, returns)
- 🏗️ Construction projects (permits, inspections, contractors)
- 💼 B2B sales (multiple deals, stakeholders, timelines)
- 🎓 Academic applications (universities, deadlines, documents)

**Key insight:** When you need to track STATE across multiple entities over time, graph memory beats plain chat history.

---

## 🔗 Architecture Comparison

**Demo 01 (This Demo):** Memory Graph Only
- Learn domain dynamically from conversations
- No fixed ontology
- Best for: Evolving domains, personalized tracking

**Demo 02:** Knowledge Graph Only  
- Fixed schema with predefined rules
- Best for: Static domain knowledge, lookup tasks

**Demo 03:** Multi-Agent (Memory + Knowledge)
- Combines both: learned memory + fixed knowledge
- Orchestrator routes between memory and knowledge agents
- Best for: Complex systems needing both capabilities

---

## 📚 Learn More

- [Graphiti Documentation](https://github.com/graphiti-ai/graphiti)
- [FalkorDB Documentation](https://docs.falkordb.com)
- [OpenAI Agents SDK](https://github.com/openai/openai-agents-python)

---

## 🐛 Troubleshooting

**Agent doesn't remember past conversations:**
- Check FalkorDB is running: `docker ps | grep falkordb`
- Verify connection: Look for "✅ Connected to FalkorDB" in server logs
- Same `user_id` across sessions? Check demo.py USER_ID constant

**Memory search returns nothing:**
- Wait a few seconds after saving (Graphiti processes episodes asynchronously)
- Check episode was saved: Look for "save_memory" tool calls in responses
- Verify user_id isolation: Search only finds memories for same user_id

**FalkorDB connection fails:**
- Port conflict? Change FALKORDB_PORT in .env
- Docker not running? `docker-compose up -d`
- Check credentials if using authentication

---

**Ready to see multi-agent orchestration?** Check out [Demo 03: Multi-Agent System](../03-multi-agent/README.md)!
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
