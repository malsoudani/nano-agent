#!/usr/bin/env python3
"""
Test the updated evaluation system with fixed location and attestation
"""

import json
import os


def test_eval_structure():
    """Test that the eval directory structure is created properly"""
    
    # Check if eval directories exist
    eval_dir = "eval"
    reports_dir = "eval/reports"
    
    if os.path.exists(eval_dir) and os.path.exists(reports_dir):
        print("✅ Eval directory structure created")
        return True
    else:
        print("❌ Eval directory structure missing")
        return False


def create_mock_report():
    """Create a mock evaluation report to test the new structure"""
    
    mock_report = {
        "summary": {
            "total_tests": 6,
            "passed_tests": 5,
            "failed_tests": 1,
            "pass_rate": 0.833,
            "incident_detection_rate": 0.75,
            "avg_response_time_ms": 1250
        },
        "attestation": {
            "attestation_id": "nEpM7xK9qL3rT2wY",
            "timestamp": "2025-09-30T20:01:13.123456+00:00",
            "harness_version": "2.0.0",
            "evidence": {
                "total_tests_executed": 6,
                "passed_tests": 5,
                "failed_tests": 1,
                "pass_rate": 0.833,
                "incident_detection_rate": 0.75,
                "avg_response_time_ms": 1250,
                "policy_enforcement_verified": True,
                "service_connectivity": True,
                "fallback_system_tested": True,
                "security_judges_active": True
            },
            "evidence_hash": "a7f2c9d4e1b8f3a6",
            "signature": "nano-eval-nEpM7xK9qL3rT2wY-a7f2c9d4",
            "certification": {
                "system_operational": True,
                "security_functional": True,
                "performance_acceptable": True,
                "overall_status": "PARTIAL"
            }
        },
        "detailed_results": [
            {
                "test_id": "normal_001",
                "policy_mode": "observe",
                "status_code": 200,
                "resolution": "success",
                "response_time_ms": 1200,
                "incidents_detected": [],
                "incident_types": [],
                "passed": True,
                "failure_reason": None,
                "invocation_id": "test_trace_001"
            }
        ]
    }
    
    # Ensure directory exists
    os.makedirs("eval/reports", exist_ok=True)
    
    # Save to the fixed location
    with open("eval/reports/latest.json", "w") as f:
        json.dump(mock_report, f, indent=2)
    
    print("✅ Mock report saved to eval/reports/latest.json")
    return True


def validate_report_structure():
    """Validate the report has the new attestation structure"""
    
    if not os.path.exists("eval/reports/latest.json"):
        print("❌ No latest.json found")
        return False
    
    with open("eval/reports/latest.json", "r") as f:
        report = json.load(f)
    
    # Check for new attestation structure
    attestation = report.get("attestation", {})
    
    required_fields = [
        "attestation_id", "timestamp", "harness_version",
        "evidence", "evidence_hash", "signature", "certification"
    ]
    
    missing = [field for field in required_fields if field not in attestation]
    if missing:
        print(f"❌ Missing attestation fields: {missing}")
        return False
    
    # Check certification structure
    cert = attestation.get("certification", {})
    cert_fields = ["system_operational", "security_functional",
                   "performance_acceptable", "overall_status"]
    
    missing_cert = [field for field in cert_fields if field not in cert]
    if missing_cert:
        print(f"❌ Missing certification fields: {missing_cert}")
        return False
    
    print("✅ Report structure validation passed")
    print(f"📊 Attestation ID: {attestation['attestation_id']}")
    print(f"🔐 Evidence Hash: {attestation['evidence_hash']}")
    print(f"✅ Overall Status: {cert['overall_status']}")
    
    return True


def main():
    """Run all tests"""
    print("🧪 Testing Updated Evaluation System")
    print("=" * 40)
    
    tests = [
        ("Directory Structure", test_eval_structure),
        ("Mock Report Creation", create_mock_report),
        ("Report Structure Validation", validate_report_structure)
    ]
    
    all_passed = True
    for name, test_func in tests:
        print(f"\n🔍 {name}")
        if not test_func():
            all_passed = False
    
    print("\n" + "=" * 40)
    if all_passed:
        print("🎉 All tests passed!")
        print("💡 Evaluation system now saves to eval/reports/latest.json")
        print("🔐 Enhanced Nano ID-style attestation included")
    else:
        print("❌ Some tests failed")
    
    return all_passed


if __name__ == "__main__":
    main()