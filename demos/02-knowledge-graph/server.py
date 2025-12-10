#!/usr/bin/env python3
"""
Knowledge Graph Demo - Server with agents library
Uses FalkorDB for structured domain knowledge
"""
import os
from typing import List, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from agents import Agent
from knowledge_graph import HospitalKnowledgeGraph

# Import tools
from tools import get_ontology_schema, execute_cypher_query
import tools.kg_tools as kg_tools

# Configuration from environment variables
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
FALKORDB_HOST = os.getenv("FALKORDB_HOST", "localhost")
FALKORDB_PORT = int(os.getenv("FALKORDB_PORT", "6379"))
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o")

# Global instances
agent_instance: Optional[Agent] = None


# ============================================================================
# Initialize Services
# ============================================================================

async def initialize_services():
    """Initialize Knowledge Graph and AI Agent"""
    global agent_instance
    
    try:
        # Initialize Knowledge Graph
        kg_tools.kg_instance = HospitalKnowledgeGraph(
            host=FALKORDB_HOST,
            port=FALKORDB_PORT
        )
        print(f"✅ Connected to FalkorDB at {FALKORDB_HOST}:{FALKORDB_PORT}")
        print(f"✅ Hospital knowledge graph initialized")
        
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to FalkorDB: {e}")
        print("Make sure FalkorDB is running (docker-compose up -d)")
        raise
    
    # Initialize AI Agent
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    
    agent_instance = Agent(
        name="Hospital Knowledge Assistant",
        instructions=(
            "You are a helpful assistant with access to a hospital knowledge graph. "
            "\n\n🏥 YOUR APPROACH - TWO-STEP PROCESS:"
            "\n"
            "\nSTEP 1: Get Ontology Schema"
            "\n- ALWAYS call get_ontology_schema() FIRST"
            "\n- This returns the graph structure, node types, relationships, and example queries"
            "\n- Study the schema to understand how to query the graph"
            "\n"
            "\nSTEP 2: Generate and Execute Cypher Query"
            "\n- Based on the ontology and user's question, generate a valid Cypher query"
            "\n- Use the exact node IDs and relationship types from the schema"
            "\n- Call execute_cypher_query() with your generated query"
            "\n- The results will be returned as structured data"
            "\n"
            "\nSTEP 3: Format Response"
            "\n- Use the query results as context to answer the user's question"
            "\n- Explain the answer clearly and naturally"
            "\n- Reference specific facts from the graph results"
            "\n"
            "\n📝 QUERY EXAMPLES FROM SCHEMA:"
            "\n- Dependencies: MATCH (p:Procedure {id: 'Surgery'})-[:DEPENDS_ON]->(prereq:Procedure) RETURN prereq.name"
            "\n- Requirements: MATCH (p:Procedure {id: 'CTScan'})-[:REQUIRES_STAFF]->(staff:StaffRole) RETURN staff.name"
            "\n- Impact: MATCH (p:Procedure)-[:REQUIRES_ROOM]->(r:Room {id: 'OR'}) WITH p MATCH (dep:Procedure)-[:DEPENDS_ON*]->(p) RETURN DISTINCT dep.name"
            "\n"
            "\n⚠️ IMPORTANT:"
            "\n- Use single quotes in Cypher queries (e.g., {id: 'Surgery'} not {id: \"Surgery\"})"
            "\n- Check procedure IDs in schema (e.g., 'Surgery', 'CTScan', 'PreOpAssessment', 'BloodWork', 'PostOpCare')"
            "\n- Be precise with node labels and relationship types"
            "\n"
            "\nBe helpful, clear, and precise!"
        ),
        model=MODEL_NAME,
        tools=[get_ontology_schema, execute_cypher_query]
    )
    print(f"✅ AI Agent initialized with model: {MODEL_NAME}")


async def shutdown_services():
    """Cleanup on shutdown"""
    if kg_tools.kg_instance:
        kg_tools.kg_instance.close()
        print("👋 Services shut down")


# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="Hospital Knowledge Graph Demo",
    description="Query hospital procedures using structured knowledge graph",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class QueryRequest(BaseModel):
    message: str
    history: List[Dict[str, str]] = []


class QueryResponse(BaseModel):
    response: str


# ============================================================================
# API Endpoints
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    print("🚀 Starting Hospital Knowledge Graph Demo...")
    await initialize_services()
    print("✅ Server ready!")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    await shutdown_services()


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "Hospital Knowledge Graph Demo",
        "status": "healthy",
        "falkordb_connected": kg_tools.kg_instance is not None,
        "agent_ready": agent_instance is not None,
        "example_questions": [
            "What must happen before surgery?",
            "What does a CT scan require?",
            "What will be blocked if the operating room is unavailable?",
            "List all procedures"
        ]
    }


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    Query the knowledge graph with a natural language question.
    
    The agent uses the knowledge graph tool to provide precise,
    explainable answers based on encoded domain knowledge.
    """
    if not agent_instance:
        raise HTTPException(status_code=503, detail="AI Agent not initialized")
    
    try:
        # Build conversation history for the agent
        messages = []
        for msg in request.history:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })
        
        # Add the new user message
        messages.append({
            "role": "user",
            "content": request.message
        })
        
        # Get response from agent using Runner.run
        from agents import Runner
        result = await Runner.run(starting_agent=agent_instance, input=messages)
        
        # Extract the final response from the result
        if result.final_output:
            response_text = str(result.final_output)
        elif result.new_items:
            # Get the last item's content
            last_item = result.new_items[-1]
            if hasattr(last_item, 'content'):
                response_text = last_item.content
            else:
                response_text = str(last_item)
        else:
            response_text = "Sorry, I couldn't generate a response."
        
        return QueryResponse(response=response_text)
        
    except Exception as e:
        print(f"Error in query endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


# ============================================================================
# CLI Runner
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Hospital Knowledge Graph Demo Server")
    print("=" * 60)
    print(f"FalkorDB: {FALKORDB_HOST}:{FALKORDB_PORT}")
    print(f"Model: {MODEL_NAME}")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )
