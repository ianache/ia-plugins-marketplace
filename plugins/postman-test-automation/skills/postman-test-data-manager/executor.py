import os
from datetime import datetime

def execute_test_data_plan(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, f"testing/{microservice}/data")
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"TEST-DATA-PLAN-{run_id}.md")
    fm = f"---\ntype: TEST-DATA-PLAN\ntitle: \"TEST-DATA-PLAN - {microservice}\"\nstatus: draft\nmetadata:\n  run_id: {run_id}\n  microservice: {microservice}\n  created_at: {datetime.utcnow().isoformat()}Z\n  skill: postman-test-data-manager\n  version: 0.1.0\n---\n# TEST-DATA-PLAN\nDocument content.\n"
    with open(path, "w") as f: f.write(fm)
    return path
