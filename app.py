"""Antarmuka CLI 2 aktor (AdminLogistik & Pelanggan) dengan tampilan kotak & warna ANSI.

Penanggung jawab: Alfredo.
Jalankan dari folder proyek:  python3 app.py
"""
import math
import os
import re
import sys

from exceptions import InputTidakValidError, LogistikError
from routing.strategi_rute import DijkstraJarak, DijkstraWaktu
from services.manajer_logistik import ManajerLogistik
from storage.penyimpanan import PenyimpananData

FOLDER_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
JENIS_PAKET = {"1": "PaketReguler", "2": "PaketEkspres", "3": "PaketFragile"}
STATUS = {"1": "Diproses", "2": "Dalam Perjalanan", "3": "Terkirim"}

# Kode warna ANSI sederhana (aktif otomatis di terminal interaktif)
RESET = "\033[0m"
TEBAL = "\033[1m"
REDUP = "\033[2m"
BIRU = "\033[94m"
SIAN = "\033[96m"
HIJAU = "\033[92m"
KUNING = "\033[93m"
MERAH = "\033[91m"
_POLA_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _mendukung_warna() -> bool:
    if os.environ.get("NO_COLOR") is not None:
        return False
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def warnai(teks: str, *kode: str, aktif: bool | None = None) -> str:
    """Bungkus teks dengan kode ANSI bila output mendukung warna."""
    pakai = _mendukung_warna() if aktif is None else aktif
    if not pakai or not kode:
        return teks
    return f"{''.join(kode)}{teks}{RESET}"


def _panjang_tampil(teks: str) -> int:
    """Hitung panjang karakter tanpa menghitung kode escape ANSI."""
    return len(_POLA_ANSI.sub("", teks))


def _rata_kotak(teks: str, lebar: int) -> str:
    sisa = max(0, lebar - _panjang_tampil(teks))
    return teks + (" " * sisa)


def cetak_kotak(judul: str, baris_isi: list[str], subjudul: str | None = None,
                warna_tepi: str = SIAN, lebar_min: int = 56) -> None:
    """Cetak kotak panel Unicode sudut membulat yang rata di kedua sisi."""
    semua = [judul] + ([subjudul] if subjudul else []) + baris_isi
    lebar_dalam = max([lebar_min] + [_panjang_tampil(b) for b in semua])
    garis = "─" * (lebar_dalam + 2)
    kiri = warnai("│", warna_tepi)
    kanan = warnai("│", warna_tepi)

    print(warnai(f"╭{garis}╮", warna_tepi))
    print(f"{kiri} {_rata_kotak(warnai(judul, TEBAL, warna_tepi), lebar_dalam)} {kanan}")
    if subjudul:
        print(f"{kiri} {_rata_kotak(warnai(subjudul, REDUP), lebar_dalam)} {kanan}")
    if baris_isi:
        print(warnai(f"├{garis}┤", warna_tepi))
        for b in baris_isi:
            print(f"{kiri} {_rata_kotak(b, lebar_dalam)} {kanan}")
    print(warnai(f"╰{garis}╯", warna_tepi))


def _badge_status(status: str) -> str:
    if status == "Terkirim":
        return warnai(status, TEBAL, HIJAU)
    if status == "Dalam Perjalanan":
        return warnai(status, TEBAL, KUNING)
    return warnai(status, SIAN)


def input_float(label: str) -> float:
    """Baca angka float hingga (bukan NaN/Inf) atau lempar InputTidakValidError."""
    mentah = input(label).strip()
    try:
        nilai = float(mentah)
    except ValueError as e:
        raise InputTidakValidError(f"Input '{mentah}' harus berupa angka.") from e
    if not math.isfinite(nilai):
        raise InputTidakValidError(f"Input '{mentah}' harus berupa angka hingga (bukan NaN/Inf).")
    return nilai


def tampilkan_pengiriman(p) -> None:
    resi = warnai(f"[{p.paket.nomor_resi}]", TEBAL, SIAN)
    ongkir = warnai(f"Rp{p.total_ongkir:,.0f}", TEBAL, HIJAU)
    baris = [
        f"{resi} {p.id_pengiriman} | pemilik {p.id_pelanggan} | {_badge_status(p.paket.status)}",
        f"Paket  : {p.paket.get_jenis()} (P{p.paket.get_prioritas()}) • {p.paket.berat_kg} kg | Armada: {p.armada.id_armada}",
        f"Rute   : {p.hasil_rute.tampilkan_lintasan()}",
        f"Ongkir : {ongkir}",
    ]
    cetak_kotak(f"Resi {p.paket.nomor_resi}", baris, warna_tepi=BIRU, lebar_min=58)


