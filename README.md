# From Prompt Parrots to Real Agents

**LevTech GreatMinds #10 Talk & Demos**

This repository demonstrates how to build real agentic AI systems using **OpenAI Agents library**, **FalkorDB**, and **Graphiti**—moving beyond simple prompt-response patterns to create agents with memory, knowledge, and reasoning capabilities.

---

## 📋 Overview

These demos explore:
- **Memory Graphs with Graphiti + FalkorDB** - Episodic memory for conversational agents
- **Knowledge Graphs with FalkorDB** - Structured domain knowledge for reasoning
- **Combining Both** - Customer support agent using memory + knowledge
- **OpenAI Agents Library** - Function tools and agent orchestration
- **Production-Ready Patterns** - Async/await, proper initialization, tool design

---

## 🗂️ Repository Structure

```
greatminds-demo/
├── demos/
│   ├── 01-memory-graph/       # Graphiti + FalkorDB for conversation memory
│   ├── 02-knowledge-graph/    # FalkorDB + Cypher for domain knowledge
│   └── 03-multi-agent/        # Combined: memory + knowledge graphs
└── README.md                  # This file
```

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.9+**
- **Docker** (for FalkorDB)
- **OpenAI API key**

### Setup
```bash
# Clone the repository
git clone <your-repo-url>
cd greatminds-demo

# Each demo is self-contained with its own:
# - requirements.txt
# - docker-compose.yml
# - .env.example
# - README.md with detailed instructions
```

---

## 📚 Demos Overview

### Demo 1: Follow-Up AI Agent (Memory Graph)
**Bureaucratic interaction tracker that learns domain dynamically through conversation**

**Use Case:** Managing ongoing cases with Israeli government agencies and service providers (tax authority, insurance, healthcare, utilities) - tracking state, deadlines, promises, and requirements without predefined ontology.

**Stack:**
- Graphiti for dynamic episodic memory (learns structure from conversation)
- FalkorDB as graph backend (port 6379)
- OpenAI Agents library (GPT-4)
- FastAPI server

**Key Features:**
- Tracks multiple parallel cases across organizations
- Learns domain structure dynamically (no fixed schema)
- Maintains state: Open → Submitted → Resolved
- Semantic search: "What am I waiting for?", "Show tax case status"
- Temporal reasoning: deadlines, durations, sequences
- Demonstrates WHY graph beats plain chat history

**Files:**
```
demos/01-memory-graph/
├── server.py                  # Follow-Up AI agent with bureaucratic instructions
├── tools/
│   ├── memory_tools.py        # search_memory, save_memory for case tracking
│   └── __init__.py
├── demo.py                    # Interactive CLI client
├── EXAMPLE_CONVERSATION.md    # Realistic Israeli bureaucracy example
├── GRAPH_EVOLUTION.md         # Visual guide: how graph grows over time
├── docker-compose.yml         # FalkorDB service
├── requirements.txt           # openai-agents, graphiti-core, falkordb
└── .env.example               # Configuration template
```

**Start Demo:**
```bash
cd demos/01-memory-graph
docker-compose up -d
pip install -r requirements.txt
cp .env.example .env  # Add OPENAI_API_KEY
python server.py      # Terminal 1
python demo.py        # Terminal 2

# Try: "I opened case #12345 with Tax Authority for refund"
# Try: "What's the status of my tax case?"
# Try: "What am I waiting for right now?"
```

**Key Insight:** Plain chat history can't track multiple ongoing cases. The memory graph provides structured state that persists across conversations. Delete the graph → lose all context.

---

### Demo 2: Knowledge Graph with FalkorDB
**Medical knowledge query system with two-step reasoning**

**Stack:**
- FalkorDB for knowledge storage (port 6379)
- YAML ontology definition
- OpenAI Agents library
- Cypher query generation

**Key Features:**
- Two-step query process (schema → generate query → execute → format)
- Externalized ontology in YAML
- Hospital procedures domain (surgery, CT scans, dependencies)
- Tool logging with 🔧 markers

