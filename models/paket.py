"""Hierarki paket: PaketReguler, PaketEkspres, PaketFragile.

Penanggung jawab: Nandhita.
"""
from abc import ABC, abstractmethod

from exceptions import InputTidakValidError


class Paket(ABC):
    """Kelas abstrak paket kiriman."""

    URUTAN_STATUS = ["Menunggu", "Diproses", "Dalam Perjalanan", "Terkirim"]

    def __init__(self, nomor_resi: str, berat_kg: float, tarif_per_kg: float,
                 status: str = "Menunggu"):
        if berat_kg <= 0:
            raise InputTidakValidError("Berat paket harus lebih dari 0 kg.")
        if status not in self.URUTAN_STATUS:
            raise InputTidakValidError(f"Status '{status}' tidak dikenal.")
        self._nomor_resi = nomor_resi
        self._berat_kg = float(berat_kg)
        self._tarif_per_kg = float(tarif_per_kg)
        self._status = status

    @property
    def nomor_resi(self) -> str:
        return self._nomor_resi

    @property
    def berat_kg(self) -> float:
        return self._berat_kg

    @property
    def status(self) -> str:
        return self._status

    @abstractmethod
    def hitung_biaya_dasar(self) -> float:
        """Biaya paket sebelum biaya operasional armada."""

    @abstractmethod
    def get_prioritas(self) -> int:
        """1 = rendah ... 3 = tinggi."""

    def is_fragile(self) -> bool:
        return False

    def get_jenis(self) -> str:
        return type(self).__name__

    def ubah_status(self, status_baru: str) -> None:
        """Status hanya boleh maju satu tahap; status Terkirim terkunci."""
        if self._status == "Terkirim":
            raise InputTidakValidError("Paket sudah Terkirim dan tidak dapat diubah.")
        if status_baru not in self.URUTAN_STATUS:
            raise InputTidakValidError(f"Status '{status_baru}' tidak dikenal.")
        idx_lama = self.URUTAN_STATUS.index(self._status)
        idx_baru = self.URUTAN_STATUS.index(status_baru)
        if idx_baru != idx_lama + 1:
            raise InputTidakValidError(
                f"Status harus maju bertahap: {self._status} -> "
                f"{self.URUTAN_STATUS[idx_lama + 1]}."
            )
        self._status = status_baru

    def to_dict(self) -> dict:
        return {
            "nomor_resi": self._nomor_resi,
            "jenis_paket": self.get_jenis(),
            "berat_kg": self._berat_kg,
            "status": self._status,
        }


class PaketReguler(Paket):
    TARIF_PER_KG = 2500.0

    def __init__(self, nomor_resi: str, berat_kg: float, status: str = "Menunggu"):
        super().__init__(nomor_resi, berat_kg, self.TARIF_PER_KG, status)

    def hitung_biaya_dasar(self) -> float:
        return self._berat_kg * self._tarif_per_kg

    def get_prioritas(self) -> int:
        return 1


class PaketEkspres(Paket):
    TARIF_PER_KG = 4000.0
    BIAYA_PRIORITAS = 10000.0

    def __init__(self, nomor_resi: str, berat_kg: float, status: str = "Menunggu"):
        super().__init__(nomor_resi, berat_kg, self.TARIF_PER_KG, status)
        self._biaya_prioritas = self.BIAYA_PRIORITAS

    def hitung_biaya_dasar(self) -> float:
        return self._berat_kg * self._tarif_per_kg + self._biaya_prioritas

    def get_prioritas(self) -> int:
        return 3


class PaketFragile(Paket):
    TARIF_PER_KG = 3000.0
    BIAYA_ASURANSI = 7000.0

    def __init__(self, nomor_resi: str, berat_kg: float, status: str = "Menunggu"):
        super().__init__(nomor_resi, berat_kg, self.TARIF_PER_KG, status)
        self._biaya_asuransi = self.BIAYA_ASURANSI

    def hitung_biaya_dasar(self) -> float:
        return self._berat_kg * self._tarif_per_kg + self._biaya_asuransi

    def get_prioritas(self) -> int:
        return 2

    def is_fragile(self) -> bool:
        return True
