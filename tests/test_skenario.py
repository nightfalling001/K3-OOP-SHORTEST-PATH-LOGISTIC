"""Uji skenario demonstrasi & integritas.  Jalankan:  python3 -m unittest discover -s tests -v"""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import AplikasiCLI, HIJAU, TEBAL, cetak_kotak, input_float, warnai  # noqa: E402
from exceptions import (AksesDitolakError, ArmadaTidakSesuaiError, AutentikasiGagalError,  # noqa: E402
                        InputTidakValidError, MuatanPenuhError, RuteTidakDitemukanError)
from models.armada import MotorKurir  # noqa: E402
from models.paket import PaketFragile, PaketReguler  # noqa: E402
from routing.graf import Jalur  # noqa: E402
from routing.hasil_rute import HasilRute  # noqa: E402
from routing.strategi_rute import DijkstraWaktu  # noqa: E402
from services.manajer_logistik import ManajerLogistik  # noqa: E402
from storage.penyimpanan import PenyimpananData  # noqa: E402

# Fixture terpisah dari folder data/ live agar modifikasi lewat CLI tidak merusak unit test.
DATA_ASLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "data_awal")


class TestSkenario(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        shutil.copytree(DATA_ASLI, self.folder, dirs_exist_ok=True)
        self.m = ManajerLogistik(PenyimpananData(self.folder))

    def tearDown(self):
        shutil.rmtree(self.folder)

    def buka_ulang(self) -> ManajerLogistik:
        return ManajerLogistik(PenyimpananData(self.folder))

    # ---------------------------------------------------- autentikasi
    def test_login_dua_peran(self):
        self.assertEqual(self.m.login("admin1", "admin123").get_role(), "AdminLogistik")
        self.assertEqual(self.m.login("andi99", "pelanggan123").get_role(), "Pelanggan")
        with self.assertRaises(AutentikasiGagalError):
            self.m.login("andi99", "salah")

    def test_registrasi_permanen_dan_duplikat(self):
        p = self.m.daftar_pelanggan("budi", "pw", "Budi", "Jl. A", "0812")
        self.assertEqual(p.id_pengguna, "PLG-03")
        with self.assertRaises(AutentikasiGagalError):
            self.m.daftar_pelanggan("budi", "pw", "Budi", "Jl. A", "0812")
        self.assertEqual(self.buka_ulang().login("budi", "pw").id_pengguna, "PLG-03")

    def test_normalisasi_username_dan_alamat_berisi_pipe(self):
        alamat_pipe = "Jl. Merdeka | Blok B | No. 17"
        p = self.m.daftar_pelanggan("Budi_S", "pw123", "Budi Santoso", alamat_pipe, "0812-3456-789")
        self.assertEqual(p.username, "budi_s")
        with self.assertRaises(AutentikasiGagalError):
            self.m.daftar_pelanggan("BUDI_S", "pw999", "Budi Lain", "Jl. B", "0813")
        for isian_buruk in [
            ("user_ok", "pw", "", "Jl. A", "0812"),
            ("user_ok", "pw", "Nama", "", "0812"),
            ("user_ok", "pw", "Nama", "Jl. A", ""),
            ("user_ok", "pw", "Nama", "Jl. A", "0812|99"),
        ]:
            with self.subTest(isian=isian_buruk), self.assertRaises(InputTidakValidError):
                self.m.daftar_pelanggan(*isian_buruk)

        m2 = self.buka_ulang()
        akun = m2.login("BUDI_S", "pw123")
        self.assertEqual(akun.alamat, alamat_pipe)
        self.assertEqual(akun.no_hp, "0812-3456-789")

    # ------------------------------------------------------ otorisasi
    def test_pelanggan_ditolak_menu_admin(self):
        self.m.login("andi99", "pelanggan123")
        with self.assertRaises(AksesDitolakError):
            self.m.ubah_status_jalur("G1", "H1", False)
        with self.assertRaises(AksesDitolakError):
            self.m.perbarui_status_pengiriman("RESI-001", "Terkirim")
        with self.assertRaises(AksesDitolakError):
            self.m.atur_strategi_rute(DijkstraWaktu())

    def test_otorisasi_menyeluruh_sebelum_login_dan_antar_peran(self):
        paket_uji = PaketReguler("UJI", 1.0)
        operasi_wajib_login = [
            ("simulasi_rute_ongkir", lambda: self.m.simulasi_rute_ongkir("PaketReguler", 1, "G1", "T1")),
            ("buat_pengiriman", lambda: self.m.buat_pengiriman("PaketReguler", 1, "G1", "T1")),
            ("pilih_armada_tersedia", lambda: self.m.pilih_armada_tersedia(paket_uji)),
            ("lacak_resi", lambda: self.m.lacak_resi("RESI-001")),
            ("lihat_riwayat", lambda: self.m.lihat_riwayat()),
            ("perbarui_status", lambda: self.m.perbarui_status_pengiriman("RESI-001", "Terkirim")),
            ("tambah_lokasi", lambda: self.m.tambah_lokasi("T9", "Tujuan 9", "Tujuan")),
            ("tambah_jalur", lambda: self.m.tambah_jalur("G1", "T1", 5.0, 10.0)),
            ("ubah_status_jalur", lambda: self.m.ubah_status_jalur("G1", "H1", False)),
            ("ubah_faktor_kemacetan", lambda: self.m.ubah_faktor_kemacetan("G1", "H1", 1.5)),
            ("atur_strategi_rute", lambda: self.m.atur_strategi_rute(DijkstraWaktu())),
            ("lihat_peta", lambda: self.m.lihat_peta()),
            ("lihat_armada", lambda: self.m.lihat_armada()),
        ]
        for nama, aksi in operasi_wajib_login:
            with self.subTest(kondisi="sebelum_login", operasi=nama):
                with self.assertRaises(AksesDitolakError):
                    aksi()

        self.m.login("andi99", "pelanggan123")
        operasi_khusus_admin = [
            ("perbarui_status", lambda: self.m.perbarui_status_pengiriman("RESI-001", "Terkirim")),
            ("tambah_lokasi", lambda: self.m.tambah_lokasi("T9", "Tujuan 9", "Tujuan")),
            ("tambah_jalur", lambda: self.m.tambah_jalur("G1", "T1", 5.0, 10.0)),
            ("ubah_status_jalur", lambda: self.m.ubah_status_jalur("G1", "H1", False)),
            ("ubah_faktor_kemacetan", lambda: self.m.ubah_faktor_kemacetan("G1", "H1", 1.5)),
            ("atur_strategi_rute", lambda: self.m.atur_strategi_rute(DijkstraWaktu())),
            ("lihat_armada", lambda: self.m.lihat_armada()),
        ]
        for nama, aksi in operasi_khusus_admin:
            with self.subTest(kondisi="pelanggan_ke_admin", operasi=nama):
                with self.assertRaises(AksesDitolakError):
                    aksi()

    def test_isolasi_resi_pelanggan(self):
        self.m.login("siti_r", "rahasia456")
        with self.assertRaises(AksesDitolakError):
            self.m.lacak_resi("RESI-001")  # milik PLG-01
        self.assertEqual(self.m.lihat_riwayat(), [])
        self.m.login("andi99", "pelanggan123")
        self.assertEqual(self.m.lacak_resi("RESI-001").id_pelanggan, "PLG-01")

    # ---------------------------------------------------- proses 1
    def test_simulasi_tidak_mengubah_data(self):
        with open(os.path.join(self.folder, "armada.csv"), encoding="utf-8") as f:
            armada_awal = f.read()
        self.m.login("andi99", "pelanggan123")
        rute, armada, ongkir = self.m.simulasi_rute_ongkir("PaketReguler", 5, "G1", "T1")
        self.assertEqual(rute.urutan_lokasi, ["G1", "H2", "T1"])  # DijkstraJarak: 9 km
        self.assertEqual(armada.id_armada, "ARM-01")
        self.assertAlmostEqual(ongkir, 5 * 2500 + 9.0 * 1500)
        self.assertEqual(len(self.m.lihat_riwayat()), 1)
        with open(os.path.join(self.folder, "armada.csv"), encoding="utf-8") as f:
            self.assertEqual(f.read(), armada_awal)

    def test_strategi_waktu_dan_contoh_ongkir_laporan(self):
        self.m.login("admin1", "admin123")
        self.m.atur_strategi_rute(DijkstraWaktu())
        p = self.m.buat_pengiriman("PaketFragile", 8.5, "G1", "T1", "PLG-01")
        self.assertEqual(p.hasil_rute.urutan_lokasi, ["G1", "H1", "T1"])
        self.assertEqual(p.hasil_rute.total_waktu_menit, 28.0)
        self.assertEqual(p.armada.id_armada, "ARM-02")  # fragile -> bukan MotorKurir
        self.assertEqual(p.total_ongkir, 72750.0)       # sama dengan contoh pengiriman.json

    def test_admin_wajib_pelanggan_valid(self):
        self.m.login("admin1", "admin123")
        with self.assertRaises(InputTidakValidError):
            self.m.buat_pengiriman("PaketReguler", 2, "G1", "T1", "ADM-01")

    def test_input_tidak_valid(self):
        self.m.login("andi99", "pelanggan123")
        for args in [("PaketReguler", 0, "G1", "T1"), ("PaketReguler", 2, "G1", "G1"),
                     ("PaketReguler", 2, "G1", "XX"), ("PaketKilat", 2, "G1", "T1")]:
            with self.assertRaises(InputTidakValidError):
                self.m.buat_pengiriman(*args)

    def test_tolak_nan_dan_inf(self):
        for buruk in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(nilai=buruk):
                with self.assertRaises(InputTidakValidError):
                    PaketReguler("R-1", buruk)
                with self.assertRaises(InputTidakValidError):
                    Jalur("G1", "H1", buruk, 10.0, 1.0)
                with self.assertRaises(InputTidakValidError):
                    Jalur("G1", "H1", 5.0, buruk, 1.0)
                with self.assertRaises(InputTidakValidError):
                    Jalur("G1", "H1", 5.0, 10.0, buruk)
                with self.assertRaises(InputTidakValidError):
                    MotorKurir("ARM-X", "BH 1", buruk)
                with self.assertRaises(InputTidakValidError):
                    MotorKurir("ARM-X", "BH 1", 1000.0, buruk, 0.0)
                with self.assertRaises(InputTidakValidError):
                    HasilRute("DijkstraJarak", ["G1", "T1"], buruk, 10.0)
        for teks_buruk in ("abc", "nan", "inf", "-inf", ""):
            with self.subTest(input_cli=teks_buruk):
                with patch("builtins.input", return_value=teks_buruk):
                    with self.assertRaises(InputTidakValidError):
                        input_float("Angka: ")

    def test_muatan_penuh(self):
        self.m.login("andi99", "pelanggan123")
        with self.assertRaises(MuatanPenuhError):
            self.m.buat_pengiriman("PaketReguler", 5000, "G1", "T1")

    def test_fragile_tidak_boleh_motor(self):
        motor = MotorKurir("X", "BH 1", 1000)
        self.assertFalse(motor.bisa_memuat(PaketFragile("R", 1)))
        with self.assertRaises(ArmadaTidakSesuaiError):
            motor.muat_paket(PaketFragile("R", 1))

    def test_fragile_saat_semua_armada_tertutup_penuh(self):
        self.m.login("andi99", "pelanggan123")
        # Isi penuh ARM-02 (sisa 491.5 kg) dan ARM-03 (sisa 2500 kg), sementara ARM-01 (Motor) masih kosong.
        self.m.buat_pengiriman("PaketFragile", 491.5, "G1", "T1")
        self.m.buat_pengiriman("PaketFragile", 2500.0, "G1", "T1")
        with self.assertRaises(MuatanPenuhError):
            self.m.buat_pengiriman("PaketFragile", 5.0, "G1", "T1")

    # ---------------------------------------- integritas: rollback, atomik, snapshot
    def test_rollback_buat_pengiriman_saat_simpan_gagal(self):
        self.m.login("admin1", "admin123")
        arm01 = {a.id_armada: a for a in self.m.lihat_armada()}["ARM-01"]
        muatan_awal = arm01.muatan_saat_ini_kg
        jumlah_awal = len(self.m.lihat_riwayat())

        self.m.login("andi99", "pelanggan123")
        with patch.object(PenyimpananData, "simpan_pengiriman", side_effect=OSError("Gagal tulis JSON")):
            with self.assertRaises(OSError):
                self.m.buat_pengiriman("PaketReguler", 5.0, "G1", "T1")

        self.assertEqual(arm01.muatan_saat_ini_kg, muatan_awal)
        self.assertEqual(len(self.m.lihat_riwayat()), jumlah_awal)
        m2 = self.buka_ulang()
        self.assertEqual(m2.peringatan_data, [])
        m2.login("admin1", "admin123")
        arm01_disk = {a.id_armada: a for a in m2.lihat_armada()}["ARM-01"]
        self.assertEqual(arm01_disk.muatan_saat_ini_kg, muatan_awal)

    def test_rollback_perbarui_status_saat_simpan_gagal(self):
        self.m.login("admin1", "admin123")
        arm02 = {a.id_armada: a for a in self.m.lihat_armada()}["ARM-02"]
        self.assertEqual(arm02.muatan_saat_ini_kg, 8.5)

        with patch.object(PenyimpananData, "simpan_pengiriman", side_effect=OSError("Disk error")):
            with self.assertRaises(OSError):
                self.m.perbarui_status_pengiriman("RESI-001", "Terkirim")

        self.assertEqual(self.m.lacak_resi("RESI-001").paket.status, "Dalam Perjalanan")
        self.assertEqual(arm02.muatan_saat_ini_kg, 8.5)
        m2 = self.buka_ulang()
        self.assertEqual(m2.peringatan_data, [])

    def test_penulisan_atomik_tidak_mengosongkan_file_lama(self):
        path_json = os.path.join(self.folder, "pengiriman.json")
        with open(path_json, encoding="utf-8") as f:
            isi_asli = f.read()

        with patch("storage.penyimpanan.os.replace", side_effect=OSError("Replace gagal")):
            with self.assertRaises(OSError):
                PenyimpananData._tulis_json(path_json, [{"tes": 1}])

        with open(path_json, encoding="utf-8") as f:
            self.assertEqual(f.read(), isi_asli)
        self.assertFalse(os.path.exists(f"{path_json}.tmp"))

    def test_snapshot_ongkir_tetap_meski_tarif_armada_berubah(self):
        path_armada = os.path.join(self.folder, "armada.csv")
        with open(path_armada, encoding="utf-8") as f:
            teks = f.read().replace(",3500", ",9999")
        with open(path_armada, "w", encoding="utf-8") as f:
            f.write(teks)

        m2 = self.buka_ulang()
        m2.login("andi99", "pelanggan123")
        # Ongkir transaksi historis RESI-001 harus tetap 72.750, bukan dihitung ulang dengan tarif 9.999/km.
        self.assertEqual(m2.lacak_resi("RESI-001").total_ongkir, 72750.0)

    def test_peringatan_invarian_muatan_armada_tidak_sinkron(self):
        path_armada = os.path.join(self.folder, "armada.csv")
        with open(path_armada, encoding="utf-8") as f:
            teks = f.read().replace("ARM-03,TrukKargo,BH 9012 CD,2500.0,0.0,6000",
                                    "ARM-03,TrukKargo,BH 9012 CD,2500.0,400.0,6000")
        with open(path_armada, "w", encoding="utf-8") as f:
            f.write(teks)

        m2 = self.buka_ulang()
        self.assertEqual(len(m2.peringatan_data), 1)
        self.assertIn("ARM-03", m2.peringatan_data[0])

    # ---------------------------------------------------- proses 2
    def test_status_bertahap_dan_pelepasan_muatan(self):
        self.m.login("andi99", "pelanggan123")
        p = self.m.buat_pengiriman("PaketReguler", 10, "G1", "T1")
        sisa_setelah_muat = p.armada.cek_sisa_kapasitas()
        self.m.login("admin1", "admin123")
        with self.assertRaises(InputTidakValidError):
            self.m.perbarui_status_pengiriman(p.paket.nomor_resi, "Terkirim")  # lompat tahap
        for status in ["Diproses", "Dalam Perjalanan", "Terkirim"]:
            self.m.perbarui_status_pengiriman(p.paket.nomor_resi, status)
        self.assertEqual(p.armada.cek_sisa_kapasitas(), sisa_setelah_muat + 10)
        with self.assertRaises(InputTidakValidError):
            self.m.perbarui_status_pengiriman(p.paket.nomor_resi, "Terkirim")  # terkunci
        m2 = self.buka_ulang()  # persistensi
        m2.login("admin1", "admin123")
        self.assertEqual(m2.lacak_resi(p.paket.nomor_resi).paket.status, "Terkirim")
        arm = {a.id_armada: a for a in m2.lihat_armada()}[p.armada.id_armada]
        self.assertEqual(arm.cek_sisa_kapasitas(), sisa_setelah_muat + 10)

    # ---------------------------------------------------- proses 3
    def test_tutup_jalur_permanen(self):
        self.m.login("admin1", "admin123")
        self.m.ubah_status_jalur("H1", "T1", False)
        self.m.ubah_status_jalur("H2", "T1", False)
        m2 = self.buka_ulang()
        m2.login("andi99", "pelanggan123")
        with self.assertRaises(RuteTidakDitemukanError):
            m2.simulasi_rute_ongkir("PaketReguler", 1, "G1", "T1")

    def test_pengalihan_rute_buka_tutup_dan_ubah_kemacetan(self):
        self.m.login("admin1", "admin123")
        rute_awal, _, _ = self.m.simulasi_rute_ongkir("PaketReguler", 1, "G1", "T2")
        self.assertEqual(rute_awal.urutan_lokasi, ["G1", "H1", "T2"])

        # Tutup H1->T2: rute beralih lewat H2
        self.m.ubah_status_jalur("H1", "T2", False)
        rute_alih, _, _ = self.m.simulasi_rute_ongkir("PaketReguler", 1, "G1", "T2")
        self.assertEqual(rute_alih.urutan_lokasi, ["G1", "H2", "T2"])

        # Buka kembali H1->T2: rute kembali lewat H1
        self.m.ubah_status_jalur("H1", "T2", True)
        rute_pulih, _, _ = self.m.simulasi_rute_ongkir("PaketReguler", 1, "G1", "T2")
        self.assertEqual(rute_pulih.urutan_lokasi, ["G1", "H1", "T2"])

        # Ubah faktor kemacetan pada jalur H2 agar lebih cepat dari H1 pada DijkstraWaktu
        self.m.atur_strategi_rute(DijkstraWaktu())
        self.m.ubah_faktor_kemacetan("G1", "H2", 1.0)
        self.m.ubah_faktor_kemacetan("H2", "T1", 1.0)
        rute_cepat, _, _ = self.m.simulasi_rute_ongkir("PaketReguler", 1, "G1", "T1")
        self.assertEqual(rute_cepat.urutan_lokasi, ["G1", "H2", "T1"])
        self.assertEqual(rute_cepat.total_waktu_menit, 25.0)

    def test_tambah_lokasi_dan_jalur(self):
        self.m.login("admin1", "admin123")
        self.m.tambah_lokasi("T3", "Titik Tujuan C", "Tujuan")
        with self.assertRaises(InputTidakValidError):
            self.m.tambah_jalur("T2", "T9", 1, 1)  # dangling edge
        self.m.tambah_jalur("T2", "T3", 2.0, 5.0)
        m2 = self.buka_ulang()
        m2.login("andi99", "pelanggan123")
        rute, _, _ = m2.simulasi_rute_ongkir("PaketReguler", 1, "G1", "T3")
        self.assertEqual(rute.urutan_lokasi, ["G1", "H1", "T2", "T3"])

    def test_data_awal_valid(self):
        self.assertEqual(self.m.peringatan_data, [])

    def test_pembuatan_id_tahan_kunci_nonstandar_dan_celah_nomor(self):
        self.m._daftar_pengiriman["KODE_ASING"] = self.m._daftar_pengiriman["RESI-001"]
        self.m.login("andi99", "pelanggan123")
        p = self.m.buat_pengiriman("PaketReguler", 1.0, "G1", "T1")
        self.assertEqual(p.paket.nomor_resi, "RESI-002")

    # ---------------------------------------------------- lapisan CLI (app.py)
    def test_aplikasi_cli_alur_dan_validasi_menu(self):
        urutan_input = [
            "9",                        # menu utama: pilihan tidak dikenal
            "1", "andi99", "pelanggan123",  # login pelanggan
            "1", "1", "abc",            # simulasi -> reguler -> berat "abc" (InputTidakValidError)
            "1", "1", "5", "G1", "T1",  # simulasi valid
            "9",                        # menu pelanggan: pilihan tidak dikenal
            "0",                        # logout pelanggan
            "1", "admin1", "admin123",  # login admin
            "5", "9",                   # kelola peta -> pilihan 9 (tidak boleh cetak "Peta disimpan.")
            "6", "2",                   # strategi -> ubah ke DijkstraWaktu
            "6", "9",                   # strategi -> pilihan 9 (strategi tetap DijkstraWaktu)
            "4", "RESI-001", "9",       # perbarui status -> pilihan 9
            "0",                        # logout admin
            "0",                        # keluar aplikasi
        ]
        buffer = io.StringIO()
        with patch("builtins.input", side_effect=urutan_input), contextlib.redirect_stdout(buffer):
            AplikasiCLI(self.m).jalankan()

        keluaran = buffer.getvalue()
        self.assertIn("[InputTidakValidError] Input 'abc' harus berupa angka.", keluaran)
        self.assertIn("Ongkir : Rp26,000", keluaran)
        self.assertNotIn("Peta disimpan.", keluaran)
        self.assertEqual(self.m.get_nama_strategi(), "DijkstraWaktu")
        self.assertIn("Sampai jumpa.", keluaran)

    def test_aplikasi_cli_menangani_eoferror_tanpa_crash(self):
        buffer = io.StringIO()
        with patch("builtins.input", side_effect=EOFError), contextlib.redirect_stdout(buffer):
            AplikasiCLI(self.m).jalankan()
        self.assertIn("Program dihentikan. Sampai jumpa.", buffer.getvalue())

    def test_tampilan_kotak_rata_dan_warna_ansi(self):
        berwarna = warnai("OK", TEBAL, HIJAU, aktif=True)
        self.assertIn("\033[", berwarna)
        self.assertEqual(warnai("OK", TEBAL, HIJAU, aktif=False), "OK")

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            cetak_kotak("Judul Panel", [f"Status: {berwarna}", "Baris kedua"], subjudul="Subjudul")
        baris = buffer.getvalue().strip().splitlines()
        self.assertTrue(baris[0].startswith("╭") and baris[0].endswith("╮"))
        self.assertTrue(baris[-1].startswith("╰") and baris[-1].endswith("╯"))
        # Pastikan lebar visual setiap baris kotak sama rata walau berisi kode warna ANSI
        import re
        lebar_visual = {len(re.sub(r"\x1b\[[0-9;]*m", "", b)) for b in baris}
        self.assertEqual(len(lebar_visual), 1)


if __name__ == "__main__":
    unittest.main()
