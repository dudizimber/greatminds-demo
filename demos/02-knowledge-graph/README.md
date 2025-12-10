# Demo 02: Identity Detection with Knowledge Graphs

## 🎯 Overview

This demo shows how **knowledge graphs enable detection of sophisticated fraud patterns** by modeling relationships between digital identities, enabling cross-entity reasoning that would be impossible with simple keyword matching or isolated data analysis.

Unlike prompt-based or rule-based systems, this approach:
- ✅ **Reveals hidden connections** - Profiles sharing emails, IPs, or behavioral patterns
- ✅ **Provides explainability** - Every conclusion traces back to graph relationships
- ✅ **Enables pattern detection** - Coordinated networks, bot clusters, fraud rings
- ✅ **Scales to large networks** - Graph traversal handles millions of relationships efficiently

**Use Case:** Suspicious identity detection system where an agent analyzes OSINT signals to identify coordinated bot networks, disposable email usage, VPN-based coordination, and abnormal behavior patterns.

---

## 🔍 Identity Detection Domain

The demo models digital identity traces across platforms:

**Entities**:
- **Profiles**: User accounts with display names, creation dates, post counts, and risk scores
- **Emails**: Email addresses (disposable vs legitimate domains)
- **Usernames**: Username patterns (sequential, random, normal)
- **IPs**: IP addresses (VPN/proxy detection, geolocation)
- **Platforms**: Social media platforms (Twitter, Reddit, Facebook)
- **Signals**: Suspicious behavior indicators (coordinated posting, rapid account creation)
- **Clusters**: Groups of related suspicious profiles

**Relationships**:
- **USES_EMAIL** → Profile is associated with an email
- **SHARES_IP** → Profile accessed from this IP
- **FLAGGED_AS** → Profile exhibits suspicious signal
- **BELONGS_TO** → Profile belongs to coordinated cluster
- **CONNECTED_TO** → Direct connection between profiles
- **APPEARS_ON** → Profile exists on platform

**Ontology defined in `ontology.yaml`:**
```yaml
entities:
  profiles: [profile_001 (john_smith_2024), profile_002 (john_smith_2025), ...]
  emails: [tempmail001@tempmail.com (disposable), mike.johnson@gmail.com (legitimate), ...]
  ips: [185.220.101.45 (VPN, Netherlands), 192.168.1.100 (direct, USA), ...]
  signals: [coordinated_posting (Critical), disposable_email_usage (Medium), ...]
  clusters: [cluster_alpha (3 profiles, Critical risk), ...]

relationships:
  uses_email: [profile_001 → tempmail001@tempmail.com, profile_002 → tempmail001@tempmail.com, ...]
  shares_ip: [profile_001 → 185.220.101.45, profile_002 → 185.220.101.45, ...]
  flagged_as: [profile_001 → coordinated_posting, profile_001 → vpn_access, ...]
  belongs_to: [profile_001 → cluster_alpha, profile_002 → cluster_alpha, ...]
```

---

## 🚀 Quick Start

### Option A: Automated Setup (Recommended)

```bash
cd demos/02-knowledge-graph

# Edit .env if needed (or script will copy .env.example)
./start.sh
```

The script will:
- ✅ Check for `.env` file and create it from `.env.example` if needed
- ✅ Start FalkorDB with Docker Compose (ports 6380, 7301)
- ✅ Install Python dependencies
- ✅ Start the server in the background
- ✅ Launch the interactive CLI demo

### Option B: Manual Setup

### 1. Start FalkorDB

```bash
# Using Docker Compose (recommended)
docker-compose up -d

# FalkorDB runs on port 6380 (Redis) and 7301 (Browser UI)
# Different from demo-01 to avoid conflicts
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
- "Which profiles share the same email address?"
- "Show me profiles using disposable emails"
- "What suspicious signals does profile_001 have?"
- "Find coordinated profiles that share both email and IP"
- "Show me all profiles in cluster_alpha"
- "Which profiles are using VPNs and flagged for coordinated posting?"

### 6. Or Query via HTTP

```bash
curl -X POST http://localhost:8001/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Which profiles share the same email address?"}'
```

Visit `http://localhost:8001/docs` for interactive API documentation.

