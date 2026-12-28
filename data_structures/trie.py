"""Manual Trie (Prefix Tree) implementation for fast autocomplete suggestions.

Time Complexities (where L = length of word/prefix, K = number of matches):
    - insert(word):       O(L)
    - search(word):       O(L)
    - starts_with(pref):  O(L)
    - autocomplete(pref): O(L + subtree nodes visited)
    - delete(word):       O(L)
Space Complexity:
    - O(Total characters across all inserted words)
"""

from data_structures.trie_node import TrieNode


class Trie:
    """Case-insensitive Trie supporting exact search, prefix search, and autocomplete."""

    def __init__(self):
        self.root = TrieNode()
        self._word_count = 0
        self._node_count = 1  # Count includes the root node

    def _normalize(self, text):
        """Normalize text for consistent case-insensitive prefix matching."""
        if not text:
            return ""
        return " ".join(str(text).strip().lower().split())

    def insert(self, word, metadata=None, weight=1):
        """Insert a word or phrase into the Trie.

        Args:
            word (str): Display text to insert (e.g., "Software Developer").
            metadata (dict | None): Optional resource reference dict.
            weight (int): Frequency increment for suggestion ranking.
        """
        if not word or not str(word).strip():
            return False

        display_word = " ".join(str(word).strip().split())
        normalized = self._normalize(display_word)
        current = self.root

        for char in normalized:
            if char not in current.children:
                current.children[char] = TrieNode()
                self._node_count += 1
            current = current.children[char]

        if not current.is_end_of_word:
            current.is_end_of_word = True
            self._word_count += 1

        # Preserve display casing from the first/most descriptive insertion
        if current.word is None:
            current.word = display_word

        current.frequency += max(1, int(weight))
        current.add_metadata(metadata)
        return True

    def _traverse_to_node(self, prefix):
        """Walk the Trie along the characters of prefix and return the ending node."""
        normalized = self._normalize(prefix)
        if not normalized:
            return None

        current = self.root
        for char in normalized:
            if char not in current.children:
                return None
            current = current.children[char]
        return current

    def search(self, word):
        """Check whether an exact word/phrase exists in the Trie.

        Returns:
            bool: True if found as a complete inserted word, False otherwise.
        """
        node = self._traverse_to_node(word)
        return node is not None and node.is_end_of_word

    def starts_with(self, prefix):
        """Check whether any inserted word/phrase starts with the given prefix.

        Returns:
            bool: True if at least one word shares the prefix, False otherwise.
        """
        return self._traverse_to_node(prefix) is not None

    def _collect_words(self, node, results):
        """Depth-first traversal collecting terminal words beneath a given TrieNode."""
        if node.is_end_of_word and node.word is not None:
            results.append(
                {
                    "text": node.word,
                    "frequency": node.frequency,
                    "metadata": list(node.metadata),
                }
            )
        for char in sorted(node.children.keys()):
            self._collect_words(node.children[char], results)

    def autocomplete(self, prefix, limit=8):
        """Return ranked autocomplete suggestions matching the given prefix.

        Ranking order:
            1. Higher insertion/popularity frequency first.
            2. Shorter phrase length first (tighter match).
            3. Alphabetical order as a deterministic tie-breaker.
        """
        node = self._traverse_to_node(prefix)
        if node is None:
            return []

        raw_matches = []
        self._collect_words(node, raw_matches)

        # Manual sort key (Python's list sorting is acceptable for small output ranking)
        raw_matches.sort(
            key=lambda item: (-item["frequency"], len(item["text"]), item["text"].lower())
        )
        return raw_matches[: max(1, int(limit))]

    def autocomplete_words(self, prefix, limit=8):
        """Convenience helper returning only suggestion strings."""
        return [item["text"] for item in self.autocomplete(prefix, limit=limit)]

    def delete(self, word):
        """Remove a word from the Trie and prune unused nodes bottom-up.

        Returns:
            bool: True if the word existed and was removed, False otherwise.
        """
        normalized = self._normalize(word)
        if not normalized:
            return False

        deleted = [False]

        def _delete_recursive(node, index):
            if index == len(normalized):
                if not node.is_end_of_word:
                    return False
                node.is_end_of_word = False
                node.word = None
                node.frequency = 0
                node.metadata = []
                self._word_count -= 1
                deleted[0] = True
                return len(node.children) == 0

            char = normalized[index]
            child = node.children.get(char)
            if child is None:
                return False

            should_prune_child = _delete_recursive(child, index + 1)
            if should_prune_child:
                del node.children[char]
                self._node_count -= 1
                return not node.is_end_of_word and len(node.children) == 0
            return False

        _delete_recursive(self.root, 0)
        return deleted[0]

    def get_all_words(self):
        """Return all stored words in alphabetical order."""
        matches = []
        self._collect_words(self.root, matches)
        return [item["text"] for item in matches]

    def clear(self):
        """Reset the Trie to an empty state."""
        self.root = TrieNode()
        self._word_count = 0
        self._node_count = 1

    def size(self):
        """Return total number of distinct words/phrases stored."""
        return self._word_count

    def get_stats(self):
        """Return structural metrics for ADS inspection and viva demos."""
        return {
            "total_phrases": self._word_count,
            "total_nodes": self._node_count,
        }
