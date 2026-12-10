"""Hierarki armada: MotorKurir, MobilBox, TrukKargo.

Penanggung jawab: Nandhita.
"""
from abc import ABC, abstractmethod

from exceptions import ArmadaTidakSesuaiError, InputTidakValidError, MuatanPenuhError
from models.paket import Paket


class Armada(ABC):
    """Kelas abstrak kendaraan pengangkut."""

    KAPASITAS_DEFAULT_KG = 0.0

    def __init__(self, id_armada: str, plat_nomor: str, biaya_per_km: float,
                 kapasitas_maks_kg: float | None = None, muatan_saat_ini_kg: float = 0.0):
        kapasitas = self.KAPASITAS_DEFAULT_KG if kapasitas_maks_kg is None else kapasitas_maks_kg
        if kapasitas <= 0 or not 0 <= muatan_saat_ini_kg <= kapasitas:
            raise InputTidakValidError(f"Data kapasitas armada {id_armada} tidak valid.")
        self._id_armada = id_armada
        self._plat_nomor = plat_nomor
        self._kapasitas_maks_kg = float(kapasitas)
        self._muatan_saat_ini_kg = float(muatan_saat_ini_kg)
        self._biaya_per_km = float(biaya_per_km)

    @property
    def id_armada(self) -> str:
        return self._id_armada

    @property
    def biaya_per_km(self) -> float:
        return self._biaya_per_km

    @abstractmethod
    def hitung_biaya_operasional(self, jarak_km: float) -> float:
        """Biaya operasional kendaraan untuk jarak tertentu."""

    @abstractmethod
    def bisa_angkut_fragile(self) -> bool:
        """True jika kendaraan tertutup dan aman untuk barang fragile."""

    def get_jenis(self) -> str:
        return type(self).__name__

    def cek_sisa_kapasitas(self) -> float:
        return self._kapasitas_maks_kg - self._muatan_saat_ini_kg

    def bisa_memuat(self, paket: Paket) -> bool:
        """Cek kesesuaian fragile DAN sisa kapasitas tanpa mengubah state."""
        if paket.is_fragile() and not self.bisa_angkut_fragile():
            return False
        return paket.berat_kg <= self.cek_sisa_kapasitas()

    def muat_paket(self, paket: Paket) -> None:
        if paket.is_fragile() and not self.bisa_angkut_fragile():
            raise ArmadaTidakSesuaiError(f"{self.get_jenis()} tidak boleh mengangkut paket fragile.")
        if paket.berat_kg > self.cek_sisa_kapasitas():
            raise MuatanPenuhError(
                f"Sisa kapasitas {self._id_armada} hanya {self.cek_sisa_kapasitas():.1f} kg."
            )
        self._muatan_saat_ini_kg += paket.berat_kg

    def lepaskan_muatan(self, berat_kg: float) -> None:
        self._muatan_saat_ini_kg = max(0.0, self._muatan_saat_ini_kg - berat_kg)

    def to_dict(self) -> dict:
        return {
            "id_armada": self._id_armada,
            "jenis_armada": self.get_jenis(),
            "plat_nomor": self._plat_nomor,
            "kapasitas_maks_kg": self._kapasitas_maks_kg,
            "muatan_saat_ini_kg": self._muatan_saat_ini_kg,
            "biaya_per_km": self._biaya_per_km,
        }


class MotorKurir(Armada):
    KAPASITAS_DEFAULT_KG = 20.0

    def hitung_biaya_operasional(self, jarak_km: float) -> float:
        return jarak_km * self._biaya_per_km

    def bisa_angkut_fragile(self) -> bool:
        return False


class MobilBox(Armada):
    KAPASITAS_DEFAULT_KG = 500.0

    def hitung_biaya_operasional(self, jarak_km: float) -> float:
        return jarak_km * self._biaya_per_km

    def bisa_angkut_fragile(self) -> bool:
        return True


class TrukKargo(Armada):
    KAPASITAS_DEFAULT_KG = 2500.0
    BIAYA_TOL = 20000.0

    def hitung_biaya_operasional(self, jarak_km: float) -> float:
        return jarak_km * self._biaya_per_km + self.BIAYA_TOL

    def bisa_angkut_fragile(self) -> bool:
        return True
