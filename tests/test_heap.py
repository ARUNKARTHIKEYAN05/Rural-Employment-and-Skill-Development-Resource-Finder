"""Unit tests for manual Binary Max Heap implementation."""

from data_structures.heap import MaxHeap


def test_heap_insert_peek_and_extract_order():
    heap = MaxHeap()
    assert heap.is_empty() is True
    assert heap.peek() is None
    assert heap.extract_max() is None

    heap.insert(45.0, 1, "Low")
    heap.insert(92.5, 2, "Highest")
    heap.insert(70.0, 3, "Medium")
    heap.insert(88.2, 4, "High")

    assert heap.size() == 4
    assert heap.peek().priority == 92.5
    assert heap.peek().item_id == 2

    extracted = [heap.extract_max().priority for _ in range(4)]
    assert extracted == [92.5, 88.2, 70.0, 45.0]
    assert heap.is_empty() is True


def test_heapify_and_top_k_non_destructive():
    heap = MaxHeap()
    heap.heapify(
        [
            (30, "a", "A"),
            (95, "b", "B"),
            (60, "c", "C"),
            (85, "d", "D"),
            (10, "e", "E"),
        ]
    )
    assert heap.size() == 5
    top_3 = heap.get_top_k(3)
    assert [x.item_id for x in top_3] == ["b", "d", "c"]
    # Original heap remains unmodified
    assert heap.size() == 5
    assert len(heap.display()) == 5
