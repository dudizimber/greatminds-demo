"""
Tools package for financial crime investigation agent
"""
from .memory_tools import (
    start_investigation,
    record_finding,
    record_analysis_step,
    query_investigation_history,
    search_similar_investigations,
    current_case_id,
    graphiti_instance,
    case_locks
)

from .kg_tools import (
    get_financial_schema,
    search_suspicious_patterns,
    trace_money_flow,
    check_compliance_rules,
    query_financial_network,
    kg_instance
)

__all__ = [
    # Memory tools
    'start_investigation',
    'record_finding',
    'record_analysis_step',
    'query_investigation_history',
    'search_similar_investigations',
    'current_investigation_id',
    'current_investigator_id',
    'graphiti_instance',
    'investigation_locks',
    # Knowledge tools
    'get_financial_schema',
    'search_suspicious_patterns',
    'trace_money_flow',
    'check_compliance_rules',
    'query_financial_network',
    'kg_instance'
]
