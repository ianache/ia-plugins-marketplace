#!/usr/bin/env python3
"""Validate promotion prerequisites: check waived-upstream BEFORE promotion"""

import json
import sys
from pathlib import Path


def parse_okf_frontmatter(content):
    """Extract YAML frontmatter from OKF document"""
    if not content.startswith('---'):
        return {}

    lines = content.split('\n')
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            end_idx = i
            break

    if end_idx is None:
        return {}

    frontmatter = {}
    for line in lines[1:end_idx]:
        if ':' in line:
            key, value = line.split(':', 1)
            frontmatter[key.strip()] = value.strip()

    return frontmatter


def check_promotion_safe(doc_path, all_docs_registry=None):
    """Check if document can be safely promoted

    Args:
        doc_path: Path to OKF document
        all_docs_registry: Dict of {path: {status, timestamp}} for validation

    Returns:
        (can_promote: bool, reason: str or None)
    """
    all_docs_registry = all_docs_registry or {}

    try:
        doc_content = Path(doc_path).read_text(encoding='utf-8')
    except Exception as e:
        return False, f"Cannot read document: {e}"

    frontmatter = parse_okf_frontmatter(doc_content)

    # Check for waived-upstream condition
    x_condition = frontmatter.get('x-condition', '')
    if 'waived-upstream' in x_condition:
        # Document was marked as having unmet upstream dependencies
        # Extract upstream requirements from metadata

        # Look for upstream_requirements in doc
        if 'upstream_requirements' in doc_content.lower():
            # Parse the upstream requirement references
            upstream_docs = []
            for line in doc_content.split('\n'):
                if 'upstream_requirements' in line.lower() or 'upstream:' in line.lower():
                    # Extract document paths or IDs
                    parts = line.split(':')
                    if len(parts) > 1:
                        upstream_docs.append(parts[1].strip())

            # Check if upstream docs are stable
            for upstream in upstream_docs:
                upstream_status = all_docs_registry.get(upstream, {}).get('status', 'unknown')
                if upstream_status != 'stable':
                    return False, f"Cannot promote: upstream dependency '{upstream}' is not stable (status: {upstream_status})"

        return False, "Document has waived-upstream condition; upstream dependencies must be stable"

    # Check for other blocking conditions
    if 'has-assumptions' in x_condition:
        return False, "Document has assumptions not yet validated"

    if 'incomplete' in x_condition:
        return False, "Document is marked as incomplete"

    # Check for TBD markers
    if 'TBD' in doc_content or 'TODO' in doc_content:
        return False, "Document contains TBD/TODO markers"

    # Check for por definir
    if 'por definir' in doc_content.lower():
        return False, "Document contains 'por definir' placeholders"

    return True, None


def validate_before_promotion(doc_path, all_docs_registry=None):
    """Validate document before promotion attempt

    Returns:
        {promotable: bool, reason: str or None, path: str}
    """
    can_promote, reason = check_promotion_safe(doc_path, all_docs_registry)

    return {
        'path': doc_path,
        'promotable': can_promote,
        'reason': reason,
        'timestamp': __import__('datetime').datetime.now().isoformat()
    }


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: validate_promotion_prereqs.py <doc_path> [all_docs_registry.json]")
        return 1

    doc_path = sys.argv[1]
    registry = {}

    if len(sys.argv) > 2:
        try:
            with open(sys.argv[2], 'r', encoding='utf-8') as f:
                registry = json.load(f)
        except Exception as e:
            print(f"Warning: Could not load registry: {e}", file=sys.stderr)

    result = validate_before_promotion(doc_path, registry)

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result['promotable'] else 1


if __name__ == "__main__":
    sys.exit(main())
