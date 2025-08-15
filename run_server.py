#!/usr/bin/env python3
"""
Server startup script for the Customer Service Agent Flask application
"""

import os
import sys
import logging
import argparse
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

def setup_logging(debug: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('agent_server.log')
        ]
    )

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = [
        'flask',
        'flask_socketio', 
        'flask_cors',
        'google.adk'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"  - {package}")
        print("\nInstall missing packages with:")
        print("pip install flask flask-socketio flask-cors")
        print("pip install google-adk  # or your specific Google ADK package")
        return False
    
    return True

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Customer Service Agent Server')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=8080, help='Port to bind to (default: 8080)')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--no-reload', action='store_true', help='Disable auto-reload in debug mode')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.debug)
    logger = logging.getLogger(__name__)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Import app after dependency check
    try:
        from app import app, socketio
    except ImportError as e:
        logger.error(f"Failed to import app: {e}")
        print("❌ Failed to import the Flask application.")
        print("Make sure all dependencies are installed and the agent module is properly configured.")
        sys.exit(1)
    
    # Set Flask configuration
    app.config['DEBUG'] = args.debug
    
    logger.info(f"Starting Customer Service Agent Server")
    logger.info(f"Host: {args.host}")
    logger.info(f"Port: {args.port}")
    logger.info(f"Debug: {args.debug}")
    
    print("🚀 Starting Customer Service Agent Server")
    print(f"📍 Server URL: http://{args.host}:{args.port}")
    print(f"💬 Chat Interface: http://{args.host}:{args.port}/")
    print(f"🔍 Health Check: http://{args.host}:{args.port}/api/health")
    print(f"📡 WebSocket: ws://{args.host}:{args.port}")
    print("\nPress Ctrl+C to stop the server")
    print("-" * 50)
    
    try:
        # Run with SocketIO
        socketio.run(
            app, 
            debug=args.debug,
            host=args.host, 
            port=args.port,
            use_reloader=not args.no_reload and args.debug
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        print(f"❌ Server error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
