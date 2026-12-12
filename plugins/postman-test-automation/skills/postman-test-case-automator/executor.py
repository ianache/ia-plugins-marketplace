import os, json
from datetime import datetime

def execute_tc_mapping(run_id, microservice, environment):
    os.makedirs(f"testing/{microservice}/mapping", exist_ok=True)
    path = f"testing/{microservice}/mapping/TC-MAPPING-{run_id}.md"
    fm = f"""---
type: TC-MAPPING
title: "TC-MAPPING — {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-test-case-automator
  version: 0.1.0
---
# TC-MAPPING
Document content.
"""
    with open(path, "w") as f: f.write(fm)
    return path

def execute_postman(run_id, microservice, environment):
    os.makedirs(f"codebase/{microservice}/tests/functional", exist_ok=True)
    ppath = f"codebase/{microservice}/tests/functional/Postman.json"
    pdata = {
        "info": {"name": microservice, "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
        "item": [{
            "name": "Sample",
            "request": {
                "method": "GET",
                "url": {"raw": environment.get("base_url", "https://api.example.com"), "protocol": "https", "host": ["api", "example", "com"]},
                "auth": {"type": "bearer", "bearer": [{"key": "token", "value": environment.get("client_credentials", "")}]}
            }
        }]
    }
    os.makedirs(os.path.dirname(ppath), exist_ok=True)
    with open(ppath, "w") as f: json.dump(pdata, f)
    return ppath
