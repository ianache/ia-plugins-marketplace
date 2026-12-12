import os
from datetime import datetime


def execute_collection_design(run_id, microservice, environment):
    os.makedirs(f"testing/{microservice}/collection", exist_ok=True)
    path = f"testing/{microservice}/collection/COLLECTION-DESIGN-{run_id}.md"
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
# COLLECTION-DESIGN
Document content.
"""
    with open(path, "w") as f:
        f.write(fm)
    return path
