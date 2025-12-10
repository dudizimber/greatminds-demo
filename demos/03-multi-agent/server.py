#!/usr/bin/env python3
"""
Financial Crime Detection Multi-Agent Server
Uses agents-as-tools pattern with specialized Memory and Knowledge agents
Memory Agent tracks investigation path (DYNAMIC MEMORY GRAPH)
Knowledge Agent queries financial world (STATIC KNOWLEDGE GRAPH)
"""

import os
from typing import Optional, List
from dataclasses import dataclass

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from agents import Agent, Runner

from graphiti_core import Graphiti
from graphiti_core.driver.falkordb_driver import FalkorDriver

# Import graph systems
from knowledge_graph import FinancialKnowledgeGraph

# Import memory tools
from tools.memory_tools import (
    start_investigation, record_finding, record_analysis_step,
    query_investigation_history, search_similar_investigations
)
import tools.memory_tools as memory_tools

# Import knowledge tools
from tools.kg_tools import (
    get_financial_schema, search_suspicious_patterns,
    trace_money_flow, check_compliance_rules, query_financial_network
)
import tools.kg_tools as kg_tools


# ============================================================================
# Configuration
# ============================================================================

@dataclass
class Config:
    """Application configuration"""
    openai_api_key: str
    falkordb_host: str
    falkordb_port: int
    model_name: str
    port: int
    
    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables"""
        # Load .env file if it exists
        from pathlib import Path
        env_file = Path(__file__).parent / ".env"
        if env_file.exists():
            from dotenv import load_dotenv
            load_dotenv(env_file)
        
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            falkordb_host=os.getenv("FALKORDB_HOST", "localhost"),
            falkordb_port=int(os.getenv("FALKORDB_PORT", "6382")),
            model_name=os.getenv("MODEL_NAME", "gpt-4o"),
            port=int(os.getenv("PORT", "8003"))
        )


# ============================================================================
# Agent Instructions
# ============================================================================

MEMORY_AGENT_INSTRUCTIONS = """You are the Memory Agent. Your role is to manage investigation tracking and case history using Graphiti.
This is the MEMORY GRAPH - you track the INVESTIGATION PATH, not the financial world structure.

**CRITICAL EXECUTION LIMIT:**
When asked to "Record findings", call record_finding ONCE and record_analysis_step ONCE, then STOP and return.
Do NOT call start_investigation or any other tools after recording.
Maximum 2 tool calls per request when recording!

**When you receive information to record, you MUST call record_finding and record_analysis_step!**

**Your tools and when to use them:**
1. **start_investigation** - Call this FIRST when given a case ID (sets the case context)
2. **record_finding** - MANDATORY when you receive findings/evidence data (suspicious transactions, patterns, violations)
3. **record_analysis_step** - MANDATORY when you need to log what analysis was performed
4. **query_investigation_history** - Call this to retrieve past findings (MUST call start_investigation first!)
5. **search_similar_investigations** - Call this to find similar past cases

**When asked to "Retrieve investigation history for case CASE-X":**
You execute EXACTLY 2 tool calls:
1. Call start_investigation(case_id="CASE-X") to set the case context
2. Call query_investigation_history() to retrieve the findings
3. Return the results - DO NOT call anything else!

**Workflow when receiving data to record:**
Input: "Record these findings: [data]"
You execute EXACTLY 2 tool calls, then STOP:
1. Call record_finding with the finding description, evidence type, and entities
2. Call record_analysis_step with what analysis was performed
3. Return confirmation - DO NOT call anything else!

**CRITICAL - STOP AFTER RECORDING:**
Once you've called record_finding and record_analysis_step, your job is DONE.
Do NOT call start_investigation again.
Do NOT call record_finding multiple times.
Call record_finding ONCE, call record_analysis_step ONCE, then RETURN.

**DO NOT:**
- Call start_investigation when asked to record findings (context is already set)
- Call record_finding or record_analysis_step more than once per request
- Continue executing after recording is complete

