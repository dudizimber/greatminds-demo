# Demo 02: Knowledge Graph with FalkorDB

## 🎯 Overview

This demo shows how **knowledge graphs enable precise, structured reasoning** by encoding domain rules as explicit relationships in a graph database (FalkorDB).

Unlike prompt-based systems, this approach:
- ✅ **Guarantees consistency** - Same query, same answer
- ✅ **Provides provenance** - Every answer traces back to graph structure
- ✅ **Enables complex reasoning** - Graph traversal for dependencies and impact analysis
- ✅ **Scales efficiently** - Query performance independent of domain size

**Use Case:** Medical knowledge query system where an agent generates and executes Cypher queries to answer questions about hospital procedures.

---

## 🏥 Hospital Domain

The demo models a hospital's procedure workflow:

**Procedures**: Surgery, CT Scan, Blood Work, Pre-op Assessment, Post-op Care, MRI

**Relationships**:
- **Dependencies:** What must happen before (Surgery depends on CT Scan, Blood Work, Pre-op Assessment)
- **Requirements:** What's needed (Surgery requires Surgeon, Anesthesiologist, Operating Room, Surgical Tools)
- **Impact:** What gets blocked when resources unavailable

**Ontology defined in `ontology.yaml`:**
```yaml
entities:
  procedures: [Surgery, CTScan, BloodWork, ...]
  staff_roles: [Surgeon, Anesthesiologist, ...]
  rooms: [OperatingRoom, CTRoom, ...]
  equipment: [SurgicalTools, CTScanner, ...]

relationships:
  dependencies: [Surgery → CTScan, Surgery → BloodWork, ...]
  staff_requirements: [Surgery → Surgeon, ...]
  room_requirements: [Surgery → OperatingRoom, ...]
  equipment_requirements: [CTScan → CTScanner, ...]
```

---

## 🚀 Quick Start

### 1. Start FalkorDB

```bash
# Using Docker Compose (recommended)
docker-compose up -d

# Or directly with Docker
docker run -p 6379:6379 falkordb/falkordb:latest
```

### 2. Install Dependencies

```bash
cd demos/02-knowledge-graph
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

Server will start on `http://localhost:8001`

### 5. Run Interactive CLI

```bash
# In a new terminal
python demo.py
```

Try asking:
- "What must happen before surgery?"
- "What does a CT scan require?"
- "What will be blocked if the operating room is unavailable?"
- "List all procedures"

### 6. Or Query via HTTP

```bash
curl -X POST http://localhost:8001/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What must happen before surgery?"}'
```

Visit `http://localhost:8001/docs` for interactive API documentation.

## 📂 Files

```
02-knowledge-graph/
├── ontology.yaml            # Hospital domain ontology definition
├── knowledge_graph.py       # FalkorDB graph loader and query executor
├── server.py                # FastAPI server using agents library
├── demo.py                  # Interactive CLI client
├── tools/                   # Agent tools (like Demo 1)
│   ├── __init__.py
│   └── kg_tools.py          # Knowledge graph query tools
├── docker-compose.yml       # FalkorDB service definition
├── requirements.txt         # Python dependencies (agents, pyyaml)
└── .env.example             # Environment variables template
```

---

## 🔧 How It Works

### 1. Ontology Loading

The `HospitalKnowledgeGraph` class loads the ontology from YAML and builds the FalkorDB graph:

```python
class HospitalKnowledgeGraph:
    def __init__(self, host="localhost", port=6379):
        self.graph = FalkorDB(host=host, port=port).select_graph("hospital")
        self._load_ontology()
    
    def _load_ontology(self):
        with open("ontology.yaml") as f:
            ontology = yaml.safe_load(f)
        # Create nodes and relationships in FalkorDB
```

### 2. Knowledge Graph Structure

The graph uses **Cypher** (graph query language) with nodes and relationships:

```cypher
# Nodes
(p:Procedure {id: "Surgery", name: "Surgery", duration: 180, priority: "Critical"})
(s:StaffRole {id: "Surgeon", name: "Surgeon"})
(r:Room {id: "OR", name: "Operating Room"})

# Relationships
(Surgery)-[:DEPENDS_ON]->(CTScan)
(Surgery)-[:REQUIRES_STAFF]->(Surgeon)
(Surgery)-[:REQUIRES_ROOM]->(OR)
```

### 3. Agent with Two-Step Query Process

This demo uses a **two-step approach** for querying the knowledge graph:

**Step 1: Get Ontology Schema**
```python
@function_tool
def get_ontology_schema() -> str:
    """
    Returns the complete knowledge graph schema including:
    - All node types (Procedures, StaffRoles, Rooms, Equipment)
    - All relationship types (DEPENDS_ON, REQUIRES_STAFF, etc.)
    - Example Cypher queries
    - Property information
    """
    return kg_instance.get_ontology_schema()
```

**Step 2: Execute Generated Query**
```python
@function_tool
def execute_cypher_query(cypher_query: str) -> str:
    """
    Executes the Cypher query against FalkorDB and returns formatted results.
    Handles list serialization and error cases.
    """
    return kg_instance.execute_cypher(cypher_query)
```

