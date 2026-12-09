from models.node import Node

class PhaseStack:
    """Stack (LIFO) untuk menyimpan riwayat perubahan fase lampu lalu lintas (fitur Undo)."""
    def __init__(self):
        self.top = None
        self._size = 0

    def is_empty(self) -> bool:
        return self.top is None

    def size(self) -> int:
        return self._size

    def push(self, snapshot: dict):
        new_node = Node(snapshot)
        new_node.next = self.top
        self.top = new_node
        self._size += 1

    def pop(self):
        if self.is_empty():
            return None
        data = self.top.data
        self.top = self.top.next
        self._size -= 1
        return data

    def peek(self):
        return self.top.data if self.top else None

    def to_list(self) -> list:
        items = []
        curr = self.top
        while curr:
            items.append(curr.data)
            curr = curr.next
        return items