import os, json
from datetime import datetime

def execute_newman_results(run_id, microservice, environment):
    os.makedirs(f"testing/{microservice}/results", exist_ok=True)
    path = f"testing/{microservice}/results/NEWMAN-RESULTS-{run_id}.md"
    fm = f"---\ntype: NEWMAN-RESULTS\nstatus: draft\nmetadata:\n  run_id: {run_id}\n  microservice: {microservice}\n  created_at: {datetime.utcnow().isoformat()}Z\n  skill: postman-newman-executor\n  version: 0.1.0\n---\n# NEWMAN-RESULTS\nContent.\n"
    with open(path, "w") as f: f.write(fm)
    return path

def execute_postman_t06(run_id, microservice, environment):
    os.makedirs(f"codebase/{microservice}/tests/functional", exist_ok=True)
    ppath = f"codebase/{microservice}/tests/functional/Postman.json"
    pdata = {"info": {"name": microservice}, "item": [{"name": "Test", "request": {"url": environment.get("base_url", "https://api.test.com")}}]}
    with open(ppath, "w") as f: json.dump(pdata, f)
    return ppath
