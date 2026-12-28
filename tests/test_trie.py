"""Unit tests for manual Trie and TrieNode implementations."""

from data_structures.trie import Trie


def test_trie_insert_and_exact_search():
    trie = Trie()
    trie.insert("Software Developer", metadata={"type": "job", "id": 1})
    trie.insert("Software Testing", metadata={"type": "job", "id": 2})

    assert trie.size() == 2
    assert trie.search("Software Developer") is True
    assert trie.search("software developer") is True  # Case-insensitive
    assert trie.search("Software") is False  # Prefix only, not a complete word
    assert trie.search("NonExistent") is False


def test_trie_prefix_and_autocomplete():
    trie = Trie()
    trie.insert("Software Developer", weight=3)
    trie.insert("Software Testing Engineer", weight=2)
    trie.insert("Solar Panel Technician", weight=1)
    trie.insert("Data Entry Operator", weight=1)

    assert trie.starts_with("soft") is True
    assert trie.starts_with("sol") is True
    assert trie.starts_with("xyz") is False

    suggestions = trie.autocomplete_words("soft")
    assert "Software Developer" in suggestions
    assert "Software Testing Engineer" in suggestions
    assert "Solar Panel Technician" not in suggestions
    # Higher weight comes first
    assert suggestions[0] == "Software Developer"


def test_trie_delete_and_prune():
    trie = Trie()
    trie.insert("Python Developer")
    trie.insert("Python Trainer")
    assert trie.delete("Python Developer") is True
    assert trie.search("Python Developer") is False
    assert trie.search("Python Trainer") is True
    assert trie.delete("Does Not Exist") is False
    assert trie.size() == 1
