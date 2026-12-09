EMERGENCY_TYPES = {"ambulans", "pemadam", "polisi", "darurat"}

class Vehicle:
    """Merepresentasikan objek kendaraan dalam simulasi."""
    def __init__(self, vehicle_id: str, vehicle_type: str, intersection_id: str, lane_name: str):
        self.vehicle_id = " ".join(vehicle_id.strip().upper().split())
        self.vehicle_type = vehicle_type.strip().capitalize()
        self.intersection_id = intersection_id.strip().upper()
        self.lane_name = lane_name.strip().capitalize()
        self.is_emergency = self.vehicle_type.lower() in EMERGENCY_TYPES
        self.siren_active = self.is_emergency
        self.status = "Menunggu"

    def to_dict(self) -> dict:
        return {
            "vehicle_id": self.vehicle_id,
            "vehicle_type": self.vehicle_type,
            "intersection_id": self.intersection_id,
            "lane_name": self.lane_name,
            "is_emergency": self.is_emergency,
            "siren_active": self.siren_active,
            "status": self.status,
        }

    def __str__(self) -> str:
        tag = " [DARURAT • ROTATOR ON]" if self.is_emergency else ""
        return f"{self.vehicle_id} ({self.vehicle_type}{tag})"