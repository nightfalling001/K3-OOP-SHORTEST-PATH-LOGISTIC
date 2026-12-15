"""Penyimpanan permanen JSON & CSV dengan penulisan atomik.

Penanggung jawab: Alfredo.
"""
import csv
import json
import math
import os

from exceptions import InputTidakValidError
from models.armada import Armada
from models.paket import Paket
from models.pengguna import Pengguna
from models.pengiriman import Pengiriman
from routing.graf import Jalur, Lokasi, PetaLogistik
from routing.hasil_rute import HasilRute

KOLOM_PENGGUNA = ["id_pengguna", "username", "password", "nama_lengkap", "role", "info_tambahan"]
KOLOM_ARMADA = ["id_armada", "jenis_armada", "plat_nomor", "kapasitas_maks_kg",
                "muatan_saat_ini_kg", "biaya_per_km"]


class PenyimpananData:
    """Membaca file menjadi objek dan menulis objek kembali ke file secara atomik."""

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
            pengguna = Pengguna.buat(
                baris["role"],
                baris["id_pengguna"],
                baris["username"],
                baris["password"],
                baris["nama_lengkap"],
                baris["info_tambahan"],
            )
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
            hasil.append(Armada.buat(
                b["jenis_armada"],
                b["id_armada"],
                b["plat_nomor"],
                float(b["biaya_per_km"]),
                float(b["kapasitas_maks_kg"]),
                float(b["muatan_saat_ini_kg"]),
            ))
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
            armada = armada_by_id.get(d["id_armada"])
            if armada is None:
                raise InputTidakValidError(f"Referensi armada rusak pada {d['id_pengiriman']}.")
            paket = Paket.buat(p["jenis_paket"], p["nomor_resi"], p["berat_kg"], p["status"])
            hasil[paket.nomor_resi] = Pengiriman(
                d["id_pengiriman"],
                d["id_pelanggan"],
                d["waktu_buat"],
                paket,
                armada,
                d["id_asal"],
                d["id_tujuan"],
                HasilRute.from_dict(d["hasil_rute"]),
                total_ongkir=d.get("total_ongkir"),
            )
        return hasil

    def simpan_pengiriman(self, daftar: dict[str, Pengiriman]) -> None:
        self._tulis_json(self._path_pengiriman, [p.to_dict() for p in daftar.values()])

    # --------------------------------------- validasi foreign key & invarian
    def validasi_referensi(self, pengguna: dict[str, Pengguna], peta: PetaLogistik,
                           pengiriman: dict[str, Pengiriman],
                           armada: list[Armada] | None = None) -> list[str]:
        """Kembalikan daftar peringatan relasi logis atau invarian muatan yang rusak."""
        id_pelanggan = {p.id_pengguna for p in pengguna.values() if p.get_role() == "Pelanggan"}
        peringatan: list[str] = []
        for krm in pengiriman.values():
            if krm.id_pelanggan not in id_pelanggan:
                peringatan.append(f"{krm.id_pengiriman}: id_pelanggan {krm.id_pelanggan} tidak ada.")
            for id_lokasi in krm.hasil_rute.urutan_lokasi:
                if not peta.ada_lokasi(id_lokasi):
                    peringatan.append(f"{krm.id_pengiriman}: lokasi {id_lokasi} tidak ada di peta.")

        daftar_armada = armada if armada is not None else list({k.armada.id_armada: k.armada
                                                                for k in pengiriman.values()}.values())
        muatan_aktif: dict[str, float] = {a.id_armada: 0.0 for a in daftar_armada}
        for krm in pengiriman.values():
            if not krm.is_selesai() and krm.armada.id_armada in muatan_aktif:
                muatan_aktif[krm.armada.id_armada] += krm.paket.berat_kg
        for a in daftar_armada:
            ekspektasi = muatan_aktif[a.id_armada]
            if not math.isclose(a.muatan_saat_ini_kg, ekspektasi, abs_tol=1e-6):
                peringatan.append(
                    f"{a.id_armada}: muatan tercatat {a.muatan_saat_ini_kg} kg "
                    f"tidak sesuai total paket aktif {ekspektasi} kg."
                )
        return peringatan

    # ----------------------------------------------------- helper baca/tulis
    @staticmethod
    def _baca_csv(path: str) -> list[dict]:
        if not os.path.exists(path):
            return []
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    @staticmethod
    def _tulis_csv(path: str, kolom: list[str], baris: list[dict]) -> None:
        tmp_path = f"{path}.tmp"
        try:
            with open(tmp_path, "w", newline="", encoding="utf-8") as f:
                penulis = csv.DictWriter(f, fieldnames=kolom)
                penulis.writeheader()
                penulis.writerows(baris)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, path)
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            raise

    @staticmethod
    def _baca_json(path: str, default):
        if not os.path.exists(path):
            return default
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _tulis_json(path: str, data) -> None:
        tmp_path = f"{path}.tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, path)
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            raise
