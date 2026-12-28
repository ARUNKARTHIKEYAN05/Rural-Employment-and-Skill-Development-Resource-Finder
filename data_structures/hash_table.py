"""Manual Custom Hash Table implementation using separate chaining (linked lists).

Does NOT use Python's built-in dict for internal storage.
Instead, it manages a fixed/resizable array of bucket heads, where each bucket
is a singly linked list of HashNode objects to resolve hash collisions.

Time Complexities (average / worst):
    - insert(key, value): O(1) / O(n)
    - search(key):        O(1) / O(n)
    - delete(key):        O(1) / O(n)
Space Complexity:
    - O(capacity + n)
"""


class HashNode:
    """Linked-list node stored inside a Hash Table bucket chain."""

    def __init__(self, key, value, next_node=None):
        self.key = key
        self.value = value
        self.next = next_node

    def __repr__(self):
        return f"HashNode(key={self.key!r})"


class HashTable:
    """Custom Hash Table with polynomial rolling hash and separate chaining."""

    LOAD_FACTOR_THRESHOLD = 0.75

    def __init__(self, initial_capacity=31):
        """Initialize the bucket array with a prime capacity to reduce clustering."""
        self.capacity = max(7, int(initial_capacity))
        self.buckets = [None] * self.capacity
        self._size = 0
        self._collision_count = 0
        self._rehash_count = 0

    def hash_function(self, key):
        """Compute bucket index using a custom polynomial rolling hash function.

        Formula: h = (h * 31 + ord(ch)) mod capacity
        """
        key_str = str(key)
        hash_value = 0
        prime = 31
        for char in key_str:
            hash_value = (hash_value * prime + ord(char)) % self.capacity
        return hash_value

    def _next_prime(self, number):
        """Find the next prime >= number for clean bucket resizing."""
        def is_prime(n):
            if n < 2:
                return False
            if n % 2 == 0:
                return n == 2
            divisor = 3
            while divisor * divisor <= n:
                if n % divisor == 0:
                    return False
                divisor += 2
            return True

        candidate = number if number % 2 == 1 else number + 1
        while not is_prime(candidate):
            candidate += 2
        return candidate

    def _rehash(self):
        """Double bucket capacity (to next prime) and reinsert all existing nodes."""
        old_buckets = self.buckets
        self.capacity = self._next_prime(self.capacity * 2)
        self.buckets = [None] * self.capacity
        self._size = 0
        self._collision_count = 0
        self._rehash_count += 1

        for head in old_buckets:
            current = head
            while current is not None:
                self._insert_without_rehash(current.key, current.value)
                current = current.next

    def _insert_without_rehash(self, key, value):
        """Insert or update a (key, value) pair directly in the bucket chain."""
        index = self.hash_function(key)
        head = self.buckets[index]

        # Update existing key if already present in the chain
        current = head
        while current is not None:
            if current.key == key:
                current.value = value
                return False  # Updated existing entry
            current = current.next

        # Collision occurs when placing a new key into a non-empty bucket
        if head is not None:
            self._collision_count += 1

        # Prepend new node to bucket chain (O(1))
        new_node = HashNode(key, value, next_node=head)
        self.buckets[index] = new_node
        self._size += 1
        return True  # Inserted new entry

    def insert(self, key, value):
        """Insert a key-value pair or update value if key exists."""
        if (self._size + 1) / self.capacity > self.LOAD_FACTOR_THRESHOLD:
            self._rehash()
        return self._insert_without_rehash(key, value)

    def search(self, key, default=None):
        """Look up a value by key in average O(1) time.

        Returns the stored value if found, otherwise returns default.
        """
        index = self.hash_function(key)
        current = self.buckets[index]
        while current is not None:
            if current.key == key:
                return current.value
            current = current.next
        return default

    def contains(self, key):
        """Return True if key exists in the Hash Table."""
        index = self.hash_function(key)
        current = self.buckets[index]
        while current is not None:
            if current.key == key:
                return True
            current = current.next
        return False

    def delete(self, key):
        """Delete a key-value entry from its bucket chain.

        Returns:
            bool: True if the key was found and removed, False otherwise.
        """
        index = self.hash_function(key)
        current = self.buckets[index]
        prev = None

        while current is not None:
            if current.key == key:
                if prev is None:
                    self.buckets[index] = current.next
                else:
                    prev.next = current.next
                self._size -= 1
                return True
            prev = current
            current = current.next
        return False

    def keys(self):
        """Return a list of all stored keys."""
        result = []
        for head in self.buckets:
            current = head
            while current is not None:
                result.append(current.key)
                current = current.next
        return result

    def values(self):
        """Return a list of all stored values."""
        result = []
        for head in self.buckets:
            current = head
            while current is not None:
                result.append(current.value)
                current = current.next
        return result

    def items(self):
        """Return a list of all (key, value) tuples."""
        result = []
        for head in self.buckets:
            current = head
            while current is not None:
                result.append((current.key, current.value))
                current = current.next
        return result

    def clear(self):
        """Remove all entries while retaining current capacity."""
        self.buckets = [None] * self.capacity
        self._size = 0
        self._collision_count = 0

    def load_factor(self):
        """Return current load factor (size / capacity)."""
        return round(self._size / self.capacity, 3)

    def size(self):
        """Return total number of key-value pairs stored."""
        return self._size

    def get_stats(self):
        """Return collision, load factor, and chain depth diagnostics."""
        non_empty = 0
        max_chain = 0
        for head in self.buckets:
            if head is not None:
                non_empty += 1
                length = 0
                current = head
                while current is not None:
                    length += 1
                    current = current.next
                if length > max_chain:
                    max_chain = length

        return {
            "size": self._size,
            "capacity": self.capacity,
            "load_factor": self.load_factor(),
            "non_empty_buckets": non_empty,
            "collisions": self._collision_count,
            "max_chain_length": max_chain,
            "rehash_count": self._rehash_count,
        }

    def __len__(self):
        return self._size

    def __contains__(self, key):
        return self.contains(key)
