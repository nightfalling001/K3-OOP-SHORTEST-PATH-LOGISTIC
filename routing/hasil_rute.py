"""Value object hasil pencarian rute.

Dipisahkan dari modul algoritma strategi rute agar lapisan domain (Pengiriman)
dan penyimpanan (PenyimpananData) tidak bergantung pada implementasi algoritma.
"""
import math

from exceptions import InputTidakValidError


class HasilRute:
    """Value object hasil pencarian rute."""

    def __init__(self, strategi: str, urutan_lokasi: list[str],
                 total_jarak_km: float, total_waktu_menit: float):
        if (isinstance(total_jarak_km, bool) or isinstance(total_waktu_menit, bool)):
            raise InputTidakValidError("Jarak dan waktu hasil rute harus berupa angka.")
        try:
            jarak = float(total_jarak_km)
            waktu = float(total_waktu_menit)
        except (TypeError, ValueError) as e:
            raise InputTidakValidError("Jarak dan waktu hasil rute harus berupa angka.") from e
        if not (math.isfinite(jarak) and math.isfinite(waktu)) or jarak < 0 or waktu < 0:
            raise InputTidakValidError("Jarak dan waktu hasil rute harus bernilai hingga dan >= 0.")
        if not strategi or not urutan_lokasi:
            raise InputTidakValidError("Strategi dan urutan lokasi hasil rute tidak boleh kosong.")

        self._strategi = strategi
        self._urutan_lokasi = list(urutan_lokasi)
        self._total_jarak_km = round(jarak, 2)
        self._total_waktu_menit = round(waktu, 2)

    @property
    def strategi(self) -> str:
        return self._strategi

    @property
    def urutan_lokasi(self) -> list[str]:
        return list(self._urutan_lokasi)

    @property
    def total_jarak_km(self) -> float:
        return self._total_jarak_km

    @property
    def total_waktu_menit(self) -> float:
        return self._total_waktu_menit

    def tampilkan_lintasan(self) -> str:
        return (f"{' -> '.join(self._urutan_lokasi)} | {self._total_jarak_km} km | "
                f"{self._total_waktu_menit} menit ({self._strategi})")

    def to_dict(self) -> dict:
        return {
            "strategi": self._strategi,
            "urutan_lokasi": self.urutan_lokasi,
            "total_jarak_km": self._total_jarak_km,
            "total_waktu_menit": self._total_waktu_menit,
        }

    @staticmethod
    def from_dict(data: dict) -> "HasilRute":
        return HasilRute(data["strategi"], data["urutan_lokasi"],
                         data["total_jarak_km"], data["total_waktu_menit"])
