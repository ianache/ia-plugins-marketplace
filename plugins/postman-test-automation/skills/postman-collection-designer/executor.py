import os
from datetime import datetime


def execute_collection_design(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, '.iap_kbm', 'postman-test-automation', 'runs', run_id, 'tasks', 'T02')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"collection-design.yaml")
    fm = f"""---
type: COLLECTION-DESIGN
title: "COLLECTION-DESIGN - {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-collection-designer
  version: 0.1.0
---
# Postman Collection Design

## Overview
Collection structure for testing {microservice} API endpoints.

## Collection Structure
- **Name**: {microservice} API Tests
- **Environment**: {environment.get('base_url')}
- **Auth Type**: Bearer Token

## Endpoint Groups
- Authentication endpoints (login, refresh, logout)
- CRUD operations (GET, POST, PUT, DELETE)
- Bulk operations (batch imports, exports)
- Error scenarios (400, 401, 403, 404, 500)
"""
    with open(path, "w") as f:
        f.write(fm)
    return path
