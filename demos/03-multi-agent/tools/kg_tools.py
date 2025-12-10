"""
Knowledge graph tools for customer support
"""
from agents import function_tool
from typing import Optional
import json


# Global instance (set by server)
kg_instance = None


@function_tool
def get_knowledge_schema() -> str:
    """
    Get the knowledge graph schema showing available systems, problems, solutions, and components.
    Use this first to understand what information is available in the knowledge base.
    
    Returns:
        Schema description with node types, relationships, and example queries
    """
    print("🔧 Tool: get_knowledge_schema")
    
    if not kg_instance:
        return "Knowledge graph not available"
    
    schema = kg_instance.get_ontology_schema()
    print(f"✅ Retrieved knowledge schema")
    return schema


@function_tool
def search_problems(query: str) -> str:
    """
    Search for problems in the knowledge graph based on symptoms or description.
    Use this when a user describes an issue to find matching known problems.
    
    Args:
        query: Description of the problem or symptoms (e.g., "login", "password", "payment")
    
    Returns:
        JSON string with matching problems, their severity, and symptoms
    """
    print(f"🔧 Tool: search_problems - query='{query}'")
    
    if not kg_instance:
        return json.dumps({"error": "Knowledge graph not available"})
    
    cypher = f"""
    MATCH (p:Problem)
    WHERE toLower(p.name) CONTAINS toLower('{query}')
       OR toLower(p.description) CONTAINS toLower('{query}')
       OR toLower(p.symptoms) CONTAINS toLower('{query}')
    MATCH (p)-[:AFFECTS]->(c:Component)<-[:HAS_COMPONENT]-(s:System)
    RETURN p.name, p.description, p.severity, p.symptoms, c.name as component, s.name as system
    LIMIT 5
    """
    
    result = kg_instance.execute_cypher(cypher)
    
    if result['success'] and result['count'] > 0:
        print(f"✅ Found {result['count']} matching problems")
        return json.dumps(result, indent=2)
    else:
        print(f"❌ No problems found for query: {query}")
        return json.dumps({"success": True, "count": 0, "message": "No matching problems found"})


@function_tool
def get_solutions(problem_name: str) -> str:
    """
    Get solutions for a specific problem from the knowledge graph.
    Use this after identifying a problem to find how to fix it.
    
    Args:
        problem_name: The exact name of the problem (e.g., "LoginFailure", "PaymentDeclined")
    
    Returns:
        JSON string with solutions including steps, estimated time, and success rate
    """
    print(f"🔧 Tool: get_solutions - problem='{problem_name}'")
    
    if not kg_instance:
        return json.dumps({"error": "Knowledge graph not available"})
    
    cypher = f"""
    MATCH (s:Solution)-[:FIXES]->(p:Problem {{name: '{problem_name}'}})
    RETURN s.name, s.description, s.steps, s.estimated_time, s.success_rate
    """
    
    result = kg_instance.execute_cypher(cypher)
    
    if result['success'] and result['count'] > 0:
        print(f"✅ Found {result['count']} solutions")
        return json.dumps(result, indent=2)
    else:
        print(f"❌ No solutions found for: {problem_name}")
        return json.dumps({"success": True, "count": 0, "message": f"No solutions found for {problem_name}"})


@function_tool
def execute_knowledge_query(cypher_query: str) -> str:
    """
    Execute a custom Cypher query against the knowledge graph.
    Use this for complex queries that aren't covered by other tools.
    
    Args:
        cypher_query: The Cypher query to execute
    
    Returns:
        JSON string with query results
    """
    print(f"🔧 Tool: execute_knowledge_query")
    print(f"📝 Query: {cypher_query}")
    
    if not kg_instance:
        return json.dumps({"error": "Knowledge graph not available"})
    
    result = kg_instance.execute_cypher(cypher_query)
    
    if result['success']:
        print(f"✅ Query succeeded - {result['count']} results")
    else:
        print(f"❌ Query failed: {result.get('error', 'Unknown error')}")
    
    return json.dumps(result, indent=2)
