import os
from datetime import datetime


def execute_tc_analysis(run_id, microservice, environment):
    os.makedirs(f"testing/{microservice}/context", exist_ok=True)
    path = f"testing/{microservice}/context/TC-ANALYSIS-{run_id}.md"
    fm = f"""---
type: TC-ANALYSIS
title: "TC-ANALYSIS - {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-context-impact-analyzer
  version: 0.1.0
---
# TC-ANALYSIS
Document content.
"""
    with open(path, "w") as f:
        f.write(fm)
    return path
