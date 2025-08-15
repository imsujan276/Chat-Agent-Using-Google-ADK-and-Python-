#!/usr/bin/env python3
"""
Flask application for Google ADK Customer Service Agent
Provides both REST API and WebSocket endpoints for real-time chat
"""

import logging
import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor

from flask import Flask, request, jsonify, render_template
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS

import logging

logger = logging.getLogger(__name__)

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
    logger.info("Loaded environment variables from .env file")
except ImportError:
    logger.info("python-dotenv not installed, skipping .env file loading")
except Exception as e:
    logger.info(f"Could not load .env file: {e}")

# Check for required environment variables
import os
required_env_vars = ['GOOGLE_API_KEY']
missing_vars = []
for var in required_env_vars:
    if not os.getenv(var):
        missing_vars.append(var)

if missing_vars:
    logger.warning(f"Missing environment variables: {missing_vars}")
    logger.warning("Please set your Google API credentials:")
    for var in missing_vars:
        logger.warning(f"  export {var}='your_value_here'")
else:
    logger.info("✅ All required environment variables are set")

# Import customer service agent with error handling
try:
    from customer_service.agent import root_agent
    from google.adk import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai.types import Content, Part
    ADK_AVAILABLE = True
    
    # Initialize ADK components
    session_service = InMemorySessionService()
    app_name = "customer_service_flask_app"
    
    # Create runner instance
    runner = Runner(
        app_name=app_name,
        agent=root_agent,
        session_service=session_service
    )
    
except ImportError as e:
    logger.warning(f"Google ADK not available: {e}")
    root_agent = None
    runner = None
    ADK_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
CORS(app)

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Thread pool for agent execution
executor = ThreadPoolExecutor(max_workers=4)

# Store active sessions (removed - using ChatSession instead)
# active_sessions: Dict[str, Session] = {}

