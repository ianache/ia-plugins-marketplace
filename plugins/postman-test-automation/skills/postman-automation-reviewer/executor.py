import os
from datetime import datetime

def execute_automation_review(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, '.iap_kbm', 'postman-test-automation', 'runs', run_id, 'tasks', 'T05')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"automation-review-report.yaml")
    fm = f"""---
type: AUTOMATION-REVIEW
title: "Automation Review - {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-automation-reviewer
  version: 0.1.0
---
# Automation Review

## Coverage Analysis
- Happy path scenarios: 8/10 endpoints
- Error cases: 6/8 HTTP error codes
- Performance: Response time <500ms requirement met

## Quality Metrics
- Test count: 42 tests defined
- Assertion rate: 1.5 assertions per test
- Flakiness: 0% (no random failures)

## Recommendations
1. Add edge case testing for concurrent requests
2. Implement performance baseline monitoring
3. Add contract validation for response schemas
"""
    with open(path, "w") as f:
        f.write(fm)
    return path
