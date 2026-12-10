"""Graf jaringan distribusi (adjacency list).

Penanggung jawab: Sebastian.
"""
from exceptions import InputTidakValidError


class Lokasi:
    TIPE_VALID = ("Gudang", "Hub", "Tujuan")

    def __init__(self, id_lokasi: str, nama_lokasi: str, tipe_lokasi: str):
        if tipe_lokasi not in self.TIPE_VALID:
            raise InputTidakValidError(f"Tipe lokasi harus salah satu dari {self.TIPE_VALID}.")
        self._id_lokasi = id_lokasi
        self._nama_lokasi = nama_lokasi
        self._tipe_lokasi = tipe_lokasi

    @property
    def id_lokasi(self) -> str:
        return self._id_lokasi

    @property
    def nama_lokasi(self) -> str:
        return self._nama_lokasi

    def to_dict(self) -> dict:
        return {
            "id_lokasi": self._id_lokasi,
            "nama_lokasi": self._nama_lokasi,
            "tipe_lokasi": self._tipe_lokasi,
        }


class Jalur:
    """Ruas jalan berarah dari id_asal ke id_tujuan."""

    def __init__(self, id_asal: str, id_tujuan: str, jarak_km: float, waktu_menit: float,
                 faktor_kemacetan: float = 1.0, aktif: bool = True):
        if jarak_km <= 0 or waktu_menit <= 0 or faktor_kemacetan < 1.0:
            raise InputTidakValidError("Jarak/waktu harus > 0 dan faktor kemacetan >= 1.0.")
        if id_asal == id_tujuan:
            raise InputTidakValidError("Jalur tidak boleh menuju lokasi yang sama.")
        self._id_asal = id_asal
        self._id_tujuan = id_tujuan
        self._jarak_km = float(jarak_km)
        self._waktu_menit = float(waktu_menit)
        self._faktor_kemacetan = float(faktor_kemacetan)
        self._aktif = bool(aktif)

    @property
    def id_asal(self) -> str:
        return self._id_asal

    @property
    def id_tujuan(self) -> str:
        return self._id_tujuan

    @property
    def jarak_km(self) -> float:
        return self._jarak_km

    def hitung_bobot_waktu(self) -> float:
        """Waktu tempuh efektif = waktu normal x faktor kemacetan."""
        return self._waktu_menit * self._faktor_kemacetan

    def is_aktif(self) -> bool:
        return self._aktif

    def set_aktif(self, status: bool) -> None:
        self._aktif = bool(status)

    def to_dict(self) -> dict:
        return {
            "id_asal": self._id_asal,
            "id_tujuan": self._id_tujuan,
            "jarak_km": self._jarak_km,
            "waktu_menit": self._waktu_menit,
            "faktor_kemacetan": self._faktor_kemacetan,
            "aktif": self._aktif,
        }


class PetaLogistik:
    """Komposisi Lokasi dan Jalur dalam adjacency list dict[str, list[Jalur]]."""

    def __init__(self):
        self._daftar_lokasi: dict[str, Lokasi] = {}
        self._daftar_jalur: dict[str, list[Jalur]] = {}

    def tambah_lokasi(self, lokasi: Lokasi) -> None:
        if lokasi.id_lokasi in self._daftar_lokasi:
            raise InputTidakValidError(f"Lokasi {lokasi.id_lokasi} sudah terdaftar.")
        self._daftar_lokasi[lokasi.id_lokasi] = lokasi
        self._daftar_jalur[lokasi.id_lokasi] = []

    def tambah_jalur(self, jalur: Jalur) -> None:
        # Mencegah dangling edge: kedua ujung wajib terdaftar.
        for id_lokasi in (jalur.id_asal, jalur.id_tujuan):
            if not self.ada_lokasi(id_lokasi):
                raise InputTidakValidError(f"Lokasi {id_lokasi} tidak ditemukan.")
        if self._cari_jalur(jalur.id_asal, jalur.id_tujuan) is not None:
            raise InputTidakValidError(f"Jalur {jalur.id_asal}->{jalur.id_tujuan} sudah ada.")
        self._daftar_jalur[jalur.id_asal].append(jalur)

    def ubah_status_jalur(self, id_asal: str, id_tujuan: str, aktif: bool) -> None:
        jalur = self._cari_jalur(id_asal, id_tujuan)
        if jalur is None:
            raise InputTidakValidError(f"Jalur {id_asal}->{id_tujuan} tidak ditemukan.")
        jalur.set_aktif(aktif)

    def ambil_jalur_tetangga(self, id_lokasi: str) -> list[Jalur]:
        return list(self._daftar_jalur.get(id_lokasi, []))

    def ada_lokasi(self, id_lokasi: str) -> bool:
        return id_lokasi in self._daftar_lokasi

    def get_lokasi(self, id_lokasi: str) -> Lokasi:
        if not self.ada_lokasi(id_lokasi):
            raise InputTidakValidError(f"Lokasi {id_lokasi} tidak ditemukan.")
        return self._daftar_lokasi[id_lokasi]

    def semua_lokasi(self) -> list[Lokasi]:
        return list(self._daftar_lokasi.values())

    def semua_jalur(self) -> list[Jalur]:
        return [j for daftar in self._daftar_jalur.values() for j in daftar]

    def to_dict(self) -> dict:
        return {
            "lokasi": [l.to_dict() for l in self.semua_lokasi()],
            "jalur": [j.to_dict() for j in self.semua_jalur()],
        }

    def _cari_jalur(self, id_asal: str, id_tujuan: str) -> Jalur | None:
        for jalur in self._daftar_jalur.get(id_asal, []):
            if jalur.id_tujuan == id_tujuan:
                return jalur
        return None
