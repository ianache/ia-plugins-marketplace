import os, json
from datetime import datetime

def execute_tc_mapping(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, '.iap_kbm', 'postman-test-automation', 'runs', run_id, 'tasks', 'T04')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"tc-request-mapping.yaml")
    fm = f"""---
type: TC-MAPPING
title: "Test Case to Endpoint Mapping - {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-test-case-automator
  version: 0.1.0
---
# Test Case Mapping

## Endpoint Mappings
- GET /health: Health Check (TC-001)
- GET /api/items: List Items (TC-002, TC-003)
- POST /api/items: Create Item (TC-004)
- GET /api/items/:id: Get Item (TC-005)
- PUT /api/items/:id: Update Item (TC-006)
- DELETE /api/items/:id: Delete Item (TC-007)

## Test Scenarios
- Success cases: 6 endpoints
- Error cases: 400, 401, 403, 404, 500
- Performance: Response time validation
"""
    with open(path, "w") as f: f.write(fm)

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
    with open(ppath, "w") as f: json.dump(pdata, f)

    return path
