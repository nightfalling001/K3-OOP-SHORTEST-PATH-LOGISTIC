"""Antarmuka CLI 2 aktor (AdminLogistik & Pelanggan).

Penanggung jawab: Alfredo.
Jalankan dari folder proyek:  python app.py
"""
import os

from exceptions import LogistikError
from routing.strategi_rute import DijkstraJarak, DijkstraWaktu
from services.manajer_logistik import ManajerLogistik
from storage.penyimpanan import PenyimpananData

FOLDER_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
JENIS_PAKET = {"1": "PaketReguler", "2": "PaketEkspres", "3": "PaketFragile"}
STATUS = {"1": "Diproses", "2": "Dalam Perjalanan", "3": "Terkirim"}


def input_float(label: str) -> float:
    try:
        return float(input(label))
    except ValueError:
        return -1.0  # akan ditolak oleh validasi model (InputTidakValidError)


def tampilkan_pengiriman(p) -> None:
    print(f"  [{p.paket.nomor_resi}] {p.id_pengiriman} | pemilik {p.id_pelanggan} | "
          f"{p.paket.get_jenis()} {p.paket.berat_kg} kg | {p.paket.status} | "
          f"{p.armada.id_armada} | Rp{p.total_ongkir:,.0f}")
    print(f"      Rute: {p.hasil_rute.tampilkan_lintasan()}")


def input_paket_dan_rute():
    print("Jenis paket: 1) Reguler  2) Ekspres  3) Fragile")
    jenis = JENIS_PAKET.get(input("Pilih: ").strip(), "")
    berat = input_float("Berat (kg): ")
    print("Lokasi:", ", ".join(f"{l.id_lokasi}={l.nama_lokasi}" for l in manajer.lihat_peta().semua_lokasi()))
    asal = input("ID asal: ").strip().upper()
    tujuan = input("ID tujuan: ").strip().upper()
    return jenis, berat, asal, tujuan


def menu_simulasi() -> None:
    jenis, berat, asal, tujuan = input_paket_dan_rute()
    rute, armada, ongkir = manajer.simulasi_rute_ongkir(jenis, berat, asal, tujuan)
    print(f"Rute   : {rute.tampilkan_lintasan()}")
    print(f"Armada : {armada.get_jenis()} ({armada.id_armada})")
    print(f"Ongkir : Rp{ongkir:,.0f}  (simulasi, data tidak berubah)")


def menu_buat_pengiriman(atas_nama: bool) -> None:
    id_pelanggan = input("ID pelanggan pemesan (mis. PLG-01): ").strip() if atas_nama else None
    jenis, berat, asal, tujuan = input_paket_dan_rute()
    p = manajer.buat_pengiriman(jenis, berat, asal, tujuan, id_pelanggan)
    print("Pengiriman berhasil dibuat:")
    tampilkan_pengiriman(p)


def menu_lacak() -> None:
    tampilkan_pengiriman(manajer.lacak_resi(input("Nomor resi: ").strip().upper()))


def menu_riwayat() -> None:
    daftar = manajer.lihat_riwayat()
    if not daftar:
        print("  (belum ada pengiriman)")
    for p in daftar:
        tampilkan_pengiriman(p)


def menu_perbarui_status() -> None:
    resi = input("Nomor resi: ").strip().upper()
    print("Status baru: 1) Diproses  2) Dalam Perjalanan  3) Terkirim")
    p = manajer.perbarui_status_pengiriman(resi, STATUS.get(input("Pilih: ").strip(), ""))
    print(f"Status {resi} sekarang: {p.paket.status}")


