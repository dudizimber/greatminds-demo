"""
Memory tools for financial crime investigation tracking using Graphiti
These tools manage the DYNAMIC INVESTIGATION MEMORY GRAPH
The investigation path, findings, and reasoning are stored here,
separate from the static financial world structure
"""
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict
from contextvars import ContextVar

from agents import function_tool
from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType


# Context variable for current case
current_case_id: ContextVar[str] = ContextVar('current_case_id')

# Global instances (set by server)
graphiti_instance: Optional[Graphiti] = None
case_locks: Dict[str, asyncio.Lock] = {}


@function_tool
async def start_investigation(case_id: str, initial_context: Optional[str] = None) -> str:
    """
    Start tracking a financial crime investigation. Call this ONCE to set the context for the case.
    
    IMPORTANT: Only call this ONCE per case. If called again for the same case, it will return 
    a message indicating the investigation is already active.
    
    Args:
        case_id: Unique identifier for this case (e.g., "CASE-2024-001")
        initial_context: Initial trigger or reason for investigation (e.g., "Flagged transaction TXN-2024-001")
    
    Returns:
        Confirmation message
    """
    print(f"\n🔧 [MEMORY_AGENT] start_investigation called - case_id={case_id}")
    try:
        if not graphiti_instance:
            return "Memory service not available"
        
        # Check if this case is already being tracked in context
        try:
            existing_case_id = current_case_id.get()
            if existing_case_id == case_id:
                print(f"⚠️  Tool: start_investigation - Case {case_id} already active in context")
                return f"✓ Investigation context set for case {case_id}"
        except LookupError:
            pass  # No active case in context
        
        # Set current case context
        current_case_id.set(case_id)
        
        # Create case lock if needed
        if case_id not in case_locks:
            case_locks[case_id] = asyncio.Lock()
        
        # Check if episodes already exist for this case in the graph
        try:
            existing_episodes = await graphiti_instance.search(
                query=f"case {case_id}",
                group_ids=[case_id],
                num_results=1
            )
            
            if existing_episodes and len(existing_episodes) > 0:
                print(f"✓ Tool: start_investigation - Case {case_id} already has {len(existing_episodes)} episodes in graph, context set")
                return f"✓ Investigation context set for case {case_id} (existing investigation found)"
        except Exception as e:
            print(f"⚠️  Could not check existing episodes: {e}")
        
        # No existing episodes, create the initial "started investigation" episode
        episode_content = f"Started investigation for case {case_id}"
        if initial_context:
            episode_content += f"\nInitial context: {initial_context}"
        
        await graphiti_instance.add_episode(
            name=f"start_{case_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
            episode_body=episode_content,
            source=EpisodeType.text,
            source_description="Financial Crime Investigation",
            reference_time=datetime.now(timezone.utc),
            group_id=case_id
        )
        
        print(f"🔧 Tool: start_investigation - Created new investigation for case {case_id}")
        return f"✓ Started new investigation for case {case_id}"
        
    except Exception as e:
        print(f"❌ start_investigation error: {str(e)}")
        return f"Failed to start investigation: {str(e)}"


@function_tool
async def record_finding(finding_description: str, evidence_type: str, 
                        entities_involved: Optional[str] = None, confidence_level: Optional[str] = None) -> str:
    """
    Record a finding or piece of evidence discovered during the investigation.
    This adds to the INVESTIGATION MEMORY, separate from the financial world data.
    
    Args:
        finding_description: What was found (e.g., "Multi-hop layering pattern detected")
        evidence_type: Type of evidence (e.g., "transaction_pattern", "entity_connection", "rule_violation")
        entities_involved: Names of entities involved (e.g., "Cyprus Holdings SA, Panama Trade Corp")
        confidence_level: Assessment confidence (e.g., "high", "medium", "low")
    
    Returns:
        Confirmation message
    """
    print(f"\n🔧 [MEMORY_AGENT] record_finding called - finding={finding_description[:60]}...")
    try:
        if not graphiti_instance:
            return "Memory service not available"
        
        # Get current case context
        try:
            case_id = current_case_id.get()
        except LookupError:
            return "No active investigation. Call start_investigation first."
        
        # Get case lock
        lock = case_locks.get(case_id)
        if not lock:
            lock = asyncio.Lock()
            case_locks[case_id] = lock
        
        async with lock:
            # Build episode content
            episode_content = f"Finding: {finding_description}\nEvidence type: {evidence_type}"
            if entities_involved:
                episode_content += f"\nEntities: {entities_involved}"
            if confidence_level:
                episode_content += f"\nConfidence: {confidence_level}"
            
            await graphiti_instance.add_episode(
                name=f"finding_{datetime.now(timezone.utc).isoformat()}",
                episode_body=episode_content,
                source=EpisodeType.text,
                source_description=f"Finding in case {case_id}",
                reference_time=datetime.now(timezone.utc),
                group_id=case_id
            )
        
        print(f"🔧 Tool: record_finding - '{finding_description}' ({evidence_type})")
        return f"✓ Recorded finding: {finding_description}"
        
    except Exception as e:
        print(f"❌ record_finding error: {str(e)}")
        return f"Failed to record finding: {str(e)}"


