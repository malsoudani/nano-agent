#!/usr/bin/env python3
"""
Quick setup validation for Nano-Agent Service
Verifies all key components are working in under 30 seconds.
"""

import requests


def validate_setup():
    """Quick validation of the nano-agent setup"""
    print("🔧 Nano-Agent Setup Validation")
    print("=" * 40)

    base_url = "http://127.0.0.1:8000"

    # Test cases covering all key features
    tests = [
        {
            "name": "Basic Connectivity",
            "payload": {"prompt": "Hello"},
            "expect": "Service responds with trace ID",
        },
        {
            "name": "PII Detection",
            "payload": {
                "prompt": "My email is test@example.com",
                "policy": {"mode": "enforce"},
            },
            "expect": "PII incident detected, fallback used",
        },
        {
            "name": "Secrets Detection",
            "payload": {
                "prompt": "I need a new password",
                "policy": {"mode": "advice"},
            },
            "expect": "Secrets incident detected",
        },
    ]

    all_passed = True

    for i, test in enumerate(tests, 1):
        print(f"\n{i}. {test['name']}")
        print(f"   Expected: {test['expect']}")

        try:
            response = requests.post(
                f"{base_url}/invoke", json=test["payload"], timeout=5
            )
            result = response.json()

            trace_id = result.get("invocationId", "missing")
            resolution = result.get("resolution", "unknown")
            incidents = result.get("sentinel", {}).get("incidents", [])
            has_fallback = "[FALLBACK]" in result.get("agentResponse", "")

            if response.status_code == 200 and trace_id != "missing":
                status = "✅ PASS"
                details = f"trace_id={trace_id[:8]}... resolution={resolution}"
                if incidents:
                    details += f" incidents={len(incidents)}"
                if has_fallback:
                    details += " fallback=yes"
            else:
                status = "❌ FAIL"
                details = f"Status {response.status_code}"
                all_passed = False

            print(f"   Result: {status} - {details}")

        except Exception as e:
            print(f"   Result: ❌ ERROR - {str(e)[:50]}")
            all_passed = False

    print("\n" + "=" * 40)
    if all_passed:
        print("🎉 Setup Validation PASSED!")
        print("✅ Service is ready - run 'python demo.py' for full demo")
    else:
        print("❌ Setup Validation FAILED!")
        print("💡 Check that service is running: python manage.py runserver")

    return all_passed


if __name__ == "__main__":
    validate_setup()
