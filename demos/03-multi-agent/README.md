# Demo 03: Financial Crime Detection with Dual Graph Architecture

## 🎯 Overview

This demo demonstrates **intelligent money laundering detection** using a dual graph architecture:

- **Memory Agent**: Tracks investigation reasoning and history (Graphiti + FalkorDB) - **DYNAMIC MEMORY GRAPH**
- **Knowledge Agent**: Queries financial world structure (FalkorDB + Cypher) - **STATIC KNOWLEDGE GRAPH**
- **Orchestrator Agent**: Coordinates investigation workflow between specialized agents

**Dual Graph Architecture:**
- **Knowledge Graph** (Static): Financial world structure - companies, people, accounts, transactions, compliance rules
- **Memory Graph** (Dynamic): Investigation path - what was checked, what was found, reasoning steps

**Use Case:** Financial crime detection system that correlates structured financial relations with evolving investigations. The system detects suspicious money flows, compares to known patterns, tracks what has been investigated, avoids repeating analysis, and explains decisions clearly.

**Key Innovation:** Separates "the world" from "reasoning about the world" - knowledge graph stores facts, memory graph stores the investigation trail.

---

## 🏗️ Dual Graph Architecture

```
┌───────────────────────────────────────────────────────┐
│            Orchestrator Agent                         │
│    (Coordinates investigation workflow)               │
└────────────────┬──────────────────┬───────────────────┘
                 │                  │
                 ▼                  ▼
    ┌─────────────────────┐   ┌──────────────────────┐
    │  Memory Agent       │   │  Knowledge Agent     │
    │  (Investigation)    │   │  (Financial World)   │
    └──────────┬──────────┘   └──────────┬───────────┘
               │                         │
               ▼                         ▼
    ┌─────────────────────┐   ┌──────────────────────┐
    │  MEMORY GRAPH       │   │  KNOWLEDGE GRAPH     │
    │  (Graphiti)         │   │  (FalkorDB + Cypher) │
    │                     │   │                      │
    │  • Investigation    │   │  • Company           │
    │  • Finding          │   │  • Person            │
    │  • Analysis Step    │   │  • BankAccount       │
    │  • Evidence         │   │  • Transaction       │
    │  • Hypothesis       │   │  • Country           │
    │                     │   │  • Rule              │
    └─────────────────────┘   └──────────────────────┘
         DYNAMIC PATH              STATIC WORLD
```

**Dual Graph Separation:**
- **Knowledge Graph** = Structure of financial world (who owns what, money flows, rule violations)
- **Memory Graph** = Path taken through investigation (what we checked, what we found)
- Real agents need **BOTH** - world facts AND reasoning history

**Key Features:**
- Agents-as-tools pattern for clear delegation
- Investigation tracking prevents redundant analysis
- World queries remain separate from case history
- Explanations reference both structure and reasoning path
- Tool logging with 🔧 markers

---

## 🚀 Quick Start

### Quick Start with Script

```bash
cd demos/03-multi-agent
./start.sh
```

The script will:
- Check for `.env` file and API key
- Start FalkorDB (port 6382 for DB, 7302 for browser)
- Install dependencies
- Start the server
- Launch interactive demo

### Manual Start

If you prefer to start components manually:

```bash
cd demos/03-multi-agent
docker-compose up -d
```

This starts FalkorDB on port 6382 (avoiding conflicts with other demos).

### 2. Install Dependencies (if manual start)

```bash
pip install -r requirements.txt
```

### 3. Set OpenAI API Key (if manual start)

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 4. Start the Server (if manual start)

```bash
python server.py
```

Server will start on `http://localhost:8003`

### 5. Run Interactive CLI

```bash
# In a new terminal
python demo.py
```

Try:
- "Start an investigation for case CASE-2024-001"
- "Search for suspicious transaction patterns"
- "Trace the money flow from transaction TXN-2024-001"
- "What have we found so far in this investigation?"

### 6. Or Run Automated Test

```bash
python test_scenario.py
```

---

## 🔧 Configuration

### Ports
- **FalkorDB**: 6382 (Redis protocol)
- **FalkorDB Browser**: 7302 (Web UI)
- **API Server**: 8003

These ports are chosen to avoid conflicts with other demos.

