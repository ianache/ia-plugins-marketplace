#!/usr/bin/env python3
"""Issue 3: Resolution Guidance — Enhanced error messages with guidance"""

import json
import sys


SECTION_GUIDANCE = {
    "Criterios de Aceptación": {
        "description": "Measurable acceptance criteria for the story/feature",
        "examples": [
            "Given user submits form, when validation passes, then data persists",
            "API must respond in <100ms for 95th percentile",
            "Mobile UI renders correctly on 320px width"
        ],
        "dependencies": ["User Story ID", "Requirements definition"],
        "how_to_fix": "Define 3-5 specific, measurable acceptance criteria"
    },
    "Implementación": {
        "description": "Technical implementation approach and design decisions",
        "examples": [
            "Use PostgreSQL for persistence with connection pooling",
            "React hooks for state management, Redux for global state",
            "Service mesh for inter-service communication"
        ],
        "dependencies": ["Architecture approval", "Technology choices"],
        "how_to_fix": "Document chosen implementation strategy and justify tradeoffs"
    },
    "Riesgos": {
        "description": "Known risks, blockers, and mitigation strategies",
        "examples": [
            "Risk: Third-party API rate limits. Mitigation: Implement caching",
            "Risk: Database migration on large dataset. Mitigation: Blue-green deploy",
            "Risk: Breaking change to public API. Mitigation: Versioning strategy"
        ],
        "dependencies": ["Architecture review", "Security assessment"],
        "how_to_fix": "Identify 3+ risks and describe mitigation for each"
    },
    "Testing": {
        "description": "Test strategy covering unit, integration, and e2e tests",
        "examples": [
            "Unit: 80% coverage of business logic",
            "Integration: API endpoints with database interactions",
            "E2E: User workflows in staging environment"
        ],
        "dependencies": ["Acceptance criteria", "Implementation details"],
        "how_to_fix": "Define test coverage goals and testing approach"
    }
}


def get_resolution_guidance(section_name):
    """Get guidance for fixing an empty section

    Args:
        section_name: Name of the empty section

    Returns:
        Dict with description, examples, dependencies, how_to_fix
    """
    return SECTION_GUIDANCE.get(section_name, {
        "description": f"Content for section: {section_name}",
        "examples": ["Example 1", "Example 2"],
        "dependencies": ["Prior sections"],
        "how_to_fix": f"Define specific content for {section_name}"
    })


def format_error_with_guidance(section_name, error_type="empty"):
    """Format error message with resolution guidance

    Args:
        section_name: Name of problematic section
        error_type: 'empty' | 'tbd' | 'todo'

    Returns:
        Formatted error message with guidance
    """
    guidance = get_resolution_guidance(section_name)

    error_map = {
        "empty": f"Empty section detected",
        "tbd": f"Section contains TBD placeholder",
        "todo": f"Section contains TODO marker"
    }

    message = f"""
❌ {error_map.get(error_type, 'Error detected')}

📌 Section: {section_name}
   {guidance['description']}

📚 Examples:
"""

    for example in guidance.get('examples', []):
        message += f"   - {example}\n"

    message += f"""
🔗 Dependencies:
"""
    for dep in guidance.get('dependencies', []):
        message += f"   - {dep}\n"

    message += f"""
✅ Next step: {guidance.get('how_to_fix', 'Complete this section')}

For more details, check the skill's SKILL.md or run:
  python validate_okf.py --section-guidance {section_name}
"""

    return message


def validate_with_guidance(doc_content):
    """Validate document and return errors with guidance

    Returns:
        List of {section, error_type, message}
    """
    errors = []
    lines = doc_content.split('\n')

    for i, line in enumerate(lines):
        if line.startswith('## '):
            section_name = line.replace('## ', '').strip()

            # Check for empty section
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                if next_line.strip() == '' and i + 2 < len(lines):
                    following = lines[i + 2]
                    if following.startswith('## ') or following.strip() == '':
                        errors.append({
                            'section': section_name,
                            'error_type': 'empty',
                            'message': format_error_with_guidance(section_name, 'empty')
                        })

            # Check content for TBD/TODO
            section_content = '\n'.join(lines[i:i+10])  # Next 10 lines
            if 'TBD' in section_content:
                errors.append({
                    'section': section_name,
                    'error_type': 'tbd',
                    'message': format_error_with_guidance(section_name, 'tbd')
                })
            elif 'TODO' in section_content:
                errors.append({
                    'section': section_name,
                    'error_type': 'todo',
                    'message': format_error_with_guidance(section_name, 'todo')
                })

    return errors


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: resolution_guidance.py <doc_path>")
        return 1

    doc_path = sys.argv[1]

    try:
        with open(doc_path, 'r', encoding='utf-8') as f:
            doc_content = f.read()
    except Exception as e:
        print(f"Error reading document: {e}")
        return 1

    errors = validate_with_guidance(doc_content)

    if not errors:
        print("✅ Document is complete - no empty sections or TBD markers")
        return 0

    print(f"Found {len(errors)} issue(s):\n")
    for error in errors:
        print(error['message'])
        print("-" * 60)

    return 1


if __name__ == "__main__":
    sys.exit(main())
