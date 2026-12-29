# Output Path Policy

Artifact routing for the Postman Test Automation plugin.

| Artifact | Path |
|----------|------|
| Operational Control | `.iap_kbm/postman-test-automation/runs/<run-id>/` |
| Collection | `codebase/<service>/test/functional/postman.json` |
| Executable Data | `codebase/<service>/test/functional/data/` |
| Recovery Scripts | `codebase/<service>/test/functional/scripts/` |
| Suites | `codebase/<service>/test/functional/suites/` |
| QA Report | `<pack>/automated-tests/postman/<service>/postman-automation-report.yaml` |

See assets/pathmap.json for detailed routing configuration.
