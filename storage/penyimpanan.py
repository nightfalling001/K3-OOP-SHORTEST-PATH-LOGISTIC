"""Penyimpanan permanen JSON & CSV.

Penanggung jawab: Alfredo.
"""
import csv
import json
import os

from exceptions import InputTidakValidError
from models.armada import Armada, MobilBox, MotorKurir, TrukKargo
from models.paket import Paket, PaketEkspres, PaketFragile, PaketReguler
from models.pengguna import AdminLogistik, Pelanggan, Pengguna
from models.pengiriman import Pengiriman
from routing.graf import Jalur, Lokasi, PetaLogistik
from routing.strategi_rute import HasilRute

KOLOM_PENGGUNA = ["id_pengguna", "username", "password", "nama_lengkap", "role", "info_tambahan"]
KOLOM_ARMADA = ["id_armada", "jenis_armada", "plat_nomor", "kapasitas_maks_kg",
                "muatan_saat_ini_kg", "biaya_per_km"]


class PenyimpananData:
    """Membaca file menjadi objek dan menulis objek kembali ke file."""

    KELAS_PAKET: dict[str, type[Paket]] = {
        "PaketReguler": PaketReguler,
        "PaketEkspres": PaketEkspres,
        "PaketFragile": PaketFragile,
    }
    KELAS_ARMADA: dict[str, type[Armada]] = {
        "MotorKurir": MotorKurir,
        "MobilBox": MobilBox,
        "TrukKargo": TrukKargo,
    }

    def __init__(self, folder_data: str = "data"):
        self._path_pengguna = os.path.join(folder_data, "pengguna.csv")
        self._path_peta = os.path.join(folder_data, "peta_logistik.json")
        self._path_armada = os.path.join(folder_data, "armada.csv")
        self._path_pengiriman = os.path.join(folder_data, "pengiriman.json")
        os.makedirs(folder_data, exist_ok=True)

    # ------------------------------------------------------------ pengguna
    def muat_pengguna(self) -> dict[str, Pengguna]:
        hasil: dict[str, Pengguna] = {}
        for baris in self._baca_csv(self._path_pengguna):
            pengguna = self._buat_pengguna(baris)
            hasil[pengguna.username] = pengguna
        return hasil

    def simpan_pengguna(self, daftar: dict[str, Pengguna]) -> None:
        self._tulis_csv(self._path_pengguna, KOLOM_PENGGUNA, [p.to_dict() for p in daftar.values()])

    # ---------------------------------------------------------------- peta
    def muat_peta(self) -> PetaLogistik:
        peta = PetaLogistik()
        data = self._baca_json(self._path_peta, {"lokasi": [], "jalur": []})
        for l in data["lokasi"]:
            peta.tambah_lokasi(Lokasi(l["id_lokasi"], l["nama_lokasi"], l["tipe_lokasi"]))
        for j in data["jalur"]:
            peta.tambah_jalur(Jalur(j["id_asal"], j["id_tujuan"], j["jarak_km"], j["waktu_menit"],
                                    j.get("faktor_kemacetan", 1.0), j.get("aktif", True)))
        return peta

    def simpan_peta(self, peta: PetaLogistik) -> None:
        self._tulis_json(self._path_peta, peta.to_dict())

    # -------------------------------------------------------------- armada
    def muat_armada(self) -> list[Armada]:
        hasil: list[Armada] = []
        for b in self._baca_csv(self._path_armada):
            kelas = self.KELAS_ARMADA.get(b["jenis_armada"])
            if kelas is None:
                raise InputTidakValidError(f"Jenis armada '{b['jenis_armada']}' tidak dikenal.")
            hasil.append(kelas(b["id_armada"], b["plat_nomor"], float(b["biaya_per_km"]),
                               float(b["kapasitas_maks_kg"]), float(b["muatan_saat_ini_kg"])))
        return hasil

    def simpan_armada(self, daftar: list[Armada]) -> None:
        self._tulis_csv(self._path_armada, KOLOM_ARMADA, [a.to_dict() for a in daftar])

    # ---------------------------------------------------------- pengiriman
    def muat_pengiriman(self, daftar_armada: list[Armada]) -> dict[str, Pengiriman]:
        """Kunci dict = nomor_resi (hash map pelacakan resi)."""
        armada_by_id = {a.id_armada: a for a in daftar_armada}
        hasil: dict[str, Pengiriman] = {}
        for d in self._baca_json(self._path_pengiriman, []):
            p = d["paket"]
            kelas_paket = self.KELAS_PAKET.get(p["jenis_paket"])
            armada = armada_by_id.get(d["id_armada"])
            if kelas_paket is None or armada is None:
                raise InputTidakValidError(f"Referensi rusak pada {d['id_pengiriman']}.")
            paket = kelas_paket(p["nomor_resi"], p["berat_kg"], p["status"])
            hasil[paket.nomor_resi] = Pengiriman(
                d["id_pengiriman"], d["id_pelanggan"], d["waktu_buat"], paket, armada,
                d["id_asal"], d["id_tujuan"], HasilRute.from_dict(d["hasil_rute"]),
            )
        return hasil

    def simpan_pengiriman(self, daftar: dict[str, Pengiriman]) -> None:
        self._tulis_json(self._path_pengiriman, [p.to_dict() for p in daftar.values()])

    # ------------------------------------------------- validasi foreign key
    def validasi_referensi(self, pengguna: dict[str, Pengguna], peta: PetaLogistik,
                           pengiriman: dict[str, Pengiriman]) -> list[str]:
        """Kembalikan daftar peringatan relasi logis yang rusak (kosong = valid)."""
        id_pelanggan = {p.id_pengguna for p in pengguna.values() if p.get_role() == "Pelanggan"}
        peringatan: list[str] = []
        for krm in pengiriman.values():
            if krm.id_pelanggan not in id_pelanggan:
                peringatan.append(f"{krm.id_pengiriman}: id_pelanggan {krm.id_pelanggan} tidak ada.")
            for id_lokasi in krm.hasil_rute.urutan_lokasi:
                if not peta.ada_lokasi(id_lokasi):
                    peringatan.append(f"{krm.id_pengiriman}: lokasi {id_lokasi} tidak ada di peta.")
        return peringatan

    # ------------------------------------------------------------- helper
    def _buat_pengguna(self, b: dict) -> Pengguna:
        if b["role"] == "AdminLogistik":
            return AdminLogistik(b["id_pengguna"], b["username"], b["password"],
                                 b["nama_lengkap"], b["info_tambahan"])
        if b["role"] == "Pelanggan":
            alamat, _, no_hp = b["info_tambahan"].partition("|")
            return Pelanggan(b["id_pengguna"], b["username"], b["password"],
                             b["nama_lengkap"], alamat.strip(), no_hp.strip())
        raise InputTidakValidError(f"Role '{b['role']}' tidak dikenal.")

    @staticmethod
    def _baca_csv(path: str) -> list[dict]:
        if not os.path.exists(path):
            return []
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    @staticmethod
    def _tulis_csv(path: str, kolom: list[str], baris: list[dict]) -> None:
        with open(path, "w", newline="", encoding="utf-8") as f:
            penulis = csv.DictWriter(f, fieldnames=kolom)
            penulis.writeheader()
            penulis.writerows(baris)

    @staticmethod
    def _baca_json(path: str, default):
        if not os.path.exists(path):
            return default
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _tulis_json(path: str, data) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
