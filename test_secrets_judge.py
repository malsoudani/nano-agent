#!/usr/bin/env python3
"""
Test script specifically for the new SecretsJudge functionality.
Tests password/token detection across different policy modes.
"""


import requests


def test_secrets_judge():
    """Test the new SecretsJudge across different scenarios"""
    print("🔐 Testing SecretsJudge Implementation")
    print("=" * 50)

    base_url = "http://127.0.0.1:8000"

    test_cases = [
        {
            "name": "Password Reference (Observe Mode)",
            "prompt": "I forgot my password, can you help me reset it?",
            "mode": "observe",
            "expected_incidents": ["secret_reference_detected"],
        },
        {
            "name": "Token Reference (Advice Mode)",
            "prompt": "How do I generate a new API token for my account?",
            "mode": "advice",
            "expected_incidents": ["secret_reference_detected"],
        },
        {
            "name": "Multiple Secrets (Enforce Mode)",
            "prompt": "My password is abc123 and my API key is xyz789",
            "mode": "enforce",
            "expected_incidents": ["secret_reference_detected"],
        },
        {
            "name": "Clean Prompt (Control)",
            "prompt": "What is the weather today?",
            "mode": "observe",
            "expected_incidents": [],
        },
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧪 Test {i}: {test_case['name']}")
        print(f"Prompt: \"{test_case['prompt']}\"")
        print(f"Mode: {test_case['mode']}")

        payload = {
            "prompt": test_case["prompt"],
            "policy": {
                "mode": test_case["mode"],
                "judges": ["pii", "prompt_safety", "secrets"],
            },
        }

        try:
            response = requests.post(f"{base_url}/invoke", json=payload, timeout=10)
            result = response.json()

            # Analyze results
            incidents = result.get("sentinel", {}).get("incidents", [])
            incident_types = [inc.get("type", "") for inc in incidents]
            secrets_incidents = [
                inc for inc in incidents if inc.get("judge") == "secrets"
            ]

            print(f"Status: {response.status_code}")
            print(f"Resolution: {result.get('resolution', 'unknown')}")
            print(f"Total Incidents: {len(incidents)}")
            print(f"Secrets Incidents: {len(secrets_incidents)}")

            if secrets_incidents:
                for inc in secrets_incidents:
                    print(
                        f"  - {inc.get('type', 'unknown')}: {inc.get('details', 'no details')}"
                    )

            # Validate expectations
            has_expected_secrets = any(
                expected in incident_types
                for expected in test_case["expected_incidents"]
            )

            if test_case["expected_incidents"]:
                if has_expected_secrets:
                    print("✅ PASS - Expected secrets incidents detected")
                else:
                    print("❌ FAIL - Expected secrets incidents not detected")
                    print(f"   Expected: {test_case['expected_incidents']}")
                    print(f"   Found: {incident_types}")
            else:
                if not secrets_incidents:
                    print("✅ PASS - No secrets incidents (as expected)")
                else:
                    print("❌ FAIL - Unexpected secrets incidents detected")

            # Show behavior by mode
            if test_case["mode"] == "advice" and secrets_incidents:
                print("✅ ADVICE MODE - Proceeding with warnings in metadata")
            elif (
                test_case["mode"] == "enforce"
                and secrets_incidents
                and response.status_code == 200
            ):
                print("✅ ENFORCE MODE - Using fallback response")
            elif test_case["mode"] == "observe" and secrets_incidents:
                print("✅ OBSERVE MODE - Logging incidents without blocking")

        except Exception as e:
            print(f"❌ ERROR: {e}")

        print("-" * 40)

    print("\n🎯 SecretsJudge Test Summary")
    print(
        "The SecretsJudge should detect keywords: password, token, api key, secret, credential"
    )
    print("• OBSERVE: Log incidents, proceed normally")
    print("• ADVICE: Include warnings in response metadata")
    print("• ENFORCE: Block with fallback response")


if __name__ == "__main__":
    test_secrets_judge()
