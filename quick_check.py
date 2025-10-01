#!/usr/bin/env python3
"""
Simple setup validation for Nano-Agent Service
Checks basic service startup without external dependencies.
"""

import os
import subprocess
import sys


def check_django_setup():
    """Check if Django is properly configured"""
    print("🔧 Django Setup Check")
    print("=" * 30)

    try:
        # Check manage.py exists
        if not os.path.exists("manage.py"):
            print("❌ manage.py not found")
            return False

        # Check if we can import Django settings
        result = subprocess.run(
            [sys.executable, "manage.py", "check", "--deploy"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            print("✅ Django configuration valid")
            return True
        else:
            print(f"❌ Django check failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Error checking Django: {e}")
        return False


def check_database():
    """Check if database is ready"""
    print("\n💾 Database Check")
    print("=" * 20)

    try:
        result = subprocess.run(
            [sys.executable, "manage.py", "showmigrations", "--plan"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            if any("[X]" in line for line in lines):
                print("✅ Database migrations applied")
                return True
            else:
                print("⚠️  No migrations applied yet")
                print("💡 Run: python manage.py migrate")
                return False
        else:
            print(f"❌ Database check failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return False


def check_services():
    """Check if our services are importable"""
    print("\n🏗️  Service Import Check")
    print("=" * 25)

    services = [
        "nano_agent_service.orchestrator",
        "sentinel_service.judges",
        "backend.common.integrations.openai.service",
    ]

    all_good = True
    for service in services:
        try:
            result = subprocess.run(
                [sys.executable, "-c", f"import {service}; print('OK')"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0:
                print(f"✅ {service}")
            else:
                print(f"❌ {service}: {result.stderr.strip()}")
                all_good = False

        except Exception as e:
            print(f"❌ {service}: {e}")
            all_good = False

    return all_good


def main():
    """Run all validation checks"""
    print("🚀 Nano-Agent Setup Validation")
    print("=" * 40)

    django_ok = check_django_setup()
    db_ok = check_database()
    services_ok = check_services()

    print("\n" + "=" * 40)
    if django_ok and db_ok and services_ok:
        print("🎉 Basic Setup Validation PASSED!")
        print("✅ Ready to start service: python manage.py runserver")
        print("📊 Then run full demo: python demo.py")
    else:
        print("❌ Some checks failed")
        if not django_ok:
            print("💡 Fix Django configuration issues")
        if not db_ok:
            print("💡 Run database migrations: python manage.py migrate")
        if not services_ok:
            print("💡 Check service imports and dependencies")


if __name__ == "__main__":
    main()