### Environment Variables
Edit `.env` to configure:
- `OPENAI_API_KEY` - Your OpenAI API key (required)
- `MODEL_NAME` - Model to use (default: gpt-4o)
- `FALKORDB_HOST` - FalkorDB host (default: localhost)
- `FALKORDB_PORT` - FalkorDB port (default: 6382)
- `PORT` - Server port (default: 8003)

This verifies both graphs are being used correctly.

---

## 📂 Files

```
03-multi-agent/
├── server.py                # FastAPI + Agent with both graphs
├── knowledge_graph.py       # SupportKnowledgeGraph class
├── ontology.yaml            # Support knowledge definition
├── tools/
│   ├── __init__.py         # Tool exports
│   ├── memory_tools.py     # 5 async Graphiti tools
│   └── kg_tools.py         # 4 sync knowledge tools
├── demo.py                 # Interactive CLI client
├── test_scenario.py        # Automated verification test
├── docker-compose.yml      # FalkorDB service (port 6380)
├── requirements.txt        # All dependencies
└── .env.example            # Configuration template
```

---

## 🔧 How It Works

### 1. Knowledge Graph (FalkorDB)

**Domain:** Customer support for software systems

**Entities:**
- **Systems:** Authentication, Payment, Email, Database
- **Components:** LoginService, PasswordReset, PaymentGateway, EmailSMTP, etc.
- **Problems:** LoginFailure, PaymentDeclined, EmailNotSending, etc.
- **Solutions:** Step-by-step fixes with estimated time and success rates

**Relationships:**
```cypher
(System)-[:HAS_COMPONENT]->(Component)
(Problem)-[:AFFECTS]->(Component)
(Solution)-[:FIXES]->(Problem)
(Solution)-[:REQUIRES]->(Component)
(Problem)-[:RELATED_TO]->(Problem)
```

**Ontology defined in `ontology.yaml`:**
```yaml
entities:
  systems: [Authentication, Payment, Email, Database]
  components: [LoginService, PasswordReset, PaymentGateway, ...]
  problems: [LoginFailure, PaymentDeclined, EmailNotSending, ...]
  solutions: [ResetPassword, CheckPaymentGateway, VerifySMTP, ...]

relationships:
  system_components: [Authentication → LoginService, ...]
  problem_components: [LoginFailure → LoginService, ...]
  solution_problems: [ResetPassword → LoginFailure, ...]
```

### 2. Memory Graph (Graphiti + FalkorDB)

**Episodic Memory Structure:**

Graphiti tracks support sessions as episode groups:
- **Episodes:** Individual events (session start, issue reported, step taken)
- **Entities:** Automatically extracted (users, problems, systems, actions)
- **Facts:** Relationships extracted from conversations
- **Groups:** Sessions isolated by `session_id` (via ContextVar)

**Example Episode Flow:**
```
Session: session_abc123 (episode group)
├── Episode: "Support session started for user Alice"
├── Episode: "User reported: Can't log in to account"
├── Episode: "Identified problem: LoginFailure"
├── Episode: "Tried solution: Password reset"
├── Episode: "Result: Successful, user can now log in"
└── Graphiti extracts: Alice → REPORTED → LoginFailure
                       Alice → TRIED → PasswordReset
                       PasswordReset → FIXED → LoginFailure
```

**Features:**
- ✅ Semantic search across all past sessions
- ✅ Automatic entity and relationship extraction
- ✅ Time-aware context retrieval
- ✅ Session isolation (no cross-contamination)

---

## 🔄 Multi-Agent Workflow Example

### Conversation Flow:

**User:** "I can't log in to my account"

**Orchestrator Agent Internal Steps:**

1. Delegates to **memory_agent**: "Start a session for user Alice"
   - Memory Agent calls `start_session(user_id="alice", user_name="Alice")`
   - Creates episode group in Graphiti
   - 🔧 Tool log: "Created session abc123 for user alice"
   - Returns to Orchestrator: "Session started"

2. Delegates to **memory_agent**: "Record this issue"
   - Memory Agent calls `record_issue(description="Can't log in", problem_name="LoginFailure")`
   - Adds episode to Graphiti
   - 🔧 Tool log: "'Can't log in' (problem: LoginFailure)"
   - Returns to Orchestrator: "Issue recorded"

3. Delegates to **knowledge_agent**: "Search for login problems"
   - Knowledge Agent calls `search_problems(query="login")`
   - Queries FalkorDB knowledge graph
   - 🔧 Tool log: "search_problems - query='login'"
   - Returns to Orchestrator: LoginFailure details

