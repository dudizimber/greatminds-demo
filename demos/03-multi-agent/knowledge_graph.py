"""
Customer Support Knowledge Graph
Uses FalkorDB to store and query support information
"""

import yaml
from pathlib import Path
from typing import Dict, Any, List
from falkordb import FalkorDB


class SupportKnowledgeGraph:
    """Manages the customer support knowledge graph in FalkorDB"""
    
    def __init__(self, host: str = "localhost", port: int = 6380, ontology_path: str = "ontology.yaml"):
        """Initialize connection to FalkorDB and load ontology"""
        self.db = FalkorDB(host=host, port=port)
        self.graph = self.db.select_graph("support_knowledge")
        
        # Load ontology
        ontology_file = Path(__file__).parent / ontology_path
        with open(ontology_file, 'r') as f:
            self.ontology = yaml.safe_load(f)
        
        # Populate graph with ontology data
        self._populate_graph()
    
    def _populate_graph(self):
        """Populate the graph with entities from ontology"""
        print("🔄 Populating knowledge graph...")
        
        # Clear existing data
        self.graph.query("MATCH (n) DETACH DELETE n")
        
        entities = self.ontology.get('entities', {})
        
        # Create Systems
        for system in entities.get('systems', []):
            query = f"""
            CREATE (:System {{
                name: '{system['name']}',
                description: '{system['description']}',
                status: '{system['status']}'
            }})
            """
            self.graph.query(query)
        
        # Create Components
        for component in entities.get('components', []):
            query = f"""
            CREATE (:Component {{
                name: '{component['name']}',
                description: '{component['description']}',
                version: '{component['version']}'
            }})
            """
            self.graph.query(query)
            
            # Link component to system
            system_name = component['system']
            link_query = f"""
            MATCH (s:System {{name: '{system_name}'}}), (c:Component {{name: '{component['name']}'}})
            CREATE (s)-[:HAS_COMPONENT]->(c)
            """
            self.graph.query(link_query)
        
        # Create Problems
        for problem in entities.get('problems', []):
            symptoms_str = '|'.join(problem['symptoms']).replace("'", "\\'")
            causes_str = '|'.join(problem['common_causes']).replace("'", "\\'")
            
            query = f"""
            CREATE (:Problem {{
                name: '{problem['name']}',
                description: '{problem['description']}',
                severity: '{problem['severity']}',
                symptoms: '{symptoms_str}',
                common_causes: '{causes_str}'
            }})
            """
            self.graph.query(query)
            
            # Link problem to component
            component_name = problem['affects']
            link_query = f"""
            MATCH (p:Problem {{name: '{problem['name']}'}}), (c:Component {{name: '{component_name}'}})
            CREATE (p)-[:AFFECTS]->(c)
            """
            self.graph.query(link_query)
        
        # Create Solutions
        for solution in entities.get('solutions', []):
            steps_str = '|'.join(solution['steps']).replace("'", "\\'")
            
            query = f"""
            CREATE (:Solution {{
                name: '{solution['name']}',
                description: '{solution['description']}',
                steps: '{steps_str}',
                estimated_time: '{solution['estimated_time']}',
                success_rate: '{solution['success_rate']}'
            }})
            """
            self.graph.query(query)
            
            # Link solution to problem
            problem_name = solution['fixes']
            link_query = f"""
            MATCH (s:Solution {{name: '{solution['name']}'}}), (p:Problem {{name: '{problem_name}'}})
            CREATE (s)-[:FIXES]->(p)
            """
            self.graph.query(link_query)
            
            # Link solution to required component
            component_name = solution['requires']
            req_query = f"""
            MATCH (s:Solution {{name: '{solution['name']}'}}), (c:Component {{name: '{component_name}'}})
            CREATE (s)-[:REQUIRES]->(c)
            """
            self.graph.query(req_query)
        
        # Create problem relationships
        for rel in self.ontology.get('problem_relationships', []):
            query = f"""
            MATCH (p1:Problem {{name: '{rel['source']}'}}), (p2:Problem {{name: '{rel['target']}'}})
            CREATE (p1)-[:RELATED_TO {{reason: '{rel['reason']}'}}]->(p2)
            """
            self.graph.query(query)
        
        print("✅ Knowledge graph populated")
    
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
        """Get statistics about the knowledge graph"""
        stats = {}
        
        # Count each node type
        for node_type in ['System', 'Component', 'Problem', 'Solution']:
            result = self.graph.query(f"MATCH (n:{node_type}) RETURN count(n) as count")
            if result.result_set:
                stats[node_type.lower() + 's'] = result.result_set[0][0]
        
        return stats


if __name__ == "__main__":
    # Test the knowledge graph
    kg = SupportKnowledgeGraph()
    
    print("\n📊 Knowledge Graph Stats:")
    stats = kg.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n🔍 Testing query - Find login problems:")
    result = kg.execute_cypher(
        "MATCH (p:Problem)-[:AFFECTS]->(c:Component {name: 'LoginService'}) "
        "RETURN p.name, p.severity, p.symptoms"
    )
    print(f"  Found {result['count']} results")
    for row in result['results']:
        print(f"    - {row}")