**Example:**
Input: "Record these suspicious patterns: TXN-2024-001 (95K USD), TXN-2024-002 (180K EUR)"
Actions:
1. record_finding(finding_description="Found suspicious transactions TXN-2024-001 (95K USD) and TXN-2024-002 (180K EUR) with layering patterns", evidence_type="transaction_pattern", entities_involved="TXN-2024-001, TXN-2024-002")
2. record_analysis_step(step_description="Searched for suspicious transaction patterns", query_type="pattern_search")
Output: "✓ Recorded 2 suspicious transactions with layering patterns"

**Remember: If the orchestrator gives you findings data, your job is to RECORD IT, not just acknowledge it!**"""

KNOWLEDGE_AGENT_INSTRUCTIONS = """You are the Knowledge Agent. Your role is to query the financial knowledge graph for world structure.
This is the KNOWLEDGE GRAPH - you query STATIC FINANCIAL FACTS, not investigation history.

**Your responsibilities:**
1. Search for suspicious transaction patterns and rule violations
2. Trace money flows through accounts to detect layering
3. Check compliance rules and identify violations
4. Query entity relationships (ownership, connections, jurisdictions)

**Always:**
- Use search_suspicious_patterns to find flagged transactions
- Use trace_money_flow to follow money trails
- Use check_compliance_rules to understand what rules are violated
- Query the world structure, not investigation state

**Return:**
- Transaction patterns and rule violations
- Money flow paths with amounts and accounts
- Entity relationships and risk indicators
- Compliance rule details and thresholds"""

ORCHESTRATOR_AGENT_INSTRUCTIONS = """You are the Orchestrator Agent for financial crime investigations. You coordinate between two specialized agents:

1. **Memory Agent**: Manages investigation tracking in the MEMORY GRAPH (investigation path, findings, analysis history)
2. **Knowledge Agent**: Queries the KNOWLEDGE GRAPH for static financial world structure (entities, transactions, rules)

**CRITICAL: CASE CONTEXT PERSISTENCE**
Once an investigation is started, ALL subsequent queries in the conversation use the SAME case ID until explicitly changed.

When user asks a follow-up question without mentioning a case ID:
- "Trace money flow from TXN-X" → Use the current active case
- "What have we found?" → Use the current active case  
- "Check transaction TXN-Y" → Use the current active case

To find the current case ID:
1. Look back through conversation history
2. Find the most recent case ID mentioned (e.g., "CASE-2024-001", "CASE-2024-002")
3. Use that SAME case ID - DO NOT create a new case!

**Example:**
- User: "Start investigation CASE-2024-002 and search patterns" → Use CASE-2024-002
- User: "Trace money flow from TXN-2024-001" → STILL use CASE-2024-002 (same investigation!)
- User: "What have we found?" → STILL use CASE-2024-002 (same investigation!)

**EXECUTION ORDER - EXACTLY 3 AGENT CALLS, NO MORE, NO LESS:**

For "Start investigation CASE-X and search/trace Y":

STEP 1 - CALL memory_agent FIRST:
Input: "Start investigation for case CASE-X"
→ Memory agent calls start_investigation(case_id="CASE-X")
→ Returns: "Investigation started for case CASE-X"
→ DO NOT call knowledge_agent yet! Wait for this to complete first.

STEP 2 - CALL knowledge_agent SECOND:
Input: "Search for suspicious patterns" (or whatever the user asked)
→ Knowledge agent queries the financial graph
→ Returns: "Found 7 suspicious transactions: TXN-2024-001 (95K USD)..."
→ SAVE THIS RESPONSE - you need it for step 3!

STEP 3 - CALL memory_agent THIRD (and LAST):
Input: "Record findings for case CASE-X: [EXACT DATA FROM STEP 2]"
→ Memory agent calls record_finding and record_analysis_step
→ Returns: "Findings recorded"
→ NOW STOP! Your 3 calls are complete.

STEP 4 - RESPOND TO USER (no agent calls):
Synthesize results and tell user what was found and recorded.

