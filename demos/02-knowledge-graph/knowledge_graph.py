"""
Hospital Knowledge Graph using FalkorDB

This module creates a simplified hospital domain knowledge graph
with procedures, dependencies, and resource requirements.

The ontology is defined in ontology.yaml and loaded at runtime.
"""

import falkordb
import yaml
from pathlib import Path
from typing import Dict, Any, List


class HospitalKnowledgeGraph:
    """Hospital domain knowledge graph using FalkorDB"""
    
    def __init__(self, host: str = "localhost", port: int = 6379, ontology_path: str = "ontology.yaml"):
        """Initialize connection to FalkorDB and load ontology"""
        self.db = falkordb.FalkorDB(host=host, port=port)
        self.graph = self.db.select_graph("hospital")
        
        # Load ontology from YAML file
        ontology_file = Path(__file__).parent / ontology_path
        with open(ontology_file, 'r') as f:
            self.ontology = yaml.safe_load(f)
        
        self._populate_graph()
    
    def _populate_graph(self):
        """Populate the knowledge graph from ontology definition"""
        
        # Clear existing data
        self.graph.query("MATCH (n) DETACH DELETE n")
        
        # Create Procedures
        for proc in self.ontology['entities']['procedures']:
            self.graph.query(
                """
                CREATE (p:Procedure {
                    id: $id,
                    name: $name,
                    duration: $duration,
                    priority: $priority
                })
                """,
                {
                    "id": proc['id'],
                    "name": proc['name'],
                    "duration": proc['duration'],
                    "priority": proc['priority']
                }
            )
        
        # Create Staff Roles
        for staff in self.ontology['entities']['staff_roles']:
            self.graph.query(
                "CREATE (s:StaffRole {id: $id, name: $name})",
                {"id": staff['id'], "name": staff['name']}
            )
        
        # Create Rooms
        for room in self.ontology['entities']['rooms']:
            self.graph.query(
                "CREATE (r:Room {id: $id, name: $name})",
                {"id": room['id'], "name": room['name']}
            )
        
        # Create Equipment
        for equip in self.ontology['entities']['equipment']:
            self.graph.query(
                "CREATE (e:Equipment {id: $id, name: $name})",
                {"id": equip['id'], "name": equip['name']}
            )
        
        # Create Dependencies
        for dep in self.ontology['relationships']['dependencies']:
            self.graph.query(
                """
                MATCH (d:Procedure {id: $source})
                MATCH (p:Procedure {id: $target})
                CREATE (d)-[:DEPENDS_ON]->(p)
                """,
                {"source": dep['source'], "target": dep['target']}
            )
        
        # Create Staff Requirements
        for req in self.ontology['relationships']['staff_requirements']:
            self.graph.query(
                """
                MATCH (p:Procedure {id: $procedure})
                MATCH (s:StaffRole {id: $staff})
                CREATE (p)-[:REQUIRES_STAFF]->(s)
                """,
                {"procedure": req['procedure'], "staff": req['staff']}
            )
        
        # Create Room Requirements
        for req in self.ontology['relationships']['room_requirements']:
            self.graph.query(
                """
                MATCH (p:Procedure {id: $procedure})
                MATCH (r:Room {id: $room})
                CREATE (p)-[:REQUIRES_ROOM]->(r)
                """,
                {"procedure": req['procedure'], "room": req['room']}
            )
        
        # Create Equipment Requirements
        for req in self.ontology['relationships']['equipment_requirements']:
            self.graph.query(
                """
                MATCH (p:Procedure {id: $procedure})
                MATCH (e:Equipment {id: $equipment})
                CREATE (p)-[:REQUIRES_EQUIPMENT]->(e)
                """,
                {"procedure": req['procedure'], "equipment": req['equipment']}
            )
    
    def get_ontology_schema(self) -> str:
        """
        Get the ontology schema description for query generation.
        
        Returns a string describing the graph structure that can be used
        to generate Cypher queries. Generated from the loaded ontology.
        """
        schema_parts = ["HOSPITAL KNOWLEDGE GRAPH ONTOLOGY\n"]
        
        # Node Types
        schema_parts.append("Node Types:")
        for node_type in self.ontology['node_types']:
            props = ", ".join([p['name'] for p in node_type['properties']])
            schema_parts.append(f"- {node_type['name']}: {node_type['description']} with properties {{{props}}}")
        
        # Relationship Types
        schema_parts.append("\nRelationship Types:")
        for rel_type in self.ontology['relationship_types']:
            schema_parts.append(
                f"- ({rel_type['source']})-[:{rel_type['name']}]->({rel_type['target']}): {rel_type['description']}"
            )
        
        # Available Entities
        schema_parts.append("\nAvailable Procedures:")
        for proc in self.ontology['entities']['procedures']:
            schema_parts.append(f"- {proc['id']} ({proc['name']})")
        
        schema_parts.append("\nAvailable Staff Roles:")
        for staff in self.ontology['entities']['staff_roles']:
            schema_parts.append(f"- {staff['id']} ({staff['name']})")
        
        schema_parts.append("\nAvailable Rooms:")
        for room in self.ontology['entities']['rooms']:
            schema_parts.append(f"- {room['id']} ({room['name']})")
        
        schema_parts.append("\nAvailable Equipment:")
        for equip in self.ontology['entities']['equipment']:
            schema_parts.append(f"- {equip['id']} ({equip['name']})")
        
        # Example Queries
        schema_parts.append("\nExample Queries:")
        for i, example in enumerate(self.ontology['example_queries'], 1):
            schema_parts.append(f"{i}. {example['description']}")
            schema_parts.append(f"   {example['cypher']}")
        
        return "\n".join(schema_parts)
    
    def execute_cypher(self, cypher_query: str) -> Dict[str, Any]:
        """
        Execute a Cypher query and return structured results.
        
        Args:
            cypher_query: The Cypher query to execute
            
        Returns:
            Dictionary with query results
        """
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
                # Handle objects by converting to dict
                return {str(k): serialize_value(v) for k, v in vars(val).items()}
            else:
                # Fallback to string representation
                return str(val)
        
        try:
            result = self.graph.query(cypher_query)
            
            # Extract results - FalkorDB returns ResultSet
            if result.result_set:
                results = []
                
                # result.result_set is a list of records
                # Each record is a list of values
                for record in result.result_set:
                    # Convert record to simple list of values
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
    
    def close(self):
        """Close database connection"""
        # FalkorDB connection is managed by the client
        pass


# Singleton instance
_kg_instance = None

def get_knowledge_graph() -> HospitalKnowledgeGraph:
    """Get or create the knowledge graph instance"""
    global _kg_instance
    if _kg_instance is None:
        _kg_instance = HospitalKnowledgeGraph()
    return _kg_instance