**Ports Used:**
- `6380` - FalkorDB Redis interface (different from demo-01's 6379)
- `7301` - FalkorDB Browser UI (different from demo-01's 7300)
- `8001` - API Server

## 📂 Files

```
02-knowledge-graph/
├── ontology.yaml            # Identity detection ontology definition
├── knowledge_graph.py       # FalkorDB graph loader and query executor
├── server.py                # FastAPI server using agents library
├── demo.py                  # Interactive CLI client
├── start.sh                 # Automated startup script
├── demo_questions.txt       # Example questions for the demo
├── tools/                   # Agent tools
│   ├── __init__.py
│   └── kg_tools.py          # Knowledge graph query tools
├── docker-compose.yml       # FalkorDB service definition (ports 6380, 7301)
├── requirements.txt         # Python dependencies (agents, pyyaml)
└── .env.example             # Environment variables template
```

---

## 🔧 How It Works

### 1. Ontology Loading

The `IdentityKnowledgeGraph` class loads the ontology from YAML and builds the FalkorDB graph:

```python
class IdentityKnowledgeGraph:
    def __init__(self, host="localhost", port=6379):
        self.graph = FalkorDB(host=host, port=port).select_graph("identity_detection")
        self._populate_graph()
    
    def _populate_graph(self):
        with open("ontology.yaml") as f:
            ontology = yaml.safe_load(f)
        # Create nodes and relationships in FalkorDB
```

### 2. Knowledge Graph Structure

The graph uses **Cypher** (graph query language) with nodes and relationships:

```cypher
# Nodes
(p:Profile {id: "profile_001", display_name: "john_smith_2024", risk_score: 85.5})
(e:Email {id: "tempmail001@tempmail.com", disposable: true})
(ip:IP {id: "185.220.101.45", country: "Netherlands", is_vpn: true})
(s:Signal {id: "coordinated_posting", severity: "Critical"})
(c:Cluster {id: "cluster_alpha", name: "Coordinated Network Alpha", size: 3})

# Relationships
(profile_001)-[:USES_EMAIL]->(tempmail001@tempmail.com)
(profile_001)-[:SHARES_IP]->(185.220.101.45)
(profile_001)-[:FLAGGED_AS]->(coordinated_posting)
(profile_001)-[:BELONGS_TO]->(cluster_alpha)
(profile_001)-[:CONNECTED_TO]->(profile_002)
```

### 3. Agent with Two-Step Query Process

This demo uses a **two-step approach** for querying the knowledge graph:

**Step 1: Get Ontology Schema**
```python
@function_tool
def get_ontology_schema() -> str:
    """
    Returns the complete knowledge graph schema including:
    - All node types (Profile, Email, Username, IP, Platform, Signal, Cluster)
    - All relationship types (USES_EMAIL, SHARES_IP, FLAGGED_AS, BELONGS_TO, CONNECTED_TO)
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
1. User asks: "Which profiles share the same email address?"
2. Agent calls `get_ontology_schema()` to understand graph structure
3. Agent generates Cypher query:
   ```cypher
   MATCH (p1:Profile)-[:USES_EMAIL]->(e:Email)<-[:USES_EMAIL]-(p2:Profile)
   WHERE p1.id < p2.id
   RETURN p1.display_name, p2.display_name, e.id, e.disposable
   ```
4. Agent calls `execute_cypher_query(query)`
5. Agent receives results showing profiles sharing emails with disposable status
6. Agent explains WHY this is suspicious: "These profiles share a disposable email and were created within 24 hours..."

**Why Two Steps?**
- ✅ Agent generates queries dynamically based on schema (no hardcoded templates)
- ✅ More flexible than predefined query functions
- ✅ Results are used as **context**, not the final answer
- ✅ Agent can reason about the data and provide explanations
- ✅ Supports arbitrary complex queries (dependencies, impact analysis, etc.)

### 4. Query Examples

**Find Profiles Sharing Resources**:
```cypher
# Profiles sharing same email
MATCH (p1:Profile)-[:USES_EMAIL]->(e:Email)<-[:USES_EMAIL]-(p2:Profile)
WHERE p1.id < p2.id
RETURN p1.display_name, p2.display_name, e.id, e.disposable

# Profiles sharing same IP
MATCH (p1:Profile)-[:SHARES_IP]->(ip:IP)<-[:SHARES_IP]-(p2:Profile)
WHERE p1.id < p2.id
RETURN p1.display_name, p2.display_name, ip.id, ip.is_vpn
```

**Detect Coordination Patterns**:
```cypher
# Profiles sharing BOTH email AND IP (strong coordination signal)
MATCH (p1:Profile)-[:USES_EMAIL]->(e:Email)<-[:USES_EMAIL]-(p2:Profile),
      (p1)-[:SHARES_IP]->(ip:IP)<-[:SHARES_IP]-(p2)
WHERE p1.id < p2.id
RETURN p1.display_name, p2.display_name, e.id, ip.id
```

**Analyze Suspicious Signals**:
```cypher
# Profiles with multiple high-severity signals
MATCH (p:Profile)-[:FLAGGED_AS]->(s:Signal)
WITH p, COUNT(s) as signal_count, COLLECT(s.id) as signals
WHERE signal_count >= 3
RETURN p.display_name, p.risk_score, signal_count, signals
ORDER BY p.risk_score DESC
```

**Cluster Analysis**:
```cypher
# Profiles in high-risk clusters
MATCH (p:Profile)-[:BELONGS_TO]->(c:Cluster)
WHERE c.risk_level = 'Critical'
RETURN c.name, COLLECT(p.display_name) as members, AVG(p.risk_score) as avg_risk
```

## 💡 Key Advantages Over Keyword Search

| Aspect | Keyword Search | Knowledge Graph |
|--------|----------------|-----------------|
| **Pattern Detection** | Misses cross-entity patterns | Reveals hidden connections |
| **Explainability** | "Keyword matched" | "Shares email AND IP from same VPN" |
| **Coordination** | Cannot detect | Graph traversal finds networks |
| **Risk Assessment** | Isolated signals | Aggregated relationship analysis |
| **False Positives** | High (isolated matches) | Low (requires multiple connections) |

**What the Graph Reveals That Keyword Search Cannot:**
- 🔗 Profiles sharing disposable emails created within 24 hours
- 🌐 Coordinated VPN usage across multiple accounts
- 📊 Clusters of accounts with identical posting patterns
- 🎯 Indirect connections through shared resources (email → IP → platform)
- ⚠️ Risk amplification when multiple weak signals combine

## 🎓 Key Takeaways

1. **Relationships reveal fraud** - Cross-entity patterns (shared emails, IPs, behavior) expose coordination
2. **Graph-based explainability** - Every conclusion traces to explicit relationships, not black-box scoring
3. **Static ontology, dynamic queries** - Pre-defined structure enables real-time pattern detection
4. **Agent generates queries** - No hardcoded rules; agent reasons about graph structure
5. **Without the graph = blind** - Remove relationships, and the agent cannot detect sophisticated patterns

## 🛠️ Extending the Knowledge Graph

The ontology is defined in `ontology.yaml`. To add new entities or relationships:

```yaml
# Add a new suspicious profile
entities:
  profiles:
    - id: profile_007
      display_name: suspicious_bot_123
      created_date: "2024-12-10"
      post_count: 450
      risk_score: 92.0

# Add new signal types
  signals:
    - id: image_hash_duplication
      type: content
      severity: Critical

# Connect profile to resources and signals
relationships:
  uses_email:
    - profile: profile_007
      email: random8492@guerrillamail.com
  
  shares_ip:
    - profile: profile_007
      ip: 185.220.101.46
  
  flagged_as:
    - profile: profile_007
      signal: image_hash_duplication
    - profile: profile_007
      signal: coordinated_posting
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
- **Demo 02:** Knowledge graphs with FalkorDB (static ontology, cross-entity reasoning)
- **Demo 02:** Two-step query process (schema → query → explainable results)
- **Demo 01:** Async tools with ContextVar and locking
- **Demo 02:** Sync tools (Cypher execution doesn't need async)
- **Demo 02:** Emphasis on explainability: WHY a profile is suspicious, not just that it is

---

## 🔗 Next Steps

In **Demo 03: Multi-Agent System**, you'll see how to combine:
- Memory graphs (Demo 01) - Session tracking and conversation history
- Knowledge graphs (Demo 02) - Identity detection and pattern analysis
- Single agent with access to both systems
- Real-world investigation scenario

---

**Start querying: `python demo.py`** 🚀
