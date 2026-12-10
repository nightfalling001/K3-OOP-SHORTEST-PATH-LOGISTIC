"""Custom exception untuk Sistem Manajemen Logistik.

Seluruh exception khusus diturunkan dari LogistikError agar lapisan CLI
cukup menangkap satu tipe dasar tanpa menghentikan program.
"""


class LogistikError(Exception):
    """Kelas dasar semua kesalahan domain logistik."""


class AutentikasiGagalError(LogistikError):
    """Username/password salah atau username duplikat saat registrasi."""


class AksesDitolakError(LogistikError):
    """Pengguna aktif tidak memiliki izin, atau mengakses resi milik akun lain."""


class InputTidakValidError(LogistikError):
    """Berat <= 0, asal sama dengan tujuan, lokasi/resi tidak ditemukan, dsb."""


class MuatanPenuhError(LogistikError):
    """Tidak ada armada yang sisa kapasitasnya cukup."""


class ArmadaTidakSesuaiError(LogistikError):
    """Paket fragile tetapi tidak ada armada yang boleh mengangkut fragile."""


class RuteTidakDitemukanError(LogistikError):
    """Graf terputus atau seluruh jalur menuju tujuan ditutup."""