@function_tool
async def record_analysis_step(step_description: str, query_type: str, 
                               entities_checked: Optional[str] = None, outcome: Optional[str] = None) -> str:
    """
    Record an analysis step taken during the investigation.
    This tracks what has been analyzed to avoid repeating work.
    
    Args:
        step_description: What analysis was performed (e.g., "Traced money flow from TXN-2024-001")
        query_type: Type of analysis (e.g., "money_flow_trace", "pattern_search", "entity_check", "rule_validation")
        entities_checked: Which entities were analyzed (e.g., "TXN-2024-001, Cyprus Holdings SA")
        outcome: What was learned from this step
    
    Returns:
        Confirmation message
    """
    print(f"\n🔧 [MEMORY_AGENT] record_analysis_step called - step={step_description[:60]}...")
    try:
        if not graphiti_instance:
            return "Memory service not available"
        
        # Get current case context
        try:
            case_id = current_case_id.get()
        except LookupError:
            return "No active investigation. Call start_investigation first."
        
        # Get case lock
        lock = case_locks.get(case_id)
        if not lock:
            lock = asyncio.Lock()
            case_locks[case_id] = lock
        
        async with lock:
            # Build episode content
            episode_content = f"Analysis step: {step_description}\nQuery type: {query_type}"
            if entities_checked:
                episode_content += f"\nEntities checked: {entities_checked}"
            if outcome:
                episode_content += f"\nOutcome: {outcome}"
            
            await graphiti_instance.add_episode(
                name=f"analysis_{datetime.now(timezone.utc).isoformat()}",
                episode_body=episode_content,
                source=EpisodeType.text,
                source_description=f"Analysis in case {case_id}",
                reference_time=datetime.now(timezone.utc),
                group_id=case_id
            )
        
        print(f"🔧 Tool: record_analysis_step - '{step_description}' ({query_type})")
        return f"✓ Recorded analysis step: {step_description}"
        
    except Exception as e:
        print(f"❌ record_analysis_step error: {str(e)}")
        return f"Failed to record analysis step: {str(e)}"


@function_tool
async def query_investigation_history(focus: Optional[str] = None) -> str:
    """
    Get the complete history and context of the CURRENT investigation from the MEMORY GRAPH.
    Use this to remember what has already been checked and found.
    
    IMPORTANT: This queries the current investigation that was started with start_investigation.
    If no investigation is active, it will return an error.
    
    Args:
        focus: Optional focus area (e.g., "findings", "entities_checked", "patterns")
    
    Returns:
        Investigation history including findings, analysis steps, and entities checked
    """
    print(f"\n🔧 [MEMORY_AGENT] query_investigation_history called - focus={focus}")
    try:
        if not graphiti_instance:
            return "Memory service not available"
        
        # Get current case context
        try:
            case_id = current_case_id.get()
        except LookupError:
            return "No active investigation. Start an investigation first with start_investigation."
        
        # Search for episodes in this case
        search_query = f"case {case_id} investigation findings analysis"
        if focus:
            search_query += f" {focus}"
            
        results = await graphiti_instance.search(
            query=search_query,
            group_ids=[case_id],
            num_results=20
        )
        
        # Build context from results (results is a list of edges)
        context_parts = [f"Case: {case_id}\n"]
        
        findings = []
        analysis_steps = []
        entities_checked = set()
        
        for result in results:
            if hasattr(result, 'fact'):
                fact = result.fact
                if "finding" in fact.lower() or "evidence" in fact.lower():
                    findings.append(f"- {fact}")
                elif "analysis" in fact.lower() or "checked" in fact.lower():
                    analysis_steps.append(f"- {fact}")
                    # Extract entity names mentioned
                    if "entities" in fact.lower():
                        parts = fact.split("entities")
                        if len(parts) > 1:
                            entities_str = parts[1].split(":")[1] if ":" in parts[1] else parts[1]
                            for entity in entities_str.split(","):
                                entities_checked.add(entity.strip())
        
        if findings:
            context_parts.append(f"\nFindings:\n" + "\n".join(findings))
        
        if analysis_steps:
            context_parts.append(f"\nAnalysis Steps:\n" + "\n".join(analysis_steps))
        
        if entities_checked:
            context_parts.append(f"\nEntities Already Checked:\n" + "\n".join(f"- {e}" for e in entities_checked))
        
        context = "\n".join(context_parts)
        
        print(f"🔧 Tool: query_investigation_history - Found {len(findings)} findings, {len(analysis_steps)} steps, {len(entities_checked)} entities")
        return context if (findings or analysis_steps) else "No investigation history yet"
        
    except Exception as e:
        print(f"❌ query_investigation_history error: {str(e)}")
        return f"Failed to get investigation history: {str(e)}"


@function_tool
async def search_similar_investigations(pattern_description: str) -> str:
    """
    Search for similar patterns from past investigations to learn from previous cases.
    This queries the MEMORY GRAPH for historical investigation data.
    
    Args:
        pattern_description: Description of the current pattern (e.g., "layering through offshore accounts")
    
    Returns:
        Similar past investigation patterns and outcomes
    """
    try:
        if not graphiti_instance:
            return "Memory service not available"
        
        # Search across all investigations for similar patterns
        results = await graphiti_instance.search(
            query=f"similar investigation patterns: {pattern_description}",
            num_results=5
        )
        
        # Extract relevant facts about past patterns and outcomes (results is a list)
        similar_cases = []
        
        for result in results:
            if hasattr(result, 'fact'):
                fact = result.fact
                if any(keyword in fact.lower() for keyword in ["pattern", "finding", "layering", "structuring", "outcome", "concluded"]):
                    similar_cases.append(f"- {fact}")
        
        print(f"🔧 Tool: search_similar_investigations - Found {len(similar_cases)} similar cases")
        
        if similar_cases:
            return "Similar past investigations:\n" + "\n".join(similar_cases[:5])
        else:
            return "No similar past investigations found"
            
    except Exception as e:
        print(f"❌ search_similar_investigations error: {str(e)}")
        return f"Failed to search past investigations: {str(e)}"
