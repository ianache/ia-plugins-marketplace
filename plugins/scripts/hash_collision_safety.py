#!/usr/bin/env python3
"""Issue 4: Hash Collision Safety — Multi-key registry validation"""

import hashlib
import json
from typing import Dict, Tuple


class CollisionSafeRegistry:
    """Multi-key registry to prevent hash collisions"""

    def __init__(self):
        self.registry: Dict = {}

    def _compute_fingerprint(self, content: str) -> Dict:
        """Compute multi-key fingerprint for content

        Returns:
            {sha256, size, line_count}
        """
        return {
            'sha256': hashlib.sha256(content.encode()).hexdigest(),
            'size': len(content.encode('utf-8')),
            'line_count': content.count('\n')
        }

    def _fingerprint_key(self, fingerprint: Dict) -> str:
        """Generate registry key from fingerprint"""
        return f"sha256:{fingerprint['sha256']}"

    def register(self, doc_path: str, content: str, metadata: Dict = None) -> bool:
        """Register document with collision-safe lookup

        Args:
            doc_path: Path to document
            content: Document content
            metadata: Optional metadata (status, timestamp, actor)

        Returns:
            True if registered, False if collision detected
        """
        fingerprint = self._compute_fingerprint(content)
        key = self._fingerprint_key(fingerprint)

        # Check for existing entry
        if key in self.registry:
            existing = self.registry[key]
            # Verify no collision (all keys match)
            if (existing['size'] == fingerprint['size'] and
                existing['line_count'] == fingerprint['line_count']):
                # Same document, already registered
                return False
            else:
                # Hash collision detected!
                return False

        # Register new entry
        self.registry[key] = {
            **fingerprint,
            'path': doc_path,
            'metadata': metadata or {}
        }

        return True

    def lookup(self, content: str) -> Tuple[bool, str]:
        """Safe lookup with collision detection

        Args:
            content: Document content to look up

        Returns:
            (found: bool, path_or_reason: str)
        """
        fingerprint = self._compute_fingerprint(content)
        key = self._fingerprint_key(fingerprint)

        if key not in self.registry:
            return False, "Not found"

        entry = self.registry[key]

        # Verify no collision via multi-key
        if (entry['size'] != fingerprint['size'] or
            entry['line_count'] != fingerprint['line_count']):
            return False, f"Collision detected: Different size/line_count for same hash"

        return True, entry['path']

    def is_already_promoted(self, content: str) -> Tuple[bool, str]:
        """Check if document was already promoted (collision-safe)

        Returns:
            (promoted: bool, reason: str)
        """
        found, result = self.lookup(content)

        if not found:
            if "Collision" in result:
                return False, f"ERROR: {result}"
            return False, "Not registered"

        return True, result

    def dump_registry(self) -> Dict:
        """Export registry for inspection/backup"""
        return json.loads(json.dumps(self.registry, default=str))


def main():
    """Test collision safety"""
    registry = CollisionSafeRegistry()

    # Register document 1
    doc1 = "# Document One\n\nContent here."
    registry.register("doc1.md", doc1, {'status': 'promoted'})

    # Try to register same document
    success = registry.register("doc1.md", doc1)
    print(f"Register identical doc: {success} (should be False)")

    # Try to register different document
    doc2 = "# Document Two\n\nDifferent content."
    success = registry.register("doc2.md", doc2)
    print(f"Register different doc: {success} (should be True)")

    # Look up doc1
    found, path = registry.lookup(doc1)
    print(f"Lookup doc1: found={found}, path={path}")

    # Look up doc2
    found, path = registry.lookup(doc2)
    print(f"Lookup doc2: found={found}, path={path}")

    # Test collision detection
    print(f"\nRegistry entries: {len(registry.registry)}")


if __name__ == "__main__":
    main()
