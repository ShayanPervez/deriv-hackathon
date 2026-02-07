#!/usr/bin/env python3
"""
Quick test script to verify the system is working
"""

import requests
import sys
import time

API_URL = "http://localhost:5000"


def test_api_health():
    """Test if API is running"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        if response.status_code == 200:
            print("✅ API is running")
            return True
        else:
            print("❌ API responded with error")
            return False
    except requests.exceptions.RequestException:
        print("❌ API is not running. Please start it with: python api.py")
        return False


def test_login():
    """Test login functionality"""
    try:
        response = requests.post(
            f"{API_URL}/login",
            json={"employee_id": "EMP-001"},
            timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Login successful: {data['employee']['name']}")
            return data['token']
        else:
            print("❌ Login failed")
            return None
    except Exception as e:
        print(f"❌ Login error: {str(e)}")
        return None


def test_chat(token):
    """Test chat functionality"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.post(
            f"{API_URL}/chat",
            json={"message": "What is my leave balance?"},
            headers=headers,
            timeout=30
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Chat working: {data['assistant'][:100]}...")
            return True
        else:
            print("❌ Chat failed")
            return False
    except Exception as e:
        print(f"❌ Chat error: {str(e)}")
        return False


def main():
    print("=" * 60)
    print("UAE Labor Law AI Assistant - System Test")
    print("=" * 60)
    print()
    
    # Test API health
    if not test_api_health():
        print("\n⚠️  Start the API first with: python api.py")
        sys.exit(1)
    
    print()
    
    # Test login
    token = test_login()
    if not token:
        sys.exit(1)
    
    print()
    
    # Test chat (may take time on first run due to model loading)
    print("Testing chat (this may take 30-60 seconds on first run)...")
    if test_chat(token):
        print("\n" + "=" * 60)
        print("✅ All tests passed! System is ready.")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Open another terminal")
        print("2. Run: streamlit run streamlit_app.py")
        print("3. Open browser at http://localhost:8501")
    else:
        print("\n❌ Some tests failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