4. Delegates to **knowledge_agent**: "Get solutions for LoginFailure"
   - Knowledge Agent calls `get_solutions(problem_name="LoginFailure")`
   - Gets solutions from knowledge graph
   - 🔧 Tool log: "get_solutions - problem='LoginFailure'"
   - Returns to Orchestrator: ["Reset password", "Unlock account", ...]

**Orchestrator synthesizes and responds:** "I see you're having trouble logging in. Let's try these solutions: 1) Reset your password, 2) Check if your account is locked..."

---

**User:** "I tried the password reset but it didn't work"

**Orchestrator Agent Internal Steps:**

1. Delegates to **memory_agent**: "Get the session context"
   - Memory Agent calls `get_session_context()`
   - Retrieves episodes from current session via Graphiti
   - 🔧 Tool log: "Found 1 issues, 0 steps"
   - Returns to Orchestrator: Previous issue details

2. Delegates to **memory_agent**: "Record that password reset failed"
   - Memory Agent calls `record_step(action="Password reset", result="Did not work", successful=False)`
   - Adds episode about attempted solution
   - 🔧 Tool log: "'Password reset' (successful: False)"
   - Returns to Orchestrator: "Step recorded"

3. Delegates to **knowledge_agent**: "Get alternative solutions"
   - Knowledge Agent calls `get_solutions("LoginFailure")` again
   - Returns remaining solutions
   - Returns to Orchestrator: Alternative fixes

4. Delegates to **memory_agent**: "Search for similar past cases"
   - Memory Agent calls `search_similar_past_issues(description="login password reset failed")`
   - Semantic search across all Graphiti episodes
   - 🔧 Tool log: "Found 3 similar cases"
   - Returns to Orchestrator: Similar cases with resolutions

**Orchestrator synthesizes and responds:** "I see the password reset didn't work. Based on similar cases, let's try: 1) Clear your browser cache, 2) Check for account suspension..."

---

## 🛠️ Agent Hierarchy & Tools

### Orchestrator Agent

**Role:** Coordinates between Memory and Knowledge agents  
**Tools:** 2 agent tools
- `memory_agent` - Delegates to Memory Agent
- `knowledge_agent` - Delegates to Knowledge Agent

**Instructions:** Never uses tools directly, only delegates to specialist agents

---

### Memory Agent (used as tool)

**Role:** Manages session tracking and conversation history  
**Tools:** 5 async functions using Graphiti + FalkorDB

1. **`start_session(user_id: str, user_name: str = "User") -> str`**
   - Creates episode group for tracking support session
   - Sets `current_session_id` and `current_user_id` ContextVar
   - Returns session ID

2. **`record_issue(description: str, problem_name: str = None) -> str`**
   - Adds episode to Graphiti about reported issue
   - Links to current session via episode group
   - Graphiti extracts entities and relationships automatically

3. **`record_step(action: str, result: str, solution_name: str = None, successful: bool = True) -> str`**
   - Adds episode about troubleshooting action taken
   - Records success/failure for learning
   - Graphiti builds knowledge graph from steps

4. **`get_session_context() -> str`**
   - Retrieves all episodes from current session
   - Uses Graphiti semantic search within episode group
   - Returns issues and steps taken so far

5. **`search_similar_past_issues(description: str) -> str`**
   - Semantic search across ALL sessions in Graphiti
   - Finds similar problems from past interactions
   - Returns cases with their resolutions

---

### Knowledge Agent (used as tool)

**Role:** Queries the knowledge graph for technical solutions  
**Tools:** 4 sync functions using FalkorDB + Cypher

1. **`get_knowledge_schema() -> str`**
   - Returns graph structure (entities, relationships, examples)
   - Like Demo 02's `get_ontology_schema()`

2. **`search_problems(query: str) -> str`**
   - Searches for problems matching keywords
   - Returns problem details (name, symptoms, severity)

3. **`get_solutions(problem_name: str) -> str`**
   - Gets all solutions for a specific problem
   - Returns steps, estimated time, success rate

4. **`execute_knowledge_query(cypher_query: str) -> str`**
   - Executes custom Cypher query on knowledge graph
   - For complex queries beyond predefined tools

---

## ✅ Testing

The `test_scenario.py` script verifies both graphs are working:

