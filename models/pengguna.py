"""Hierarki pengguna 2 level: AdminLogistik dan Pelanggan.

Penanggung jawab: Sebastian.
"""
from abc import ABC, abstractmethod

from exceptions import InputTidakValidError


class Pengguna(ABC):
    """Kelas abstrak pengguna sistem."""

    KELAS_PENGGUNA: dict[str, type["Pengguna"]] = {}

    def __init__(self, id_pengguna: str, username: str, password: str, nama_lengkap: str):
        id_bersih = str(id_pengguna).strip() if id_pengguna is not None else ""
        user_bersih = str(username).strip().lower() if username is not None else ""
        nama_bersih = str(nama_lengkap).strip() if nama_lengkap is not None else ""
        if not id_bersih:
            raise InputTidakValidError("ID pengguna wajib diisi.")
        if not user_bersih or any(c.isspace() for c in user_bersih):
            raise InputTidakValidError("Username wajib diisi dan tidak boleh mengandung spasi.")
        if not password:
            raise InputTidakValidError("Password wajib diisi.")
        if not nama_bersih:
            raise InputTidakValidError("Nama lengkap wajib diisi.")
        self._id_pengguna = id_bersih
        self._username = user_bersih
        self._password = password
        self._nama_lengkap = nama_bersih

    @classmethod
    def buat(cls, role: str, id_pengguna: str, username: str, password: str,
             nama_lengkap: str, info_tambahan: str) -> "Pengguna":
        """Factory pembuatan objek Pengguna berdasarkan role menggunakan registry."""
        kelas = cls.KELAS_PENGGUNA.get(role)
        if kelas is None:
            raise InputTidakValidError(f"Role '{role}' tidak dikenal.")
        return kelas.dari_info_tambahan(id_pengguna, username, password, nama_lengkap, info_tambahan)

    @classmethod
    @abstractmethod
    def dari_info_tambahan(cls, id_pengguna: str, username: str, password: str,
                           nama_lengkap: str, info_tambahan: str) -> "Pengguna":
        """Bangun objek pengguna spesifik peran dari kolom info_tambahan CSV."""

    # --- akses baca (enkapsulasi: tidak ada setter untuk password) ---
    @property
    def id_pengguna(self) -> str:
        return self._id_pengguna

    @property
    def username(self) -> str:
        return self._username

    @property
    def nama_lengkap(self) -> str:
        return self._nama_lengkap

    def verifikasi_password(self, pw: str) -> bool:
        return self._password == pw

    @abstractmethod
    def get_role(self) -> str:
        """Nama peran, dipakai sebagai kolom `role` di pengguna.csv."""

    @abstractmethod
    def get_hak_akses(self) -> list[str]:
        """Daftar izin yang dicek oleh ManajerLogistik.cek_akses()."""

    @abstractmethod
    def get_info_tambahan(self) -> str:
        """Isi kolom `info_tambahan` di pengguna.csv."""

    def to_dict(self) -> dict:
        return {
            "id_pengguna": self._id_pengguna,
            "username": self._username,
            "password": self._password,
            "nama_lengkap": self._nama_lengkap,
            "role": self.get_role(),
            "info_tambahan": self.get_info_tambahan(),
        }


class AdminLogistik(Pengguna):
    HAK_AKSES = [
        "simulasi_rute",
        "buat_pengiriman",
        "buat_pengiriman_atas_nama",
        "lacak_semua_resi",
        "perbarui_status",
        "kelola_peta",
        "atur_strategi",
        "cek_armada",
    ]

    def __init__(self, id_pengguna: str, username: str, password: str,
                 nama_lengkap: str, kode_admin: str):
        super().__init__(id_pengguna, username, password, nama_lengkap)
        kode_bersih = str(kode_admin).strip() if kode_admin is not None else ""
        if not kode_bersih:
            raise InputTidakValidError("Kode admin wajib diisi.")
        self._kode_admin = kode_bersih

    @classmethod
    def dari_info_tambahan(cls, id_pengguna: str, username: str, password: str,
                           nama_lengkap: str, info_tambahan: str) -> "AdminLogistik":
        return cls(id_pengguna, username, password, nama_lengkap, info_tambahan)

    def get_role(self) -> str:
        return "AdminLogistik"

    def get_hak_akses(self) -> list[str]:
        return list(self.HAK_AKSES)

    def get_info_tambahan(self) -> str:
        return self._kode_admin


class Pelanggan(Pengguna):
    HAK_AKSES = [
        "simulasi_rute",
        "buat_pengiriman",
        "lacak_resi_sendiri",
    ]

    def __init__(self, id_pengguna: str, username: str, password: str,
                 nama_lengkap: str, alamat: str, no_hp: str):
        super().__init__(id_pengguna, username, password, nama_lengkap)
        alamat_bersih = str(alamat).strip() if alamat is not None else ""
        hp_bersih = str(no_hp).strip() if no_hp is not None else ""
        if not alamat_bersih:
            raise InputTidakValidError("Alamat pelanggan wajib diisi.")
        if not hp_bersih or "|" in hp_bersih or not any(c.isdigit() for c in hp_bersih):
            raise InputTidakValidError("Nomor HP wajib diisi, mengandung angka, dan tanpa karakter '|'.")
        self._alamat = alamat_bersih
        self._no_hp = hp_bersih

    @property
    def alamat(self) -> str:
        return self._alamat

    @property
    def no_hp(self) -> str:
        return self._no_hp

    @classmethod
    def dari_info_tambahan(cls, id_pengguna: str, username: str, password: str,
                           nama_lengkap: str, info_tambahan: str) -> "Pelanggan":
        """Memakai rpartition('|') agar alamat yang berisi '|' tidak terpotong."""
        alamat, pemisah, no_hp = str(info_tambahan).rpartition("|")
        if not pemisah:
            raise InputTidakValidError("Format info_tambahan Pelanggan harus 'alamat | no_hp'.")
        return cls(id_pengguna, username, password, nama_lengkap, alamat.strip(), no_hp.strip())

    def get_role(self) -> str:
        return "Pelanggan"

    def get_hak_akses(self) -> list[str]:
        return list(self.HAK_AKSES)

    def get_info_tambahan(self) -> str:
        return f"{self._alamat} | {self._no_hp}"


Pengguna.KELAS_PENGGUNA = {
    "AdminLogistik": AdminLogistik,
    "Pelanggan": Pelanggan,
}
