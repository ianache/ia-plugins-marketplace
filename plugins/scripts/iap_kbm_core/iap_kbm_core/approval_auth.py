"""Fail-closed approval identity boundary.

The verifier is supplied by trusted application code, never by CLI arguments.
It must authenticate the principal and authorize this exact approval request.
"""
def authenticate_approval(run, actor, gate, evidence):
    verifier = run.spec.get("approval_verifier")
    if not callable(verifier):
        raise ValueError("Trusted approval verifier is not configured")
    request = {"actor": actor, "gate": gate, "run_id": run.id,
               "workspace": str(run.ws), "evidence": evidence,
               "plan_revision": run.plan.get("revision", 0)}
    identity = verifier(dict(request))
    if not isinstance(identity, dict) or identity.get("actor") != actor or identity.get("authorized") is not True:
        raise ValueError("Approval identity or authorization rejected")
    issuer = identity.get("issuer")
    subject = identity.get("subject")
    if not isinstance(issuer, str) or not issuer.strip() or not isinstance(subject, str) or not subject.strip():
        raise ValueError("Verified issuer and subject are required")
    return {"issuer": issuer, "subject": subject}
