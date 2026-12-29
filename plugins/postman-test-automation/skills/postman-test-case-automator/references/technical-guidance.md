# Technical Guidance — Test Case Automator (T04)

## SEVT Phases in Postman Collection

**Setup → Execute → Verify → Teardown**

### Request Naming Convention

```
[TC-ID]-[PHASE]-[DESCRIPTION]
```

Example:
- `TC-001-Setup-create-test-distributor`
- `TC-001-Execute-register-distributor`
- `TC-001-Verify-distributor-exists`
- `TC-001-Teardown-cleanup-distributor`

### Pre-Request Script (Setup Phase)

```javascript
// Load fixture from test data manifest
const fixture = JSON.parse(pm.environment.get("tc_001_fixture"));
pm.variables.set("distributor_name", fixture.name);
pm.variables.set("distributor_ruc", fixture.ruc);
pm.variables.set("test_run_id", fixture.test_run_id);
```

### Tests Script (Verify Phase) — Oracle Preservation

**Rule:** Every acceptance criterion becomes an assertion.

| AC (from TC) | Assertion (Chai syntax) |
|---|---|
| "Status 200" | `pm.test("Status 200", () => pm.response.code === 200)` |
| "Response contains id" | `pm.test("Response has id", () => pm.response.json().id !== undefined)` |
| "ID format matches UUID" | `pm.test("ID is UUID", () => /^[0-9a-f]{8}-...$/i.test(pm.response.json().id))` |

**Example Tests script:**
```javascript
pm.test("Status code 200", function() {
  pm.response.to.have.status(200);
});

pm.test("Response contains distributor ID", function() {
  const json = pm.response.json();
  pm.expect(json).to.have.property('id');
  pm.expect(json.id).to.not.be.null;
});

pm.test("Response contains name", function() {
  const json = pm.response.json();
  pm.expect(json.name).to.equal(pm.variables.get("distributor_name"));
});
```

## Variables Strategy

**Global variables (Collection):**
- `base_url`: `https://api.service.local`
- `auth_token`: `Bearer {{token}}`

**Environment variables (per execution):**
- `test_run_id`: UUID from T03
- `tc_001_fixture`: JSON fixture for TC-001

**Local variables (Pre-request):**
- `distributor_id`: extracted from response

## Traceability: tc-request-mapping.yaml

One entry per TC, listing all requests:

```yaml
- tc_id: TC-001
  oracle_source: "QAS Document v1.2"
  requests:
    - request_id: "req_001_setup"
      phase: Setup
      url: "POST /distributors"
      purpose: "Create test distributor"
    - request_id: "req_001_execute"
      phase: Execute
      url: "POST /distributors"
      assertions_count: 3
```

**Use case:** If a reviewer questions "where did you get this Assertion?", tc-request-mapping.yaml traces it back to the original TC.

## Minimal T04 Example

**Input TC-001:**
```
Title: Register distributor (success)
Given: Valid distributor data exists
When: POST /distributors with valid payload
Then: Status 200, response contains id, id is UUID
```

**Output Collection request:**
```json
{
  "name": "TC-001-Execute-register-distributor",
  "request": {
    "method": "POST",
    "url": "{{base_url}}/distributors",
    "header": [{"key": "Authorization", "value": "{{auth_token}}"}],
    "body": {
      "mode": "raw",
      "raw": "{\"name\": \"{{distributor_name}}\", \"ruc\": \"{{distributor_ruc}}\"}"
    }
  },
  "tests": "pm.test('Status 200', () => pm.response.code === 200);\npm.test('Response has id', () => pm.response.json().id !== undefined);"
}
```

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 8 (Collection structure, SEVT, oracle preservation)
