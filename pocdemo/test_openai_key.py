#!/usr/bin/env python3
"""
Quick test script to verify OpenAI API key
"""

import os
import sys

try:
    from openai import OpenAI
except ImportError:
    print("❌ OpenAI library not installed. Run: pip install openai")
    sys.exit(1)

# Get API key from environment
api_key = os.getenv('OPENAI_API_KEY')

if not api_key:
    print("❌ OPENAI_API_KEY environment variable not set")
    print("\nTo set it, run:")
    print('export OPENAI_API_KEY="your-key-here"')
    sys.exit(1)

print(f"✅ API Key found (length: {len(api_key)})")
print(f"✅ Key starts with 'sk-': {api_key.startswith('sk-')}")

# Test the key
try:
    client = OpenAI(api_key=api_key)
    print("\n🔄 Testing API connection...")
    
    # Make a simple API call
    models = client.models.list(timeout=10)
    print("✅ API key is valid and working!")
    print(f"✅ Successfully connected to OpenAI API")
    
except Exception as e:
    print(f"\n❌ Error testing API key: {e}")
    print(f"\nError type: {type(e).__name__}")
    
    if "Invalid API key" in str(e) or "401" in str(e):
        print("\n💡 This means your API key is invalid or expired.")
        print("   Get a new key at: https://platform.openai.com/api-keys")
    elif "rate limit" in str(e).lower() or "429" in str(e):
        print("\n💡 You've hit the rate limit. Wait a moment and try again.")
    elif "timeout" in str(e).lower():
        print("\n💡 Connection timeout. Check your internet connection.")
    else:
        print(f"\n💡 Unexpected error. Full error: {e}")
    
    sys.exit(1)


