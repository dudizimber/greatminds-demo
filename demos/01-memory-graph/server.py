#!/usr/bin/env python3
"""
Graphiti Demo Lite - Minimal Python server for multi-turn conversations with memory
Uses FalkorDB + Graphiti for graph-based memory management
"""
import os
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from graphiti_core import Graphiti
from graphiti_core.driver.falkordb_driver import FalkorDriver
from agents import Agent

# Import tools
from tools import search_memory, save_memory, current_user_id
import tools.memory_tools as memory_tools

# Configuration from environment variables
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
FALKORDB_HOST = os.getenv("FALKORDB_HOST", "localhost")
FALKORDB_PORT = os.getenv("FALKORDB_PORT", "6379")
FALKORDB_USERNAME = os.getenv("FALKORDB_USERNAME")
FALKORDB_PASSWORD = os.getenv("FALKORDB_PASSWORD")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4-turbo")

# Global instances
agent_instance: Optional[Agent] = None


# ============================================================================
# Initialize Services
# ============================================================================

async def initialize_services():
    """Initialize Graphiti and AI Agent"""
    global agent_instance
    
    try:
        # Initialize FalkorDB driver
        driver = FalkorDriver(
            host=FALKORDB_HOST,
            port=FALKORDB_PORT,
            username=FALKORDB_USERNAME,
            password=FALKORDB_PASSWORD
        )
        
        # Initialize Graphiti and set it in the tools module
        memory_tools.graphiti_instance = Graphiti(graph_driver=driver)
        print(f"✅ Connected to FalkorDB at {FALKORDB_HOST}:{FALKORDB_PORT}")
        
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to FalkorDB: {e}")
        print("Memory features will be limited.")
    
    # Initialize AI Agent
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    
    agent_instance = Agent(
        name="AI Assistant",
        instructions=(
            "You are a helpful AI assistant with memory capabilities. "
            "\n\n🔍 IMPORTANT RULES:"
            "\n1. If the user shares NEW information → use save_memory FIRST"
            "\n2. If the user asks a question → use search_memory before answering"
            "\n3. If BOTH new info AND question → save_memory FIRST, then search_memory"
            "\n"
            "\n✅ WHEN TO SEARCH:"
            "\n- Questions about the user (name, job, preferences, etc.)"
            "\n- Questions about other people (coworkers, friends, etc.)"
            "\n- Questions about past conversations or events"
            "\n- Requests for recommendations (check their preferences!)"
            "\n- Any question where the answer might have been mentioned before"
            "\n"
            "\n❌ DON'T SEARCH FOR:"
            "\n- Simple greetings ('hi', 'hello')"
            "\n- Small talk ('how are you?')"
            "\n- General knowledge questions ('what is Python?')"
            "\n"
            "\n💾 SAVING MEMORIES:"
            "\n- Call save_memory ONLY ONCE per user message"
            "\n- Combine multiple facts into ONE call"
            "\n- Example: 'John works at Google as an engineer' (not 3 separate calls)"
            "\n"
            "\nAlways be helpful, friendly, and conversational!"
        ),
        model=MODEL_NAME,
        tools=[search_memory, save_memory]
    )
    print(f"✅ AI Agent initialized with model: {MODEL_NAME}")


async def shutdown_services():
    """Cleanup on shutdown"""
    if memory_tools.graphiti_instance:
        await memory_tools.graphiti_instance.close()
        print("👋 Services shut down")


# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="Graphiti Demo Lite",
    description="Minimal server for multi-turn conversations with graph-based memory",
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
class ChatRequest(BaseModel):
    message: str
    user_id: str = "default_user"
    history: List[Dict[str, str]] = []


class ChatResponse(BaseModel):
    response: str
    user_id: str


# ============================================================================
# API Endpoints
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    print("🚀 Starting Graphiti Demo Lite...")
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
        "service": "Graphiti Demo Lite",
        "status": "healthy",
        "falkordb_connected": memory_tools.graphiti_instance is not None,
        "agent_ready": agent_instance is not None
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a message and get a response with memory capabilities
    
    The agent can:
    - Remember information from past conversations
    - Search through conversation history
    - Maintain context across multiple turns
    """
    if not agent_instance:
        raise HTTPException(status_code=503, detail="AI Agent not initialized")
    
    try:
        # Set the current user context
        memory_tools.current_user_id.set(request.user_id)
        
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
        
        return ChatResponse(
            response=response_text,
            user_id=request.user_id
        )
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


# ============================================================================
# CLI Runner
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Graphiti Demo Lite Server")
    print("=" * 60)
    print(f"FalkorDB: {FALKORDB_HOST}:{FALKORDB_PORT}")
    print(f"Model: {MODEL_NAME}")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
