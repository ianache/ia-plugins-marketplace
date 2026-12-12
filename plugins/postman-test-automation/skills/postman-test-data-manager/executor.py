import os, json
from datetime import datetime

def execute_test_data_plan(run_id, microservice, environment):
    os.makedirs(f"testing/{microservice}/data", exist_ok=True)
    path = f"testing/{microservice}/data/TEST-DATA-PLAN-{run_id}.md"
    fm = f"""---
type: TEST-DATA-PLAN
title: "TEST-DATA-PLAN — {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-test-data-manager
  version: 0.1.0
---
# TEST-DATA-PLAN
Document content.
"""
    with open(path, "w") as f: f.write(fm)
    return path
