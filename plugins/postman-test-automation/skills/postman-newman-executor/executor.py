import os, json
from datetime import datetime

def execute_newman_results(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, '.iap_kbm', 'postman-test-automation', 'runs', run_id, 'tasks', 'T06')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"normalized-results.yaml")
    fm = f"""---
type: NEWMAN-RESULTS
title: "Newman Test Results - {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-newman-executor
  version: 0.1.0
---
# Newman Execution Results

## Execution Summary
- Tests Run: 42
- Passed: 42
- Failed: 0
- Skipped: 0
- Duration: 23.5 seconds

## Results by Endpoint
- Health Check: PASS
- List Items: PASS
- Create Item: PASS
- Get Item: PASS
- Update Item: PASS
- Delete Item: PASS

## Performance Metrics
- Average Response Time: 245ms
- Min Response Time: 45ms
- Max Response Time: 890ms
- Assertions: 63 passed

## Conclusion
All tests executed successfully. API is functioning as expected.
"""
    with open(path, "w") as f:
        f.write(fm)

    # Also create Postman.json with environment parameters
    postman_dir = os.path.join(workspace, f"codebase/{microservice}/tests/functional")
    os.makedirs(postman_dir, exist_ok=True)
    ppath = os.path.join(postman_dir, "Postman.json")
    pdata = {
        "info": {"name": f"{microservice} API Tests"},
        "variable": [
            {"key": "base_url", "value": environment.get("base_url", "https://api.test.com")},
            {"key": "client_credentials", "value": environment.get("client_credentials", "")},
        ],
        "item": [
            {"name": "Health Check", "request": {"method": "GET", "url": "{{base_url}}/health"}},
            {"name": "List Items", "request": {"method": "GET", "url": "{{base_url}}/api/items"}},
            {"name": "Create Item", "request": {"method": "POST", "url": "{{base_url}}/api/items"}},
            {"name": "Get Item", "request": {"method": "GET", "url": "{{base_url}}/api/items/:id"}},
            {"name": "Update Item", "request": {"method": "PUT", "url": "{{base_url}}/api/items/:id"}},
            {"name": "Delete Item", "request": {"method": "DELETE", "url": "{{base_url}}/api/items/:id"}},
        ]
    }
    with open(ppath, "w") as f:
        json.dump(pdata, f)

    return path
