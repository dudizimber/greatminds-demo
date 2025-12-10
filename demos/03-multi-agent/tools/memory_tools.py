"""
Memory tools for customer support sessions using Graphiti
"""
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict
from contextvars import ContextVar

from agents import function_tool
from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType


# Context variable for current session
current_session_id: ContextVar[str] = ContextVar('current_session_id')
current_user_id: ContextVar[str] = ContextVar('current_user_id')

# Global instances (set by server)
graphiti_instance: Optional[Graphiti] = None
session_locks: Dict[str, asyncio.Lock] = {}


@function_tool
async def start_session(user_id: str, user_name: Optional[str] = None) -> str:
    """
    Start a new support session for a user. Call this at the beginning of a conversation.
    
    Args:
        user_id: Unique identifier for the user
        user_name: Optional display name for the user
    
    Returns:
        Confirmation message with session info
    """
    try:
        if not graphiti_instance:
            return "Memory service not available"
        
        # Generate session ID and set context
        session_id = f"session_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{user_id}"
        current_session_id.set(session_id)
        current_user_id.set(user_id)
        
        # Create session lock
        if session_id not in session_locks:
            session_locks[session_id] = asyncio.Lock()
        
        # Add episode to Graphiti
        episode_content = f"Started support session for {user_name or user_id}"
        
        await graphiti_instance.add_episode(
            name=f"start_{session_id}",
            episode_body=episode_content,
            source=EpisodeType.text,
            source_description="Customer Support Session",
            reference_time=datetime.now(timezone.utc),
            group_id=user_id
        )
        
        print(f"🔧 Tool: start_session - Created session {session_id} for user {user_id}")
        return f"✓ Started session {session_id} for {user_name or user_id}"
        
    except Exception as e:
        print(f"❌ start_session error: {str(e)}")
        return f"Failed to start session: {str(e)}"


@function_tool
async def record_issue(description: str, problem_name: Optional[str] = None) -> str:
    """
    Record an issue reported by the user in the current session.
    
    Args:
        description: User's description of the issue
        problem_name: Optional identified problem name from knowledge graph
    
    Returns:
        Confirmation message
    """
    try:
        user_id = current_user_id.get()
        session_id = current_session_id.get()
        
        if not graphiti_instance:
            return "Memory service not available"
        
        if not session_id:
            return "No active session. Call start_session first."
        
        # Get session lock
        lock = session_locks.get(session_id)
        if not lock:
            lock = asyncio.Lock()
            session_locks[session_id] = lock
        
        async with lock:
            # Build episode content
            episode_content = f"User reported issue: {description}"
            if problem_name:
                episode_content += f"\nIdentified as: {problem_name}"
            
            await graphiti_instance.add_episode(
                name=f"issue_{datetime.now(timezone.utc).isoformat()}",
                episode_body=episode_content,
                source=EpisodeType.text,
                source_description=f"Issue in {session_id}",
                reference_time=datetime.now(timezone.utc),
                group_id=user_id
            )
        
        print(f"🔧 Tool: record_issue - '{description}' (problem: {problem_name})")
        return f"✓ Recorded issue: {description}"
        
    except Exception as e:
        print(f"❌ record_issue error: {str(e)}")
        return f"Failed to record issue: {str(e)}"


@function_tool
async def record_step(action: str, result: Optional[str] = None, 
                     solution_name: Optional[str] = None, successful: Optional[bool] = None) -> str:
    """
    Record a troubleshooting step taken during the session.
    
    Args:
        action: What was done (e.g., "User reset password")
        result: Outcome of the action (e.g., "Email received")
        solution_name: Optional name of solution being applied
        successful: Whether the step resolved the issue
    
    Returns:
        Confirmation message
    """
    try:
        user_id = current_user_id.get()
        session_id = current_session_id.get()
        
        if not graphiti_instance:
            return "Memory service not available"
        
        if not session_id:
            return "No active session. Call start_session first."
        
        # Get session lock
        lock = session_locks.get(session_id)
        if not lock:
            lock = asyncio.Lock()
            session_locks[session_id] = lock
        
        async with lock:
            # Build episode content
            episode_content = f"Troubleshooting step: {action}"
            if result:
                episode_content += f"\nResult: {result}"
            if solution_name:
                episode_content += f"\nApplied solution: {solution_name}"
            if successful is not None:
                episode_content += f"\nSuccess: {successful}"
            
            await graphiti_instance.add_episode(
                name=f"step_{datetime.now(timezone.utc).isoformat()}",
                episode_body=episode_content,
                source=EpisodeType.text,
                source_description=f"Step in {session_id}",
                reference_time=datetime.now(timezone.utc),
                group_id=user_id
            )
        
        print(f"🔧 Tool: record_step - '{action}' (successful: {successful})")
        return f"✓ Recorded step: {action}"
        
    except Exception as e:
        print(f"❌ record_step error: {str(e)}")
        return f"Failed to record step: {str(e)}"


@function_tool
async def get_session_context() -> str:
    """
    Get the complete history and context of the current support session.
    Use this to remember what has been discussed and tried so far.
    
    Returns:
        Session history including issues and steps taken
    """
    try:
        user_id = current_user_id.get()
        session_id = current_session_id.get()
        
        if not graphiti_instance:
            return "Memory service not available"
        
        if not session_id:
            return "No active session"
        
        # Search for episodes in this session
        results = await graphiti_instance.search(
            query=f"session {session_id} issues troubleshooting steps",
            group_ids=[user_id],
            num_results=20
        )
        
        # Build context from results
        context_parts = [f"Session: {session_id}\n"]
        
        issues = []
        steps = []
        
        for edge in results.edges:
            fact = edge.fact
            if "issue" in fact.lower() or "reported" in fact.lower():
                issues.append(f"- {fact}")
            elif "step" in fact.lower() or "troubleshooting" in fact.lower():
                steps.append(f"- {fact}")
        
        if issues:
            context_parts.append(f"\nReported Issues:\n" + "\n".join(issues))
        
        if steps:
            context_parts.append(f"\nTroubleshooting Steps:\n" + "\n".join(steps))
        
        context = "\n".join(context_parts)
        
        print(f"🔧 Tool: get_session_context - Found {len(issues)} issues, {len(steps)} steps")
        return context if (issues or steps) else "No session history yet"
        
    except Exception as e:
        print(f"❌ get_session_context error: {str(e)}")
        return f"Failed to get session context: {str(e)}"


@function_tool
async def search_similar_past_issues(description: str) -> str:
    """
    Search for similar issues from past support sessions to learn from previous resolutions.
    
    Args:
        description: Description of the current issue
    
    Returns:
        Similar past issues and their successful solutions
    """
    try:
        if not graphiti_instance:
            return "Memory service not available"
        
        # Search across all sessions for similar issues
        results = await graphiti_instance.search(
            query=f"similar issues: {description}",
            num_results=5
        )
        
        # Extract relevant facts about past issues and solutions
        similar_issues = []
        
        for edge in results.edges:
            fact = edge.fact
            if any(keyword in fact.lower() for keyword in ["issue", "problem", "solution", "successful", "resolved"]):
                similar_issues.append(f"- {fact}")
        
        print(f"🔧 Tool: search_similar_past_issues - Found {len(similar_issues)} similar cases")
        
        if similar_issues:
            return "Similar past issues:\n" + "\n".join(similar_issues[:5])
        else:
            return "No similar past issues found"
            
    except Exception as e:
        print(f"❌ search_similar_past_issues error: {str(e)}")
        return f"Failed to search past issues: {str(e)}"
