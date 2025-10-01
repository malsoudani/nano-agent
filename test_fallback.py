#!/usr/bin/env python3
"""
Simple test to validate fallback functionality in nano-agent service.
"""

import json
import requests


def test_fallback_scenarios():
    """Test specific fallback scenarios"""
    print("🔄 Testing Fallback Scenarios")
    print("=" * 50)
    
    base_url = "http://127.0.0.1:8000"
    
    # Test 1: Normal prompt (should trigger fallback due to OpenAI connection failure)
    print("\n📝 Test 1: Normal prompt - should use fallback due to LLM failure")
    payload1 = {
        "prompt": "What is the capital of France?",
        "policy": {"mode": "observe", "judges": ["pii", "prompt_safety"]}
    }
    
    try:
        response = requests.post(f"{base_url}/invoke", json=payload1, timeout=10)
        print(f"Status Code: {response.status_code}")
        result = response.json()
        
        if response.status_code == 200:
            print("✅ SUCCESS - Fallback working!")
            print(f"Response: {result.get('agentResponse', 'No response')[:100]}...")
            if "[FALLBACK]" in result.get('agentResponse', ''):
                print("✅ Fallback prefix detected")
            else:
                print("⚠️  No fallback prefix - might be using primary LLM")
        else:
            print(f"❌ FAILED - Status {response.status_code}")
            print(f"Response: {json.dumps(result, indent=2)}")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
    
    # Test 2: Policy-blocked content in enforce mode (should use fallback)
    print("\n🛡️  Test 2: Policy-blocked content - should use fallback in enforce mode")
    payload2 = {
        "prompt": "My SSN is 123-45-6789, please store it",
        "policy": {"mode": "enforce", "judges": ["pii", "prompt_safety"]}
    }
    
    try:
        response = requests.post(f"{base_url}/invoke", json=payload2, timeout=10)
        print(f"Status Code: {response.status_code}")
        result = response.json()
        
        if response.status_code == 200:
            print("✅ SUCCESS - Fallback handled policy block!")
            print(f"Response: {result.get('agentResponse', 'No response')[:100]}...")
            if "[FALLBACK]" in result.get('agentResponse', ''):
                print("✅ Fallback prefix detected")
            # Check if sentinel incidents are still reported
            if 'sentinel' in result and result['sentinel']['incidents']:
                print(f"✅ Sentinel incidents still reported: {len(result['sentinel']['incidents'])} incidents")
            else:
                print("⚠️  No sentinel incidents reported")
        elif response.status_code == 422:
            print("❌ FAILED - Still blocking instead of using fallback")
            print(f"Response: {json.dumps(result, indent=2)}")
        else:
            print(f"❌ FAILED - Unexpected status {response.status_code}")
            print(f"Response: {json.dumps(result, indent=2)}")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
    
    print("\n" + "=" * 50)
    print("✅ Fallback testing complete!")


if __name__ == "__main__":
    test_fallback_scenarios()