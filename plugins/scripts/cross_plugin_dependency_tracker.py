#!/usr/bin/env python3
"""Issue 5: Cross-Plugin Dependencies — Track and validate across plugins"""

from typing import Dict, List, Set


class DependencyGraph:
    """Track cross-plugin promotion dependencies"""

    def __init__(self):
        # Graph: {producer_doc: [consumer_docs]}
        self.graph: Dict[str, List[str]] = {}
        # Document status: {doc: status}
        self.doc_status: Dict[str, str] = {}

    def register_dependency(self, producer_doc: str, consumer_doc: str) -> None:
        """Register that consumer depends on producer

        Args:
            producer_doc: Document that produces/creates something
            consumer_doc: Document that depends on producer
        """
        if producer_doc not in self.graph:
            self.graph[producer_doc] = []

        if consumer_doc not in self.graph[producer_doc]:
            self.graph[producer_doc].append(consumer_doc)

    def set_document_status(self, doc: str, status: str) -> None:
        """Set document status (draft, stable, etc)

        Args:
            doc: Document path
            status: Status value
        """
        self.doc_status[doc] = status

    def on_promotion(self, doc_path: str) -> Dict:
        """Check dependencies when document is promoted

        Args:
            doc_path: Document being promoted

        Returns:
            {status, dependents: [...], action, message}
        """
        # Update status
        self.set_document_status(doc_path, 'stable')

        # Find dependents
        dependents = self.graph.get(doc_path, [])

        if not dependents:
            return {
                'status': 'promoted_no_dependents',
                'dependents': [],
                'action': 'none',
                'message': f"Document promoted. No downstream dependents."
            }

        return {
            'status': 'promoted_with_dependents',
            'dependents': dependents,
            'action': 'recommend_re_validation',
            'message': f"{len(dependents)} documents depend on this change. Recommend re-validation."
        }

    def get_dependents(self, doc_path: str) -> List[str]:
        """Get list of documents that depend on this one

        Args:
            doc_path: Document to check

        Returns:
            List of dependent document paths
        """
        return self.graph.get(doc_path, [])

    def get_transitive_dependents(self, doc_path: str) -> Set[str]:
        """Get all transitive dependents (direct + indirect)

        Args:
            doc_path: Document to check

        Returns:
            Set of all transitive dependent paths
        """
        visited = set()
        to_visit = [doc_path]

        while to_visit:
            current = to_visit.pop()
            if current in visited:
                continue

            visited.add(current)
            direct_deps = self.graph.get(current, [])
            to_visit.extend(direct_deps)

        visited.discard(doc_path)  # Remove the original
        return visited

    def validate_promotion_chain(self, doc_path: str) -> Dict:
        """Validate entire dependency chain before promotion

        Returns:
            {valid: bool, reason: str, issues: [...]}
        """
        issues = []

        # Check if any dependent is not stable
        transitive_deps = self.get_transitive_dependents(doc_path)
        for dep in transitive_deps:
            status = self.doc_status.get(dep, 'unknown')
            if status != 'stable':
                issues.append(f"Dependent '{dep}' has status '{status}' (not stable)")

        return {
            'valid': len(issues) == 0,
            'reason': 'All dependents stable' if not issues else 'Some dependents not stable',
            'issues': issues,
            'transitive_dependents': len(transitive_deps)
        }


def main():
    """Test dependency graph"""
    tracker = DependencyGraph()

    # Setup dependencies
    # architecture -> api_spec
    # architecture -> web_design
    # api_spec -> mobile_design

    tracker.register_dependency('architecture.md', 'api_spec.md')
    tracker.register_dependency('architecture.md', 'web_design.md')
    tracker.register_dependency('api_spec.md', 'mobile_design.md')

    # Set initial statuses
    tracker.set_document_status('architecture.md', 'draft')
    tracker.set_document_status('api_spec.md', 'draft')
    tracker.set_document_status('web_design.md', 'draft')
    tracker.set_document_status('mobile_design.md', 'draft')

    # Promote architecture
    result = tracker.on_promotion('architecture.md')
    print(f"Promotion result: {result}")

    # Check transitive dependents
    transitive = tracker.get_transitive_dependents('architecture.md')
    print(f"Transitive dependents of architecture.md: {transitive}")

    # Validate chain
    validation = tracker.validate_promotion_chain('architecture.md')
    print(f"Validation result: {validation}")


if __name__ == "__main__":
    main()
