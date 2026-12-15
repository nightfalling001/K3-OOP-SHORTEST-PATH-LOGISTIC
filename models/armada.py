"""Hierarki armada: MotorKurir, MobilBox, TrukKargo.

Penanggung jawab: Nandhita.
"""
import math
from abc import ABC, abstractmethod

from exceptions import ArmadaTidakSesuaiError, InputTidakValidError, MuatanPenuhError
from models.paket import Paket


class Armada(ABC):
    """Kelas abstrak kendaraan pengangkut."""

    KAPASITAS_DEFAULT_KG = 0.0
    KELAS_ARMADA: dict[str, type["Armada"]] = {}

    def __init__(self, id_armada: str, plat_nomor: str, biaya_per_km: float,
                 kapasitas_maks_kg: float | None = None, muatan_saat_ini_kg: float = 0.0):
        kapasitas_mentah = self.KAPASITAS_DEFAULT_KG if kapasitas_maks_kg is None else kapasitas_maks_kg
        if (isinstance(kapasitas_mentah, bool)
                or isinstance(muatan_saat_ini_kg, bool)
                or isinstance(biaya_per_km, bool)):
            raise InputTidakValidError(f"Data numerik armada {id_armada} tidak valid.")
        try:
            kapasitas = float(kapasitas_mentah)
            muatan = float(muatan_saat_ini_kg)
            biaya = float(biaya_per_km)
        except (TypeError, ValueError) as e:
            raise InputTidakValidError(f"Data numerik armada {id_armada} tidak valid.") from e
        if not (math.isfinite(kapasitas) and math.isfinite(muatan) and math.isfinite(biaya)):
            raise InputTidakValidError(f"Data numerik armada {id_armada} harus bernilai hingga (bukan NaN/Inf).")
        if kapasitas <= 0 or biaya < 0 or not 0 <= muatan <= kapasitas:
            raise InputTidakValidError(f"Data kapasitas armada {id_armada} tidak valid.")
        self._id_armada = id_armada
        self._plat_nomor = plat_nomor
        self._kapasitas_maks_kg = kapasitas
        self._muatan_saat_ini_kg = muatan
        self._biaya_per_km = biaya

    @classmethod
    def buat(cls, jenis_armada: str, id_armada: str, plat_nomor: str, biaya_per_km: float,
             kapasitas_maks_kg: float | None = None, muatan_saat_ini_kg: float = 0.0) -> "Armada":
        """Factory pembuatan objek Armada berdasarkan nama jenisnya."""
        kelas = cls.KELAS_ARMADA.get(jenis_armada)
        if kelas is None:
            raise InputTidakValidError(f"Jenis armada '{jenis_armada}' tidak dikenal.")
        return kelas(id_armada, plat_nomor, biaya_per_km, kapasitas_maks_kg, muatan_saat_ini_kg)

    @property
    def id_armada(self) -> str:
        return self._id_armada

    @property
    def plat_nomor(self) -> str:
        return self._plat_nomor

    @property
    def kapasitas_maks_kg(self) -> float:
        return self._kapasitas_maks_kg

    @property
    def muatan_saat_ini_kg(self) -> float:
        return self._muatan_saat_ini_kg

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
        self._muatan_saat_ini_kg = round(self._muatan_saat_ini_kg + paket.berat_kg, 6)

    def lepaskan_muatan(self, berat_kg: float) -> None:
        if isinstance(berat_kg, bool):
            raise InputTidakValidError("Berat pelepasan muatan harus berupa angka.")
        try:
            berat = float(berat_kg)
        except (TypeError, ValueError) as e:
            raise InputTidakValidError("Berat pelepasan muatan harus berupa angka.") from e
        if not math.isfinite(berat) or berat < 0:
            raise InputTidakValidError("Berat pelepasan muatan harus berupa angka hingga >= 0.")
        if berat > self._muatan_saat_ini_kg + 1e-6:
            raise InputTidakValidError(
                f"Pelepasan muatan {berat} kg melebihi muatan aktif {self._id_armada} "
                f"({self._muatan_saat_ini_kg} kg)."
            )
        self._muatan_saat_ini_kg = max(0.0, round(self._muatan_saat_ini_kg - berat, 6))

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


Armada.KELAS_ARMADA = {
    "MotorKurir": MotorKurir,
    "MobilBox": MobilBox,
    "TrukKargo": TrukKargo,
}
