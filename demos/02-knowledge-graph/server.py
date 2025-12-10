#!/usr/bin/env python3
"""
Identity Detection Demo - Server with agents library
Uses FalkorDB for detecting suspicious digital identities
"""
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from agents import Agent
from knowledge_graph import IdentityKnowledgeGraph

# Load environment variables from .env file
load_dotenv()

# Import tools
from tools import get_ontology_schema, execute_cypher_query
import tools.kg_tools as kg_tools

# Configuration from environment variables
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
FALKORDB_HOST = os.getenv("FALKORDB_HOST", "localhost")
FALKORDB_PORT = int(os.getenv("FALKORDB_PORT", "6380"))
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
        kg_tools.kg_instance = IdentityKnowledgeGraph(
            host=FALKORDB_HOST,
            port=FALKORDB_PORT
        )
        print(f"✅ Connected to FalkorDB at {FALKORDB_HOST}:{FALKORDB_PORT}")
        print(f"✅ Identity detection knowledge graph initialized")
        
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to FalkorDB: {e}")
        print("Make sure FalkorDB is running (docker-compose up -d)")
        raise
    
    # Initialize AI Agent
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    
    agent_instance = Agent(
        name="Identity Detection Assistant",
        instructions=(
            "You are an expert assistant specialized in detecting suspicious digital identities using a knowledge graph. "
            "Your role is to analyze relationships between profiles, emails, IPs, and behavioral signals to identify coordinated networks and fraud."
            "\n\n🔍 YOUR APPROACH - TWO-STEP PROCESS:"
            "\n"
            "\nSTEP 1: Get Ontology Schema"
            "\n- ALWAYS call get_ontology_schema() FIRST"
            "\n- This returns the graph structure, node types, relationships, and example queries"
            "\n- Study the schema to understand available profiles, signals, and relationships"
            "\n"
            "\nSTEP 2: Generate and Execute Cypher Query"
            "\n- Based on the ontology and user's question, generate a valid Cypher query"
            "\n- Use the exact node IDs and relationship types from the schema"
            "\n- Call execute_cypher_query() with your generated query"
            "\n- The results will be returned as structured data"
            "\n"
            "\nSTEP 3: Explain Findings with Context"
            "\n- Use the query results to explain WHY a profile or cluster looks suspicious"
            "\n- Highlight specific patterns: shared IPs, disposable emails, coordinated behavior"
            "\n- Provide risk context based on the graph relationships"
            "\n- Explain what would be impossible to detect WITHOUT the graph structure"
            "\n"
            "\n📝 COMMON QUERY PATTERNS:"
            "\n- Shared resources: MATCH (p1:Profile)-[:USES_EMAIL]->(e:Email)<-[:USES_EMAIL]-(p2:Profile) WHERE p1.id < p2.id RETURN p1, p2, e"
            "\n- Suspicious signals: MATCH (p:Profile {id: 'profile_001'})-[:FLAGGED_AS]->(s:Signal) RETURN s.type, s.severity"
            "\n- Coordinated networks: MATCH (p1:Profile)-[:USES_EMAIL]->(e:Email)<-[:USES_EMAIL]-(p2:Profile), (p1)-[:SHARES_IP]->(ip:IP)<-[:SHARES_IP]-(p2) RETURN p1, p2, e, ip"
            "\n- Cluster analysis: MATCH (p:Profile)-[:BELONGS_TO]->(c:Cluster) RETURN c.name, COUNT(p) as size, AVG(p.risk_score) as avg_risk"
            "\n"
            "\n⚠️ IMPORTANT:"
            "\n- Use single quotes in Cypher queries (e.g., {id: 'profile_001'} not {id: \"profile_001\"})"
            "\n- Check profile IDs in schema (e.g., 'profile_001', 'profile_002', etc.)"
            "\n- Be precise with node labels and relationship types"
            "\n- Always EXPLAIN the reasoning - not just report data"
            "\n- Emphasize what the graph reveals that simple keyword search cannot"
            "\n"
            "\n🎯 YOUR GOAL:"
            "\nDemonstrate how graph-based reasoning enables detection of sophisticated fraud patterns"
            "\nthat would be invisible without understanding the relationships between entities."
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
    title="Identity Detection Knowledge Graph Demo",
    description="Analyze suspicious digital identities using graph-based reasoning",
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
    print("🚀 Starting Identity Detection Knowledge Graph Demo...")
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
        "service": "Identity Detection Knowledge Graph Demo",
        "status": "healthy",
        "falkordb_connected": kg_tools.kg_instance is not None,
        "agent_ready": agent_instance is not None,
        "example_questions": [
            "Which profiles share the same email address?",
            "Show me profiles using disposable emails",
            "What suspicious signals does profile_001 have?",
            "Find coordinated profiles that share both email and IP"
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
    print("Identity Detection Knowledge Graph Demo Server")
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
