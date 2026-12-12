# Pathmap — Artifact Routing

Machine-readable routing in assets/pathmap.json. Routes specify where each artifact is stored.

| Key | Path | Purpose |
|-----|------|---------|
| collection | `codebase/<service>/test/functional/postman.json` | Postman Collection v2.1 |
| test_data | `codebase/<service>/test/functional/data/` | Test data isolation |
| suite_manifest | `codebase/<service>/test/functional/suites/manifest.yaml` | Suite definition |
| report | `<pack>/automated-tests/postman/<service>/postman-automation-report.yaml` | QA report (compatible) |
| run_control | `.iap_kbm/postman-test-automation/runs/<run-id>/` | Run control plane |

Variables: `<service>` = microservice name, `<run-id>` = RUN-YYYYMMDD-###, `<pack>` = engineering pack ID
