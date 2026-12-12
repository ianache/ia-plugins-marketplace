import os
from datetime import datetime

def execute_automation_review(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, f"testing/{microservice}/review")
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"AUTOMATION-REVIEW-{run_id}.md")
    fm = f"---\ntype: AUTOMATION-REVIEW\nstatus: draft\nmetadata:\n  run_id: {run_id}\n  microservice: {microservice}\n  created_at: {datetime.utcnow().isoformat()}Z\n  skill: postman-automation-reviewer\n  version: 0.1.0\n---\n# AUTOMATION-REVIEW\nContent.\n"
    with open(path, "w") as f: f.write(fm)
    return path
