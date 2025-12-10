# Financial Crime Detection - Dual Graph Architecture

## 🏗️ Architecture Overview

This system uses **TWO CONCEPTUAL GRAPHS**:

### 1. Knowledge Graph (STATIC) - Financial World Structure
Stores facts about the financial world: entities, relationships, transactions, rules.
**Storage:** FalkorDB with direct Cypher queries

### 2. Memory Graph (DYNAMIC) - Investigation Reasoning
Stores investigation history: what was checked, findings, analysis steps, reasoning.
**Storage:** Graphiti + FalkorDB backend

**Key Principle:** World facts ≠ Investigation history

---

## 📊 Knowledge Graph (Financial World)

### Node Types

```
Country (5 nodes)
  ├─ name: string
  ├─ iso_code: string (e.g., "US", "CY", "PA")
  └─ risk_level: low|medium|high|sanctioned

Person (3 nodes)
  ├─ name: string
  ├─ id_number: string
  ├─ nationality: string
  ├─ date_of_birth: string
  └─ pep_status: boolean (Politically Exposed Person)

Company (4 nodes)
  ├─ name: string
  ├─ registration_number: string
  ├─ incorporation_date: string
  ├─ business_type: string
  └─ risk_score: float (0-10)

BankAccount (4 nodes)
  ├─ account_number: string (IBAN format)
  ├─ bank_name: string
  ├─ account_type: string
  ├─ balance: float
  └─ opened_date: string

Transaction (5 nodes)
  ├─ transaction_id: string
  ├─ amount: float
  ├─ currency: string
  ├─ date: string
  ├─ description: string
  └─ is_flagged: boolean

Rule (6 nodes) - Compliance patterns
  ├─ name: string
  ├─ description: string
  ├─ severity: critical|high|medium|low
  ├─ pattern_type: string (e.g., "multi_hop", "geography")
  └─ threshold: string
```

### Relationships (Financial World)

```
Person -[OWNS {percentage}]-> Company
Company -[OWNS]-> BankAccount
Company -[OWNS]-> Company (subsidiaries)
Transaction -[TRANSFERRED_FROM]-> BankAccount
Transaction -[TRANSFERRED_TO]-> BankAccount
Company|BankAccount -[OPERATES_IN]-> Country
Transaction -[VIOLATES]-> Rule
Person|Company -[CONNECTED_TO {relationship}]-> Person|Company
```

## 🧠 Memory Graph (Investigation Path)

The memory graph tracks **what the investigation agent has done**, stored via Graphiti.

### Conceptual Structure (stored as episodes/facts)

```
Investigation
  ├─ investigation_id: string
  ├─ case_id: string
  ├─ investigator_id: string
  ├─ start_time: datetime
  └─ initial_context: string

Finding
  ├─ finding_description: string
  ├─ evidence_type: string (e.g., "transaction_pattern", "entity_connection")
  ├─ entities_involved: list
  ├─ confidence_level: high|medium|low
  └─ timestamp: datetime

Analysis Step
  ├─ step_description: string (what was checked)
  ├─ query_type: string (e.g., "money_flow_trace", "pattern_search")
  ├─ entities_checked: list
  ├─ outcome: string (what was learned)
  └─ timestamp: datetime

Historical Pattern
  ├─ pattern_description: string
  ├─ similar_cases: list
  └─ outcomes: string
```

**Key Distinction:**
- Knowledge Graph stores: "Transaction TXN-2024-001 transferred $95k from US to Cyprus"
- Memory Graph stores: "Checked TXN-2024-001, found it's part of 3-hop layering pattern, high confidence"

---

## 📈 Example Financial Data

### Countries & Risk Levels
- **United States** (US) - Low risk
- **United Kingdom** (GB) - Low risk  
- **Cyprus** (CY) - Medium risk (offshore financial center)
- **Panama** (PA) - High risk (secrecy jurisdiction)
- **Iran** (IR) - Sanctioned

### Key Entities
- **David Cohen** - Israeli, 60% owner of TechCorp Ltd
- **Maria Petrova** - Cypriot, PEP, owns Cyprus Holdings & Panama Trade Corp
- **John Smith** - American, 55% owner of Global Exports Inc

