"""Graf jaringan distribusi (adjacency list).

Penanggung jawab: Sebastian.
"""
import math

from exceptions import InputTidakValidError


def _konversi_angka_hingga(nilai: float, label: str) -> float:
    """Konversi ke float dan tolak bool, non-angka, NaN, atau Inf."""
    if isinstance(nilai, bool):
        raise InputTidakValidError(f"{label} harus berupa angka.")
    try:
        angka = float(nilai)
    except (TypeError, ValueError) as e:
        raise InputTidakValidError(f"{label} harus berupa angka.") from e
    if not math.isfinite(angka):
        raise InputTidakValidError(f"{label} harus berupa angka hingga (bukan NaN/Inf).")
    return angka


class Lokasi:
    TIPE_VALID = ("Gudang", "Hub", "Tujuan")

    def __init__(self, id_lokasi: str, nama_lokasi: str, tipe_lokasi: str):
        if not id_lokasi or not str(id_lokasi).strip() or not nama_lokasi or not str(nama_lokasi).strip():
            raise InputTidakValidError("ID lokasi dan nama lokasi wajib diisi.")
        if tipe_lokasi not in self.TIPE_VALID:
            raise InputTidakValidError(f"Tipe lokasi harus salah satu dari {self.TIPE_VALID}.")
        self._id_lokasi = str(id_lokasi).strip()
        self._nama_lokasi = str(nama_lokasi).strip()
        self._tipe_lokasi = tipe_lokasi

    @property
    def id_lokasi(self) -> str:
        return self._id_lokasi

    @property
    def nama_lokasi(self) -> str:
        return self._nama_lokasi

    @property
    def tipe_lokasi(self) -> str:
        return self._tipe_lokasi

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
        jarak = _konversi_angka_hingga(jarak_km, "Jarak jalur")
        waktu = _konversi_angka_hingga(waktu_menit, "Waktu jalur")
        macet = _konversi_angka_hingga(faktor_kemacetan, "Faktor kemacetan")
        if jarak <= 0 or waktu <= 0 or macet < 1.0:
            raise InputTidakValidError("Jarak/waktu harus > 0 dan faktor kemacetan >= 1.0.")
        if id_asal == id_tujuan:
            raise InputTidakValidError("Jalur tidak boleh menuju lokasi yang sama.")
        self._id_asal = id_asal
        self._id_tujuan = id_tujuan
        self._jarak_km = jarak
        self._waktu_menit = waktu
        self._faktor_kemacetan = macet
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

    @property
    def faktor_kemacetan(self) -> float:
        return self._faktor_kemacetan

    def hitung_bobot_waktu(self) -> float:
        """Waktu tempuh efektif = waktu normal x faktor kemacetan."""
        return self._waktu_menit * self._faktor_kemacetan

    def is_aktif(self) -> bool:
        return self._aktif

    def set_aktif(self, status: bool) -> None:
        self._aktif = bool(status)

    def set_faktor_kemacetan(self, faktor_baru: float) -> None:
        macet = _konversi_angka_hingga(faktor_baru, "Faktor kemacetan")
        if macet < 1.0:
            raise InputTidakValidError("Faktor kemacetan harus >= 1.0.")
        self._faktor_kemacetan = macet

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

    def hapus_lokasi(self, id_lokasi: str) -> None:
        """Digunakan untuk rollback jika penyimpanan peta gagal."""
        self._daftar_lokasi.pop(id_lokasi, None)
        self._daftar_jalur.pop(id_lokasi, None)

    def tambah_jalur(self, jalur: Jalur) -> None:
        # Mencegah dangling edge: kedua ujung wajib terdaftar.
        for id_lokasi in (jalur.id_asal, jalur.id_tujuan):
            if not self.ada_lokasi(id_lokasi):
                raise InputTidakValidError(f"Lokasi {id_lokasi} tidak ditemukan.")
        if self._cari_jalur(jalur.id_asal, jalur.id_tujuan) is not None:
            raise InputTidakValidError(f"Jalur {jalur.id_asal}->{jalur.id_tujuan} sudah ada.")
        self._daftar_jalur[jalur.id_asal].append(jalur)

    def hapus_jalur(self, id_asal: str, id_tujuan: str) -> None:
        """Digunakan untuk rollback jika penyimpanan peta gagal."""
        if id_asal in self._daftar_jalur:
            self._daftar_jalur[id_asal] = [
                j for j in self._daftar_jalur[id_asal] if j.id_tujuan != id_tujuan
            ]

    def ubah_status_jalur(self, id_asal: str, id_tujuan: str, aktif: bool) -> None:
        jalur = self._cari_jalur(id_asal, id_tujuan)
        if jalur is None:
            raise InputTidakValidError(f"Jalur {id_asal}->{id_tujuan} tidak ditemukan.")
        jalur.set_aktif(aktif)

    def ubah_faktor_kemacetan(self, id_asal: str, id_tujuan: str, faktor_baru: float) -> None:
        jalur = self._cari_jalur(id_asal, id_tujuan)
        if jalur is None:
            raise InputTidakValidError(f"Jalur {id_asal}->{id_tujuan} tidak ditemukan.")
        jalur.set_faktor_kemacetan(faktor_baru)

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
