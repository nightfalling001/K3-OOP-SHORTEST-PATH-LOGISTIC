# Proyek Logistik OOP — Sistem Manajemen Logistik dan Pencarian Rute Terpendek

Implementasi aplikasi manajemen logistik berbasis terminal (CLI) dengan tampilan panel kotak Unicode & warna ANSI menggunakan Python murni (*standard library*), menerapkan **Empat Pilar OOP** (Enkapsulasi, Abstraksi, Pewarisan, Polimorfisme), **Prinsip SOLID**, **Strategy & Template Method Pattern** untuk algoritma Dijkstra, serta persistensi file **JSON dan CSV** yang atomik.

- **Mata Kuliah**: Pemrograman Berorientasi Objek
- **Program Studi**: Informatika, Universitas Jambi (Kelompok 3 — Kelas R-001)
- **Anggota Kelompok**:
  1. **Sebastian Muhtadi** (F1E325053) — Modul `routing/`, `models/pengiriman.py`, `storage/`, `app.py`
  2. **Alfredo Nobel Tambunan** (F1E325059) — Modul `models/pengguna.py`, `exceptions.py`, `services/`, `app.py`
  3. **Nandhita Novelie Mykella** (F1E325040) — Modul `models/paket.py`, `models/armada.py`

---

## Struktur Direktori Proyek

```text
proyek_logistik_oop/
├── app.py                        # Kelas AplikasiCLI 2 aktor dengan panel kotak Unicode & warna ANSI
├── exceptions.py                 # Hierarki LogistikError + 6 custom exception
├── README.md                     # Dokumentasi struktur proyek & cara menjalankan
├── data/                         # Penyimpanan permanen JSON & CSV (data operasional)
│   ├── armada.csv                # Master kendaraan & kapasitas muatan aktif
│   ├── pengguna.csv              # Akun AdminLogistik dan Pelanggan
│   ├── pengiriman.json           # Riwayat transaksi pengiriman, rute, & snapshot ongkir
│   └── peta_logistik.json        # Graf lokasi dan jalur distribusi berarah
├── docs/                         # Dokumentasi arsitektur & UML
│   ├── class_diagram.puml        # Sumber PlantUML Class Diagram
│   └── class_diagram.png         # Gambar UML Class Diagram resolusi tinggi
├── models/                       # Entitas domain bisnis & aktor (+ factory registry)
│   ├── __init__.py
│   ├── armada.py                 # Armada (ABC), MotorKurir, MobilBox, TrukKargo
│   ├── paket.py                  # Paket (ABC), PaketReguler, PaketEkspres, PaketFragile
│   ├── pengguna.py               # Pengguna (ABC), AdminLogistik, Pelanggan
│   └── pengiriman.py             # Pengiriman (komposisi Paket & HasilRute, agregasi Armada, snapshot ongkir)
├── routing/                      # Struktur graf & algoritma pencarian rute terpendek
│   ├── __init__.py
│   ├── graf.py                   # Lokasi, Jalur, PetaLogistik (adjacency list berarah)
│   ├── hasil_rute.py             # Value object HasilRute (terpisah dari modul algoritma)
│   └── strategi_rute.py          # StrategiRute (ABC), DijkstraDasar (Template Method), DijkstraJarak, DijkstraWaktu
├── services/                     # Orkestrasi layanan, rollback transaksi, & otorisasi hak akses
│   ├── __init__.py
│   └── manajer_logistik.py       # ManajerLogistik (Facade)
├── storage/                      # Serialisasi atomik & validasi referensi/invarian file JSON/CSV
│   ├── __init__.py
│   └── penyimpanan.py            # PenyimpananData
└── tests/                        # Pengujian otomatis 28 skenario bisnis, integritas, CLI, & exception
    ├── __init__.py
    ├── fixtures/
    │   └── data_awal/            # Data fixture terisolasi untuk pengujian deterministik
    └── test_skenario.py
```

---

## Cara Menjalankan Aplikasi

Pastikan menggunakan **Python 3.10+** (tanpa dependensi pustaka eksternal — murni *standard library* Python).

1. Masuk ke direktori proyek:
   ```bash
   cd K3-OOP-SHORTEST-PATH-LOGISTIC
   ```

2. Jalankan aplikasi CLI di terminal:
   ```bash
   python3 app.py
   ```

3. Akun bawaan untuk pengujian (`data/pengguna.csv`):
   | Role | Username | Password |
   | :--- | :--- | :--- |
   | **AdminLogistik** | `adminsebas` | `admin123` |
   | **Pelanggan** | `anobel` | `pelanggan123` |
   | **Pelanggan** | `nanan` | `rahasia456` |
   | **Pelanggan** | `lebahmadu` | `123456` |

---

## Cara Menjalankan Unit Test

Pengujian menggunakan fixture terisolasi di `tests/fixtures/data_awal/` sehingga perubahan data melalui CLI pada folder `data/` tidak mengganggu hasil pengujian otomatis:

```bash
python3 -m unittest discover -s tests -v
```
