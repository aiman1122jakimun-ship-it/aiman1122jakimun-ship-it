from models.node import Node

class VehicleQueue:
    """
    Queue (FIFO) berbasis Linked Node untuk antrean kendaraan per jalur.
    Aturan Prioritas Terbatas (Level 1 - Intra-Jalur):
    Kendaraan darurat disisipkan di depan antrean reguler (FRONT),
    namun tetap mengantre secara FIFO di belakang sesama kendaraan darurat
    yang telah tiba lebih dulu.
    """
    def __init__(self, lane_name: str):
        self.lane_name = lane_name
        self.front = None
        self.rear = None
        self._size = 0

    def is_empty(self) -> bool:
        return self.front is None

    def size(self) -> int:
        return self._size

    def peek(self):
        return self.front.data if self.front else None

    def has_emergency(self) -> bool:
        return bool(self.front and getattr(self.front.data, "is_emergency", False))

    def emergency_count(self) -> int:
        count = 0
        curr = self.front
        while curr:
            if getattr(curr.data, "is_emergency", False):
                count += 1
            curr = curr.next
        return count

    def enqueue(self, vehicle):
        new_node = Node(vehicle)
        if self.is_empty():
            self.front = self.rear = new_node
            self._size += 1
            return

        if getattr(vehicle, "is_emergency", False):
            if not getattr(self.front.data, "is_emergency", False):
                new_node.next = self.front
                self.front = new_node
            else:
                curr = self.front
                while curr.next and getattr(curr.next.data, "is_emergency", False):
                    curr = curr.next
                new_node.next = curr.next
                curr.next = new_node
                if new_node.next is None:
                    self.rear = new_node
        else:
            self.rear.next = new_node
            self.rear = new_node

        self._size += 1

    def dequeue(self):
        if self.is_empty():
            return None
        removed_data = self.front.data
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self._size -= 1
        return removed_data

    def to_list(self) -> list:
        result = []
        curr = self.front
        while curr:
            result.append(curr.data)
            curr = curr.next
        return result