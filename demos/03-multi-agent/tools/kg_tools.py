"""
Knowledge graph tools for financial crime investigation
These tools query the STATIC FINANCIAL WORLD STRUCTURE (knowledge graph)
Investigation progress is tracked separately via memory tools
"""
from agents import function_tool
from typing import Optional
import json


# Global instance (set by server)
kg_instance = None


@function_tool
def get_financial_schema() -> str:
    """
    Get the financial knowledge graph schema showing entities, relationships, and example queries.
    Use this first to understand the structure of the financial world data.
    
    Returns:
        Schema description with node types (Company, Person, BankAccount, Transaction, Country, Rule),
        relationships (OWNS, TRANSFERRED_TO, OPERATES_IN, VIOLATES), and example queries
    """
    print("\n🔧 [KNOWLEDGE_AGENT] get_financial_schema")
    
    if not kg_instance:
        return "Financial knowledge graph not available"
    
    schema = kg_instance.get_ontology_schema()
    print(f"✅ Retrieved financial schema")
    return schema


@function_tool
def search_suspicious_patterns(pattern_type: Optional[str] = None, min_amount: Optional[float] = None) -> str:
    """
    Search for suspicious transaction patterns in the financial network.
    Use this to identify potential money laundering or fraud patterns.
    
    Args:
        pattern_type: Type of pattern to search for (e.g., "layering", "structuring", "rapid_movement")
                     Leave empty to find all flagged transactions
        min_amount: Minimum transaction amount to consider (optional)
    
    Returns:
        JSON string with flagged transactions and the rules they violate
    """
    print(f"\n🔧 [KNOWLEDGE_AGENT] search_suspicious_patterns - pattern_type='{pattern_type}', min_amount={min_amount}")
    
    if not kg_instance:
        return json.dumps({"error": "Financial knowledge graph not available"})
    
    # Build query conditions
    conditions = ["t.is_flagged = true"]
    if min_amount:
        conditions.append(f"t.amount >= {min_amount}")
    
    where_clause = " AND ".join(conditions)
    
    cypher = f"""
    MATCH (t:Transaction)-[:VIOLATES]->(r:Rule)
    WHERE {where_clause}
    RETURN t.transaction_id, t.amount, t.currency, t.date, t.description, 
           r.name as rule_violated, r.severity, r.description as rule_description
    ORDER BY t.amount DESC
    LIMIT 10
    """
    
    result = kg_instance.execute_cypher(cypher)
    
    if result['success'] and result['count'] > 0:
        print(f"✅ Found {result['count']} suspicious patterns")
        return json.dumps(result, indent=2)
    else:
        print(f"❌ No suspicious patterns found")
        return json.dumps({"success": True, "count": 0, "message": "No suspicious patterns found"})


@function_tool
def trace_money_flow(account_number: Optional[str] = None, transaction_id: Optional[str] = None, max_hops: int = 3) -> str:
    """
    Trace the flow of money through accounts to detect layering patterns.
    Use this to follow money trails and identify circular or multi-hop transactions.
    
    Args:
        account_number: Starting account to trace from (optional)
        transaction_id: Specific transaction to trace from (optional)
        max_hops: Maximum number of transaction hops to follow (default: 3)
    
    Returns:
        JSON string with the money flow path including accounts, transactions, and amounts
    """
    print(f"\n🔧 [KNOWLEDGE_AGENT] trace_money_flow - account={account_number}, txn={transaction_id}, hops={max_hops}")
    
    if not kg_instance:
        return json.dumps({"error": "Financial knowledge graph not available"})
    
    if transaction_id:
        # Trace from a specific transaction
        cypher = f"""
        MATCH path = (start:Transaction {{transaction_id: '{transaction_id}'}})-[:TRANSFERRED_TO]->(a:BankAccount)
        <-[:TRANSFERRED_FROM]-(t:Transaction)-[:TRANSFERRED_TO*0..{max_hops-1}]->(end:BankAccount)
        RETURN path
        LIMIT 5
        """
    elif account_number:
        # Trace from a specific account
        cypher = f"""
        MATCH path = (start:BankAccount {{account_number: '{account_number}'}})<-[:TRANSFERRED_FROM]-(t:Transaction)
        -[:TRANSFERRED_TO]->(a:BankAccount)<-[:TRANSFERRED_FROM*0..{max_hops-1}]-(t2:Transaction)
        RETURN path
        LIMIT 5
        """
    else:
        # Find multi-hop patterns in flagged transactions
        cypher = f"""
        MATCH path = (t1:Transaction {{is_flagged: true}})-[:TRANSFERRED_TO]->(a1:BankAccount)
        <-[:TRANSFERRED_FROM]-(t2:Transaction)-[:TRANSFERRED_TO]->(a2:BankAccount)
        <-[:TRANSFERRED_FROM]-(t3:Transaction)-[:TRANSFERRED_TO]->(a3:BankAccount)
        RETURN t1.transaction_id as first_txn, t1.amount as first_amount,
               a1.bank_name as hop1_bank,
               t2.transaction_id as second_txn, t2.amount as second_amount,
               a2.bank_name as hop2_bank,
               t3.transaction_id as third_txn, t3.amount as third_amount,
               a3.bank_name as hop3_bank
        LIMIT 5
        """
    
    result = kg_instance.execute_cypher(cypher)
    
    if result['success'] and result['count'] > 0:
        print(f"✅ Traced {result['count']} money flow paths")
        return json.dumps(result, indent=2)
    else:
        print(f"❌ No money flow paths found")
        return json.dumps({"success": True, "count": 0, "message": "No money flow paths found"})