**Files:**
```
demos/02-knowledge-graph/
├── server.py              # FastAPI + Agent
├── knowledge_graph.py     # HospitalKnowledgeGraph class
├── ontology.yaml          # Domain definition
├── tools/
│   ├── kg_tools.py        # get_ontology_schema, execute_cypher_query
│   └── __init__.py
├── demo.py                # Interactive CLI
├── docker-compose.yml     # FalkorDB service
├── requirements.txt       # openai-agents, falkordb, pyyaml
└── .env.example           # Configuration
```

**Start Demo:**
```bash
cd demos/02-knowledge-graph
docker-compose up -d
pip install -r requirements.txt
cp .env.example .env  # Add OPENAI_API_KEY
python server.py      # Terminal 1
python demo.py        # Terminal 2
```

**Try Asking:**
- "What must happen before surgery?"
- "What does a CT scan require?"
- "What will be blocked if the operating room is unavailable?"

---

### Demo 3: Customer Support with Memory + Knowledge
**Support chatbot combining both graph systems**

**Stack:**
- FalkorDB (port 6380) for both graphs
- Graphiti for session memory
- Knowledge graph for problems/solutions
- OpenAI Agents library
- Unified agent with 9 tools

**Key Features:**
- **Memory Tools (5 async):** start_session, record_issue, record_step, get_session_context, search_similar_past_issues
- **Knowledge Tools (4 sync):** get_knowledge_schema, search_problems, get_solutions, execute_knowledge_query
- Session tracking with ContextVar
- Customer support domain (auth, payment, email, database systems)

**Files:**
```
demos/03-multi-agent/
├── server.py              # FastAPI + Agent with both graphs
├── knowledge_graph.py     # SupportKnowledgeGraph class
├── ontology.yaml          # Support knowledge definition
├── tools/
│   ├── memory_tools.py    # 5 async Graphiti tools
│   ├── kg_tools.py        # 4 sync knowledge tools
│   └── __init__.py
├── demo.py                # Interactive CLI
├── test_scenario.py       # Automated verification
├── docker-compose.yml     # FalkorDB service
├── requirements.txt       # All dependencies
└── .env.example           # Configuration
```

**Start Demo:**
```bash
cd demos/03-multi-agent
docker-compose up -d
pip install -r requirements.txt
cp .env.example .env  # Add OPENAI_API_KEY
python server.py      # Terminal 1
python demo.py        # Terminal 2
# or
python test_scenario.py  # Automated test
```

---

## 🏗️ Architecture Patterns

All demos follow consistent patterns:

### Agent Library (openai-agents==0.6.2)
```python
from agents import Agent, function_tool

@function_tool
def my_tool(param: str) -> str:
    """Tool description for agent"""
    return result

agent = Agent(
    model="gpt-4o",
    instructions="System prompt",
    tools=[my_tool]
)
```

### Async Initialization
```python
async def initialize_services():
    """Initialize graphs and agent on startup"""
    global agent_instance
    # Setup FalkorDB, Graphiti, etc.
    agent_instance = Agent(...)

@app.on_event("startup")
async def startup_event():
    await initialize_services()
```

### Tool Design
- **Memory tools:** Async with ContextVar for user/session tracking
- **Knowledge tools:** Sync Cypher query execution
- **Logging:** Print statements with 🔧 markers
- **Error handling:** Try/except with user-friendly messages

### Database Configuration
- Demo 01: FalkorDB port 6379
- Demo 02: FalkorDB port 6379
- Demo 03: FalkorDB port 6380
- All use localhost by default (configurable via .env)

---

## 🎓 Key Takeaways

**Memory Graphs (Graphiti):**
- ✅ Episodic memory for conversations
- ✅ Automatic entity/relationship extraction
- ✅ Semantic search across history
- ✅ Time-aware context retrieval

**Knowledge Graphs (FalkorDB):**
- ✅ Structured domain knowledge
- ✅ Deterministic reasoning via Cypher
- ✅ Complex graph traversal queries
- ✅ Consistent, explainable answers

**Combining Both:**
- ✅ Knowledge provides expertise
- ✅ Memory provides context
- ✅ Agent orchestrates between both
- ✅ Powerful for support, research, analysis

---

## 📄 License

MIT License - feel free to use these demos for learning and building your own projects.

---

## 📧 Contact

Questions? Open an issue or reach out!

**Talk:** LevTech GreatMinds #10  
**Topic:** From Prompt Parrots to Real Agents  
**Date:** Dec 10th, 2025
