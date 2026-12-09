import random
from models.data_model import Vehicle
from structures.queue import VehicleQueue
from structures.linked_list import HistoryList
from structures.stack import PhaseStack
from structures.graph import RoadGraph

VALID_PHASES = {"MERAH", "KUNING", "HIJAU"}

class SignalController:
    """
    Mengatur fase lampu lalu lintas, aturan menerobos lampu merah bagi kendaraan
    prioritas (rotator & sirene aktif), serta pemrosesan siklus kendaraan.
    """
    def __init__(self, traffic_system):
        self.system = traffic_system

    def set_phase(self, intersection_id: str, lane_name: str, new_phase: str, reason: str = "Rotasi / Manual") -> tuple:
        iid = intersection_id.strip().upper()
        lane = lane_name.strip().capitalize()
        phase = new_phase.strip().upper()

        if phase not in VALID_PHASES:
            return False, "Fase lampu harus MERAH, KUNING, atau HIJAU."
        if iid not in self.system.lanes:
            return False, f"Persimpangan '{iid}' tidak ditemukan."
        if lane not in self.system.lanes[iid]:
            return False, f"Jalur '{lane}' tidak ditemukan pada persimpangan '{iid}'."

        old_phase = self.system.phases[iid][lane]
        self.system.phase_stack.push({
            "intersection_id": iid,
            "intersection_name": self.system.road_graph.vertex_names.get(iid, iid),
            "lane_name": lane,
            "old_phase": old_phase,
            "new_phase": phase,
            "reason": reason,
        })

        if phase in ("HIJAU", "KUNING"):
            for other_lane in self.system.lanes[iid]:
                self.system.phases[iid][other_lane] = phase if other_lane == lane else "MERAH"
        else:
            self.system.phases[iid][lane] = phase

        sim_name = self.system.road_graph.vertex_names.get(iid, iid)
        return True, f"Lampu {sim_name} - Jalur {lane}: {old_phase} -> {phase} ({reason})."

    def process_emergency_red_light_override(self, intersection_id: str, max_emergency: int = 1) -> tuple:
        """
        Aturan Simulasi Kendaraan Prioritas (Rotator Merah/Biru & Sirene Aktif):
        1. Kendaraan darurat di jalur MERAH/KUNING boleh melintas (menerobos lampu merah
           dengan mengutamakan keselamatan) tanpa merusak rotasi lampu hijau jalur lain.
        2. Pengguna jalan reguler di jalur merah menggeser ke kiri/kanan memberi ruang,
           sehingga kendaraan reguler tetap berhenti dan HANYA kendaraan prioritas yang
           di-dequeue melintas.
        """
        iid = intersection_id.strip().upper()
        if iid not in self.system.lanes:
            return False, f"Persimpangan '{iid}' tidak ditemukan.", []

        sim_name = self.system.road_graph.vertex_names.get(iid, iid)
        passed_emerg = []

        for lane in self.system.lanes[iid]:
            if len(passed_emerg) >= max_emergency:
                break
            phase = self.system.phases[iid][lane]
            queue = self.system.queues[iid][lane]

            if phase != "HIJAU" and queue.has_emergency():
                vehicle = queue.dequeue()
                vehicle.status = f"Terobos Aman Lampu {phase} (Rotator/Sirene)"
                record = {
                    "cycle": self.system.cycle_count,
                    "vehicle_id": vehicle.vehicle_id,
                    "vehicle_type": vehicle.vehicle_type,
                    "is_emergency": True,
                    "pass_mode": f"TEROBOS {phase} (ROTATOR ON)",
                    "light_phase": phase,
                    "intersection_id": iid,
                    "intersection_name": sim_name,
                    "lane_name": lane,
                }
                self.system.history_list.append_passed_vehicle(record)
                passed_emerg.append(record)

        if not passed_emerg:
            return False, "Tidak ada kendaraan prioritas di jalur merah.", []

        v = passed_emerg[0]
        msg = (
            f"🚨 PRIORITAS ROTATOR/SIRENE: {v['vehicle_id']} ({v['vehicle_type']}) menerobos aman "
            f"lampu {v['light_phase']} di {sim_name} Jalur {v['lane_name']} (kendaraan lain memberi jalan)!"
        )
        return True, msg, passed_emerg

    def undo_last_phase(self) -> tuple:
        last = self.system.phase_stack.pop()
        if not last:
            return False, "Riwayat perubahan fase lampu kosong (tidak ada yang bisa di-undo)."
        iid = last["intersection_id"]
        lane = last["lane_name"]
        old_phase = last["old_phase"]
        self.system.phases[iid][lane] = old_phase
        sim_name = self.system.road_graph.vertex_names.get(iid, iid)
        return True, f"Undo berhasil: {sim_name} Jalur {lane} kembali ke {old_phase}."

    def process_cycle(self, intersection_id: str, capacity_per_lane: int = 2, allow_red_emergency: bool = True) -> tuple:
        iid = intersection_id.strip().upper()
        if iid not in self.system.lanes:
            return False, f"Persimpangan '{iid}' tidak ditemukan.", []
        if capacity_per_lane < 1:
            return False, "Kapasitas per siklus minimal 1 kendaraan.", []

        self.system.cycle_count += 1
        cycle_num = self.system.cycle_count
        passed_now = []
        sim_name = self.system.road_graph.vertex_names.get(iid, iid)

        # 1. Jalur HIJAU memproses kendaraan sesuai kapasitas siklus (FIFO + Darurat)
        for lane in self.system.lanes[iid]:
            phase = self.system.phases[iid][lane]
            queue = self.system.queues[iid][lane]

            if phase != "HIJAU":
                continue

            processed_in_lane = 0
            while processed_in_lane < capacity_per_lane and not queue.is_empty():
                vehicle = queue.dequeue()
                vehicle.status = f"Melintas Hijau (Siklus #{cycle_num})"
                record = {
                    "cycle": cycle_num,
                    "vehicle_id": vehicle.vehicle_id,
                    "vehicle_type": vehicle.vehicle_type,
                    "is_emergency": vehicle.is_emergency,
                    "pass_mode": "PRIORITAS HIJAU" if vehicle.is_emergency else "LAMPU HIJAU",
                    "light_phase": "HIJAU",
                    "intersection_id": iid,
                    "intersection_name": sim_name,
                    "lane_name": lane,
                }
                self.system.history_list.append_passed_vehicle(record)
                passed_now.append(record)
                processed_in_lane += 1

        # 2. Kendaraan prioritas di jalur MERAH/KUNING boleh menerobos aman (rotator & sirene menyala)
        if allow_red_emergency:
            for lane in self.system.lanes[iid]:
                phase = self.system.phases[iid][lane]
                queue = self.system.queues[iid][lane]
                if phase != "HIJAU" and queue.has_emergency():
                    vehicle = queue.dequeue()
                    vehicle.status = f"Terobos Aman {phase} (Siklus #{cycle_num})"
                    record = {
                        "cycle": cycle_num,
                        "vehicle_id": vehicle.vehicle_id,
                        "vehicle_type": vehicle.vehicle_type,
                        "is_emergency": True,
                        "pass_mode": f"TEROBOS {phase} (ROTATOR ON)",
                        "light_phase": phase,
                        "intersection_id": iid,
                        "intersection_name": sim_name,
                        "lane_name": lane,
                    }
                    self.system.history_list.append_passed_vehicle(record)
                    passed_now.append(record)
                    break

        if not passed_now:
            msg = f"Siklus #{cycle_num} ({sim_name}): Tidak ada kendaraan melintas (antrean hijau kosong)."
        else:
            ids = ", ".join([f"{r['vehicle_id']} [{r['pass_mode']}]" for r in passed_now])
            msg = f"Siklus #{cycle_num} ({sim_name}): {len(passed_now)} kendaraan melintas -> {ids}."
        return True, msg, passed_now


