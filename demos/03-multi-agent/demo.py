#!/usr/bin/env python3
"""
Interactive Customer Support Demo
"""

import httpx
import sys
import time
from typing import List, Dict


# Server configuration
SERVER_URL = "http://localhost:8003"


def print_banner():
    """Print welcome banner"""
    print("\n" + "="*70)
    print("🎯  CUSTOMER SUPPORT AGENT DEMO")
    print("="*70)
    print("\nThis demo showcases multi-agent support combining:")
    print("  📚 Knowledge Graph (FalkorDB) - Systems, problems, solutions")
    print("  🧠 Memory Graph (Neo4j) - Session history, troubleshooting steps")
    print("\n" + "="*70)


def check_server():
    """Check if server is running"""
    try:
        response = httpx.get(f"{SERVER_URL}/health", timeout=5.0)
        if response.status_code == 200:
            health = response.json()
            print("\n✅ Server is running")
            print(f"   Knowledge Graph: {health.get('knowledge_graph', 'unknown')}")
            print(f"   Memory Graph: {health.get('memory_graph', 'unknown')}")
            print(f"   Agent: {health.get('agent', 'unknown')}")
            return True
        return False
    except Exception as e:
        print(f"\n❌ Server is not running: {e}")
        print(f"   Please start the server with: ./server.py")
        return False


def send_message(messages: List[Dict], user_id: str = "demo_user") -> Dict:
    """Send a message to the support agent"""
    try:
        response = httpx.post(
            f"{SERVER_URL}/query",
            json={"messages": messages, "user_id": user_id},
            timeout=60.0
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"\n❌ Error communicating with server: {e}")
        return None


def print_response(response: str):
    """Pretty print agent response"""
    print("\n" + "─"*70)
    print("🤖 Support Agent:")
    print("─"*70)
    print(f"{response}")
    print("─"*70)


def show_help():
    """Show available commands"""
    print("\n📖 Available Commands:")
    print("  /help      - Show this help message")
    print("  /clear     - Clear conversation history")
    print("  /stats     - Show graph statistics")
    print("  /examples  - Show example queries")
    print("  /quit      - Exit the demo")
    print()


def show_examples():
    """Show example queries"""
    print("\n💡 Example Support Queries:")
    print("\n1. Login Issues:")
    print("   'I can't log in to my account'")
    print("   'My password isn't working'")
    print("\n2. Email Problems:")
    print("   'I requested a password reset but didn't get the email'")
    print("   'Where is my confirmation email?'")
    print("\n3. Payment Issues:")
    print("   'My payment was declined'")
    print("   'My credit card isn't working'")
    print("\n4. Performance:")
    print("   'The app is really slow'")
    print("   'Everything is timing out'")
    print("\n5. Two-Factor Auth:")
    print("   'My 2FA code says it's invalid'")
    print()


def show_stats():
    """Show graph statistics"""
    try:
        response = httpx.get(f"{SERVER_URL}/stats", timeout=10.0)
        if response.status_code == 200:
            stats = response.json()
            print("\n📊 Graph Statistics:")
            print("\n  Knowledge Graph:")
            for key, value in stats.get('knowledge_graph', {}).items():
                print(f"    {key}: {value}")
            print("\n  Memory Graph:")
            for key, value in stats.get('memory_graph', {}).items():
                print(f"    {key}: {value}")
            print()
    except Exception as e:
        print(f"\n❌ Error getting stats: {e}\n")


def interactive_mode():
    """Run interactive chat loop"""
    print_banner()
    
    if not check_server():
        return
    
    print("\n💬 Starting support session...")
    print("   Type your message or use commands (/help, /clear, /examples, /quit)")
    print()
    
    messages = []
    user_id = f"demo_user_{int(time.time())}"
    
    while True:
        try:
            # Get user input
            user_input = input("\n👤 You: ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.startswith('/'):
                command = user_input.lower()
                
                if command == '/quit':
                    print("\n👋 Thanks for using the support demo!\n")
                    break
                elif command == '/help':
                    show_help()
                    continue
                elif command == '/clear':
                    messages = []
                    print("\n🔄 Conversation history cleared\n")
                    continue
                elif command == '/examples':
                    show_examples()
                    continue
                elif command == '/stats':
                    show_stats()
                    continue
                else:
                    print(f"\n❌ Unknown command: {command}")
                    print("   Type /help for available commands\n")
                    continue
            
            # Add user message
            messages.append({"role": "user", "content": user_input})
            
            # Show loading animation
            print("\n⏳ Support agent is thinking", end="", flush=True)
            loading_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
            
            # Send message in background
            import threading
            result = [None]
            
            def send_in_background():
                result[0] = send_message(messages, user_id)
            
            thread = threading.Thread(target=send_in_background)
            thread.start()
            
            # Show animation while waiting
            i = 0
            while thread.is_alive():
                print(f"\r⏳ Support agent is thinking {loading_chars[i % len(loading_chars)]}", 
                      end="", flush=True)
                i += 1
                time.sleep(0.1)
            
            thread.join()
            print("\r" + " " * 50 + "\r", end="", flush=True)
            
            # Get result
            response_data = result[0]
            
            if response_data:
                agent_response = response_data.get('response', '')
                session_id = response_data.get('session_id')
                
                # Add agent response to history
                messages.append({"role": "assistant", "content": agent_response})
                
                # Print response
                print_response(agent_response)
                
                if session_id:
                    print(f"\n📋 Session ID: {session_id}")
            else:
                print("\n❌ Failed to get response from agent")
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


def main():
    """Main entry point"""
    interactive_mode()


if __name__ == "__main__":
    main()
