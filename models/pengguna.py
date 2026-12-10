"""Hierarki pengguna 2 level: AdminLogistik dan Pelanggan.

Penanggung jawab: Alfredo.
"""
from abc import ABC, abstractmethod


class Pengguna(ABC):
    """Kelas abstrak pengguna sistem."""

    def __init__(self, id_pengguna: str, username: str, password: str, nama_lengkap: str):
        self._id_pengguna = id_pengguna
        self._username = username
        self._password = password
        self._nama_lengkap = nama_lengkap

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
        self._kode_admin = kode_admin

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
        self._alamat = alamat
        self._no_hp = no_hp

    def get_role(self) -> str:
        return "Pelanggan"

    def get_hak_akses(self) -> list[str]:
        return list(self.HAK_AKSES)

    def get_info_tambahan(self) -> str:
        return f"{self._alamat} | {self._no_hp}"