class TrafficSystem:
    """Facade utama yang mengintegrasikan seluruh struktur data."""
    def __init__(self):
        self.intersections = []          # Array List
        self.lanes = {}                  # {intersection_id: [Array List jalur]}
        self.queues = {}                 # {intersection_id: {lane_name: VehicleQueue}}
        self.phases = {}                 # {intersection_id: {lane_name: fase}}
        self.vehicles_by_id = {}         # Dictionary {vehicle_id: Vehicle}
        self.history_list = HistoryList()
        self.phase_stack = PhaseStack()
        self.road_graph = RoadGraph()
        self.controller = SignalController(self)
        self.cycle_count = 0

    def add_intersection(self, intersection_id: str, name: str, lane_names: list) -> tuple:
        iid = intersection_id.strip().upper()
        if not iid or not name.strip():
            return False, "ID dan nama persimpangan tidak boleh kosong."
        if iid in self.intersections:
            return False, f"Persimpangan '{iid}' sudah ada."
        clean_lanes = []
        for ln in lane_names:
            c = ln.strip().capitalize()
            if c and c not in clean_lanes:
                clean_lanes.append(c)
        if len(clean_lanes) < 2 or len(clean_lanes) > 4:
            return False, "Jumlah jalur per persimpangan harus 2 sampai 4 jalur."

        self.intersections.append(iid)
        self.lanes[iid] = clean_lanes
        self.queues[iid] = {ln: VehicleQueue(ln) for ln in clean_lanes}
        self.phases[iid] = {ln: ("HIJAU" if idx == 0 else "MERAH") for idx, ln in enumerate(clean_lanes)}
        self.road_graph.add_intersection(iid, name)
        return True, f"Persimpangan {name} ({iid}) berhasil dibuat dengan jalur: {', '.join(clean_lanes)}."

    def add_vehicle(self, vehicle_id: str, vehicle_type: str, intersection_id: str, lane_name: str, **kwargs) -> tuple:
        vid = " ".join(vehicle_id.strip().upper().split())
        iid = intersection_id.strip().upper()
        lane = lane_name.strip().capitalize()

        if not vid or not vehicle_type.strip():
            return False, "Plat nomor dan jenis kendaraan wajib diisi."
        if vid in self.vehicles_by_id:
            return False, f"Plat nomor '{vid}' sudah terdaftar dalam sistem."
        if iid not in self.lanes:
            return False, f"Persimpangan '{iid}' tidak ditemukan."
        if lane not in self.lanes[iid]:
            return False, f"Jalur '{lane}' tidak tersedia di {iid}."

        vehicle = Vehicle(vid, vehicle_type, iid, lane)
        self.vehicles_by_id[vid] = vehicle
        self.queues[iid][lane].enqueue(vehicle)
        sim_name = self.road_graph.vertex_names.get(iid, iid)
        phase = self.phases[iid][lane]

        if vehicle.is_emergency:
            if phase != "HIJAU":
                return True, (
                    f"🚨 {vehicle} masuk {sim_name} Jalur {lane} (Lampu {phase}): "
                    f"Kendaraan reguler menggeser memberi ruang gerak (FRONT), siap terobos aman!"
                )
            return True, f"🚨 {vehicle} masuk {sim_name} Jalur {lane} (Lampu HIJAU) di posisi FRONT!"

        return True, f"Kendaraan {vehicle} masuk ke {sim_name} - Jalur {lane}."

    def generate_indonesian_plate(self, is_emergency: bool = False) -> str:
        """Menghasilkan plat nomor kendaraan Indonesia yang unik."""
        region_codes = ["F", "F", "F", "B", "B", "D"]
        letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
        while True:
            region = random.choice(region_codes)
            if is_emergency:
                num = random.randint(110, 999)
                suffix = random.choice(["AMB", "PMK", "POL", "RS"])
            else:
                num = random.randint(1001, 8999)
                suffix_len = random.choice([2, 3])
                suffix = "".join(random.choice(letters) for _ in range(suffix_len))
            plate = f"{region} {num} {suffix}"
            if plate not in self.vehicles_by_id:
                return plate

    def spawn_random_vehicle(self, intersection_id: str = None, **kwargs) -> tuple:
        """Menambahkan kendaraan otomatis berplat nomor Indonesia ke antrean."""
        if not self.intersections:
            return False, "Belum ada persimpangan."
        iid = intersection_id.strip().upper() if intersection_id and intersection_id.strip().upper() in self.lanes else random.choice(self.intersections)
        lane = random.choice(self.lanes[iid])

        if self.queues[iid][lane].size() >= 6:
            available_lanes = [ln for ln in self.lanes[iid] if self.queues[iid][ln].size() < 6]
            if not available_lanes:
                return False, "Semua jalur penuh sementara."
            lane = random.choice(available_lanes)

        is_emerg = random.random() < 0.18
        vtype = random.choice(["Ambulans", "Pemadam", "Polisi"]) if is_emerg else random.choice(["Mobil", "Motor", "Bus", "Truk"])
        plate = self.generate_indonesian_plate(is_emergency=is_emerg)
        return self.add_vehicle(plate, vtype, iid, lane)

    def find_vehicle(self, vehicle_id: str):
        clean_id = " ".join(vehicle_id.strip().upper().split())
        return self.vehicles_by_id.get(clean_id)

    def show_queues(self, intersection_id: str = None) -> str:
        if not self.intersections:
            return "Belum ada persimpangan yang terdaftar."
        targets = [intersection_id.strip().upper()] if intersection_id else self.intersections
        lines = []
        for iid in targets:
            if iid not in self.lanes:
                return f"Persimpangan '{iid}' tidak ditemukan."
            lines.append(f"=== {self.road_graph.vertex_names.get(iid, '')} ({iid}) ===")
            for lane in self.lanes[iid]:
                phase = self.phases[iid][lane]
                q_items = self.queues[iid][lane].to_list()
                q_str = " -> ".join(str(v) for v in q_items) if q_items else "[Kosong]"
                lines.append(f"  Jalur {lane:<8} | Lampu: {phase:<6} | Antrean ({len(q_items)}): {q_str}")
        return "\n".join(lines)

    def load_sample_data(self):
        
        if self.intersections:
            return False, "Data simulasi sudah terisi."
        self.add_intersection("SJB", "Simpang Jalan Baru", ["Utara", "Timur", "Selatan", "Barat"])
        self.add_intersection("SJD", "Simpang Jambu Dua", ["Utara", "Timur", "Selatan", "Barat"])
        self.road_graph.add_road("SJB", "SJD", "Jl. KS Tubun / Jl. Sholeh Iskandar", 1400)

        # Antrean awal Simpang Jalan Baru
        self.add_vehicle("F 1428 AB", "Mobil", "SJB", "Utara")
        self.add_vehicle("F 4821 KQ", "Motor", "SJB", "Utara")
        self.add_vehicle("F 9012 CD", "Truk", "SJB", "Utara")
        self.add_vehicle("B 2745 GH", "Mobil", "SJB", "Timur")
        self.add_vehicle("F 118 AMB", "Ambulans", "SJB", "Timur")   # Darurat di jalur MERAH Timur
        self.add_vehicle("F 7710 BUS", "Bus", "SJB", "Selatan")
        self.add_vehicle("F 3190 MN", "Motor", "SJB", "Barat")

        # Antrean awal Simpang Jambu Dua
        self.add_vehicle("F 7802 KL", "Bus", "SJD", "Utara")
        self.add_vehicle("B 1845 RTY", "Mobil", "SJD", "Timur")
        self.add_vehicle("F 113 PMK", "Pemadam", "SJD", "Selatan")
        return True, "Data Simpang Jalan Baru & Simpang Jambu Dua berhasil dimuat!"

    def reset_all(self, load_default: bool = True) -> tuple:
        """Mereset total seluruh Antrean, Linked List Riwayat, Stack Lampu, dan Graph."""
        self.intersections = []
        self.lanes = {}
        self.queues = {}
        self.phases = {}
        self.vehicles_by_id = {}
        self.history_list = HistoryList()
        self.phase_stack = PhaseStack()
        self.road_graph = RoadGraph()
        self.controller = SignalController(self)
        self.cycle_count = 0

        if load_default:
            self.load_sample_data()
            return True, "🔄 Simulasi di-reset total ke data awal (Simpang Jalan Baru & Simpang Jambu Dua)!"
        return True, "🗑️ Seluruh data (Antrean, Riwayat Melintas, Stack & Graph) berhasil dikosongkan ke 0!"
