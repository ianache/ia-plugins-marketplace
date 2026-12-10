#!/usr/bin/env python3
"""Partial Promotion: Selective multi-document promotion with blocking tracking"""

import json
import sys
from pathlib import Path
from datetime import datetime


def promote_selective(run_id, documents):
    """Promote eligible documents; track blocked ones separately

    Args:
        run_id: Run identifier
        documents: List of {path, content, metadata} dicts

    Returns:
        {promoted: [...paths], blocked: [...{path, reason}], status: 'partial'|'success'}
    """
    promoted = []
    blocked = []

    for doc in documents:
        doc_path = doc.get('path', '')
        content = doc.get('content', '')

        # Check if promotable using validation rules
        reason = check_promotable(content)

        if reason is None:
            # Eligible for promotion
            promoted.append(doc_path)
            print(f"✅ Promoted: {doc_path}")
        else:
            # Blocked - record reason
            blocked.append({
                'path': doc_path,
                'reason': reason,
                'resolution': doc.get('metadata', {}).get('resolution_steps', [])
            })
            print(f"⏹️  Blocked: {doc_path} ({reason})")

    return {
        'run_id': run_id,
        'promoted': promoted,
        'blocked': blocked,
        'status': 'partial' if blocked else 'success',
        'promoted_count': len(promoted),
        'blocked_count': len(blocked),
        'timestamp': datetime.now().isoformat()
    }


def check_promotable(content):
    """Check if document is promotable

    Returns:
        None if promotable, else reason string
    """
    # Check for x-condition: has-assumptions
    if 'x-condition: has-assumptions' in content:
        return 'has-assumptions (pending evidence)'

    # Check for incomplete condition
    if 'x-condition: incomplete' in content:
        return 'incomplete (pending work)'

    # Check for TBD markers
    if 'TBD' in content or 'TODO' in content or 'FIXME' in content:
        return 'contains TBD/TODO markers'

    # Check for por definir
    if 'por definir' in content.lower():
        return 'contains "por definir"'

    # Check for empty sections (## Heading\n\n## NextHeading with no content)
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if line.startswith('## '):
            # Check if next section is empty (immediately followed by another ## or EOF)
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                if next_line == '' and i + 2 < len(lines):
                    following_line = lines[i + 2]
                    if following_line.startswith('## ') or following_line == '':
                        section_name = line.replace('## ', '').strip()
                        return f'empty section: {section_name}'

    return None


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: promote_selective.py <run_id> [documents.json]")
        return 1

    run_id = sys.argv[1]

    # Load documents from JSON if provided
    if len(sys.argv) > 2:
        try:
            with open(sys.argv[2], 'r', encoding='utf-8') as f:
                documents = json.load(f)
        except Exception as e:
            print(f"Error loading documents: {e}", file=sys.stderr)
            return 1
    else:
        # Example documents
        documents = [
            {
                'path': 'design/web/run-001/architecture.md',
                'content': '# Architecture\n\n## Overview\n\nThis is the architecture.'
            },
            {
                'path': 'design/web/run-001/decisions.md',
                'content': '# Decisions\n\n## Decision 1\n\nTBD'
            }
        ]

    result = promote_selective(run_id, documents)

    print(f"\n{'='*60}")
    print(f"Promotion Result: {result['status'].upper()}")
    print(f"Promoted: {result['promoted_count']}, Blocked: {result['blocked_count']}")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    return 0 if result['blocked_count'] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
