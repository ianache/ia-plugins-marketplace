#!/usr/bin/env python3
"""Validador STD-OKF-001 con modos --strict-kb, --publication."""

import sys, re, argparse
from pathlib import Path

OKF_FM = re.compile(rb'\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)', re.S)

def validate_okf_x_condition(fm_text, status):
    errors = []
    cond = re.search(r'^x-condition:\s*(.+?)(?:\s*#|$)', fm_text, re.M)
    if cond:
        val = cond.group(1).strip()
        if status == 'draft':
            valid = {'null', 'clean', 'has-assumptions', 'incomplete', 'conflict-detected', 'waived-upstream'}
            if val not in valid:
                errors.append(f"Invalid x-condition '{val}' for draft (valid: {', '.join(valid)})")
        elif status in ('stable', 'deprecated'):
            if val.lower() != 'null':
                errors.append(f"x-condition must be null for {status}, found '{val}'")
    return errors

def validate_okf_citations(fm_text, body, strict=False):
    errors = []
    source_ids = {m.group(1).strip() for m in re.finditer(r'^\s*-\s+id:\s*([^\n\r,]+)', fm_text, re.M)}
    body_no_code = re.sub(r'```[\s\S]*?```', '', body)
    cited = {m.group(1) for m in re.finditer(r'\[\^([A-Za-z0-9_-]+)\]', body_no_code)}

    for c in cited:
        if c not in source_ids:
            errors.append(f"Citation [^{c}] not in sources")

    if strict:
        for s in source_ids:
            if s not in cited:
                errors.append(f"Source '{s}' declared but not cited (strict mode)")

    return errors

def validate_okf_contracts(fm_text, doc_type, strict=False):
    errors = []
    if doc_type in ('AGG', 'VO', 'EVT', 'ENT'):
        if not re.search(r'^\s*bounded_context_id:', fm_text, re.M):
            errors.append(f"Type '{doc_type}' requires 'bounded_context_id'")
    if doc_type in ('FDT', 'SVC'):
        for key in ['service_id', 'bounded_context_id', 'pack', 'skill']:
            if not re.search(rf'^\s*{key}:', fm_text, re.M):
                errors.append(f"Type '{doc_type}' requires '{key}'")
    if doc_type in ('WEB', 'MOB', 'HOF'):
        for key in ['product', 'pack', 'skill']:
            if not re.search(rf'^\s*{key}:', fm_text, re.M):
                errors.append(f"Type '{doc_type}' requires '{key}'")
    if doc_type in ('QTD', 'QTE', 'AT'):
        for key in ['pack', 'skill']:
            if not re.search(rf'^\s*{key}:', fm_text, re.M):
                errors.append(f"Type '{doc_type}' requires '{key}'")
    return errors

def validate_okf_file(file_path, strict_kb=False, publication=False):
    errors = []
    try:
        content = Path(file_path).read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return [f"Cannot read: {e}"]

    m = OKF_FM.match(content.encode('utf-8'))
    if not m:
        return ["No frontmatter found"]

    fm_text = m.group(1).decode('utf-8', 'replace')
    body = content[m.end():].strip()

    type_m = re.search(r'^type:\s*([^\s#]+)', fm_text, re.M)
    doc_type = type_m.group(1) if type_m else None
    status_m = re.search(r'^status:\s*([^\s#]+)', fm_text, re.M)
    status = status_m.group(1) if status_m else ''

    errors.extend(validate_okf_x_condition(fm_text, status))

    if re.search(r'\*\*Status:\*\*|status:\s*[A-Za-z]', body):
        errors.append("Body contains 'Status:' (should be in frontmatter)")

    errors.extend(validate_okf_citations(fm_text, body, strict=strict_kb))

    if doc_type and strict_kb:
        errors.extend(validate_okf_contracts(fm_text, doc_type, strict=strict_kb))

    if publication and status == 'stable':
        verified = re.search(r'^verified:\s*(.+?)$', fm_text, re.M)
        if not verified or not verified.group(1).strip():
            errors.append("status 'stable' requires non-empty 'verified' field")

    return errors

def main():
    parser = argparse.ArgumentParser(description='STD-OKF-001 Validator')
    parser.add_argument('file', help='Markdown file to validate')
    parser.add_argument('--strict-kb', action='store_true', help='Strict KB validation')
    parser.add_argument('--publication', action='store_true', help='Publication mode')
    parser.add_argument('--workspace', default=None, help='Workspace root')

    args = parser.parse_args()
    errors = validate_okf_file(args.file, strict_kb=args.strict_kb, publication=args.publication)

    if errors:
        print(f"Validation errors in {args.file}:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    else:
        print(f"✓ {args.file} is valid")
        return 0

if __name__ == '__main__':
    sys.exit(main())
