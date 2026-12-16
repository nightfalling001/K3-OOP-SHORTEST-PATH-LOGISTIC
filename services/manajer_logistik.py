"""Orkestrasi proses bisnis + otorisasi 2 aktor.

Penanggung jawab: Alfredo.
"""
from datetime import datetime

from exceptions import (AksesDitolakError, ArmadaTidakSesuaiError, AutentikasiGagalError,
                        InputTidakValidError, MuatanPenuhError)
from models.armada import Armada
from models.paket import Paket
from models.pengguna import Pelanggan, Pengguna
from models.pengiriman import Pengiriman
from routing.graf import Jalur, Lokasi, PetaLogistik
from routing.hasil_rute import HasilRute
from routing.strategi_rute import DijkstraJarak, StrategiRute
from storage.penyimpanan import PenyimpananData


class ManajerLogistik:
    """Satu-satunya pintu masuk CLI ke logika bisnis."""

    def __init__(self, penyimpanan: PenyimpananData, strategi_rute: StrategiRute | None = None):
        self._penyimpanan = penyimpanan
        self._daftar_pengguna: dict[str, Pengguna] = penyimpanan.muat_pengguna()
        self._peta: PetaLogistik = penyimpanan.muat_peta()
        self._daftar_armada: list[Armada] = penyimpanan.muat_armada()
        self._daftar_pengiriman: dict[str, Pengiriman] = penyimpanan.muat_pengiriman(self._daftar_armada)
        self._strategi_rute: StrategiRute = strategi_rute or DijkstraJarak()
        self._pengguna_aktif: Pengguna | None = None
        self.peringatan_data = penyimpanan.validasi_referensi(
            self._daftar_pengguna, self._peta, self._daftar_pengiriman, self._daftar_armada)

    # ========================================================= autentikasi
    def login(self, username: str, password: str) -> Pengguna:
        user_norm = str(username).strip().lower() if username is not None else ""
        pengguna = self._daftar_pengguna.get(user_norm)
        if pengguna is None or not pengguna.verifikasi_password(password):
            raise AutentikasiGagalError("Username atau password salah.")
        self._pengguna_aktif = pengguna
        return pengguna

    def logout(self) -> None:
        self._pengguna_aktif = None

    def daftar_pelanggan(self, username: str, password: str, nama_lengkap: str,
                         alamat: str, no_hp: str) -> Pelanggan:
        user_norm = str(username).strip().lower() if username is not None else ""
        if not user_norm or not password:
            raise InputTidakValidError("Username dan password wajib diisi.")
        if user_norm in self._daftar_pengguna:
            raise AutentikasiGagalError(f"Username '{user_norm}' sudah digunakan.")
        id_baru = self._buat_id_pelanggan()
        pelanggan = Pelanggan(id_baru, user_norm, password, nama_lengkap, alamat, no_hp)
        self._daftar_pengguna[user_norm] = pelanggan
        try:
            self._penyimpanan.simpan_pengguna(self._daftar_pengguna)
        except Exception:
            self._daftar_pengguna.pop(user_norm, None)
            raise
        return pelanggan

    def get_pengguna_aktif(self) -> Pengguna | None:
        return self._pengguna_aktif

    def cek_akses(self, izin: str) -> None:
        """Polimorfik: tidak memeriksa tipe kelas, cukup daftar hak akses."""
        if self._pengguna_aktif is None:
            raise AksesDitolakError("Silakan login terlebih dahulu.")
        if izin not in self._pengguna_aktif.get_hak_akses():
            raise AksesDitolakError(f"Peran {self._pengguna_aktif.get_role()} tidak memiliki izin '{izin}'.")

    # =========================================== proses 1: rute & pesanan
    def atur_strategi_rute(self, strategi: StrategiRute) -> None:
        self.cek_akses("atur_strategi")
        self._strategi_rute = strategi

    def get_nama_strategi(self) -> str:
        return self._strategi_rute.get_nama()

    def simulasi_rute_ongkir(self, jenis_paket: str, berat_kg: float, id_asal: str,
                             id_tujuan: str) -> tuple[HasilRute, Armada, float]:
        """Hitung rute + ongkir TANPA mengubah armada maupun transaksi."""
        self.cek_akses("simulasi_rute")
        paket = self._buat_paket(jenis_paket, berat_kg, "SIMULASI")
        hasil_rute = self._strategi_rute.cari_rute_terbaik(self._peta, id_asal, id_tujuan)
        armada = self._pilih_armada_tersedia(paket)
        ongkir = Pengiriman.hitung_ongkir(paket, armada, hasil_rute.total_jarak_km)
        return hasil_rute, armada, ongkir

    def buat_pengiriman(self, jenis_paket: str, berat_kg: float, id_asal: str, id_tujuan: str,
                        id_pelanggan: str | None = None) -> Pengiriman:
        self.cek_akses("buat_pengiriman")
        id_pemilik = self._tentukan_pemilik(id_pelanggan)
        nomor_resi = self._buat_nomor_resi()
        id_pengiriman = self._buat_id_pengiriman()
        paket = self._buat_paket(jenis_paket, berat_kg, nomor_resi)
        hasil_rute = self._strategi_rute.cari_rute_terbaik(self._peta, id_asal, id_tujuan)
        armada = self._pilih_armada_tersedia(paket)

        armada.muat_paket(paket)
        armada_tersimpan = False
        try:
            pengiriman = Pengiriman(
                id_pengiriman,
                id_pemilik,
                datetime.now().isoformat(timespec="seconds"),
                paket,
                armada,
                id_asal,
                id_tujuan,
                hasil_rute,
            )
            self._daftar_pengiriman[nomor_resi] = pengiriman
            self._penyimpanan.simpan_armada(self._daftar_armada)
            armada_tersimpan = True
            self._penyimpanan.simpan_pengiriman(self._daftar_pengiriman)
            return pengiriman
        except Exception:
            armada.lepaskan_muatan(paket.berat_kg)
            self._daftar_pengiriman.pop(nomor_resi, None)
            if armada_tersimpan:
                try:
                    self._penyimpanan.simpan_armada(self._daftar_armada)
                except Exception:
                    pass
            raise

    def pilih_armada_tersedia(self, paket: Paket) -> Armada:
        """Antarmuka publik pemilihan armada (dijaga otorisasi simulasi_rute)."""
        self.cek_akses("simulasi_rute")
        return self._pilih_armada_tersedia(paket)

    # ==================================== proses 2: lacak & perbarui status
    def lacak_resi(self, nomor_resi: str) -> Pengiriman:
        if self._pengguna_aktif is None:
            raise AksesDitolakError("Silakan login terlebih dahulu.")
        pengiriman = self._daftar_pengiriman.get(nomor_resi)
        if pengiriman is None:
            raise InputTidakValidError(f"Resi {nomor_resi} tidak ditemukan.")
        if self._boleh_lihat(pengiriman):
            return pengiriman
        raise AksesDitolakError("Anda tidak berhak melihat resi milik akun lain.")

    def lihat_riwayat(self) -> list[Pengiriman]:
        if self._pengguna_aktif is None:
            raise AksesDitolakError("Silakan login terlebih dahulu.")
        return [p for p in self._daftar_pengiriman.values() if self._boleh_lihat(p)]

    def perbarui_status_pengiriman(self, nomor_resi: str, status_baru: str) -> Pengiriman:
        self.cek_akses("perbarui_status")
        pengiriman = self.lacak_resi(nomor_resi)
        status_lama = pengiriman.paket.status
        pengiriman.perbarui_status(status_baru)

        muatan_dilepas = False
        armada_tersimpan = False
        try:
            if pengiriman.is_selesai():  # pelepasan kapasitas tepat satu kali
                pengiriman.armada.lepaskan_muatan(pengiriman.paket.berat_kg)
                muatan_dilepas = True
                self._penyimpanan.simpan_armada(self._daftar_armada)
                armada_tersimpan = True
            self._penyimpanan.simpan_pengiriman(self._daftar_pengiriman)
            return pengiriman
        except Exception:
            pengiriman.paket.kembalikan_status(status_lama)
            if muatan_dilepas:
                pengiriman.armada.muat_paket(pengiriman.paket)
                if armada_tersimpan:
                    try:
                        self._penyimpanan.simpan_armada(self._daftar_armada)
                    except Exception:
                        pass
            raise

    # ======================================== proses 3: kelola peta & armada
    def tambah_lokasi(self, id_lokasi: str, nama_lokasi: str, tipe_lokasi: str) -> None:
        self.cek_akses("kelola_peta")
        lokasi = Lokasi(id_lokasi, nama_lokasi, tipe_lokasi)
        self._peta.tambah_lokasi(lokasi)
        try:
            self._penyimpanan.simpan_peta(self._peta)
        except Exception:
            self._peta.hapus_lokasi(lokasi.id_lokasi)
            raise

    def tambah_jalur(self, id_asal: str, id_tujuan: str, jarak_km: float,
                     waktu_menit: float, faktor_kemacetan: float = 1.0) -> None:
        self.cek_akses("kelola_peta")
        jalur = Jalur(id_asal, id_tujuan, jarak_km, waktu_menit, faktor_kemacetan)
        self._peta.tambah_jalur(jalur)
        try:
            self._penyimpanan.simpan_peta(self._peta)
        except Exception:
            self._peta.hapus_jalur(jalur.id_asal, jalur.id_tujuan)
            raise

    def ubah_status_jalur(self, id_asal: str, id_tujuan: str, aktif: bool) -> None:
        self.cek_akses("kelola_peta")
        jalur_lama = next((j for j in self._peta.ambil_jalur_tetangga(id_asal)
                           if j.id_tujuan == id_tujuan), None)
        status_sebelum = jalur_lama.is_aktif() if jalur_lama is not None else None
        self._peta.ubah_status_jalur(id_asal, id_tujuan, aktif)
        try:
            self._penyimpanan.simpan_peta(self._peta)
        except Exception:
            if status_sebelum is not None:
                self._peta.ubah_status_jalur(id_asal, id_tujuan, status_sebelum)
            raise

    def ubah_faktor_kemacetan(self, id_asal: str, id_tujuan: str, faktor_baru: float) -> None:
        self.cek_akses("kelola_peta")
        jalur_lama = next((j for j in self._peta.ambil_jalur_tetangga(id_asal)
                           if j.id_tujuan == id_tujuan), None)
        faktor_sebelum = jalur_lama.faktor_kemacetan if jalur_lama is not None else None
        self._peta.ubah_faktor_kemacetan(id_asal, id_tujuan, faktor_baru)
        try:
            self._penyimpanan.simpan_peta(self._peta)
        except Exception:
            if faktor_sebelum is not None:
                self._peta.ubah_faktor_kemacetan(id_asal, id_tujuan, faktor_sebelum)
            raise

    def lihat_peta(self) -> PetaLogistik:
        if self._pengguna_aktif is None:
            raise AksesDitolakError("Silakan login terlebih dahulu.")
        return self._peta

    def lihat_armada(self) -> list[Armada]:
        self.cek_akses("cek_armada")
        return list(self._daftar_armada)

    # ============================================================= helper
    def _pilih_armada_tersedia(self, paket: Paket) -> Armada:
        """Pilih armada termurah (biaya_per_km) yang sesuai jenis & kapasitas."""
        sesuai = [a for a in self._daftar_armada
                  if a.bisa_angkut_fragile() or not paket.is_fragile()]
        if not sesuai:
            raise ArmadaTidakSesuaiError("Tidak ada armada tertutup untuk paket fragile.")
        cukup = [a for a in sesuai if a.bisa_memuat(paket)]
        if not cukup:
            raise MuatanPenuhError(f"Tidak ada armada dengan sisa kapasitas >= {paket.berat_kg} kg.")
        return min(cukup, key=lambda a: a.biaya_per_km)

    def _tentukan_pemilik(self, id_pelanggan: str | None) -> str:
        """Pelanggan memesan untuk dirinya; Admin wajib menyebut id Pelanggan."""
        aktif = self._pengguna_aktif
        if aktif is None:
            raise AksesDitolakError("Silakan login terlebih dahulu.")
        if "buat_pengiriman_atas_nama" not in aktif.get_hak_akses():
            return aktif.id_pengguna
        if not any(p.id_pengguna == id_pelanggan and p.get_role() == "Pelanggan"
                   for p in self._daftar_pengguna.values()):
            raise InputTidakValidError(f"Pelanggan dengan id '{id_pelanggan}' tidak ditemukan.")
        return id_pelanggan

    def _boleh_lihat(self, pengiriman: Pengiriman) -> bool:
        akses = self._pengguna_aktif.get_hak_akses() if self._pengguna_aktif else []
        if "lacak_semua_resi" in akses:
            return True
        return "lacak_resi_sendiri" in akses and pengiriman.milik(self._pengguna_aktif.id_pengguna)

    @staticmethod
    def _buat_paket(jenis_paket: str, berat_kg: float, nomor_resi: str) -> Paket:
        return Paket.buat(jenis_paket, nomor_resi, berat_kg)

    def _buat_id_pelanggan(self) -> str:
        nomor = [int(p.id_pengguna[4:]) for p in self._daftar_pengguna.values()
                 if p.id_pengguna.startswith("PLG-") and p.id_pengguna[4:].isdigit()]
        return f"PLG-{max(nomor, default=0) + 1:02d}"

    def _buat_nomor_resi(self) -> str:
        nomor = [int(r[5:]) for r in self._daftar_pengiriman
                 if r.startswith("RESI-") and r[5:].isdigit()]
        return f"RESI-{max(nomor, default=0) + 1:03d}"

    def _buat_id_pengiriman(self) -> str:
        tanggal = datetime.now().strftime("%Y%m%d")
        awalan = f"KRM-{tanggal}-"
        nomor = [int(p.id_pengiriman[len(awalan):]) for p in self._daftar_pengiriman.values()
                 if p.id_pengiriman.startswith(awalan) and p.id_pengiriman[len(awalan):].isdigit()]
        return f"{awalan}{max(nomor, default=0) + 1:03d}"