class AplikasiCLI:
    """Lapisan presentasi CLI yang bergantung pada injeksi ManajerLogistik (DIP)."""

    def __init__(self, manajer: ManajerLogistik):
        self._manajer = manajer
        self._menu_admin = {
            "1": ("Simulasi rute & ongkir", self.menu_simulasi),
            "2": ("Buat pengiriman (atas nama pelanggan)", lambda: self.menu_buat_pengiriman(True)),
            "3": ("Lihat semua pengiriman", self.menu_riwayat),
            "4": ("Perbarui status pengiriman", self.menu_perbarui_status),
            "5": ("Kelola peta & tutup/buka jalur", self.menu_kelola_peta),
            "6": ("Atur strategi rute", self.menu_strategi),
            "7": ("Cek armada", self.menu_armada),
        }
        self._menu_pelanggan = {
            "1": ("Simulasi rute & ongkir", self.menu_simulasi),
            "2": ("Buat pengiriman", lambda: self.menu_buat_pengiriman(False)),
            "3": ("Lacak resi", self.menu_lacak),
            "4": ("Riwayat pengiriman saya", self.menu_riwayat),
        }

    def input_paket_dan_rute(self) -> tuple[str, float, str, str]:
        cetak_kotak(
            "Pilih Jenis Paket",
            ["[1] Reguler (Rp2.500/kg)", "[2] Ekspres (Rp4.000/kg + Prioritas)", "[3] Fragile (Rp3.000/kg + Asuransi)"],
            warna_tepi=BIRU,
            lebar_min=46,
        )
        pilih_jenis = input(warnai("Pilih: ", TEBAL)).strip()
        if pilih_jenis not in JENIS_PAKET:
            raise InputTidakValidError("Pilihan jenis paket tidak dikenal.")
        jenis = JENIS_PAKET[pilih_jenis]
        berat = input_float(warnai("Berat (kg): ", TEBAL))
        lokasi_str = ", ".join(
            f"{warnai(l.id_lokasi, TEBAL, SIAN)}={l.nama_lokasi}"
            for l in self._manajer.lihat_peta().semua_lokasi()
        )
        print(f"Lokasi tersedia: {lokasi_str}")
        asal = input(warnai("ID asal: ", TEBAL)).strip().upper()
        tujuan = input(warnai("ID tujuan: ", TEBAL)).strip().upper()
        return jenis, berat, asal, tujuan

    def menu_simulasi(self) -> None:
        jenis, berat, asal, tujuan = self.input_paket_dan_rute()
        rute, armada, ongkir = self._manajer.simulasi_rute_ongkir(jenis, berat, asal, tujuan)
        cetak_kotak(
            "Hasil Simulasi Rute & Ongkir",
            [
                f"Rute   : {rute.tampilkan_lintasan()}",
                f"Armada : {armada.get_jenis()} ({armada.id_armada})",
                f"Ongkir : {warnai(f'Rp{ongkir:,.0f}', TEBAL, HIJAU)}  (simulasi, data tidak berubah)",
            ],
            warna_tepi=HIJAU,
        )

    def menu_buat_pengiriman(self, atas_nama: bool) -> None:
        id_pelanggan = (
            input(warnai("ID pelanggan pemesan (mis. PLG-01): ", TEBAL)).strip()
            if atas_nama else None
        )
        jenis, berat, asal, tujuan = self.input_paket_dan_rute()
        p = self._manajer.buat_pengiriman(jenis, berat, asal, tujuan, id_pelanggan)
        print(warnai("✓ Pengiriman berhasil dibuat:", TEBAL, HIJAU))
        tampilkan_pengiriman(p)

    def menu_lacak(self) -> None:
        resi = input(warnai("Nomor resi: ", TEBAL)).strip().upper()
        tampilkan_pengiriman(self._manajer.lacak_resi(resi))

    def menu_riwayat(self) -> None:
        daftar = self._manajer.lihat_riwayat()
        if not daftar:
            cetak_kotak("Riwayat Pengiriman", ["(belum ada pengiriman)"], warna_tepi=BIRU)
            return
        for p in daftar:
            tampilkan_pengiriman(p)

    def menu_perbarui_status(self) -> None:
        resi = input(warnai("Nomor resi: ", TEBAL)).strip().upper()
        cetak_kotak(
            f"Perbarui Status {resi}",
            ["[1] Diproses", "[2] Dalam Perjalanan", "[3] Terkirim"],
            warna_tepi=BIRU,
            lebar_min=38,
        )
        pilih = input(warnai("Pilih: ", TEBAL)).strip()
        if pilih not in STATUS:
            print(warnai("! Pilihan tidak dikenal.", KUNING))
            return
        p = self._manajer.perbarui_status_pengiriman(resi, STATUS[pilih])
        print(warnai(f"✓ Status {resi} sekarang: {p.paket.status}", TEBAL, HIJAU))

    def menu_kelola_peta(self) -> None:
        peta = self._manajer.lihat_peta()
        baris_jalur = []
        for j in peta.semua_jalur():
            st = warnai("AKTIF", TEBAL, HIJAU) if j.is_aktif() else warnai("DITUTUP", TEBAL, MERAH)
            baris_jalur.append(
                f"{j.id_asal} -> {j.id_tujuan:<3} | {j.jarak_km:>4.1f} km | macet x{j.faktor_kemacetan:<3.1f} | {st}"
            )
        baris_jalur.extend([
            "─" * 52,
            "[1] Tambah lokasi   [2] Tambah jalur   [3] Tutup jalur",
            "[4] Buka jalur      [5] Ubah faktor kemacetan",
        ])
        cetak_kotak("Jaringan Peta Distribusi", baris_jalur, warna_tepi=SIAN)
        pilih = input(warnai("Pilih: ", TEBAL)).strip()
        if pilih == "1":
            self._manajer.tambah_lokasi(
                input("ID: ").strip().upper(),
                input("Nama: ").strip(),
                input("Tipe (Gudang/Hub/Tujuan): ").strip().title(),
            )
        elif pilih == "2":
            self._manajer.tambah_jalur(
                input("ID asal: ").strip().upper(),
                input("ID tujuan: ").strip().upper(),
                input_float("Jarak (km): "),
                input_float("Waktu (menit): "),
                input_float("Faktor kemacetan (>=1.0): "),
            )
        elif pilih in ("3", "4"):
            self._manajer.ubah_status_jalur(
                input("ID asal: ").strip().upper(),
                input("ID tujuan: ").strip().upper(),
                pilih == "4",
            )
        elif pilih == "5":
            self._manajer.ubah_faktor_kemacetan(
                input("ID asal: ").strip().upper(),
                input("ID tujuan: ").strip().upper(),
                input_float("Faktor kemacetan baru (>=1.0): "),
            )
        else:
            print(warnai("! Pilihan tidak dikenal.", KUNING))
            return
        print(warnai("✓ Peta disimpan.", TEBAL, HIJAU))

    def menu_strategi(self) -> None:
        cetak_kotak(
            "Pengaturan Strategi Rute",
            [
                f"Strategi aktif: {warnai(self._manajer.get_nama_strategi(), TEBAL, KUNING)}",
                "[1] DijkstraJarak (jarak terpendek)",
                "[2] DijkstraWaktu (waktu efektif tercepat)",
            ],
            warna_tepi=SIAN,
        )
        pilih = input(warnai("Pilih: ", TEBAL)).strip()
        if pilih == "1":
            self._manajer.atur_strategi_rute(DijkstraJarak())
        elif pilih == "2":
            self._manajer.atur_strategi_rute(DijkstraWaktu())
        else:
            print(warnai("! Pilihan tidak dikenal.", KUNING))
            return
        print(warnai(f"✓ Strategi aktif sekarang: {self._manajer.get_nama_strategi()}", TEBAL, HIJAU))

    def menu_armada(self) -> None:
        baris = []
        for a in self._manajer.lihat_armada():
            d = a.to_dict()
            baris.append(
                f"{warnai(d['id_armada'], TEBAL, SIAN)} | {d['jenis_armada']:<10} | {d['plat_nomor']:<11} | "
                f"muatan {d['muatan_saat_ini_kg']:>5.1f}/{d['kapasitas_maks_kg']:<6.1f} kg | "
                f"Rp{d['biaya_per_km']:,.0f}/km"
            )
        cetak_kotak("Status Armada Operasional", baris, warna_tepi=BIRU, lebar_min=68)

    def jalankan_menu(self, menu: dict) -> None:
        pengguna = self._manajer.get_pengguna_aktif()
        while pengguna is not None:
            print()
            opsi = [
                f"{warnai(f'[{kunci}]', TEBAL, KUNING)} {label}"
                for kunci, (label, _) in menu.items()
            ]
            opsi.append(f"{warnai('[0]', TEBAL, MERAH)} Logout")
            cetak_kotak(
                f"Menu {pengguna.get_role()} — {pengguna.nama_lengkap} ({pengguna.id_pengguna})",
                opsi,
                subjudul=f"Strategi Rute Aktif: {self._manajer.get_nama_strategi()}",
                warna_tepi=SIAN,
            )
            pilih = input(warnai("Pilih: ", TEBAL)).strip()
            if pilih == "0":
                self._manajer.logout()
                return
            if pilih in menu:
                try:
                    menu[pilih][1]()
                except LogistikError as e:
                    print(warnai(f"✗ [{type(e).__name__}] {e}", TEBAL, MERAH))
            else:
                print(warnai("! Pilihan tidak dikenal.", KUNING))

    def jalankan(self) -> None:
        for pesan in self._manajer.peringatan_data:
            print(warnai(f"! [Peringatan data] {pesan}", TEBAL, KUNING))
        try:
            while True:
                print()
                cetak_kotak(
                    "SISTEM MANAJEMEN LOGISTIK",
                    [
                        f"{warnai('[1]', TEBAL, KUNING)} Login",
                        f"{warnai('[2]', TEBAL, KUNING)} Registrasi pelanggan",
                        f"{warnai('[0]', TEBAL, MERAH)} Keluar",
                    ],
                    subjudul="Pencarian Rute Terpendek (Dijkstra) & Otorisasi 2 Aktor",
                    warna_tepi=SIAN,
                )
                pilih = input(warnai("Pilih: ", TEBAL)).strip()
                try:
                    if pilih == "1":
                        pengguna = self._manajer.login(
                            input(warnai("Username: ", TEBAL)).strip(),
                            input(warnai("Password: ", TEBAL)),
                        )
                        # Menu dipilih dari hak akses (polimorfik), bukan isinstance.
                        menu = (
                            self._menu_admin
                            if "kelola_peta" in pengguna.get_hak_akses()
                            else self._menu_pelanggan
                        )
                        self.jalankan_menu(menu)
                    elif pilih == "2":
                        p = self._manajer.daftar_pelanggan(
                            input(warnai("Username: ", TEBAL)).strip(),
                            input(warnai("Password: ", TEBAL)),
                            input(warnai("Nama lengkap: ", TEBAL)).strip(),
                            input(warnai("Alamat: ", TEBAL)).strip(),
                            input(warnai("No HP: ", TEBAL)).strip(),
                        )
                        print(warnai(f"✓ Registrasi berhasil. ID Anda: {p.id_pengguna}", TEBAL, HIJAU))
                    elif pilih == "0":
                        print(warnai("Sampai jumpa.", TEBAL, SIAN))
                        return
                    else:
                        print(warnai("! Pilihan tidak dikenal.", KUNING))
                except LogistikError as e:
                    print(warnai(f"✗ [{type(e).__name__}] {e}", TEBAL, MERAH))
        except (KeyboardInterrupt, EOFError):
            if self._manajer.get_pengguna_aktif() is not None:
                self._manajer.logout()
            print(warnai("\nProgram dihentikan. Sampai jumpa.", KUNING))


def main(manajer: ManajerLogistik | None = None) -> None:
    try:
        layanan = manajer or ManajerLogistik(PenyimpananData(FOLDER_DATA))
        AplikasiCLI(layanan).jalankan()
    except LogistikError as e:
        print(warnai(f"✗ [Kesalahan data awal — {type(e).__name__}] {e}", TEBAL, MERAH))
    except Exception as e:
        print(warnai(f"✗ [Kesalahan tak terduga — {type(e).__name__}] {e}", TEBAL, MERAH))


if __name__ == "__main__":
    main()