### Suspicious Pattern Example
```
TXN-2024-001: $95k  US → Cyprus  (Flagged)
TXN-2024-002: $180k Cyprus → Panama (Flagged)
TXN-2024-003: $220k Panama → UK    (Flagged)

Pattern: 3-hop layering through high-risk jurisdictions
Violates: "Layering Pattern" rule (critical severity)
Total: $495k moved through shell companies
```

## 🔍 Example Queries

### Knowledge Graph Queries (Financial World)

#### Find flagged transactions from high-risk countries
```cypher
MATCH (t:Transaction)-[:TRANSFERRED_FROM]->(a:BankAccount)-[:OPERATES_IN]->(c:Country)
WHERE t.is_flagged = true AND c.risk_level IN ['high', 'sanctioned']
RETURN t.transaction_id, t.amount, c.name, c.risk_level
```

#### Trace multi-hop money flow
```cypher
MATCH path = (t1:Transaction)-[:TRANSFERRED_TO]->(a1:BankAccount)
<-[:TRANSFERRED_FROM]-(t2:Transaction)-[:TRANSFERRED_TO]->(a2:BankAccount)
<-[:TRANSFERRED_FROM]-(t3:Transaction)
WHERE t1.is_flagged = true
RETURN t1.transaction_id, t1.amount, a1.bank_name,
       t2.transaction_id, t2.amount, a2.bank_name,
       t3.transaction_id, t3.amount
```

#### Find companies owned by PEPs
```cypher
MATCH (p:Person {pep_status: true})-[:OWNS]->(c:Company)
RETURN p.name, c.name, c.risk_score, c.business_type
```

#### Check which rules a transaction violates
```cypher
MATCH (t:Transaction {transaction_id: 'TXN-2024-001'})-[:VIOLATES]->(r:Rule)
RETURN t.amount, t.description, r.name, r.severity, r.pattern_type
```

### Memory Graph Queries (Investigation History)

Via Graphiti semantic search:
- "What entities have we already checked?"
- "What findings have we recorded so far?"
- "Similar layering patterns from past investigations"
- "What was the outcome of checking Cyprus Holdings SA?"

---

## 🎯 Investigation Workflow Example

1. **Start Investigation** (Memory)
   ```
   investigation_id: investigation_20240110_120000_CASE-2024-001
   initial_context: "Flagged transaction TXN-2024-001"
   ```

2. **Search Patterns** (Knowledge)
   ```cypher
   MATCH (t:Transaction {is_flagged: true})-[:VIOLATES]->(r:Rule)
   RETURN t, r
   ```

3. **Record Finding** (Memory)
   ```
   finding: "Multi-hop layering pattern detected"
   evidence_type: "transaction_pattern"
   entities: "TXN-2024-001, TXN-2024-002, TXN-2024-003"
   confidence: "high"
   ```

4. **Trace Money Flow** (Knowledge)
   ```cypher
   MATCH path = (:Transaction {transaction_id: 'TXN-2024-001'})
   -[:TRANSFERRED_TO*1..3]->(:BankAccount)
   RETURN path
   ```

5. **Record Analysis Step** (Memory)
   ```
   step: "Traced flow from TXN-2024-001"
   entities_checked: "TXN-2024-001, Cyprus Holdings, Panama Trade"
   outcome: "Found 3-hop pattern through high-risk countries"
   ```

6. **Query History** (Memory)
   ```
   "What have we checked?"
   → Shows all analysis steps
   → Shows which entities already analyzed
   → Prevents redundant work
   ```

## 🚫 What NOT to Do

❌ Don't store investigation state in knowledge graph
❌ Don't merge the two graphs conceptually  
❌ Don't query memory graph for world facts
❌ Don't query knowledge graph for what was already checked

✅ Keep world structure and investigation path separate
✅ Use knowledge graph for "what exists"
✅ Use memory graph for "what we did"
    severity: high
    symptoms:
      - "Symptom 1"
      - "Symptom 2"
    common_causes:
      - "Cause 1"
      - "Cause 2"
    affects: ComponentName
```

### Add a Solution
```yaml
solutions:
  - name: NewSolution
    description: How to fix it
    steps:
      - "Step 1"
      - "Step 2"
      - "Step 3"
    estimated_time: "5-10 minutes"
    success_rate: "85%"
    fixes: ProblemName
    requires: ComponentName
```

### Link Related Problems
```yaml
problem_relationships:
  - source: Problem1
    target: Problem2
    type: RELATED_TO
    reason: "Why they're related"
```
