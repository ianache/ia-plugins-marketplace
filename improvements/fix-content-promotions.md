---
title: Fix Content Promotions — Improvements & Edge Cases
version: 0.1.0
date: 2026-12-09
status: draft
---

# Content Promotion Fixes & Improvements

**Objective:** Address known issues and edge cases in OKF document promotion to `stable` status, building on RCP-KB-GOV-001 (Oleadas 1-3).

## Known Issues & Fixes

### Issue 1: Partial Promotion in Multi-Document Outputs

**Problem:** When a skill produces multiple OKF documents, if one is blocked, the entire output fails. All-or-nothing behavior is too strict.

**Current (Oleada 1-3):** One document with `has-assumptions` blocks all siblings.

**Proposed Fix:** `promote_selective()` returns `{promoted: [...], blocked: [...], status: 'partial'}` for incremental progress.

---

### Issue 2: Waived-Upstream Detection Lag

**Problem:** `x-condition: waived-upstream` only validated in CI, allowing local bypass.

**Current (Oleada 1-3):** Validation only in `validate_okf.py --strict-kb`.

**Proposed Fix:** `check_promotion_safe()` enforces waiver rules immediately before any promotion attempt.

---

### Issue 3: Missing Resolution Guidance

**Problem:** CA-04.2 blocks but doesn't guide user on resolution.

**Proposed Fix:** Add `section_guidance` metadata to SKILL.md with examples and resolution steps.

---

### Issue 4: Hash Collision Safety

**Problem:** SHA256 collisions theoretically possible in promotion registry.

**Proposed Fix:** Multi-key lookup: `sha256 + size + line_count` for disambiguation.

---

### Issue 5: Cross-Plugin Promotion Dependencies

**Problem:** No visibility into cross-plugin dependencies when promoting.

**Proposed Fix:** `DependencyGraph` tracks producers/consumers, recommends re-validation.

---

## Implementation Roadmap

| Fix | Priority | Oleada |
|-----|----------|--------|
| Partial Promotion | High | 4 |
| Waived-Upstream Detection Lag | Medium | 4 |
| Resolution Guidance | High | 4 |
| Hash Collision Safety | Low | 5 |
| Cross-Plugin Dependencies | Medium | 5 |

Each fix requires unit + integration + behavioral tests before rollout.
