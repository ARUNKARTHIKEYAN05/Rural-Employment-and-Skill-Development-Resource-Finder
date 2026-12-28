"""Manual Binary Max Heap implementation for priority-based job ranking.

Does NOT use Python's heapq module. All heap maintenance operations
(heapify_up, heapify_down, build_heap, insert, extract_max, peek)
are implemented manually over a Python list representing a complete binary tree.

Array Index Relationships (0-indexed):
    - parent(i) = (i - 1) // 2
    - left(i)   = 2 * i + 1
    - right(i)  = 2 * i + 2

Time Complexities:
    - insert:       O(log n)
    - extract_max:  O(log n)
    - peek:         O(1)
    - heapify_down: O(log n)
    - build_heap:   O(n)
"""


class HeapEntry:
    """Wrapper holding a numeric priority score and its associated payload."""

    def __init__(self, priority, item_id, payload=None, tie_breaker=0):
        self.priority = float(priority)
        self.item_id = item_id
        self.payload = payload
        self.tie_breaker = tie_breaker

    def is_higher_than(self, other):
        """Return True if this entry has higher priority than other."""
        if self.priority != other.priority:
            return self.priority > other.priority
        if self.tie_breaker != other.tie_breaker:
            return self.tie_breaker > other.tie_breaker
        return str(self.item_id) < str(other.item_id)

    def to_dict(self):
        return {
            "priority": round(self.priority, 2),
            "item_id": self.item_id,
            "payload": self.payload,
        }

    def __repr__(self):
        return f"HeapEntry(priority={self.priority:.2f}, item_id={self.item_id!r})"


class MaxHeap:
    """Array-based Binary Max Heap storing HeapEntry objects."""

    def __init__(self):
        self._heap = []
        self._sequence = 0

    def _parent(self, index):
        return (index - 1) // 2

    def _left(self, index):
        return 2 * index + 1

    def _right(self, index):
        return 2 * index + 2

    def _swap(self, i, j):
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]

    def heapify_up(self, index):
        """Restore max-heap property upward from index to root."""
        current = index
        while current > 0:
            parent = self._parent(current)
            if self._heap[current].is_higher_than(self._heap[parent]):
                self._swap(current, parent)
                current = parent
            else:
                break

    def heapify_down(self, index):
        """Restore max-heap property downward from index toward leaves."""
        n = len(self._heap)
        current = index

        while True:
            largest = current
            left = self._left(current)
            right = self._right(current)

            if left < n and self._heap[left].is_higher_than(self._heap[largest]):
                largest = left
            if right < n and self._heap[right].is_higher_than(self._heap[largest]):
                largest = right

            if largest != current:
                self._swap(current, largest)
                current = largest
            else:
                break

    def heapify(self, entries):
        """Build a valid Max Heap in O(n) time from a list of (priority, item_id, payload) tuples or HeapEntry."""
        self._heap = []
        self._sequence = 0

        for entry in entries:
            if isinstance(entry, HeapEntry):
                self._heap.append(entry)
            else:
                priority, item_id = entry[0], entry[1]
                payload = entry[2] if len(entry) > 2 else None
                self._sequence += 1
                self._heap.append(HeapEntry(priority, item_id, payload, tie_breaker=-self._sequence))

        # Floyd's bottom-up heap construction starting from the last internal node
        start_index = (len(self._heap) // 2) - 1
        for index in range(start_index, -1, -1):
            self.heapify_down(index)

    def insert(self, priority, item_id, payload=None):
        """Insert a new item into the Max Heap in O(log n) time."""
        self._sequence += 1
        entry = HeapEntry(priority, item_id, payload, tie_breaker=-self._sequence)
        self._heap.append(entry)
        self.heapify_up(len(self._heap) - 1)
        return entry

    def peek(self):
        """Return the highest-priority HeapEntry without removing it (O(1))."""
        if not self._heap:
            return None
        return self._heap[0]

    def extract_max(self):
        """Remove and return the highest-priority HeapEntry (O(log n))."""
        if not self._heap:
            return None

        if len(self._heap) == 1:
            return self._heap.pop()

        max_entry = self._heap[0]
        self._heap[0] = self._heap.pop()
        self.heapify_down(0)
        return max_entry

    def get_top_k(self, k=10):
        """Extract up to k highest-priority entries without mutating this heap."""
        temp_heap = MaxHeap()
        temp_heap._heap = list(self._heap)
        results = []
        limit = min(int(k), len(temp_heap._heap))
        for _ in range(limit):
            item = temp_heap.extract_max()
            if item is not None:
                results.append(item)
        return results

    def display(self):
        """Return all heap elements in internal level-order array representation."""
        return [entry.to_dict() for entry in self._heap]

    def is_empty(self):
        return len(self._heap) == 0

    def size(self):
        return len(self._heap)

    def clear(self):
        self._heap = []
        self._sequence = 0

    def get_stats(self):
        """Return summary statistics for the ADS inspector."""
        top = self.peek()
        return {
            "size": len(self._heap),
            "top_priority": round(top.priority, 2) if top else 0.0,
            "top_item_id": top.item_id if top else None,
        }

    def __len__(self):
        return len(self._heap)
