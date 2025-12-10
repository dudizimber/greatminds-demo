"""
Financial Crime Detection Knowledge Graph
Uses FalkorDB to store and query financial world structure
This is the STATIC KNOWLEDGE GRAPH representing the financial world
Investigation state is tracked separately in the MEMORY GRAPH
"""

import yaml
from pathlib import Path
from typing import Dict, Any, List
from falkordb import FalkorDB


class FinancialKnowledgeGraph:
    """Manages the financial crime detection knowledge graph in FalkorDB"""
    
    def __init__(self, host: str = "localhost", port: int = 6382, ontology_path: str = "ontology.yaml"):
        """Initialize connection to FalkorDB and load ontology"""
        self.db = FalkorDB(host=host, port=port)
        self.graph = self.db.select_graph("financial_knowledge")
        
        # Load ontology
        ontology_file = Path(__file__).parent / ontology_path
        with open(ontology_file, 'r') as f:
            self.ontology = yaml.safe_load(f)
        
        # Populate graph with ontology data
        self._populate_graph()
    
    def _populate_graph(self):
        """Populate the graph with financial entities from ontology"""
        print("🔄 Populating financial knowledge graph...")
        
        # Clear existing data
        self.graph.query("MATCH (n) DETACH DELETE n")
        
        entities = self.ontology.get('entities', {})
        
        # Create Countries
        for country in entities.get('countries', []):
            query = f"""
            CREATE (:Country {{
                name: '{country['name']}',
                iso_code: '{country['iso_code']}',
                risk_level: '{country['risk_level']}'
            }})
            """
            self.graph.query(query)
        
        # Create People
        for person in entities.get('people', []):
            query = f"""
            CREATE (:Person {{
                name: '{person['name']}',
                id_number: '{person['id_number']}',
                nationality: '{person['nationality']}',
                date_of_birth: '{person['date_of_birth']}',
                pep_status: {str(person['pep_status']).lower()}
            }})
            """
            self.graph.query(query)
        
        # Create Companies
        for company in entities.get('companies', []):
            query = f"""
            CREATE (:Company {{
                name: '{company['name']}',
                registration_number: '{company['registration_number']}',
                incorporation_date: '{company['incorporation_date']}',
                business_type: '{company['business_type']}',
                risk_score: {company['risk_score']}
            }})
            """
            self.graph.query(query)
            
            # Link company to operating country
            country_name = company['operates_in']
            link_query = f"""
            MATCH (c:Company {{name: '{company['name']}'}}), (co:Country {{name: '{country_name}'}})
            CREATE (c)-[:OPERATES_IN]->(co)
            """
            self.graph.query(link_query)
        
        # Create Bank Accounts
        for account in entities.get('bank_accounts', []):
            query = f"""
            CREATE (:BankAccount {{
                account_number: '{account['account_number']}',
                bank_name: '{account['bank_name']}',
                account_type: '{account['account_type']}',
                balance: {account['balance']},
                opened_date: '{account['opened_date']}'
            }})
            """
            self.graph.query(query)
            
            # Link account to holder (company)
            holder_name = account['holder']
            link_query = f"""
            MATCH (c:Company {{name: '{holder_name}'}}), (a:BankAccount {{account_number: '{account['account_number']}'}})
            CREATE (c)-[:OWNS]->(a)
            """
            self.graph.query(link_query)
            
            # Link account to operating country
            country_name = account['operates_in']
            country_link = f"""
            MATCH (a:BankAccount {{account_number: '{account['account_number']}'}}), (co:Country {{name: '{country_name}'}})
            CREATE (a)-[:OPERATES_IN]->(co)
            """
            self.graph.query(country_link)
        
        # Create Transactions
        for txn in entities.get('transactions', []):
            query = f"""
            CREATE (:Transaction {{
                transaction_id: '{txn['transaction_id']}',
                amount: {txn['amount']},
                currency: '{txn['currency']}',
                date: '{txn['date']}',
                description: '{txn['description']}',
                is_flagged: {str(txn['is_flagged']).lower()}
            }})
            """
            self.graph.query(query)
            
            # Link transaction to source account
            from_link = f"""
            MATCH (t:Transaction {{transaction_id: '{txn['transaction_id']}'}}), 
                  (a:BankAccount {{account_number: '{txn['from_account']}'}})
            CREATE (t)-[:TRANSFERRED_FROM]->(a)
            """
            self.graph.query(from_link)
            
            # Link transaction to destination account
            to_link = f"""
            MATCH (t:Transaction {{transaction_id: '{txn['transaction_id']}'}}), 
                  (a:BankAccount {{account_number: '{txn['to_account']}'}})
            CREATE (t)-[:TRANSFERRED_TO]->(a)
            """
            self.graph.query(to_link)
        
        # Create Compliance Rules
        for rule in entities.get('rules', []):
            query = f"""
            CREATE (:Rule {{
                name: '{rule['name']}',
                description: '{rule['description'].replace("'", "\\'")}',
                severity: '{rule['severity']}',
                pattern_type: '{rule['pattern_type']}',
                threshold: '{rule['threshold']}'
            }})
            """
            self.graph.query(query)
        
        # Create ownership relationships
        for ownership in self.ontology.get('ownership_relationships', []):
            query = f"""
            MATCH (p:Person {{name: '{ownership['owner']}'}}), 
                  (c:Company {{name: '{ownership['owns']}'}})
            CREATE (p)-[:OWNS {{percentage: {ownership['ownership_percentage']}}}]->(c)
            """
            self.graph.query(query)
        
        # Create business connections
        for conn in self.ontology.get('business_connections', []):
            query = f"""
            MATCH (e1 {{name: '{conn['entity1']}'}}), 
                  (e2 {{name: '{conn['entity2']}'}})
            CREATE (e1)-[:CONNECTED_TO {{relationship: '{conn['relationship']}'}}]->(e2)
            """
            self.graph.query(query)
        
        # Link flagged transactions to violated rules
        # Layering Pattern - multi-hop transactions
        layering_query = """
        MATCH (r:Rule {name: 'Layering Pattern'})
        MATCH (t:Transaction {is_flagged: true})
        WHERE t.transaction_id IN ['TXN-2024-001', 'TXN-2024-002', 'TXN-2024-003']
        CREATE (t)-[:VIOLATES]->(r)
        """
        self.graph.query(layering_query)
        
        # High Risk Jurisdiction - transactions through Panama/Cyprus
        jurisdiction_query = """
        MATCH (r:Rule {name: 'High Risk Jurisdiction'})
        MATCH (t:Transaction)-[:TRANSFERRED_TO|TRANSFERRED_FROM]->(a:BankAccount)-[:OPERATES_IN]->(c:Country)
        WHERE c.risk_level IN ['high', 'medium'] AND t.is_flagged = true
        CREATE (t)-[:VIOLATES]->(r)
        """
        self.graph.query(jurisdiction_query)
        
        print("✅ Financial knowledge graph populated")
    
    def get_ontology_schema(self) -> str:
        """Get a description of the knowledge graph schema for query generation"""
        schema_parts = []
        
        # Node types
        schema_parts.append("Node Types:")
        for node_type in self.ontology.get('node_types', []):
            props = [p['name'] for p in node_type['properties']]
            schema_parts.append(f"- {node_type['name']}: {node_type['description']}")
            schema_parts.append(f"  Properties: {', '.join(props)}")
        
        # Relationship types
        schema_parts.append("\nRelationship Types:")
        for rel_type in self.ontology.get('relationship_types', []):
            schema_parts.append(
                f"- {rel_type['name']}: {rel_type['source']} → {rel_type['target']} "
                f"({rel_type['description']})"
            )
        
        # Example queries
        schema_parts.append("\nExample Queries:")
        for example in self.ontology.get('example_queries', []):
            schema_parts.append(f"- {example['description']}")
            schema_parts.append(f"  {example['cypher']}")
        
        return "\n".join(schema_parts)
    
    def execute_cypher(self, cypher_query: str) -> Dict[str, Any]:
        """Execute a Cypher query and return results"""
        def serialize_value(val):
            """Convert complex types to JSON-serializable format"""
            if val is None:
                return None
            elif isinstance(val, (str, int, float, bool)):
                return val
            elif isinstance(val, list):
                return [serialize_value(v) for v in val]
            elif isinstance(val, dict):
                return {str(k): serialize_value(v) for k, v in val.items()}
            elif hasattr(val, '__dict__'):
                return {str(k): serialize_value(v) for k, v in vars(val).items()}
            else:
                return str(val)
        
        try:
            result = self.graph.query(cypher_query)
            
            if result.result_set:
                results = []
                for record in result.result_set:
                    row = []
                    for val in record:
                        row.append(serialize_value(val))
                    results.append(row)
                
                return {
                    "success": True,
                    "query": cypher_query,
                    "results": results,
                    "count": len(results)
                }
            else:
                return {
                    "success": True,
                    "query": cypher_query,
                    "results": [],
                    "count": 0
                }
        
        except Exception as e:
            import traceback
            return {
                "success": False,
                "query": cypher_query,
                "error": f"{str(e)}\n{traceback.format_exc()}"
            }
    
    def get_stats(self) -> Dict[str, int]:
        """Get statistics about the financial knowledge graph"""
        stats = {}
        
        # Count each node type
        for node_type in ['Country', 'Person', 'Company', 'BankAccount', 'Transaction', 'Rule']:
            result = self.graph.query(f"MATCH (n:{node_type}) RETURN count(n) as count")
            if result.result_set:
                stats[node_type.lower() + 's'] = result.result_set[0][0]
        
        return stats


if __name__ == "__main__":
    # Test the knowledge graph
    kg = FinancialKnowledgeGraph()
    
    print("\n📊 Financial Knowledge Graph Stats:")
    stats = kg.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n🔍 Testing query - Find flagged transactions:")
    result = kg.execute_cypher(
        "MATCH (t:Transaction {is_flagged: true})-[:VIOLATES]->(r:Rule) "
        "RETURN t.transaction_id, t.amount, r.name, r.severity LIMIT 5"
    )
    print(f"  Found {result['count']} results")
    for row in result['results']:
        print(f"    - {row}")
