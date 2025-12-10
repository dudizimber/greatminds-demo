"""
Identity Detection Knowledge Graph using FalkorDB

This module creates a knowledge graph for detecting suspicious digital identities
with profiles, emails, IPs, signals, and relationships between them.

The ontology is defined in ontology.yaml and loaded at runtime.
"""

import falkordb
import yaml
from pathlib import Path
from typing import Dict, Any, List


class IdentityKnowledgeGraph:
    """Identity detection knowledge graph using FalkorDB"""
    
    def __init__(self, host: str = "localhost", port: int = 6379, ontology_path: str = "ontology.yaml"):
        """Initialize connection to FalkorDB and load ontology"""
        self.db = falkordb.FalkorDB(host=host, port=port)
        self.graph = self.db.select_graph("identity_detection")
        
        # Load ontology from YAML file
        ontology_file = Path(__file__).parent / ontology_path
        with open(ontology_file, 'r') as f:
            self.ontology = yaml.safe_load(f)
        
        self._populate_graph()
    
    def _populate_graph(self):
        """Populate the knowledge graph from ontology definition"""
        
        # Clear existing data
        self.graph.query("MATCH (n) DETACH DELETE n")
        
        # Create Profiles
        for profile in self.ontology['entities']['profiles']:
            self.graph.query(
                """
                CREATE (p:Profile {
                    id: $id,
                    display_name: $display_name,
                    created_date: $created_date,
                    post_count: $post_count,
                    risk_score: $risk_score
                })
                """,
                {
                    "id": profile['id'],
                    "display_name": profile['display_name'],
                    "created_date": profile['created_date'],
                    "post_count": profile['post_count'],
                    "risk_score": profile['risk_score']
                }
            )
        
        # Create Emails
        for email in self.ontology['entities']['emails']:
            self.graph.query(
                "CREATE (e:Email {id: $id, domain: $domain, disposable: $disposable})",
                {"id": email['id'], "domain": email['domain'], "disposable": email['disposable']}
            )
        
        # Create Usernames
        for username in self.ontology['entities']['usernames']:
            self.graph.query(
                "CREATE (u:Username {id: $id, pattern: $pattern})",
                {"id": username['id'], "pattern": username['pattern']}
            )
        
        # Create IPs
        for ip in self.ontology['entities']['ips']:
            self.graph.query(
                "CREATE (ip:IP {id: $id, country: $country, is_vpn: $is_vpn})",
                {"id": ip['id'], "country": ip['country'], "is_vpn": ip['is_vpn']}
            )
        
        # Create Platforms
        for platform in self.ontology['entities']['platforms']:
            self.graph.query(
                "CREATE (pl:Platform {id: $id, name: $name})",
                {"id": platform['id'], "name": platform['name']}
            )
        
        # Create Signals
        for signal in self.ontology['entities']['signals']:
            self.graph.query(
                "CREATE (s:Signal {id: $id, type: $type, severity: $severity})",
                {"id": signal['id'], "type": signal['type'], "severity": signal['severity']}
            )
        
        # Create Clusters
        for cluster in self.ontology['entities']['clusters']:
            self.graph.query(
                "CREATE (c:Cluster {id: $id, name: $name, size: $size, risk_level: $risk_level})",
                {"id": cluster['id'], "name": cluster['name'], "size": cluster['size'], "risk_level": cluster['risk_level']}
            )
        
        # Create USES_EMAIL relationships
        for rel in self.ontology['relationships']['uses_email']:
            self.graph.query(
                """
                MATCH (p:Profile {id: $profile})
                MATCH (e:Email {id: $email})
                CREATE (p)-[:USES_EMAIL]->(e)
                """,
                {"profile": rel['profile'], "email": rel['email']}
            )
        
        # Create USES_USERNAME relationships
        for rel in self.ontology['relationships']['uses_username']:
            self.graph.query(
                """
                MATCH (p:Profile {id: $profile})
                MATCH (u:Username {id: $username})
                CREATE (p)-[:USES_USERNAME]->(u)
                """,
                {"profile": rel['profile'], "username": rel['username']}
            )
        
        # Create SHARES_IP relationships
        for rel in self.ontology['relationships']['shares_ip']:
            self.graph.query(
                """
                MATCH (p:Profile {id: $profile})
                MATCH (ip:IP {id: $ip})
                CREATE (p)-[:SHARES_IP]->(ip)
                """,
                {"profile": rel['profile'], "ip": rel['ip']}
            )
        
        # Create APPEARS_ON relationships
        for rel in self.ontology['relationships']['appears_on']:
            self.graph.query(
                """
                MATCH (p:Profile {id: $profile})
                MATCH (pl:Platform {id: $platform})
                CREATE (p)-[:APPEARS_ON]->(pl)
                """,
                {"profile": rel['profile'], "platform": rel['platform']}
            )
        
        # Create FLAGGED_AS relationships
        for rel in self.ontology['relationships']['flagged_as']:
            self.graph.query(
                """
                MATCH (p:Profile {id: $profile})
                MATCH (s:Signal {id: $signal})
                CREATE (p)-[:FLAGGED_AS]->(s)
                """,
                {"profile": rel['profile'], "signal": rel['signal']}
            )
        
        # Create BELONGS_TO relationships
        for rel in self.ontology['relationships']['belongs_to']:
            self.graph.query(
                """
                MATCH (p:Profile {id: $profile})
                MATCH (c:Cluster {id: $cluster})
                CREATE (p)-[:BELONGS_TO]->(c)
                """,
                {"profile": rel['profile'], "cluster": rel['cluster']}
            )
        
        # Create CONNECTED_TO relationships
        for rel in self.ontology['relationships']['connected_to']:
            self.graph.query(
                """
                MATCH (p1:Profile {id: $source})
                MATCH (p2:Profile {id: $target})
                CREATE (p1)-[:CONNECTED_TO]->(p2)
                """,
                {"source": rel['source'], "target": rel['target']}
            )
    
    def get_ontology_schema(self) -> str:
        """
        Get the ontology schema description for query generation.
        
        Returns a string describing the graph structure that can be used
        to generate Cypher queries. Generated from the loaded ontology.
        """
        schema_parts = ["IDENTITY DETECTION KNOWLEDGE GRAPH ONTOLOGY\n"]
        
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
        schema_parts.append("\nAvailable Profiles:")
        for profile in self.ontology['entities']['profiles']:
            schema_parts.append(f"- {profile['id']}: {profile['display_name']} (risk: {profile['risk_score']})")
        
        schema_parts.append("\nAvailable Emails:")
        for email in self.ontology['entities']['emails']:
            disposable_str = "disposable" if email['disposable'] else "legitimate"
            schema_parts.append(f"- {email['id']} ({disposable_str})")
        
        schema_parts.append("\nAvailable IPs:")
        for ip in self.ontology['entities']['ips']:
            vpn_str = "VPN" if ip['is_vpn'] else "direct"
            schema_parts.append(f"- {ip['id']} ({ip['country']}, {vpn_str})")
        
        schema_parts.append("\nAvailable Signals:")
        for signal in self.ontology['entities']['signals']:
            schema_parts.append(f"- {signal['id']}: {signal['type']} ({signal['severity']} severity)")
        
        schema_parts.append("\nAvailable Clusters:")
        for cluster in self.ontology['entities']['clusters']:
            schema_parts.append(f"- {cluster['id']}: {cluster['name']} (size: {cluster['size']}, risk: {cluster['risk_level']})")
        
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

def get_knowledge_graph() -> IdentityKnowledgeGraph:
    """Get or create the knowledge graph instance"""
    global _kg_instance
    if _kg_instance is None:
        _kg_instance = IdentityKnowledgeGraph()
    return _kg_instance