**What it tests:**
1. **Knowledge Graph:** Searches for problems and retrieves solutions
2. **Memory Graph:** Creates session and records issues/steps
3. **Context Memory:** Verifies agent remembers previous interactions
4. **Tool Integration:** All 9 tools execute without errors

**Run it:**
```bash
python test_scenario.py
```

Expected output:
- ✅ Knowledge graph queries successful
- ✅ Memory episodes created in Graphiti
- ✅ Session context retrieved
- ✅ Similar issues found from memory

---

## 🎓 Key Concepts

### Agents-as-Tools Pattern

This demo implements the **agents-as-tools pattern** from OpenAI:

```python
# Specialized agents
memory_agent = Agent(
    name="memory_agent",
    instructions="Manage session tracking and history...",
    tools=[start_session, record_issue, ...]
)

knowledge_agent = Agent(
    name="knowledge_agent", 
    instructions="Query knowledge graph for solutions...",
    tools=[get_knowledge_schema, search_problems, ...]
)

# Orchestrator uses agents as tools
orchestrator_agent = Agent(
    name="orchestrator_agent",
    instructions="Coordinate between specialized agents...",
    tools=[
        memory_agent.as_tool(
            tool_name="memory_agent",
            tool_description="Handles session tracking..."
        ),
        knowledge_agent.as_tool(
            tool_name="knowledge_agent",
            tool_description="Queries knowledge graph..."
        )
    ]
)
```

**Benefits of this pattern:**
- ✅ Clear separation of concerns (memory vs. knowledge)
- ✅ Each agent has focused, specialized role
- ✅ Orchestrator coordinates without knowing implementation details
- ✅ Easy to add new specialized agents
- ✅ Better than one agent with all tools (clearer reasoning)

### Why Multi-Agent?

| Architecture | Single Agent (9 tools) | Multi-Agent (2 agents as tools) |
|--------------|------------------------|----------------------------------|
| **Clarity** | ⚠️ Can confuse tool selection | ✅ Clear delegation path |
| **Maintainability** | ⚠️ Complex instructions | ✅ Focused agent roles |
| **Scalability** | ❌ Doesn't scale well | ✅ Add more specialist agents |
| **Debugging** | ⚠️ Hard to trace decisions | ✅ Clear agent boundaries |
| **Specialization** | ⚠️ One agent does everything | ✅ Expert agents |

**Real-World Benefits:**
- ✅ Memory Agent focuses on conversation continuity
- ✅ Knowledge Agent focuses on technical accuracy  
- ✅ Orchestrator focuses on user experience
- ✅ Each agent can be improved independently
- ✅ Clear traces show which agent handled what

---

## 🛠️ Customization

### Extend the Knowledge Base

Edit `ontology.yaml`:
```yaml
entities:
  systems:
    - id: Monitoring
      name: Monitoring System
      description: System monitoring and alerting
  
  problems:
    - id: AlertStorm
      name: Alert Storm
      symptoms: Too many alerts, system overwhelmed
      severity: High

relationships:
  solution_problems:
    - solution: ConfigureThresholds
      problem: AlertStorm
```

Restart server to reload.

### Customize Memory Behavior

Edit `tools/memory_tools.py`:
```python
# Adjust search parameters
results = await graphiti_instance.search(
    query,
    group_ids=[session_id],
    num_results=10,  # Get more results
    ...
)

# Change episode content
episode_body = f"""
Session: {session_id}
User: {user_name}
Issue: {description}
Problem: {problem_name}
Timestamp: {datetime.now()}
"""
```

---

## 📚 Further Reading

**Related Demos:**
- [Demo 01](../01-memory-graph/) - Graphiti episodic memory
- [Demo 02](../02-knowledge-graph/) - FalkorDB knowledge graphs

**Frameworks & Tools:**
- [Graphiti Documentation](https://github.com/getzep/graphiti)
- [FalkorDB Documentation](https://docs.falkordb.com/)
- [OpenAI Agents SDK](https://github.com/openai/openai-agents-python)

**Research:**
- [Multi-Agent Systems](https://arxiv.org/abs/2308.08155)
- [Memory-Augmented Agents](https://arxiv.org/abs/2304.03442)
- [Knowledge Graphs for AI](https://arxiv.org/abs/2003.02320)

---

**Start supporting: `python demo.py`** 🚀
