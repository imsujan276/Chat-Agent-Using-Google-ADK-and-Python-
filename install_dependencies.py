#!/usr/bin/env python3
"""
Dependency installation script for the Customer Service Agent Flask app
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, description):
    """Run a shell command and handle errors"""
    print(f"📦 {description}...")
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            check=True, 
            capture_output=True, 
            text=True
        )
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Error: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print(f"❌ Python {version.major}.{version.minor} is not supported. Please use Python 3.8+")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
    return True

def main():
    """Main installation process"""
    print("Customer Service Agent - Dependency Installation")
    print("=" * 55)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Get the directory of this script
    script_dir = Path(__file__).parent
    requirements_file = script_dir / "requirements.txt"
    
    if not requirements_file.exists():
        print(f"❌ Requirements file not found: {requirements_file}")
        sys.exit(1)
    
    print(f"📍 Installing from: {requirements_file}")
    print()
    
    # Install Flask dependencies
    success = run_command(
        f"pip install -r {requirements_file}",
        "Installing Flask dependencies"
    )
    
    if not success:
        print("\n⚠️  Flask installation failed. You may need to:")
        print("   - Use a virtual environment")
        print("   - Install with --user flag: pip install --user -r requirements.txt")
        print("   - Use pip3 instead of pip")
    
    print("\n" + "=" * 55)
    
    # Google ADK installation note
    print("📋 Google ADK Setup:")
    print("   The Google ADK library needs to be installed separately.")
    print("   Please refer to Google's ADK documentation for installation:")
    print("   - Check your existing Google ADK installation")
    print("   - Ensure your agent is working in terminal mode first")
    print("   - Verify your Google Cloud credentials are configured")
    
    print("\n🧪 Testing Installation:")
    print("   Run: python test_integration.py")
    
    print("\n🚀 Starting the Server:")
    print("   Run: python run_server.py --debug")
    
    print("\n📱 Access the Chat:")
    print("   Open: http://localhost:5000")

if __name__ == "__main__":
    main()
