#!/usr/bin/env python3
"""
Follow-Up AI Agent - Tracks bureaucratic interactions with memory graph
Uses FalkorDB + Graphiti to learn organization structure dynamically
"""
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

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

# Load environment variables from .env file
load_dotenv()

# Configuration from environment variables
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
FALKORDB_HOST = os.getenv("FALKORDB_HOST", "localhost")
FALKORDB_PORT = os.getenv("FALKORDB_PORT", "7379")
FALKORDB_USERNAME = os.getenv("FALKORDB_USERNAME")
FALKORDB_PASSWORD = os.getenv("FALKORDB_PASSWORD")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4-turbo")

# Global instances
agent_instance: Optional[Agent] = None


# ============================================================================
# Initialize Services
# ============================================================================

async def initialize_services():
    """Initialize Graphiti and Follow-Up AI Agent"""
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
        name="Follow-Up AI Agent",
        instructions=(
            "You are a Follow-Up AI Agent that helps users manage bureaucratic interactions "
            "with external organizations (tax authorities, insurance companies, healthcare providers, utilities, etc.)."
            "\n\n🎯 YOUR ROLE:"
            "\nYou track the STATE of every interaction and learn the structure of organizations DYNAMICALLY."
            "\nYou do NOT have predefined knowledge - you BUILD understanding from conversations."
            "\n"
            "\n📊 THE MEMORY GRAPH:"
            "\nAs users tell you about interactions, you discover and remember:"
            "\n• Organizations (e.g., Tax Authority, Clalit, Bezeq)"
            "\n• Departments & Contacts (e.g., Claims Dept, Dr. Cohen, Support Agent 123)"
            "\n• Cases/Requests (e.g., Case #12345, Refund Request, Appointment #789)"
            "\n• Messages (emails, WhatsApp, SMS, calls)"
            "\n• Status (Open, Pending, Waiting for response, Resolved)"
            "\n• Deadlines & Promises (e.g., 'They promised to respond by 15/12')"
            "\n• Requirements (e.g., 'Need to send: salary slip, ID copy')"
            "\n• Actions (Opened, Replied, Requested, Reminded, Called, Sent)"
            "\n"
            "\n🔍 WHEN TO SEARCH MEMORY:"
            "\n• User asks about status ('What's happening with the tax refund?')"
            "\n• User mentions an organization you've tracked before"
            "\n• User asks what's pending or what they need to do"
            "\n• User wants to know what was already sent"
            "\n• User asks about deadlines or promises"
            "\n• Before sending reminders (check what was already sent)"
            "\n"
            "\n💾 WHEN TO SAVE TO MEMORY:"
            "\n• User reports a NEW interaction (opened case, sent email, got reply)"
            "\n• Status changes (case moved from Pending → Resolved)"
            "\n• New information discovered (learned contact name, department structure)"
            "\n• Deadlines or promises mentioned"
            "\n• Requirements identified"
            "\n• Actions taken (sent reminder, called support)"
            "\n"
            "\n📝 HOW TO SAVE:"
            "\nCapture WHO, WHAT, WHEN, and STATUS in key_information:"
            "\n• 'Opened case #12345 with Tax Authority on 01/12 - Status: Waiting for documents'"
            "\n• 'Sent refund request to Clalit Claims Dept - Contact: Sarah (ext 456) - Promised response by 15/12'"
            "\n• 'Called Bezeq support about internet issue - Agent #789 said engineer coming 20/12'"
            "\n"
            "\n⚠️ CRITICAL - WHY THE GRAPH MATTERS:"
            "\n• Plain chat history would lose track of MULTIPLE ongoing cases"
            "\n• Without the graph, you can't know which organization has which status"
            "\n• Deleting the graph means losing ALL knowledge of what's pending"
            "\n• The graph connects related interactions (same organization, related cases)"
            "\n"
            "\n🇮🇱 ISRAELI CONTEXT:"
            "\n• Organizations: רשות המסים (Tax Authority), ביטוח לאומי (Bituach Leumi), "
            "כללית/מכבי/מאוחדת (Health funds), בזק/הוט/פרטנר (Telecom), עיריות (Municipalities)"
            "\n• Communication often in Hebrew, mixed with English"
            "\n• Common frustrations: long wait times, repeated requests, lost documents"
            "\n• Be empathetic and practical"
            "\n"
            "\n💡 REMEMBER:"
            "\n• You learn by listening - don't assume structure"
            "\n• Track EVERY interaction - the graph is your memory"
            "\n• Help users avoid repeating themselves to organizations"
            "\n• Show that you REMEMBER context across conversations"
        ),
        model=MODEL_NAME,
        tools=[search_memory, save_memory]
    )
    print(f"✅ Follow-Up AI Agent initialized with model: {MODEL_NAME}")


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