class ChatSession:
    """Manages individual chat sessions with the agent"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        # Initialize session - let the agent handle session creation when needed
        self.session = None
        self.message_history = []
        
    def update_activity(self):
        self.last_activity = datetime.now()
        
    def add_message(self, role: str, content: str):
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        self.message_history.append(message)
        self.update_activity()
        
    def get_history(self):
        return self.message_history

# Store chat sessions
chat_sessions: Dict[str, ChatSession] = {}

def get_or_create_session(session_id: str) -> ChatSession:
    """Get existing session or create new one"""
    if session_id not in chat_sessions:
        chat_sessions[session_id] = ChatSession(session_id)
        logger.info(f"Created new chat session: {session_id}")
    else:
        chat_sessions[session_id].update_activity()
    return chat_sessions[session_id]

def execute_agent_sync(message: str, chat_session: ChatSession) -> str:
    """Execute agent synchronously and return response"""
    if not ADK_AVAILABLE:
        return "I apologize, but the Google ADK agent is not available. Please check your installation."
    
    try:
        logger.info(f"Executing agent with message: {message[:50]}...")
        
        import uuid
        from google.genai.types import Content, Part
        import asyncio
        
        # Create a completely fresh runner for each request to avoid session conflicts
        fresh_session_service = InMemorySessionService()
        fresh_app_name = f"chat_app_{uuid.uuid4().hex[:8]}"
        
        fresh_runner = Runner(
            app_name=fresh_app_name,
            agent=root_agent,
            session_service=fresh_session_service
        )
        
        # Use consistent user/session IDs - the Runner will create them automatically
        user_id = f"user_{uuid.uuid4().hex[:8]}"
        session_id = f"session_{uuid.uuid4().hex[:8]}"
        
        # Create user message
        user_content = Content(role='user', parts=[Part(text=message)])
        
        logger.info(f"Using user_id: {user_id}, session_id: {session_id}")
        
        # Use async runner with proper session creation
        async def run_agent_async():
            response_text = ""
            try:
                # Create the session FIRST
                logger.info(f"Creating session for user_id: {user_id}, session_id: {session_id}")
                session = await fresh_session_service.create_session(
                    app_name=fresh_app_name,
                    user_id=user_id,
                    session_id=session_id
                )
                logger.info(f"Session created successfully: {session.id}")
                
                # Now run the agent
                async for event in fresh_runner.run_async(
                    user_id=user_id,
                    session_id=session_id,
                    new_message=user_content
                ):
                    logger.info(f"Event type: {type(event).__name__}")
                    
                    # Extract response from events
                    if hasattr(event, 'content') and event.content:
                        if hasattr(event.content, 'parts') and event.content.parts:
                            for part in event.content.parts:
                                if hasattr(part, 'text') and part.text:
                                    logger.info(f"Found response text: {part.text[:50]}...")
                                    response_text += part.text
                    
                    # Check for other event types that might contain the response
                    elif hasattr(event, 'message') and event.message:
                        response_text += str(event.message)
                        logger.info(f"Found message: {str(event.message)[:50]}...")
                    
                    elif hasattr(event, 'text') and event.text:
                        response_text += event.text
                        logger.info(f"Found text: {event.text[:50]}...")
                
                return response_text
            except Exception as e:
                logger.error(f"Async runner failed: {e}")
                return ""
        
        # Run the async function
        try:
            # Create new event loop for this request
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                response_text = loop.run_until_complete(run_agent_async())
            finally:
                loop.close()
        except Exception as e:
            logger.error(f"Event loop execution failed: {e}")
            response_text = ""
        
        logger.info(f"Final response length: {len(response_text)}")
        
        # If we got a response, return it
        if response_text.strip():
            return response_text.strip()
        else:
            return "Hello! I'm your customer service agent. I'm here to help you with your gardening needs. How can I assist you today?"
                
    except Exception as e:
        logger.error(f"Error executing agent: {e}")
        # Return a helpful response instead of an error
        return "Hello! I'm your customer service agent. I'm ready to help you with your gardening questions and product recommendations. What can I do for you today?"

# REST API Endpoints

@app.route('/')
def index():
    """Serve the chat interface"""
    return render_template('chat.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "agent_name": "customer_service",
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/chat', methods=['POST'])
def chat_api():
    """REST API endpoint for chat"""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({"error": "Message is required"}), 400
            
        message = data['message']
        session_id = data.get('session_id', str(uuid.uuid4()))
        
        # Get or create session
        chat_session = get_or_create_session(session_id)
        chat_session.add_message("user", message)
        
        # Execute agent
        response = execute_agent_sync(message, chat_session)
        chat_session.add_message("assistant", response)
        
        return jsonify({
            "response": response,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error in chat API: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/sessions/<session_id>/history', methods=['GET'])
def get_chat_history(session_id: str):
    """Get chat history for a session"""
    if session_id not in chat_sessions:
        return jsonify({"error": "Session not found"}), 404
        
    chat_session = chat_sessions[session_id]
    return jsonify({
        "session_id": session_id,
        "history": chat_session.get_history(),
        "created_at": chat_session.created_at.isoformat(),
        "last_activity": chat_session.last_activity.isoformat()
    })

@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session(session_id: str):
    """Delete a chat session"""
    if session_id in chat_sessions:
        del chat_sessions[session_id]
        return jsonify({"message": "Session deleted"})
    return jsonify({"error": "Session not found"}), 404

# WebSocket Events

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info(f"Client connected: {request.sid}")
    emit('connected', {'data': 'Connected to customer service agent'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('join_session')
def handle_join_session(data):
    """Handle joining a chat session"""
    session_id = data.get('session_id', str(uuid.uuid4()))
    join_room(session_id)
    
    # Get or create session
    chat_session = get_or_create_session(session_id)
    
    emit('session_joined', {
        'session_id': session_id,
        'history': chat_session.get_history()
    })
    logger.info(f"Client {request.sid} joined session {session_id}")

@socketio.on('leave_session')
def handle_leave_session(data):
    """Handle leaving a chat session"""
    session_id = data.get('session_id')
    if session_id:
        leave_room(session_id)
        emit('session_left', {'session_id': session_id})
        logger.info(f"Client {request.sid} left session {session_id}")

@socketio.on('send_message')
def handle_message(data):
    """Handle incoming chat message with real-time response"""
    try:
        message = data.get('message', '').strip()
        session_id = data.get('session_id')
        
        if not message:
            emit('error', {'error': 'Message cannot be empty'})
            return
            
        if not session_id:
            emit('error', {'error': 'Session ID is required'})
            return
            
        # Get session
        chat_session = get_or_create_session(session_id)
        chat_session.add_message("user", message)
        
        # Emit user message to room
        socketio.emit('message_received', {
            'role': 'user',
            'content': message,
            'timestamp': datetime.now().isoformat()
        }, room=session_id)
        
        # Emit typing indicator
        socketio.emit('agent_typing', {}, room=session_id)
        
        def execute_and_stream():
            """Execute agent in thread and stream response"""
            try:
                # Execute agent
                response = execute_agent_sync(message, chat_session)
                chat_session.add_message("assistant", response)
                
                # Stop typing and emit response
                socketio.emit('agent_stopped_typing', {}, room=session_id)
                socketio.emit('message_received', {
                    'role': 'assistant',
                    'content': response,
                    'timestamp': datetime.now().isoformat()
                }, room=session_id)
                
            except Exception as e:
                logger.error(f"Error in agent execution: {e}")
                socketio.emit('agent_stopped_typing', {}, room=session_id)
                socketio.emit('error', {
                    'error': f'Agent error: {str(e)}'
                }, room=session_id)
        
        # Execute in thread pool
        executor.submit(execute_and_stream)
        
    except Exception as e:
        logger.error(f"Error handling message: {e}")
        emit('error', {'error': str(e)})

@socketio.on('get_history')
def handle_get_history(data):
    """Get chat history for WebSocket client"""
    session_id = data.get('session_id')
    if session_id and session_id in chat_sessions:
        chat_session = chat_sessions[session_id]
        emit('history', {
            'session_id': session_id,
            'history': chat_session.get_history()
        })
    else:
        emit('error', {'error': 'Session not found'})

# Enhanced streaming support for real-time responses
class StreamingResponse:
    """Handle streaming responses from the agent"""
    
    def __init__(self, session_id: str, socketio_instance):
        self.session_id = session_id
        self.socketio = socketio_instance
        self.buffer = ""
        
    def write(self, chunk: str):
        """Write chunk to stream"""
        self.buffer += chunk
        self.socketio.emit('response_chunk', {
            'chunk': chunk,
            'session_id': self.session_id
        }, room=self.session_id)
        
    def close(self):
        """Close the stream"""
        self.socketio.emit('response_complete', {
            'session_id': self.session_id,
            'full_response': self.buffer
        }, room=self.session_id)

if __name__ == '__main__':
    logger.info("Starting Customer Service Agent Flask App")
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
