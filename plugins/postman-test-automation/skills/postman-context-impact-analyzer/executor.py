import os
from datetime import datetime


def execute_tc_analysis(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, f"testing/{microservice}/context")
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"TC-ANALYSIS-{run_id}.md")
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
