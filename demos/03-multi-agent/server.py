#!/usr/bin/env python3
"""
Customer Support Multi-Agent Server
Uses agents-as-tools pattern with specialized Memory and Knowledge agents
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
from knowledge_graph import SupportKnowledgeGraph

# Import memory tools
from tools.memory_tools import (
    start_session, record_issue, record_step, 
    get_session_context, search_similar_past_issues,
    current_user_id
)
import tools.memory_tools as memory_tools

# Import knowledge tools
from tools.kg_tools import (
    get_knowledge_schema, search_problems, 
    get_solutions, execute_knowledge_query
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
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            falkordb_host=os.getenv("FALKORDB_HOST", "localhost"),
            falkordb_port=int(os.getenv("FALKORDB_PORT", "6380")),
            model_name=os.getenv("MODEL_NAME", "gpt-4o"),
            port=int(os.getenv("PORT", "8003"))
        )


# ============================================================================
# Agent Instructions
# ============================================================================

MEMORY_AGENT_INSTRUCTIONS = """You are the Memory Agent. Your role is to manage user sessions and conversation history using Graphiti.

**Your responsibilities:**
1. Start and track support sessions
2. Record issues reported by users
3. Log troubleshooting steps and their outcomes
4. Retrieve session context when needed
5. Search for similar past issues to inform current solutions

**Always:**
- Start a session before recording any information
- Log all issues and steps with clear descriptions
- Use semantic search to find relevant past cases
- Maintain accurate session context

**Return:**
- Clear, concise status messages
- Relevant context from past sessions
- Confirmation of recorded information"""

KNOWLEDGE_AGENT_INSTRUCTIONS = """You are the Knowledge Agent. Your role is to query the knowledge graph for technical information about systems, problems, and solutions.

**Your responsibilities:**
1. Search for problems based on user symptoms
2. Retrieve detailed solutions for identified problems
3. Provide information about systems and components
4. Execute complex knowledge graph queries when needed

**Always:**
- Use search_problems to find matching issues
- Get complete solution details with get_solutions
- Provide step-by-step instructions from solutions
- Include estimated time and success rates

**Return:**
- Structured information about problems
- Detailed solutions with steps
- Technical specifications and dependencies"""

ORCHESTRATOR_AGENT_INSTRUCTIONS = """You are the Orchestrator Agent for customer support. You coordinate between two specialized agents:

1. **Memory Agent**: Manages session tracking and conversation history
2. **Knowledge Agent**: Queries the knowledge graph for technical solutions

**Your Workflow:**

1. **Start Every Conversation:**
   - Use memory_agent to start a session for the user
   - This enables tracking of the entire conversation

2. **Understanding the Issue:**
   - Listen carefully to the user's problem description
   - Use memory_agent to record the issue
   - Use knowledge_agent to search for matching known problems
   - Use memory_agent to check for similar past issues

3. **Finding Solutions:**
   - Once knowledge_agent identifies the problem, get detailed solutions
   - Present solutions clearly with step-by-step instructions
   - Explain estimated time and success rates

4. **Tracking Progress:**
   - As the user tries solutions, use memory_agent to record each step
   - If the user says "that didn't work", use memory_agent to get session context
   - If one solution fails, use knowledge_agent to find alternatives

5. **Coordination:**
   - Always delegate to the appropriate specialized agent
   - memory_agent for: sessions, issues, steps, context, past cases
   - knowledge_agent for: problems, solutions, technical information
   - Never try to handle tasks yourself - always use the agent tools

**Response Style:**
- Be friendly and professional
- Synthesize information from both agents into coherent responses
- Break down complex solutions into clear steps
- Set expectations about resolution time
- Acknowledge user frustration and celebrate successful resolutions

**Critical Rules:**
- You NEVER use tools directly - you only coordinate between memory_agent and knowledge_agent
- Always start sessions via memory_agent before doing anything else
- Record all actions via memory_agent for future reference
- Get all technical information via knowledge_agent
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
    """Create the Memory Agent with session tracking tools"""
    return Agent(
        name="memory_agent",
        model=model_name,
        instructions=MEMORY_AGENT_INSTRUCTIONS,
        tools=[
            start_session,
            record_issue,
            record_step,
            get_session_context,
            search_similar_past_issues
        ]
    )


def create_knowledge_agent(model_name: str) -> Agent:
    """Create the Knowledge Agent with knowledge graph query tools"""
    return Agent(
        name="knowledge_agent",
        model=model_name,
        instructions=KNOWLEDGE_AGENT_INSTRUCTIONS,
        tools=[
            get_knowledge_schema,
            search_problems,
            get_solutions,
            execute_knowledge_query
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
                tool_description="Handles session tracking, recording issues/steps, retrieving context, and searching past interactions"
            ),
            knowledge_agent.as_tool(
                tool_name="knowledge_agent",
                tool_description="Queries the knowledge graph for problems, solutions, and technical information about systems"
            )
        ]
    )


# ============================================================================
# Service Initialization
# ============================================================================

async def initialize_services():
    """Initialize knowledge graph, memory graph, and multi-agent system"""
    global config, memory_agent, knowledge_agent, orchestrator_agent
    
    print("🚀 Initializing Multi-Agent Customer Support System...")
    print()
    
    # Load configuration
    config = Config.from_env()
    
    # Validate API key
    if not config.openai_api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    
    # Initialize knowledge graph
    print("📚 Loading knowledge graph...")
    kg = SupportKnowledgeGraph(host=config.falkordb_host, port=config.falkordb_port)
    kg_tools.kg_instance = kg
    
    # Initialize Graphiti memory graph
    print("🧠 Initializing memory graph with Graphiti...")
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
    print("📊 Knowledge Graph Stats:")
    stats = kg.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print()
    print("🎯 Agent Hierarchy:")
    print("  Orchestrator Agent → delegates to:")
    print(f"    ├─ Memory Agent ({len(memory_agent.tools)} tools)")
    for tool in memory_agent.tools:
        print(f"    │  └─ {tool.name}")
    print(f"    └─ Knowledge Agent ({len(knowledge_agent.tools)} tools)")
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
    Process a support query using the multi-agent system
    """
    if not orchestrator_agent:
        raise HTTPException(status_code=503, detail="Agents not initialized")
    
    try:
        # Set user_id context
        current_user_id.set(request.user_id)
        
        # Convert request messages to agent format
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        
        # Run orchestrator agent
        print(f"\n{'='*80}")
        print(f"📨 New query from user: {request.user_id}")
        print(f"{'='*80}\n")
        
        result = await Runner.run(
            starting_agent=orchestrator_agent,
            input=messages
        )
        
        # Extract response
        if result.messages:
            response_content = result.messages[-1].get("content", "")
        else:
            response_content = "I apologize, but I couldn't process your request. Please try again."
        
        print(f"\n{'='*80}")
        print(f"✅ Query processed successfully")
        print(f"{'='*80}\n")
        
        # Try to get current session_id
        try:
            from tools.memory_tools import current_session_id
            session_id = current_session_id.get(None)
        except:
            session_id = None
        
        return QueryResponse(
            response=response_content,
            session_id=session_id
        )
    
    except Exception as e:
        print(f"❌ Error processing query: {str(e)}")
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
    print(f"🚀 Starting Multi-Agent Customer Support Server on port {cfg.port}")
    print(f"📝 API Documentation: http://localhost:{cfg.port}/docs")
    print()
    
    uvicorn.run(app, host="0.0.0.0", port=cfg.port)
