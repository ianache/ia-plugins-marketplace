import os, json
from datetime import datetime

def execute_automation_review(run_id, microservice, environment):
    os.makedirs(f"testing/{microservice}/review", exist_ok=True)
    path = f"testing/{microservice}/review/AUTOMATION-REVIEW-{run_id}.md"
    fm = f"""---
type: AUTOMATION-REVIEW
title: "AUTOMATION-REVIEW — {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-automation-reviewer
  version: 0.1.0
---
# AUTOMATION-REVIEW
Document content.
"""
    with open(path, "w") as f: f.write(fm)
    return path
