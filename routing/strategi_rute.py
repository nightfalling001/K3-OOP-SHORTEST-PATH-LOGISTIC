"""Strategy Pattern pencarian rute + Template Method Dijkstra.

Penanggung jawab: Sebastian.

StrategiRute      : antarmuka (kontrak cari_rute_terbaik)
DijkstraDasar     : implementasi Dijkstra + min-heap, bobot abstrak
DijkstraJarak     : bobot = jarak_km
DijkstraWaktu     : bobot = waktu_menit x faktor_kemacetan
"""
import heapq
from abc import ABC, abstractmethod

from exceptions import InputTidakValidError, RuteTidakDitemukanError
from routing.graf import Jalur, PetaLogistik
from routing.hasil_rute import HasilRute


class StrategiRute(ABC):
    """Antarmuka strategi pencarian rute (dapat ditukar saat runtime)."""

    @abstractmethod
    def cari_rute_terbaik(self, peta: PetaLogistik, id_asal: str, id_tujuan: str) -> HasilRute:
        """Kembalikan HasilRute atau lempar RuteTidakDitemukanError."""

    @abstractmethod
    def get_nama(self) -> str:
        """Nama strategi yang dicatat di HasilRute."""


class DijkstraDasar(StrategiRute, ABC):
    """Dijkstra single-source dengan min-heap, O((V + E) log V)."""

    def cari_rute_terbaik(self, peta: PetaLogistik, id_asal: str, id_tujuan: str) -> HasilRute:
        if not peta.ada_lokasi(id_asal) or not peta.ada_lokasi(id_tujuan):
            raise InputTidakValidError("Lokasi asal/tujuan tidak ditemukan.")
        if id_asal == id_tujuan:
            raise InputTidakValidError("Lokasi asal tidak boleh sama dengan tujuan.")

        bobot_min: dict[str, float] = {id_asal: 0.0}
        sebelumnya: dict[str, Jalur] = {}
        antrian: list[tuple[float, str]] = [(0.0, id_asal)]
        dikunjungi: set[str] = set()

        while antrian:
            bobot, simpul = heapq.heappop(antrian)
            if simpul in dikunjungi:
                continue
            dikunjungi.add(simpul)
            if simpul == id_tujuan:
                break
            for jalur in peta.ambil_jalur_tetangga(simpul):
                if not jalur.is_aktif():  # aturan: jalur tertutup dilewati
                    continue
                bobot_baru = bobot + self._hitung_bobot(jalur)
                if bobot_baru < bobot_min.get(jalur.id_tujuan, float("inf")):
                    bobot_min[jalur.id_tujuan] = bobot_baru
                    sebelumnya[jalur.id_tujuan] = jalur
                    heapq.heappush(antrian, (bobot_baru, jalur.id_tujuan))

        if id_tujuan not in dikunjungi:
            raise RuteTidakDitemukanError(
                f"Tidak ada rute aktif dari {id_asal} ke {id_tujuan}."
            )
        return self._bangun_hasil(sebelumnya, id_asal, id_tujuan)

    @abstractmethod
    def _hitung_bobot(self, jalur: Jalur) -> float:
        """Bobot satu ruas jalan menurut strategi turunan."""

    def _bangun_hasil(self, sebelumnya: dict[str, Jalur], id_asal: str, id_tujuan: str) -> HasilRute:
        lintasan: list[Jalur] = []
        simpul = id_tujuan
        while simpul != id_asal:
            jalur = sebelumnya[simpul]
            lintasan.append(jalur)
            simpul = jalur.id_asal
        lintasan.reverse()
        urutan = [id_asal] + [j.id_tujuan for j in lintasan]
        total_jarak = sum(j.jarak_km for j in lintasan)
        total_waktu = sum(j.hitung_bobot_waktu() for j in lintasan)
        return HasilRute(self.get_nama(), urutan, total_jarak, total_waktu)


class DijkstraJarak(DijkstraDasar):
    def _hitung_bobot(self, jalur: Jalur) -> float:
        return jalur.jarak_km

    def get_nama(self) -> str:
        return "DijkstraJarak"


class DijkstraWaktu(DijkstraDasar):
    def _hitung_bobot(self, jalur: Jalur) -> float:
        return jalur.hitung_bobot_waktu()

    def get_nama(self) -> str:
        return "DijkstraWaktu"
