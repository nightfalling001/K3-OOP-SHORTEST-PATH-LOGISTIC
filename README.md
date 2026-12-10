# Proyek Logistik OOP — Sistem Manajemen Logistik dan Pencarian Rute Terpendek

Implementasi aplikasi manajemen logistik berbasis terminal (CLI) menggunakan Python dengan penerapan **Empat Pilar OOP** (Enkapsulasi, Abstraksi, Pewarisan, Polimorfisme), **Prinsip SOLID**, **Strategy & Template Method Pattern** untuk algoritma Dijkstra, serta persistensi file **JSON dan CSV**.

- **Mata Kuliah**: Pemrograman Berorientasi Objek
- **Program Studi**: Informatika, Universitas Jambi (Kelompok 3 — Kelas R-001)
- **Anggota Kelompok**:
  1. **Sebastian Muhtadi** (F1E325053) — Modul `routing/`
  2. **Alfredo Nobel Tambunan** (F1E325059) — Modul `models/pengguna.py`, `exceptions.py`, `storage/`, `services/`, `app.py`
  3. **Nandhita Novelie Mykella** (F1E325040) — Modul `models/paket.py`, `models/armada.py`, `models/pengiriman.py`

---

## Struktur Direktori Proyek

```text
proyek_logistik_oop/
├── app.py                        # Titik masuk antarmuka CLI 2 aktor (Admin & Pelanggan)
├── exceptions.py                 # Hierarki LogistikError + 6 custom exception
├── README.md                     # Dokumentasi struktur proyek & cara menjalankan
├── Laporan_Proyek_OOP_K3_Revisi.docx  # Laporan proyek akhir (class diagram & subbab tersinkronisasi)
├── data/                         # Penyimpanan permanen JSON & CSV
│   ├── armada.csv                # Master kendaraan & kapasitas muatan aktif
│   ├── pengguna.csv              # Akun AdminLogistik dan Pelanggan
│   ├── pengiriman.json           # Riwayat transaksi pengiriman & hasil rute
│   └── peta_logistik.json        # Graf lokasi dan jalur distribusi
├── docs/                         # Dokumentasi arsitektur & UML
│   ├── class_diagram.puml        # Sumber PlantUML Class Diagram
│   └── class_diagram.png         # Gambar UML Class Diagram resolusi tinggi
├── models/                       # Entitas domain bisnis & aktor
│   ├── __init__.py
│   ├── armada.py                 # Armada (ABC), MotorKurir, MobilBox, TrukKargo
│   ├── paket.py                  # Paket (ABC), PaketReguler, PaketEkspres, PaketFragile
│   ├── pengguna.py               # Pengguna (ABC), AdminLogistik, Pelanggan
│   └── pengiriman.py             # Pengiriman (komposisi Paket & HasilRute, agregasi Armada)
├── routing/                      # Struktur graf & algoritma pencarian rute terpendek
│   ├── __init__.py
│   ├── graf.py                   # Lokasi, Jalur, PetaLogistik (adjacency list)
│   └── strategi_rute.py          # HasilRute, StrategiRute (ABC), DijkstraDasar, DijkstraJarak, DijkstraWaktu
├── services/                     # Orkestrasi layanan & otorisasi hak akses
│   ├── __init__.py
│   └── manajer_logistik.py       # ManajerLogistik
├── storage/                      # Serialisasi & validasi referensi file JSON/CSV
│   ├── __init__.py
│   └── penyimpanan.py            # PenyimpananData
└── tests/                        # Pengujian otomatis 14 skenario bisnis & exception
    ├── __init__.py
    └── test_skenario.py
```

---

## Cara Menjalankan Aplikasi

Pastikan menggunakan **Python 3.10+** (tanpa dependensi pustaka eksternal — murni *standard library* Python).

1. Masuk ke direktori proyek:
   ```bash
   cd /Users/sebastian/.gemini/antigravity/scratch/proyek_logistik_oop
   ```

2. Jalankan aplikasi CLI:
   ```bash
   python3 app.py
   ```

3. Akun bawaan untuk pengujian (`data/pengguna.csv`):
   | Role | Username | Password |
   | :--- | :--- | :--- |
   | **AdminLogistik** | `admin1` | `admin123` |
   | **Pelanggan** | `andi99` | `pelanggan123` |
   | **Pelanggan** | `siti_r` | `rahasia456` |

---

## Cara Menjalankan Unit Test

Untuk memverifikasi seluruh skenario (autentikasi 2 peran, penolakan hak akses, isolasi resi antar-pelanggan, strategi Dijkstra jarak vs waktu, pelepasan muatan armada otomatis, penutupan jalur permanen, dan custom exception):

```bash
python3 -m unittest discover -s tests -v
```