def menu_kelola_peta() -> None:
    peta = manajer.lihat_peta()
    for j in peta.semua_jalur():
        print(f"  {j.id_asal}->{j.id_tujuan} {j.jarak_km} km {'AKTIF' if j.is_aktif() else 'DITUTUP'}")
    print("1) Tambah lokasi  2) Tambah jalur  3) Tutup jalur  4) Buka jalur")
    pilih = input("Pilih: ").strip()
    if pilih == "1":
        manajer.tambah_lokasi(input("ID: ").strip().upper(), input("Nama: ").strip(),
                              input("Tipe (Gudang/Hub/Tujuan): ").strip().title())
    elif pilih == "2":
        manajer.tambah_jalur(input("ID asal: ").strip().upper(), input("ID tujuan: ").strip().upper(),
                             input_float("Jarak (km): "), input_float("Waktu (menit): "),
                             input_float("Faktor kemacetan (>=1.0): "))
    elif pilih in ("3", "4"):
        manajer.ubah_status_jalur(input("ID asal: ").strip().upper(),
                                  input("ID tujuan: ").strip().upper(), pilih == "4")
    print("Peta disimpan.")


def menu_strategi() -> None:
    print(f"Strategi aktif: {manajer.get_nama_strategi()}")
    print("1) DijkstraJarak (terpendek)  2) DijkstraWaktu (tercepat)")
    manajer.atur_strategi_rute(DijkstraWaktu() if input("Pilih: ").strip() == "2" else DijkstraJarak())
    print(f"Strategi aktif sekarang: {manajer.get_nama_strategi()}")


def menu_armada() -> None:
    for a in manajer.lihat_armada():
        d = a.to_dict()
        print(f"  {d['id_armada']} {d['jenis_armada']:<10} {d['plat_nomor']:<11} "
              f"muatan {d['muatan_saat_ini_kg']}/{d['kapasitas_maks_kg']} kg  Rp{d['biaya_per_km']:,.0f}/km")


MENU_ADMIN = {
    "1": ("Simulasi rute & ongkir", menu_simulasi),
    "2": ("Buat pengiriman (atas nama pelanggan)", lambda: menu_buat_pengiriman(True)),
    "3": ("Lihat semua pengiriman", menu_riwayat),
    "4": ("Perbarui status pengiriman", menu_perbarui_status),
    "5": ("Kelola peta & tutup/buka jalur", menu_kelola_peta),
    "6": ("Atur strategi rute", menu_strategi),
    "7": ("Cek armada", menu_armada),
}
MENU_PELANGGAN = {
    "1": ("Simulasi rute & ongkir", menu_simulasi),
    "2": ("Buat pengiriman", lambda: menu_buat_pengiriman(False)),
    "3": ("Lacak resi", menu_lacak),
    "4": ("Riwayat pengiriman saya", menu_riwayat),
}


def jalankan_menu(menu: dict) -> None:
    pengguna = manajer.get_pengguna_aktif()
    while True:
        print(f"\n=== Menu {pengguna.get_role()} ({pengguna.nama_lengkap}) ===")
        for kunci, (label, _) in menu.items():
            print(f"{kunci}) {label}")
        print("0) Logout")
        pilih = input("Pilih: ").strip()
        if pilih == "0":
            manajer.logout()
            return
        if pilih in menu:
            try:
                menu[pilih][1]()
            except LogistikError as e:
                print(f"[{type(e).__name__}] {e}")


def main() -> None:
    for pesan in manajer.peringatan_data:
        print(f"[Peringatan data] {pesan}")
    while True:
        print("\n=== SISTEM MANAJEMEN LOGISTIK ===\n1) Login\n2) Registrasi pelanggan\n0) Keluar")
        pilih = input("Pilih: ").strip()
        try:
            if pilih == "1":
                pengguna = manajer.login(input("Username: ").strip(), input("Password: "))
                # Menu dipilih dari hak akses (polimorfik), bukan isinstance.
                jalankan_menu(MENU_ADMIN if "kelola_peta" in pengguna.get_hak_akses() else MENU_PELANGGAN)
            elif pilih == "2":
                p = manajer.daftar_pelanggan(input("Username: ").strip(), input("Password: "),
                                             input("Nama lengkap: ").strip(), input("Alamat: ").strip(),
                                             input("No HP: ").strip())
                print(f"Registrasi berhasil. ID Anda: {p.id_pengguna}")
            elif pilih == "0":
                print("Sampai jumpa.")
                return
        except LogistikError as e:
            print(f"[{type(e).__name__}] {e}")


if __name__ == "__main__":
    manajer = ManajerLogistik(PenyimpananData(FOLDER_DATA))
    main()
