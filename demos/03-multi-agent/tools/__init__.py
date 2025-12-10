"""
Tools package for customer support agent
"""
from .memory_tools import (
    start_session,
    record_issue,
    record_step,
    get_session_context,
    search_similar_past_issues,
    current_session_id,
    current_user_id,
    graphiti_instance,
    session_locks
)

from .kg_tools import (
    get_knowledge_schema,
    search_problems,
    get_solutions,
    execute_knowledge_query,
    kg_instance
)

__all__ = [
    # Memory tools
    'start_session',
    'record_issue',
    'record_step',
    'get_session_context',
    'search_similar_past_issues',
    'current_session_id',
    'current_user_id',
    'graphiti_instance',
    'session_locks',
    # Knowledge tools
    'get_knowledge_schema',
    'search_problems',
    'get_solutions',
    'execute_knowledge_query',
    'kg_instance'
]
