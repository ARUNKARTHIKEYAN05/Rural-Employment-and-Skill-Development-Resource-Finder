"""TrieNode implementation for the manual Trie (Prefix Tree) data structure."""


class TrieNode:
    """Represents a single character node inside a Trie.

    Attributes:
        children (dict[str, TrieNode]): Mapping of lowercase characters to child nodes.
        is_end_of_word (bool): True when this node completes an inserted phrase/term.
        word (str | None): Original display-cased phrase stored at the terminal node.
        frequency (int): Insertion or popularity count used to rank suggestions.
        metadata (list[dict]): Optional list of resource references (e.g., type, id, title).
    """

    def __init__(self):
        self.children = {}
        self.is_end_of_word = False
        self.word = None
        self.frequency = 0
        self.metadata = []

    def add_metadata(self, entry):
        """Attach a resource reference without duplicating identical (type, id) pairs."""
        if entry is None:
            return
        entry_key = (entry.get("type"), entry.get("id"))
        for existing in self.metadata:
            if (existing.get("type"), existing.get("id")) == entry_key:
                return
        self.metadata.append(entry)

    def __repr__(self):
        return (
            f"TrieNode(is_end={self.is_end_of_word}, "
            f"word={self.word!r}, children={len(self.children)})"
        )
