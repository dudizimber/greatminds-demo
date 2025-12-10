"""
Knowledge Graph tools for the agent

Two-step approach:
1. get_ontology_schema - Returns the graph schema for query generation
2. execute_cypher_query - Executes the generated query and returns results
"""
from typing import Optional, Dict, Any
from agents import function_tool
from knowledge_graph import HospitalKnowledgeGraph


# Global instance (set by server)
kg_instance: Optional[HospitalKnowledgeGraph] = None


@function_tool
def get_ontology_schema() -> str:
    """
    Get the hospital knowledge graph ontology schema.
    
    This schema describes the graph structure including:
    - Node types (Procedure, StaffRole, Room, Equipment)
    - Relationship types (DEPENDS_ON, REQUIRES_STAFF, REQUIRES_ROOM, REQUIRES_EQUIPMENT)
    - Available entities and their IDs
    - Example Cypher queries
    
    Use this FIRST to understand the graph structure before generating a Cypher query.
    
    Returns:
        Ontology schema description as a string
    """
    print("🔧 [TOOL] get_ontology_schema() called")
    try:
        if not kg_instance:
            print("   ❌ Knowledge graph instance not available")
            return "Knowledge graph service not available"
        
        schema = kg_instance.get_ontology_schema()
        print(f"   ✅ Returned ontology schema ({len(schema)} characters)")
        return schema
            
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return f"Error getting ontology schema: {str(e)}"


@function_tool
def execute_cypher_query(cypher_query: str) -> str:
    """
    Execute a Cypher query against the hospital knowledge graph.
    
    Use this AFTER getting the ontology schema and generating a valid Cypher query.
    The query should follow the graph structure defined in the ontology.
    
    Args:
        cypher_query: Valid Cypher query to execute
        
    Returns:
        Query results as formatted string
    
    Examples:
        - Find dependencies: MATCH (p:Procedure {id: "Surgery"})-[:DEPENDS_ON]->(prereq:Procedure) RETURN prereq.name
        - Find requirements: MATCH (p:Procedure {id: "CTScan"})-[:REQUIRES_STAFF]->(staff:StaffRole) RETURN staff.name
        - Find impact: MATCH (p:Procedure)-[:REQUIRES_ROOM]->(r:Room {id: "OR"}) RETURN p.name
    """
    print(f"🔧 [TOOL] execute_cypher_query() called")
    print(f"   📝 Query: {cypher_query}")
    try:
        if not kg_instance:
            print("   ❌ Knowledge graph instance not available")
            return "Knowledge graph service not available"
        
        result = kg_instance.execute_cypher(cypher_query)
        
        if result.get("success"):
            results = result.get("results", [])
            count = result.get("count", 0)
            
            print(f"   ✅ Query successful - {count} result(s) returned")
            
            if count == 0:
                return "Query executed successfully but returned no results."
            
            # Format results as a readable string
            import json
            return f"Query returned {count} result(s):\n{json.dumps(results, indent=2)}"
        else:
            error = result.get("error", "Unknown error")
            print(f"   ❌ Query failed: {error}")
            return f"Query failed: {error}"
            
    except Exception as e:
        return f"Error executing query: {str(e)}"