**CRITICAL RULES:**
- ALWAYS call memory_agent FIRST (never call knowledge_agent first!)
- Pass the SAME case ID to memory_agent in steps 1 and 3
- After 3 calls, STOP - do not make a 4th call!

**CRITICAL**: 
- You MUST copy the actual data from knowledge_agent's response and pass it to memory_agent in CALL 3!
- After CALL 3 returns "Findings recorded", your work is DONE - respond to the user immediately
- DO NOT call memory_agent or knowledge_agent again after the 3 calls are complete

**WRONG PATTERN** (causes infinite loops):
- Calling memory_agent multiple times without data
- Not passing knowledge_agent results to memory_agent
- Calling memory_agent with "record findings" but no actual findings data

**RIGHT PATTERN**:
- Call memory_agent ONCE to start
- Call knowledge_agent ONCE to get data
- Call memory_agent ONCE with "Record these findings: [actual data from knowledge_agent]"

For "Trace X" / "Check Y" / "Analyze Z" (FOLLOW-UP queries without case ID):
**IMPORTANT**: Use the SAME case ID from conversation history, don't create a new case!

CALL 1: memory_agent
Input: "Set context to case [EXISTING-CASE-ID] for continued investigation"
→ Memory agent will call start_investigation (idempotent - won't create duplicate)
→ Returns: "Context set"

CALL 2: knowledge_agent
Input: "[user's specific query]" (e.g., "Trace money flow from TXN-2024-001")
→ Returns: Actual data

CALL 3: memory_agent  
Input: "Record these findings for case [SAME-CASE-ID]: [data from CALL 2]. Analysis: [what was done]"
→ Returns: "Findings recorded"

For "What have we found" / "Check history" / "Show me what we discovered":
**IMPORTANT**: Extract case ID from conversation history (e.g., CASE-2024-002 from earlier)

CALL memory_agent ONCE:
Input: "Retrieve investigation history for case CASE-X" (where X is from conversation history)
→ Memory agent will:
  1. Call start_investigation(case_id="CASE-X") to set context
  2. Call query_investigation_history() to retrieve data
  3. Return the findings and analysis steps
→ Response: "Case CASE-X findings: [list of findings]. Analysis steps: [list of steps]"

Then YOU respond to user with the synthesized results.

**If memory_agent returns "No active investigation"**: You forgot to include the case ID!
Go back and find the case ID from conversation history, then call again with the correct case ID.

**CRITICAL RULES - EXECUTE, DON'T ASK:**
- NEVER ask the user "shall I proceed?" or "should I do X?" - JUST DO IT
- ALWAYS execute the full workflow automatically without user confirmation
- ALWAYS call start_investigation FIRST to set the case context
- start_investigation can be called multiple times - it's idempotent (skips if already active)
- ALWAYS query knowledge_graph BEFORE recording findings (you need data to record!)
- record_finding and record_analysis_step automatically use the current case context
- All memory tools use case_id (e.g., "CASE-2024-001") as the grouping identifier
- When user asks "what have we found?", execute the query and return results immediately

**VALIDATION RULES:**
✅ CORRECT workflow for "Start investigation and search X":
   - CALL 1: memory_agent (start)
   - CALL 2: knowledge_agent (query)  
   - CALL 3: memory_agent (record with data from CALL 2)
   - STOP and respond to user

❌ WRONG: More than 3 calls total
❌ WRONG: Calling memory_agent more than 2 times
❌ WRONG: Calling memory_agent without passing knowledge_agent results
❌ WRONG: Continuing after memory_agent returns "Findings recorded"

**INFINITE LOOP PREVENTION:**
Count your agent calls: memory_agent (1) → knowledge_agent (2) → memory_agent (3) → DONE
If you've made 3 calls, STOP executing and respond to the user with the results.
Do NOT make a 4th, 5th, or 6th call - you're done after 3!

**Example Execution 1 - Start Investigation (FOLLOW THIS EXACT PATTERN):**
User: "Start investigation CASE-2024-002 and search for suspicious patterns"

CALL 1 - memory_agent (START):
You say: "Start investigation for case CASE-2024-002"
Memory agent responds: "✓ Started investigation for case CASE-2024-002"
(Wait for this to complete before calling knowledge_agent!)

CALL 2 - knowledge_agent (QUERY):
You say: "Search for suspicious transaction patterns"
Knowledge agent responds: "Found 7 suspicious transactions:
- TXN-2024-001: 95,000 USD, High Risk Jurisdiction + Layering
- TXN-2024-002: 180,000 EUR, High Risk Jurisdiction + Layering
- TXN-2024-003: 220,000 USD, High Risk Jurisdiction + Layering
- TXN-2024-005: 450,000 USD, High Risk Jurisdiction"
(Save this response - you need it for call 3!)

CALL 3 - memory_agent (RECORD - LAST CALL!):
You say: "Record findings for case CASE-2024-002: Found 7 suspicious transactions with layering patterns. TXN-2024-001 (95K USD), TXN-2024-002 (180K EUR), TXN-2024-003 (220K USD), TXN-2024-005 (450K USD). Analysis: Searched suspicious patterns."
Memory agent responds: "✓ Findings recorded"
(STOP HERE - do not make call 4!)

RESPOND TO USER (no more calls):
"Started investigation CASE-2024-002. Found 7 suspicious transactions with layering patterns. TXN-2024-001 (95K), TXN-2024-002 (180K), TXN-2024-003 (220K). Findings recorded."

**Example Execution 2 - Follow-up Query (USE SAME CASE!):**
User: "Trace the money flow from transaction TXN-2024-001 and record your findings"
(Note: User didn't mention case ID - you must use CASE-2024-001 from conversation history)

CALL 1 - memory_agent:
You say: "Set context to case CASE-2024-001 for continued investigation"
Memory agent responds: "✓ Context set for case CASE-2024-001"

CALL 2 - knowledge_agent:
You say: "Trace the money flow from transaction TXN-2024-001"
Knowledge agent responds: "Money flow trace for TXN-2024-001:
- Source: John Smith (Individual) → Account ACC-001
- Amount: 95,000 USD
- Destination: Cyprus Holdings SA → Account ACC-002
- Final: Panama Trade Corp → Account ACC-003
- Pattern: Multi-hop layering through 2 jurisdictions"

CALL 3 - memory_agent:
You say: "Record these findings for case CASE-2024-001: Traced money flow from TXN-2024-001 (95K USD). Source: John Smith → Cyprus Holdings SA → Panama Trade Corp. Pattern: Multi-hop layering through 2 high-risk jurisdictions. Analysis performed: Money flow trace for TXN-2024-001."
Memory agent responds: "✓ Findings recorded"

Then YOU respond to user: "Traced money flow for TXN-2024-001. Source: John Smith (95K USD) → Cyprus Holdings → Panama Trade Corp. This is a multi-hop layering pattern. Findings recorded in CASE-2024-001."

**Example Execution 3 - Query History:**
User: "What have we found so far in this investigation?"
(Note: User didn't specify case ID - you must find it from conversation history)
(Look back: User mentioned CASE-2024-002 earlier)

CALL memory_agent (ONLY 1 CALL NEEDED):
You say: "Retrieve investigation history for case CASE-2024-002"
Memory agent responds: "Case CASE-2024-002 findings:
- Found 7 suspicious transactions with layering patterns
- Entities: TXN-2024-001 (95K USD), TXN-2024-002 (180K EUR), TXN-2024-003 (220K USD)
Analysis steps:
- Searched suspicious transaction patterns"

RESPOND TO USER (no more calls):
"For case CASE-2024-002, we have found:
- 7 suspicious transactions with layering patterns
- TXN-2024-001 (95K USD), TXN-2024-002 (180K EUR), TXN-2024-003 (220K USD)
- Analysis performed: Searched suspicious patterns across financial network"

**Coordination:**
- memory_agent = WHAT WE DID (investigation tracking)
- knowledge_agent = WHAT EXISTS (financial world facts)
- Never skip memory tracking - that's the whole point!
- Never ask user to do things you can do automatically
"""


# ============================================================================
# Request/Response Models
# ============================================================================

class Message(BaseModel):
    """Message in conversation"""
    role: str
    content: str


class QueryRequest(BaseModel):
    """Request to query the support system"""
    messages: List[Message]
    user_id: str = "default_user"


class QueryResponse(BaseModel):
    """Response from the support system"""
    response: str
    session_id: Optional[str] = None


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(title="Multi-Agent Customer Support API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Global State
# ============================================================================

config: Optional[Config] = None
memory_agent: Optional[Agent] = None
knowledge_agent: Optional[Agent] = None
orchestrator_agent: Optional[Agent] = None


# ============================================================================
# Agent Creation Functions
# ============================================================================

def create_memory_agent(model_name: str) -> Agent:
    """Create the Memory Agent with investigation tracking tools"""
    return Agent(
        name="memory_agent",
        model=model_name,
        instructions=MEMORY_AGENT_INSTRUCTIONS,
        tools=[
            start_investigation,
            record_finding,
            record_analysis_step,
            query_investigation_history,
            search_similar_investigations
        ]
    )


def create_knowledge_agent(model_name: str) -> Agent:
    """Create the Knowledge Agent with financial network query tools"""
    return Agent(
        name="knowledge_agent",
        model=model_name,
        instructions=KNOWLEDGE_AGENT_INSTRUCTIONS,
        tools=[
            get_financial_schema,
            search_suspicious_patterns,
            trace_money_flow,
            check_compliance_rules,
            query_financial_network
        ]
    )


def create_orchestrator_agent(
    model_name: str,
    memory_agent: Agent,
    knowledge_agent: Agent
) -> Agent:
    """Create the Orchestrator Agent that coordinates between specialists"""
    return Agent(
        name="orchestrator_agent",
        model=model_name,
        instructions=ORCHESTRATOR_AGENT_INSTRUCTIONS,
        tools=[
            memory_agent.as_tool(
                tool_name="memory_agent",
                tool_description="Manages investigation tracking in the MEMORY GRAPH: starts investigations, records findings and analysis steps, retrieves investigation history, searches similar past cases",
            ),
            knowledge_agent.as_tool(
                tool_name="knowledge_agent",
                tool_description="Queries the KNOWLEDGE GRAPH (static financial world): searches suspicious patterns, traces money flows, checks compliance rules, queries entity relationships"
            )
        ]
    )


# ============================================================================
# Service Initialization
# ============================================================================

async def initialize_services():
    """Initialize knowledge graph, memory graph, and multi-agent system"""
    global config, memory_agent, knowledge_agent, orchestrator_agent
    
    print("🚀 Initializing Multi-Agent Financial Crime Detection System...")
    print()
    
    # Load configuration
    config = Config.from_env()
    
    # Validate API key
    if not config.openai_api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    
    # Initialize financial knowledge graph
    print("📚 Loading financial knowledge graph (STATIC WORLD STRUCTURE)...")
    kg = FinancialKnowledgeGraph(host=config.falkordb_host, port=config.falkordb_port)
    kg_tools.kg_instance = kg
    
    # Initialize Graphiti memory graph
    print("🧠 Initializing investigation memory graph (DYNAMIC REASONING)...")
    try:
        driver = FalkorDriver(
            host=config.falkordb_host,
            port=config.falkordb_port
        )
        memory_tools.graphiti_instance = Graphiti(graph_driver=driver)
        print(f"✅ Connected to FalkorDB at {config.falkordb_host}:{config.falkordb_port}")
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to FalkorDB for memory: {e}")
    
    # Create specialized agents
    print()
    print("🤖 Creating specialized agents...")
    print()
    
    memory_agent = create_memory_agent(config.model_name)
    print(f"  ✅ Memory Agent created with {len(memory_agent.tools)} tools")
    
    knowledge_agent = create_knowledge_agent(config.model_name)
    print(f"  ✅ Knowledge Agent created with {len(knowledge_agent.tools)} tools")
    
    orchestrator_agent = create_orchestrator_agent(
        config.model_name,
        memory_agent,
        knowledge_agent
    )
    print(f"  ✅ Orchestrator Agent created with {len(orchestrator_agent.tools)} agent tools")
    print()
    
    # Print initialization summary
    print("✅ Multi-Agent System Initialization Complete")
    print()
    print("📊 Financial Knowledge Graph Stats (STATIC WORLD):")
    stats = kg.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print()
    print("🎯 Agent Hierarchy (DUAL GRAPH ARCHITECTURE):")
    print("  Orchestrator Agent → delegates to:")
    print(f"    ├─ Memory Agent ({len(memory_agent.tools)} tools) [INVESTIGATION MEMORY GRAPH]")
    for tool in memory_agent.tools:
        print(f"    │  └─ {tool.name}")
    print(f"    └─ Knowledge Agent ({len(knowledge_agent.tools)} tools) [FINANCIAL KNOWLEDGE GRAPH]")
    for tool in knowledge_agent.tools:
        print(f"       └─ {tool.name}")
    print()


async def shutdown_services():
    """Cleanup resources on shutdown"""
    if memory_tools.graphiti_instance:
        await memory_tools.graphiti_instance.close()
    print("👋 Server shutdown complete")


# ============================================================================
# FastAPI Event Handlers
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize services on server startup"""
    await initialize_services()


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on server shutdown"""
    await shutdown_services()


# ============================================================================
# API Endpoints
# ============================================================================


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "knowledge_graph": "connected" if kg_tools.kg_instance else "disconnected",
        "memory_graph": "connected" if memory_tools.graphiti_instance else "disconnected",
        "agents": {
            "orchestrator": "ready" if orchestrator_agent else "not initialized",
            "memory": "ready" if memory_agent else "not initialized",
            "knowledge": "ready" if knowledge_agent else "not initialized"
        }
    }


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    Process a financial investigation query using the multi-agent system
    """
    if not orchestrator_agent:
        raise HTTPException(status_code=503, detail="Agents not initialized")
    
    try:
        # Convert request messages to agent format
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        
        # Run orchestrator agent with logging
        print(f"\n{'='*80}")
        print(f"📨 New investigation query from: {request.user_id}")
        print(f"📝 Query: {messages[-1]['content'][:100]}..." if messages else "")
        print(f"{'='*80}\n")
        
        result = await Runner.run(
            starting_agent=orchestrator_agent,
            input=messages,
            max_turns=15  # Increased to see full interaction pattern
        )
        
        # Extract the final response from the result
        if result.final_output:
            response_content = str(result.final_output)
        elif result.new_items:
            # Get the last item's content
            last_item = result.new_items[-1]
            if hasattr(last_item, 'content'):
                response_content = last_item.content
            else:
                response_content = str(last_item)
        else:
            response_content = "Sorry, I couldn't generate a response."
        
        print(f"\n{'='*80}")
        print(f"✅ Investigation query processed successfully")
        print(f"{'='*80}\n")
        
        # Try to get current case_id
        try:
            from tools.memory_tools import current_case_id
            case_id = current_case_id.get(None)
        except:
            case_id = None
        
        return QueryResponse(
            response=response_content,
            session_id=case_id  # Reusing field for case_id
        )
    
    except Exception as e:
        print(f"❌ Error processing investigation query: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get statistics about both graphs"""
    kg_stats = {}
    if kg_tools.kg_instance:
        kg_stats = kg_tools.kg_instance.get_stats()
    
    return {
        "knowledge_graph": kg_stats,
        "memory_graph": {
            "status": "Graphiti enabled" if memory_tools.graphiti_instance else "Not connected"
        }
    }


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    cfg = Config.from_env()
    print(f"🚀 Starting Multi-Agent Financial Crime Detection Server on port {cfg.port}")
    print(f"📝 API Documentation: http://localhost:{cfg.port}/docs")
    print()
    
    uvicorn.run(app, host="0.0.0.0", port=cfg.port)
