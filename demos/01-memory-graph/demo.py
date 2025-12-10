#!/usr/bin/env python3
"""
Interactive CLI client for Graphiti Demo Lite
Chat with an AI that remembers your conversations
"""
import requests
import sys
import os
import time
import threading
from typing import List, Dict, Optional

class ChatClient:
    def __init__(self, base_url: str = "http://localhost:8000", user_id: str = "cli_user"):
        self.base_url = base_url
        self.user_id = user_id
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
    
    def chat(self, message: str) -> str:
        """Send a message and get a response"""
        url = f"{self.base_url}/chat"
        
        payload = {
            "message": message,
            "user_id": self.user_id,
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
            return "❌ Error: Cannot connect to server. Is the server running at http://localhost:8000?"
        except requests.exceptions.Timeout:
            self._stop_spinner = True
            return "❌ Error: Request timed out. The server might be processing a complex query."
        except requests.exceptions.RequestException as e:
            self._stop_spinner = True
            return f"❌ Error: {str(e)}"
    
    def clear_history(self):
        """Clear conversation history (memory in graph remains)"""
        self.history = []
        print("🗑️  Conversation history cleared (graph memory preserved)")
    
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
    print("🧠 Graphiti Demo Lite - Interactive CLI")
    print("="*70)
    print("Chat with an AI that remembers your conversations using graph memory")
    print("-"*70)
    print("Commands:")
    print("  /help     - Show this help message")
    print("  /clear    - Clear conversation history")
    print("  /user     - Change user ID")
    print("  /quit     - Exit the chat")
    print("="*70 + "\n")


def print_help():
    """Print help message"""
    print("\n" + "-"*70)
    print("📖 Help")
    print("-"*70)
    print("Commands:")
    print("  /help              - Show this help message")
    print("  /clear             - Clear conversation history")
    print("  /user <user_id>    - Switch to a different user")
    print("  /quit or /exit     - Exit the chat")
    print("\nTips:")
    print("  • Share personal information and the AI will remember it")
    print("  • Ask questions about yourself or past conversations")
    print("  • Each user has their own isolated memory space")
    print("  • The AI automatically searches memory when needed")
    print("-"*70 + "\n")


def handle_command(client: ChatClient, command: str) -> Optional[str]:
    """Handle special commands. Returns None to continue, 'quit' to exit"""
    cmd = command.strip().lower()
    
    if cmd in ['/quit', '/exit', '/q']:
        print("\n👋 Goodbye! Your memories are saved in the graph.\n")
        return 'quit'
    
    elif cmd == '/help' or cmd == '/h':
        print_help()
        return None
    
    elif cmd == '/clear':
        client.clear_history()
        return None
    
    elif cmd.startswith('/user'):
        new_user = command[5:].strip()
        if not new_user:
            print(f"Current user: {client.user_id}")
            print("Usage: /user <user_id>")
            return None
        
        client.user_id = new_user
        client.clear_history()
        print(f"✓ Switched to user: {new_user}\n")
        return None
    
    else:
        print(f"Unknown command: {command}")
        print("Type /help for available commands\n")
        return None


def main():
    """Run interactive CLI chat"""
    # Parse command line arguments
    server_url = os.getenv("GRAPHITI_SERVER", "http://localhost:8000")
    user_id = sys.argv[1] if len(sys.argv) > 1 else "cli_user"
    
    # Create client
    client = ChatClient(base_url=server_url, user_id=user_id)
    
    # Check server health
    print("Connecting to server...")
    if not client.health_check():
        print("❌ Error: Cannot connect to server at", server_url)
        print("Please ensure the server is running:")
        print("  python server.py")
        sys.exit(1)
    
    print("✅ Connected to server\n")
    
    # Print banner
    print_banner()
    print(f"👤 User: {client.user_id}")
    print("Type /help for commands or start chatting!\n")
    
    # Main chat loop
    try:
        while True:
            # Get user input
            try:
                user_input = input("You: ").strip()
            except EOFError:
                print("\n👋 Goodbye!\n")
                break
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.startswith('/'):
                result = handle_command(client, user_input)
                if result == 'quit':
                    break
                continue
            
            # Send message to AI
            print()  # New line before spinner
            response = client.chat(user_input)
            print(f"🤖 AI: {response}\n")
    
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye! Your memories are saved in the graph.\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
