"""Transaksi pengiriman.

Penanggung jawab: Nandhita.
"""
from exceptions import InputTidakValidError
from models.armada import Armada
from models.paket import Paket
from routing.strategi_rute import HasilRute


class Pengiriman:
    """Satu transaksi: komposisi Paket + HasilRute, agregasi Armada."""

    def __init__(self, id_pengiriman: str, id_pelanggan: str, waktu_buat: str,
                 paket: Paket, armada: Armada, id_asal: str, id_tujuan: str,
                 hasil_rute: HasilRute):
        self._id_pengiriman = id_pengiriman
        self._id_pelanggan = id_pelanggan
        self._waktu_buat = waktu_buat
        self._paket = paket
        self._armada = armada
        self._id_asal = id_asal
        self._id_tujuan = id_tujuan
        self._hasil_rute = hasil_rute
        self._total_ongkir = self.hitung_total_ongkir()

    @property
    def id_pengiriman(self) -> str:
        return self._id_pengiriman

    @property
    def id_pelanggan(self) -> str:
        return self._id_pelanggan

    @property
    def paket(self) -> Paket:
        return self._paket

    @property
    def armada(self) -> Armada:
        return self._armada

    @property
    def hasil_rute(self) -> HasilRute:
        return self._hasil_rute

    @property
    def total_ongkir(self) -> float:
        return self._total_ongkir

    def hitung_total_ongkir(self) -> float:
        """Polimorfik: biaya dasar paket + biaya operasional armada."""
        return (self._paket.hitung_biaya_dasar()
                + self._armada.hitung_biaya_operasional(self._hasil_rute.total_jarak_km))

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
