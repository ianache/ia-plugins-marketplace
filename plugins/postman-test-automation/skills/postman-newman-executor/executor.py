import os, json
from datetime import datetime

def execute_newman_results(run_id, microservice, environment, workspace='.'):
    output_dir = os.path.join(workspace, f"testing/{microservice}/results")
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"NEWMAN-RESULTS-{run_id}.md")
    fm = f"---\ntype: NEWMAN-RESULTS\nstatus: draft\nmetadata:\n  run_id: {run_id}\n  microservice: {microservice}\n  created_at: {datetime.utcnow().isoformat()}Z\n  skill: postman-newman-executor\n  version: 0.1.0\n---\n# NEWMAN-RESULTS\nContent.\n"
    with open(path, "w") as f: f.write(fm)

    # Also create Postman.json with environment parameters
    postman_dir = os.path.join(workspace, f"codebase/{microservice}/tests/functional")
    os.makedirs(postman_dir, exist_ok=True)
    ppath = os.path.join(postman_dir, "Postman.json")
    pdata = {
        "info": {"name": microservice},
        "variable": [
            {"key": "base_url", "value": environment.get("base_url", "https://api.test.com")},
            {"key": "client_credentials", "value": environment.get("client_credentials", "")},
        ],
        "item": [{"name": "Test", "request": {"url": "{{base_url}}/test"}}]
    }
    with open(ppath, "w") as f: json.dump(pdata, f)

    return path