@function_tool
def check_compliance_rules(entity_name: Optional[str] = None, rule_name: Optional[str] = None) -> str:
    """
    Check which compliance rules are being violated and by which transactions.
    Use this to understand what specific regulations or patterns are being triggered.
    
    Args:
        entity_name: Name of person or company to check (optional)
        rule_name: Specific rule to check (e.g., "Layering Pattern", "High Risk Jurisdiction") (optional)
    
    Returns:
        JSON string with rules, violations, and severity levels
    """
    print(f"\n🔧 [KNOWLEDGE_AGENT] check_compliance_rules - entity='{entity_name}', rule='{rule_name}'")
    
    if not kg_instance:
        return json.dumps({"error": "Financial knowledge graph not available"})
    
    if entity_name:
        # Check violations for a specific entity
        cypher = f"""
        MATCH (e {{name: '{entity_name}'}})-[:OWNS*1..2]->(a:BankAccount)
        <-[:TRANSFERRED_FROM|TRANSFERRED_TO]-(t:Transaction)-[:VIOLATES]->(r:Rule)
        RETURN e.name as entity, t.transaction_id, t.amount, 
               r.name as rule, r.severity, r.description
        """
    elif rule_name:
        # Check all violations of a specific rule
        cypher = f"""
        MATCH (t:Transaction)-[:VIOLATES]->(r:Rule {{name: '{rule_name}'}})
        RETURN r.name as rule, r.severity, r.description,
               count(t) as violation_count,
               sum(t.amount) as total_amount
        """
    else:
        # Get summary of all rule violations
        cypher = """
        MATCH (t:Transaction)-[:VIOLATES]->(r:Rule)
        RETURN r.name as rule, r.severity, r.pattern_type,
               count(t) as violations, sum(t.amount) as total_amount
        ORDER BY r.severity DESC, violations DESC
        """
    
    result = kg_instance.execute_cypher(cypher)
    
    if result['success'] and result['count'] > 0:
        print(f"✅ Found {result['count']} compliance rule results")
        return json.dumps(result, indent=2)
    else:
        print(f"❌ No compliance violations found")
        return json.dumps({"success": True, "count": 0, "message": "No violations found"})


@function_tool
def query_financial_network(cypher_query: str) -> str:
    """
    Execute a custom Cypher query against the financial knowledge graph.
    Use this for complex queries about entities, relationships, or patterns not covered by other tools.
    This queries the STATIC WORLD STRUCTURE, not the investigation history.
    
    Args:
        cypher_query: The Cypher query to execute
    
    Returns:
        JSON string with query results
    """
    print(f"\n🔧 [KNOWLEDGE_AGENT] query_financial_network")
    print(f"📝 Query: {cypher_query}")
    
    if not kg_instance:
        return json.dumps({"error": "Financial knowledge graph not available"})
    
    result = kg_instance.execute_cypher(cypher_query)
    
    if result['success']:
        print(f"✅ Query succeeded - {result['count']} results")
    else:
        print(f"❌ Query failed: {result.get('error', 'Unknown error')}")
    
    return json.dumps(result, indent=2)
