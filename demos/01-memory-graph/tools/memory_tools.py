"""
Memory tools for the Graphiti agent
"""
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict
from contextvars import ContextVar

from agents import function_tool
from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType
from graphiti_core.search.search_config_recipes import NODE_HYBRID_SEARCH_RRF


# Context variable for current user
current_user_id: ContextVar[str] = ContextVar('current_user_id')

# Global instances (set by server)
graphiti_instance: Optional[Graphiti] = None
user_locks: Dict[str, asyncio.Lock] = {}


@function_tool
async def search_memory(query: str) -> str:
    """
    Search through conversation history and stored memories for relevant information.
    Use this before answering questions about the user, past conversations, or preferences.
    
    Args:
        query: What to search for
    
    Returns:
        Relevant information from memory
    """
    try:
        user_id = current_user_id.get()
        
        if not graphiti_instance:
            return "Memory service not available"
        
        # Search for relevant facts (edges)
        results = await graphiti_instance.search(
            query, 
            group_ids=[user_id],
            driver=graphiti_instance.driver.clone(user_id)
        )
        
        memories = []
        for result in results[:5]:
            if hasattr(result, 'fact'):
                memories.append(result.fact)
        
        # Also get the most similar entity (node)
        node_config = NODE_HYBRID_SEARCH_RRF.model_copy(deep=True)
        node_config.limit = 1
        
        node_results = await graphiti_instance.search_(
            query=query,
            config=node_config,
            group_ids=[user_id],
            driver=graphiti_instance.driver.clone(user_id)
        )
        
        if node_results.nodes:
            node = node_results.nodes[0]
            node_info = f"\n\nMost similar entity: {node.name}"
            if node.summary:
                node_info += f" - {node.summary}"
            memories.append(node_info)
        
        if memories:
            return "\n".join(memories)
        else:
            return "No relevant memories found."
            
    except Exception as e:
        return f"Could not search memories: {str(e)}"


@function_tool
async def save_memory(user_message: str, key_information: str) -> str:
    """
    Save important information from the conversation to long-term memory.
    Combine multiple facts into a single call.
    
    Args:
        user_message: The original user message
        key_information: Brief summary of ALL facts to remember
    
    Returns:
        Confirmation message
    """
    try:
        user_id = current_user_id.get()
        
        if not graphiti_instance:
            return "Memory service not available"
        
        # Get or create lock for this user
        if user_id not in user_locks:
            user_locks[user_id] = asyncio.Lock()
        
        lock = user_locks[user_id]
        
        async with lock:
            assistant_response = f"I'll remember that: {key_information}"
            episode_content = f"User: {user_message}\nAssistant: {assistant_response}"
            
            await graphiti_instance.add_episode(
                name=f"conversation_{datetime.now(timezone.utc).isoformat()}",
                episode_body=episode_content,
                source=EpisodeType.message,
                source_description=f"Chat with {user_id}",
                reference_time=datetime.now(timezone.utc),
                group_id=user_id
            )
        
        return f"✓ Saved to memory: {key_information}"
        
    except Exception as e:
        return f"Failed to save memory: {str(e)}"
