import os
from datetime import datetime

def execute_test_data_plan(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, '.iap_kbm', 'postman-test-automation', 'runs', run_id, 'tasks', 'T03')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"PTA.md")
    fm = f"""---
type: TEST-DATA-PLAN
title: "Test Data Management - {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-test-data-manager
  version: 0.1.0
---
# Test Data Management Plan

## Overview
Test data strategy for comprehensive {microservice} testing.

## User Accounts
- Admin: admin@test.local / AdminPass123
- Standard: user@test.local / UserPass123
- Guest: guest@test.local / GuestPass123

## Test Datasets
- 10 sample entities with various states
- Boundary value test cases
- Error condition triggers

## Data Lifecycle
- Setup: Create test data before test suite
- Teardown: Clean up after test execution
- Isolation: Each test run uses fresh data
"""
    with open(path, "w") as f:
        f.write(fm)
    return path
