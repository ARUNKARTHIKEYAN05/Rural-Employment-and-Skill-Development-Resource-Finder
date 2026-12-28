"""Unit tests for manual Custom Hash Table with separate chaining."""

from data_structures.hash_table import HashTable


def test_hash_table_insert_search_update_delete():
    ht = HashTable(initial_capacity=7)
    ht.insert(1, {"title": "Software Developer"})
    ht.insert(2, {"title": "Solar Technician"})
    assert ht.size() == 2
    assert ht.search(1)["title"] == "Software Developer"
    assert ht.contains(2) is True
    assert ht.search(99) is None

    # Update existing key
    ht.insert(1, {"title": "Senior Software Developer"})
    assert ht.size() == 2
    assert ht.search(1)["title"] == "Senior Software Developer"

    # Delete existing and missing key
    assert ht.delete(2) is True
    assert ht.contains(2) is False
    assert ht.delete(999) is False
    assert ht.size() == 1


def test_hash_table_collision_chaining_and_rehash():
    ht = HashTable(initial_capacity=7)
    # Insert 25 items to guarantee collisions and trigger automatic rehashing
    for i in range(1, 26):
        ht.insert(f"job:{i}", {"id": i})

    assert ht.size() == 25
    stats = ht.get_stats()
    assert stats["rehash_count"] >= 1
    assert stats["capacity"] > 7
    assert stats["load_factor"] <= 0.75

    for i in range(1, 26):
        assert ht.search(f"job:{i}") == {"id": i}

    # Delete half and verify remaining remain intact inside chains
    for i in range(1, 14):
        assert ht.delete(f"job:{i}") is True
    for i in range(14, 26):
        assert ht.search(f"job:{i}") == {"id": i}
