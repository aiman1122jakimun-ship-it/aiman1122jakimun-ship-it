class RoadGraph:
    """Graph (Adjacency List) untuk jaringan persimpangan dan pencarian rute BFS."""
    def __init__(self):
        self.adjacency_list = {}
        self.vertex_names = {}

    def add_intersection(self, intersection_id: str, name: str) -> bool:
        iid = intersection_id.strip().upper()
        if iid in self.adjacency_list:
            return False
        self.adjacency_list[iid] = []
        self.vertex_names[iid] = name.strip()
        return True

    def add_road(self, src_id: str, dst_id: str, road_name: str, distance_m: int = 500, bidirectional: bool = True) -> tuple:
        s = src_id.strip().upper()
        d = dst_id.strip().upper()
        if s not in self.adjacency_list or d not in self.adjacency_list:
            return False, "Salah satu atau kedua persimpangan tidak ditemukan."
        if s == d:
            return False, "Tidak dapat menghubungkan persimpangan ke dirinya sendiri."
        for neighbor, _, _ in self.adjacency_list[s]:
            if neighbor == d:
                return False, f"Jalan antara {s} dan {d} sudah terdaftar."

        self.adjacency_list[s].append((d, road_name.strip(), distance_m))
        if bidirectional:
            self.adjacency_list[d].append((s, road_name.strip(), distance_m))
        return True, f"Jalan '{road_name}' berhasil menghubungkan {s} <-> {d} ({distance_m}m)."

    def bfs_shortest_path(self, start_id: str, target_id: str):
        s = start_id.strip().upper()
        t = target_id.strip().upper()
        if s not in self.adjacency_list or t not in self.adjacency_list:
            return None
        visited = {s}
        queue = [[s]]
        while queue:
            path = queue.pop(0)
            node = path[-1]
            if node == t:
                return path
            for neighbor, _, _ in self.adjacency_list[node]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])
        return None

    def display_network(self) -> str:
        if not self.adjacency_list:
            return "Belum ada persimpangan dalam jaringan."
        lines = []
        for iid, edges in self.adjacency_list.items():
            label = f"{iid} ({self.vertex_names.get(iid, '')})"
            if not edges:
                lines.append(f"• {label} -> [Belum terhubung]")
            else:
                conn = ", ".join([f"{dst} via {road} ({dist}m)" for dst, road, dist in edges])
                lines.append(f"• {label} -> {conn}")
        return "\n".join(lines)