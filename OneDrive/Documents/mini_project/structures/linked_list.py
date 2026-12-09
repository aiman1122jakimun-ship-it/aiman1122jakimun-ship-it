from models.node import Node

class HistoryList:
    """Single Linked List untuk mencatat riwayat kendaraan yang telah melintas."""
    def __init__(self):
        self.head = None
        self.tail = None
        self._count = 0

    def is_empty(self) -> bool:
        return self.head is None

    def count(self) -> int:
        return self._count

    def append_passed_vehicle(self, record: dict):
        new_node = Node(record)
        if self.is_empty():
            self.head = self.tail = new_node
        else:
            self.tail.next = new_node
            self.tail = new_node
        self._count += 1

    def to_list(self) -> list:
        items = []
        curr = self.head
        while curr:
            items.append(curr.data)
            curr = curr.next
        return items

    def display_history(self) -> str:
        if self.is_empty():
            return "Belum ada kendaraan yang melintas."
        lines = []
        curr = self.head
        idx = 1
        while curr:
            r = curr.data
            tag = " [DARURAT]" if r.get("is_emergency") else ""
            lines.append(
                f"{idx}. [Siklus #{r['cycle']}] {r['vehicle_id']} ({r['vehicle_type']}{tag}) "
                f"- {r['intersection_id']} Jalur {r['lane_name']}"
            )
            curr = curr.next
            idx += 1
        return "\n".join(lines)