#!/usr/bin/env python3
"""
Example API client for the Customer Service Agent
Demonstrates how to interact with the REST API endpoints
"""

import requests
import json
import time
from datetime import datetime

class CustomerServiceAPIClient:
    """Client for interacting with the Customer Service Agent API"""
    
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url
        self.session_id = None
        
    def health_check(self):
        """Check if the API is healthy"""
        try:
            response = requests.get(f"{self.base_url}/api/health")
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}
    
    def send_message(self, message: str, session_id: str = None):
        """Send a message to the agent via REST API"""
        if session_id:
            self.session_id = session_id
            
        payload = {
            "message": message,
            "session_id": self.session_id
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                self.session_id = data.get("session_id")
                return data
            else:
                return {"error": f"HTTP {response.status_code}: {response.text}"}
                
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}
    
    def get_history(self, session_id: str = None):
        """Get chat history for a session"""
        sid = session_id or self.session_id
        if not sid:
            return {"error": "No session ID provided"}
            
        try:
            response = requests.get(f"{self.base_url}/api/sessions/{sid}/history")
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}
    
    def delete_session(self, session_id: str = None):
        """Delete a session"""
        sid = session_id or self.session_id
        if not sid:
            return {"error": "No session ID provided"}
            
        try:
            response = requests.delete(f"{self.base_url}/api/sessions/{sid}")
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}

def main():
    """Example usage of the API client"""
    print("Customer Service Agent API Client Example")
    print("=" * 50)
    
    # Initialize client
    client = CustomerServiceAPIClient()
    
    # Health check
    print("1. Health Check:")
    health = client.health_check()
    print(json.dumps(health, indent=2))
    print()
    
    if "error" in health:
        print("❌ API is not available. Make sure the Flask app is running.")
        return
    
    print("✅ API is healthy!")
    print()
    
    # Interactive chat
    print("2. Interactive Chat (type 'quit' to exit, 'history' to see chat history):")
    print("-" * 50)
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            elif user_input.lower() == 'history':
                history = client.get_history()
                if "error" in history:
                    print(f"Error: {history['error']}")
                else:
                    print("\nChat History:")
                    for msg in history.get("history", []):
                        role = "You" if msg["role"] == "user" else "Agent"
                        timestamp = datetime.fromisoformat(msg["timestamp"].replace('Z', '+00:00'))
                        print(f"[{timestamp.strftime('%H:%M:%S')}] {role}: {msg['content']}")
                continue
            elif not user_input:
                continue
                
            print("Agent: Thinking...", end="", flush=True)
            
            # Send message
            response = client.send_message(user_input)
            
            print("\r" + " " * 20 + "\r", end="")  # Clear "Thinking..."
            
            if "error" in response:
                print(f"❌ Error: {response['error']}")
            else:
                print(f"Agent: {response['response']}")
                if client.session_id:
                    print(f"(Session: {client.session_id[:8]}...)")
                    
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
    
    # Show final history
    if client.session_id:
        print(f"\n3. Final Session Summary:")
        print("-" * 30)
        history = client.get_history()
        if "history" in history:
            print(f"Session: {history['session_id']}")
            print(f"Messages: {len(history['history'])}")
            print(f"Created: {history['created_at']}")
            print(f"Last Activity: {history['last_activity']}")

if __name__ == "__main__":
    main()
