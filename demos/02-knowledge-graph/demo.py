#!/usr/bin/env python3
"""
Interactive CLI client for Identity Detection Demo
Analyze suspicious digital identities using graph-based reasoning
"""
import requests
import sys
import os
import time
import threading
from typing import List, Dict

class KnowledgeGraphClient:
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
        self.history: List[Dict[str, str]] = []
        self._stop_spinner = False
    
    def _show_spinner(self):
        """Show a thinking spinner"""
        spinner_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        idx = 0
        while not self._stop_spinner:
            sys.stdout.write(f"\r🤖 AI: {spinner_chars[idx % len(spinner_chars)]} Thinking...")
            sys.stdout.flush()
            time.sleep(0.1)
            idx += 1
        # Clear the spinner line
        sys.stdout.write("\r" + " " * 50 + "\r")
        sys.stdout.flush()
    
    def query(self, message: str) -> str:
        """Send a query and get a response"""
        url = f"{self.base_url}/query"
        
        payload = {
            "message": message,
            "history": self.history
        }
        
        try:
            # Start spinner in a separate thread
            self._stop_spinner = False
            spinner_thread = threading.Thread(target=self._show_spinner, daemon=True)
            spinner_thread.start()
            
            response = requests.post(url, json=payload, timeout=120)
            
            # Stop spinner
            self._stop_spinner = True
            spinner_thread.join(timeout=0.5)
            
            response.raise_for_status()
            
            result = response.json()
            assistant_response = result["response"]
            
            # Update history
            self.history.append({"role": "user", "content": message})
            self.history.append({"role": "assistant", "content": assistant_response})
            
            return assistant_response
        except requests.exceptions.ConnectionError:
            self._stop_spinner = True
            return "❌ Error: Cannot connect to server. Is the server running at http://localhost:8001?"
        except requests.exceptions.Timeout:
            self._stop_spinner = True
            return "❌ Error: Request timed out."
        except requests.exceptions.RequestException as e:
            self._stop_spinner = True
            return f"❌ Error: {str(e)}"
    
    def clear_history(self):
        """Clear conversation history"""
        self.history = []
        print("🗑️  Conversation history cleared")
    
    def health_check(self) -> bool:
        """Check if server is running"""
        try:
            response = requests.get(f"{self.base_url}/", timeout=5)
            return response.status_code == 200
        except:
            return False


def print_banner():
    """Print welcome banner"""
    print("\n" + "="*70)
    print("🔍 Identity Detection Knowledge Graph - Interactive CLI")
    print("="*70)
    print("Analyze suspicious digital identities using graph-based reasoning")
    print("-"*70)
    print("Commands:")
    print("  /help     - Show this help message")
    print("  /clear    - Clear conversation history")
    print("  /examples - Show example questions")
    print("  /quit     - Exit")
    print("-"*70)
    print()


def print_examples():
    """Print example questions"""
    print("\n📚 Example Questions:")
    print("  • Which profiles share the same email address?")
    print("  • Show me profiles using disposable emails")
    print("  • What suspicious signals does profile_001 have?")
    print("  • Find coordinated profiles that share both email and IP")
    print("  • Show me all profiles in cluster_alpha and explain why they're risky")
    print("  • Which profiles are using VPNs and flagged for coordinated posting?")
    print("  • List all high-risk profiles with multiple suspicious signals")
    print("  • Why does profile_001 look suspicious?")
    print()


def main():
    """Main CLI loop"""
    print_banner()
    
    client = KnowledgeGraphClient()
    
    # Check server health
    print("Checking server connection...")
    if not client.health_check():
        print("❌ Cannot connect to server at http://localhost:8001")
        print("Make sure the server is running:")
        print("  1. Start FalkorDB: docker-compose up -d")
        print("  2. Start server: python server.py")
        return
    
    print("✅ Connected to server\n")
    print("Type your question or /help for commands\n")
    
    while True:
        try:
            # Get user input
            user_input = input("💬 You: ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.startswith("/"):
                command = user_input.lower()
                
                if command in ["/quit", "/exit", "/q"]:
                    print("\n👋 Goodbye!")
                    break
                
                elif command == "/help":
                    print_banner()
                    continue
                
                elif command == "/clear":
                    client.clear_history()
                    continue
                
                elif command == "/examples":
                    print_examples()
                    continue
                
                else:
                    print(f"❌ Unknown command: {user_input}")
                    print("Type /help for available commands")
                    continue
            
            # Send query to server
            print()  # Blank line before spinner
            response = client.query(user_input)
            print(f"🤖 AI: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    main()
