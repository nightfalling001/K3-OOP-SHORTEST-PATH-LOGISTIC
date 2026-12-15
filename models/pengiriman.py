"""Transaksi pengiriman.

Penanggung jawab: Nandhita, sebastian
"""
import math

from exceptions import InputTidakValidError
from models.armada import Armada
from models.paket import Paket
from routing.hasil_rute import HasilRute


class Pengiriman:
    """Satu transaksi: komposisi Paket + HasilRute, agregasi Armada."""

    def __init__(self, id_pengiriman: str, id_pelanggan: str, waktu_buat: str,
                 paket: Paket, armada: Armada, id_asal: str, id_tujuan: str,
                 hasil_rute: HasilRute, total_ongkir: float | None = None):
        self._id_pengiriman = id_pengiriman
        self._id_pelanggan = id_pelanggan
        self._waktu_buat = waktu_buat
        self._paket = paket
        self._armada = armada
        self._id_asal = id_asal
        self._id_tujuan = id_tujuan
        self._hasil_rute = hasil_rute
        if total_ongkir is None:
            self._total_ongkir = self.hitung_total_ongkir()
        else:
            if isinstance(total_ongkir, bool):
                raise InputTidakValidError("Total ongkir harus berupa angka.")
            try:
                ongkir = float(total_ongkir)
            except (TypeError, ValueError) as e:
                raise InputTidakValidError("Total ongkir harus berupa angka.") from e
            if not math.isfinite(ongkir) or ongkir < 0:
                raise InputTidakValidError("Total ongkir harus bernilai hingga dan >= 0.")
            self._total_ongkir = ongkir

    @property
    def id_pengiriman(self) -> str:
        return self._id_pengiriman

    @property
    def id_pelanggan(self) -> str:
        return self._id_pelanggan

    @property
    def waktu_buat(self) -> str:
        return self._waktu_buat

    @property
    def paket(self) -> Paket:
        return self._paket

    @property
    def armada(self) -> Armada:
        return self._armada

    @property
    def id_asal(self) -> str:
        return self._id_asal

    @property
    def id_tujuan(self) -> str:
        return self._id_tujuan

    @property
    def hasil_rute(self) -> HasilRute:
        return self._hasil_rute

    @property
    def total_ongkir(self) -> float:
        return self._total_ongkir

    @staticmethod
    def hitung_ongkir(paket: Paket, armada: Armada, jarak_km: float) -> float:
        """Rumus tunggal ongkir: biaya dasar paket + biaya operasional armada."""
        if isinstance(jarak_km, bool) or not math.isfinite(float(jarak_km)) or float(jarak_km) < 0:
            raise InputTidakValidError("Jarak perhitungan ongkir tidak valid.")
        return paket.hitung_biaya_dasar() + armada.hitung_biaya_operasional(float(jarak_km))

    def hitung_total_ongkir(self) -> float:
        """Polimorfik: memanggil rumus tunggal hitung_ongkir."""
        return self.hitung_ongkir(self._paket, self._armada, self._hasil_rute.total_jarak_km)

    def perbarui_status(self, status_baru: str) -> None:
        if self.is_selesai():
            raise InputTidakValidError(f"Pengiriman {self._id_pengiriman} sudah Terkirim (terkunci).")
        self._paket.ubah_status(status_baru)

    def is_selesai(self) -> bool:
        return self._paket.status == "Terkirim"

    def milik(self, id_pelanggan: str) -> bool:
        return self._id_pelanggan == id_pelanggan

    def to_dict(self) -> dict:
        return {
            "id_pengiriman": self._id_pengiriman,
            "id_pelanggan": self._id_pelanggan,
            "waktu_buat": self._waktu_buat,
            "paket": self._paket.to_dict(),
            "id_armada": self._armada.id_armada,
            "id_asal": self._id_asal,
            "id_tujuan": self._id_tujuan,
            "hasil_rute": self._hasil_rute.to_dict(),
            "total_ongkir": self._total_ongkir,
        }
