"""Uji skenario demonstrasi.  Jalankan:  python -m unittest -v"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from exceptions import (AksesDitolakError, ArmadaTidakSesuaiError, AutentikasiGagalError,  # noqa: E402
                        InputTidakValidError, MuatanPenuhError, RuteTidakDitemukanError)
from models.armada import MotorKurir  # noqa: E402
from models.paket import PaketFragile  # noqa: E402
from routing.strategi_rute import DijkstraWaktu  # noqa: E402
from services.manajer_logistik import ManajerLogistik  # noqa: E402
from storage.penyimpanan import PenyimpananData  # noqa: E402

DATA_ASLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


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

    # ------------------------------------------------------ otorisasi
    def test_pelanggan_ditolak_menu_admin(self):
        self.m.login("andi99", "pelanggan123")
        with self.assertRaises(AksesDitolakError):
            self.m.ubah_status_jalur("G1", "H1", False)
        with self.assertRaises(AksesDitolakError):
            self.m.perbarui_status_pengiriman("RESI-001", "Terkirim")
        with self.assertRaises(AksesDitolakError):
            self.m.atur_strategi_rute(DijkstraWaktu())

    def test_isolasi_resi_pelanggan(self):
        self.m.login("siti_r", "rahasia456")
        with self.assertRaises(AksesDitolakError):
            self.m.lacak_resi("RESI-001")  # milik PLG-01
        self.assertEqual(self.m.lihat_riwayat(), [])
        self.m.login("andi99", "pelanggan123")
        self.assertEqual(self.m.lacak_resi("RESI-001").id_pelanggan, "PLG-01")

    # ---------------------------------------------------- proses 1
    def test_simulasi_tidak_mengubah_data(self):
        with open(os.path.join(self.folder, "armada.csv")) as f:
            armada_awal = f.read()
        self.m.login("andi99", "pelanggan123")
        rute, armada, ongkir = self.m.simulasi_rute_ongkir("PaketReguler", 5, "G1", "T1")
        self.assertEqual(rute.urutan_lokasi, ["G1", "H2", "T1"])  # DijkstraJarak: 9 km
        self.assertEqual(armada.id_armada, "ARM-01")
        self.assertAlmostEqual(ongkir, 5 * 2500 + 9.0 * 1500)
        self.assertEqual(len(self.m.lihat_riwayat()), 1)
        with open(os.path.join(self.folder, "armada.csv")) as f:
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

    def test_muatan_penuh(self):
        self.m.login("andi99", "pelanggan123")
        with self.assertRaises(MuatanPenuhError):
            self.m.buat_pengiriman("PaketReguler", 5000, "G1", "T1")

    def test_fragile_tidak_boleh_motor(self):
        motor = MotorKurir("X", "BH 1", 1000)
        self.assertFalse(motor.bisa_memuat(PaketFragile("R", 1)))
        with self.assertRaises(ArmadaTidakSesuaiError):
            motor.muat_paket(PaketFragile("R", 1))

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


if __name__ == "__main__":
    unittest.main()
