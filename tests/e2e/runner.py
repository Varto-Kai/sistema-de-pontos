#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kairós E2E Test Suite Runner (Portaria MTP 671 / LGPD)
Executes and reports opaque-box E2E tests across Tiers 1-4.

Usage:
    python tests/e2e/runner.py
    python tests/e2e/runner.py --tier 1
    python tests/e2e/runner.py --tier 2 --verbose
    python tests/e2e/runner.py --reset
"""
import sys
import os
import argparse
import time
import pytest

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from reset_ambiente import reset_ambiente


TIER_FILES = {
    1: ("Tier 1: Feature Coverage", "tests/e2e/test_tier1_feature_coverage.py"),
    2: ("Tier 2: Boundary & Corner Cases", "tests/e2e/test_tier2_boundary_corner_cases.py"),
    3: ("Tier 3: Cross-Feature Combinations", "tests/e2e/test_tier3_cross_feature_combinations.py"),
    4: ("Tier 4: Real-World Scenarios", "tests/e2e/test_tier4_real_world_scenarios.py"),
}


def print_banner():
    banner = """
================================================================================
          KAIRÓS — OPAQUE-BOX E2E TEST RUNNER (PORTARIA 671 & LGPD)
================================================================================
  Target Environment : FastAPI Backend + Vite React 19 Frontend Dist
  Test Framework     : Pytest + TestClient (In-Process HTTP & Crypto)
  Methodology        : 4-Tier Opaque-Box E2E Architecture
================================================================================
"""
    print(banner)


def main():
    parser = argparse.ArgumentParser(description="Kairós E2E Test Runner")
    parser.add_argument(
        "--tier",
        type=int,
        choices=[1, 2, 3, 4],
        default=None,
        help="Run only tests from a specific tier (1, 2, 3, or 4)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset database to factory pristine state before test execution"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose test execution output"
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Quiet output"
    )

    args = parser.parse_args()

    print_banner()

    if args.reset:
        print("[SETUP] Executing factory environment reset (reset_ambiente.py)...")
        reset_ambiente()
        print("-" * 80)

    pytest_args = []
    if args.verbose:
        pytest_args.append("-v")
    elif args.quiet:
        pytest_args.append("-q")
    else:
        pytest_args.append("-v")

    # Add no-header and summary options
    pytest_args.append("--tb=short")

    if args.tier:
        tier_name, tier_file = TIER_FILES[args.tier]
        print(f"[RUNNER] Executing {tier_name} ({tier_file})...\n")
        pytest_args.append(tier_file)
    else:
        print("[RUNNER] Executing Full E2E Test Suite (Tiers 1-4)...\n")
        pytest_args.append("tests/e2e")

    start_time = time.time()
    exit_code = pytest.main(pytest_args)
    elapsed = time.time() - start_time

    print("\n" + "=" * 80)
    print("                        E2E TEST RUN SUMMARY")
    print("=" * 80)
    print(f"  Duration : {elapsed:.2f} seconds")
    print(f"  Result   : {'SUCCESS (ALL PASSED / XFAIL)' if exit_code == 0 else f'FAILED (exit code {exit_code})'}")
    print("=" * 80 + "\n")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