**Agent Workflow:**
1. User asks: "What must happen before surgery?"
2. Agent calls `get_ontology_schema()` to understand graph structure
3. Agent generates Cypher query:
   ```cypher
   MATCH (p:Procedure {id: 'Surgery'})-[:DEPENDS_ON]->(prereq:Procedure)
   RETURN prereq.name
   ```
4. Agent calls `execute_cypher_query(query)`
5. Agent receives results: `["CT Scan", "Blood Work", "Pre-op Assessment"]`
6. Agent formats natural language response

**Why Two Steps?**
- ✅ Agent generates queries dynamically based on schema (no hardcoded templates)
- ✅ More flexible than predefined query functions
- ✅ Results are used as **context**, not the final answer
- ✅ Agent can reason about the data and provide explanations
- ✅ Supports arbitrary complex queries (dependencies, impact analysis, etc.)

### 4. Query Examples

**Dependencies**:
```cypher
MATCH (p:Procedure {id: $proc})-[:DEPENDS_ON]->(prereq:Procedure)
RETURN prereq.name
```

**Requirements**:
```cypher
MATCH (p:Procedure {id: $proc})
OPTIONAL MATCH (p)-[:REQUIRES_STAFF]->(staff:StaffRole)
OPTIONAL MATCH (p)-[:REQUIRES_ROOM]->(room:Room)
OPTIONAL MATCH (p)-[:REQUIRES_EQUIPMENT]->(equip:Equipment)
RETURN collect(staff.name), collect(room.name), collect(equip.name)
```

**Impact Analysis** (cascading):
```cypher
# Direct impact
MATCH (p:Procedure)-[:REQUIRES_ROOM]->(r:Room {id: $room})
RETURN p

# Indirect impact (depends on blocked procedures)
MATCH (dependent:Procedure)-[:DEPENDS_ON*]->(blocked:Procedure {id: $proc})
RETURN DISTINCT dependent
```

## 💡 Key Advantages

| Aspect | LLM Only | Knowledge Graph |
|--------|----------|-----------------|
| **Consistency** | Varies by prompt | Guaranteed |
| **Reasoning** | Probabilistic | Deterministic |
| **Explainability** | "Model said so" | "This relationship exists" |
| **Complex queries** | Limited | Graph traversal |
| **Updates** | Retrain/re-prompt | Update graph |

## 🎓 Key Takeaways

1. **Structure beats text** - Encoding domain rules as relationships enables precise reasoning
2. **Tools are key** - Agents need access to structured data, not just prompts
3. **Graph traversal** - Complex queries (dependencies, impact) solved with simple graph patterns
4. **Hybrid approach** - LLM for natural language understanding + Graph for reasoning

## 🛠️ Extending the Knowledge Graph

The ontology is defined in `ontology.yaml`. To add new entities or relationships:

```yaml
# Add a new procedure
entities:
  procedures:
    - id: MRI
      name: MRI Scan
      duration: 60
      priority: High

# Add a dependency
relationships:
  dependencies:
    - source: Surgery
      target: MRI

# Add resource requirements
  staff_requirements:
    - procedure: MRI
      staff: Radiologist
  
  room_requirements:
    - procedure: MRI
      room: CTRoom  # or add a new room
```

After modifying `ontology.yaml`, restart the server to reload the ontology.

## 🔗 Next Steps

In **Demo 3: Multi-Agent System**, you'll see how to combine:
- Memory graphs (Demo 1) - Conversation context
- Knowledge graphs (Demo 2) - Domain expertise
- Multiple agents - Specialized roles collaborating

## 📚 Further Reading

- [FalkorDB Documentation](https://docs.falkordb.com/)
- [Cypher Query Language](https://neo4j.com/docs/cypher-manual/current/)
- [Graph Databases vs Relational](https://neo4j.com/blog/why-graph-databases-are-the-future/)
- [Knowledge Graphs for AI](https://arxiv.org/abs/2003.02320)

---

## 🏗️ Architecture Pattern

This demo follows the same pattern as Demo 01:

**Consistent Elements:**
- ✅ `openai-agents==0.6.2` (OpenAI Agents library)
- ✅ Tools defined with `@function_tool` decorator
- ✅ `tools/` directory structure
- ✅ `async def initialize_services()` startup pattern
- ✅ Server uses `Agent` and `await Runner.run()`
- ✅ Interactive CLI client
- ✅ Docker Compose for FalkorDB
- ✅ `.env.example` for configuration

**Key Differences:**
- **Demo 01:** Memory graphs with Graphiti (temporal, conversational memory)
- **Demo 02:** Knowledge graphs with FalkorDB (structured domain knowledge)
- **Demo 02:** Two-step query process (schema → query → results as context)
- **Demo 01:** Async tools with ContextVar and locking
- **Demo 02:** Sync tools (Cypher execution doesn't need async)

---

## 🔗 Next Steps

In **Demo 03: Multi-Agent System**, you'll see how to combine:
- Memory graphs (Demo 01) - Session tracking and conversation history
- Knowledge graphs (Demo 02) - Domain expertise and solutions
- Single agent with access to both systems
- Customer support use case

---

**Start querying: `python demo.py`** 🚀
