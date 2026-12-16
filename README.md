# Proyek Logistik OOP — Sistem Manajemen Logistik dan Pencarian Rute Terpendek

Implementasi aplikasi manajemen logistik berbasis terminal (**CLI**) dengan tampilan **panel kotak Unicode & warna ANSI** menggunakan **Python 3.10+ murni (*standard library*)**. Proyek ini menerapkan **Empat Pilar OOP** (*Enkapsulasi, Abstraksi, Pewarisan, Polimorfisme*), **Prinsip SOLID**, **Strategy & Template Method Pattern** pada algoritma **Dijkstra** (*min-heap*), serta persistensi file **JSON dan CSV** yang atomik dan tahan kegagalan (*transactional rollback*).

- **Mata Kuliah**: Pemrograman Berorientasi Objek
- **Program Studi**: Informatika, Universitas Jambi (Kelompok 3 — Kelas R-001)
- **Anggota Kelompok**:
  1. **Sebastian Muhtadi** (`F1E325053`) — Modul `routing/`, `models/pengiriman.py`, `storage/`, `app.py`
  2. **Alfredo Nobel Tambunan** (`F1E325059`) — Modul `models/pengguna.py`, `exceptions.py`, `services/`, `app.py`
  3. **Nandhita Novelie Mykella** (`F1E325040`) — Modul `models/paket.py`, `models/armada.py`, `models/pengiriman.py`

---

## Fitur Utama & Keunggulan Arsitektur

1. **Otorisasi Polimorfik 2 Aktor (`AdminLogistik` & `Pelanggan`)**:
   - Pemilihan menu di CLI dan pemeriksaan izin `ManajerLogistik.cek_akses()` bekerja secara polimorfik melalui `get_hak_akses()` tanpa percabangan `isinstance()`.
   - Isolasi kepemilikan transaksi: Pelanggan hanya dapat melacak resi dan melihat riwayat miliknya sendiri.
   - Normalisasi *username* huruf kecil (`.lower()`), validasi data registrasi, serta dukungan karakter `|` di dalam alamat pelanggan menggunakan `rpartition("|")`.

2. **Pencarian Rute Optimal Dijkstra (*Strategy* + *Template Method Pattern*)**:
   - `DijkstraDasar` mengimplementasikan *Template Method* `cari_rute_terbaik()` berbasis *priority queue* (`heapq`, kompleksitas `O((V + E) log V)`) yang otomatis melewati ruas jalan berstatus ditutup.
   - Dua strategi yang dapat ditukar saat *runtime*: **`DijkstraJarak`** (jarak km terpendek) dan **`DijkstraWaktu`** (`waktu_menit × faktor_kemacetan` tercepat).
   - Admin dapat menambah lokasi, menambah jalur berarah (*directed edge*), menutup/membuka jalur, serta memperbarui faktor kemacetan secara dinamis (`ubah_faktor_kemacetan`).
   - *Value object* `HasilRute` dipisahkan ke `routing/hasil_rute.py` agar model domain tidak bergantung pada modul algoritma.

3. **Alokasi Armada, Rumus Ongkir Polimorfik & *Snapshot* Historis**:
   - Memilih armada berkapasitas cukup dengan `biaya_per_km` terendah serta memvalidasi aturan barang *fragile* (wajib kendaraan tertutup: `MobilBox` atau `TrukKargo`).
   - Rumus ongkir disatukan pada `Pengiriman.hitung_ongkir()` dan disimpan sebagai **snapshot `total_ongkir`** agar perubahan tarif armada di masa depan tidak mengubah ongkos kirim transaksi historis.
   - Kapasitas muatan armada bertambah saat pengiriman dibuat dan otomatis dilepaskan tepat satu kali ketika status mencapai **`Terkirim`**.

4. **Integritas Data, Penulisan Atomik & *Rollback* Transaksi**:
   - **Tulis Atomik**: `_tulis_csv()` dan `_tulis_json()` menulis ke file sementara `.tmp` + `os.fsync()` lalu mengganti file sasaran via `os.replace()` (dengan `allow_nan=False` pada JSON) sehingga file tidak pernah terpotong kosong saat terjadi gangguan.
   - **Rollback Otomatis**: `buat_pengiriman()`, `perbarui_status_pengiriman()`, registrasi akun, dan operasi peta memulihkan state memori maupun file jika salah satu penulisan gagal.
   - **Validasi Invarian & Angka Hingga**: Seluruh input numerik divalidasi dengan `math.isfinite()` (menolak `NaN`, `Inf`, dan `bool`), dan `validasi_referensi()` memeriksa kecocokan *foreign key* beserta kesesuaian `muatan_saat_ini_kg` armada terhadap total paket aktif saat *startup*.
   - **Factory di Model Domain**: Konstruksi objek dikelola oleh *registry* masing-masing model (`Paket.buat`, `Armada.buat`, `Pengguna.buat`).

5. **Antarmuka CLI Panel Kotak Unicode & Warna ANSI**:
   - Dibungkus dalam kelas `AplikasiCLI(manajer)` melalui injeksi konstruktor (**DIP**, tanpa variabel global).
   - Menampilkan bingkai kotak Unicode rata kanan-kiri (`cetak_kotak`) dengan pewarnaan ANSI otomatis di terminal interaktif (otomatis nonaktif pada *pipe* / unit test atau saat `NO_COLOR=1`) serta penanganan `Ctrl+C` / `EOFError` tanpa *crash*.

---

## Struktur Direktori Proyek

```text
K3-OOP-SHORTEST-PATH-LOGISTIC/
├── .gitignore                    # Mengabaikan __pycache__/, *.pyc, *.tmp, dan .DS_Store
├── app.py                        # Kelas AplikasiCLI 2 aktor dengan panel kotak Unicode & warna ANSI
├── exceptions.py                 # Kelas dasar LogistikError + 6 custom exception domain
├── README.md                     # Dokumentasi arsitektur, struktur proyek, & panduan penggunaan
├── data/                         # Penyimpanan permanen JSON & CSV (data operasional aktif)
│   ├── armada.csv                # Master kendaraan & kapasitas muatan aktif
│   ├── pengguna.csv              # Akun AdminLogistik dan Pelanggan
│   ├── pengiriman.json           # Riwayat transaksi pengiriman, hasil rute, & snapshot ongkir
│   └── peta_logistik.json        # Graf lokasi dan jalur distribusi berarah
├── docs/                         # Dokumentasi arsitektur & UML Class Diagram
│   ├── class_diagram.puml        # Sumber PlantUML Class Diagram (30 kelas aplikasi)
│   └── class_diagram.png         # Gambar UML Class Diagram resolusi tinggi
├── models/                       # Entitas domain bisnis, aktor, & factory registry
│   ├── __init__.py
│   ├── armada.py                 # Armada (ABC), MotorKurir, MobilBox, TrukKargo
│   ├── paket.py                  # Paket (ABC), PaketReguler, PaketEkspres, PaketFragile
│   ├── pengguna.py               # Pengguna (ABC), AdminLogistik, Pelanggan
│   └── pengiriman.py             # Pengiriman (komposisi Paket & HasilRute, agregasi Armada, snapshot ongkir)
├── routing/                      # Struktur graf berarah & algoritma pencarian rute terpendek
│   ├── __init__.py
│   ├── graf.py                   # Lokasi, Jalur, PetaLogistik (adjacency list berarah)
│   ├── hasil_rute.py             # Value object HasilRute (terpisah dari modul algoritma)
│   └── strategi_rute.py          # StrategiRute (ABC), DijkstraDasar (Template Method), DijkstraJarak, DijkstraWaktu
├── services/                     # Orkestrasi proses bisnis, rollback transaksi, & otorisasi
│   ├── __init__.py
│   └── manajer_logistik.py       # ManajerLogistik (Facade)
├── storage/                      # Serialisasi atomik & validasi referensi/invarian file JSON/CSV
│   ├── __init__.py
│   └── penyimpanan.py            # PenyimpananData
└── tests/                        # Pengujian otomatis 28 skenario bisnis, integritas, CLI, & exception
    ├── __init__.py
    ├── fixtures/
    │   └── data_awal/            # Data fixture terisolasi untuk pengujian deterministik
    └── test_skenario.py          # Kelas TestSkenario (28 unit test)
```

---

## Ringkasan Arsitektur Kelas (30 Kelas Aplikasi + 1 Kelas Uji)

![UML Class Diagram](docs/class_diagram.png)

| Lapisan / Modul | Jumlah | Kelas | Peran Utama |
| :--- | :---: | :--- | :--- |
| `app.py` | 1 | `AplikasiCLI` | Antarmuka terminal berbingkai kotak & warna ANSI berbasis injeksi `ManajerLogistik` |
| `services/manajer_logistik.py` | 1 | `ManajerLogistik` | *Facade* proses bisnis, otorisasi `cek_akses()`, pemilihan armada, & *rollback* transaksi |
| `storage/penyimpanan.py` | 1 | `PenyimpananData` | Baca/tulis CSV & JSON secara atomik (`.tmp` + `os.replace`) & `validasi_referensi()` |
| `models/pengguna.py` | 3 | `Pengguna` *(ABC)*, `AdminLogistik`, `Pelanggan` | Akun multi-peran, hak akses polimorfik, normalisasi *username*, & factory `Pengguna.buat()` |
| `models/paket.py` | 4 | `Paket` *(ABC)*, `PaketReguler`, `PaketEkspres`, `PaketFragile` | Biaya dasar polimorfik, transisi status bertahap satu arah, & factory `Paket.buat()` |
| `models/armada.py` | 4 | `Armada` *(ABC)*, `MotorKurir`, `MobilBox`, `TrukKargo` | Enkapsulasi kapasitas muatan, validasi barang *fragile*, biaya tol, & factory `Armada.buat()` |
| `models/pengiriman.py` | 1 | `Pengiriman` | Transaksi pengiriman, rumus tunggal `hitung_ongkir()`, & *snapshot* `total_ongkir` |
| `routing/graf.py` | 3 | `Lokasi`, `Jalur`, `PetaLogistik` | Graf *adjacency list* berarah, buka/tutup ruas jalan, & pengubahan faktor kemacetan |
| `routing/hasil_rute.py` | 1 | `HasilRute` | *Value object* penyimpan strategi, urutan lokasi, total jarak, & total waktu efektif |
| `routing/strategi_rute.py` | 4 | `StrategiRute` *(ABC)*, `DijkstraDasar` *(ABC)*, `DijkstraJarak`, `DijkstraWaktu` | *Strategy Pattern* + *Template Method* pencarian rute terpendek/tercepat |
| `exceptions.py` | 7 | `LogistikError` + 6 subkelas (`AutentikasiGagalError`, `AksesDitolakError`, `InputTidakValidError`, `MuatanPenuhError`, `ArmadaTidakSesuaiError`, `RuteTidakDitemukanError`) | Hierarki *custom exception* domain agar CLI menangkap kesalahan secara terpusat |
| **Total Aplikasi** | **30** | *(+1 kelas `TestSkenario` pada `tests/test_skenario.py`)* | |

---

## Cara Menjalankan Aplikasi

Pastikan menggunakan **Python 3.10+** (tanpa pustaka eksternal — murni *standard library* Python).

1. Masuk ke direktori proyek:
   ```bash
   cd K3-OOP-SHORTEST-PATH-LOGISTIC
   ```

2. Jalankan aplikasi CLI di terminal:
   ```bash
   python3 app.py
   ```
   *(Opsional: gunakan `NO_COLOR=1 python3 app.py` apabila ingin menonaktifkan warna ANSI).*

3. Akun bawaan pada `data/pengguna.csv`:
   | Role | ID | Username | Password | Nama |
   | :--- | :---: | :--- | :--- | :--- |
   | **AdminLogistik** | `ADM-01` | `adminsebas` | `admin123` | Sebastian M |
   | **Pelanggan** | `PLG-01` | `anobel` | `pelanggan123` | Alfredo |
   | **Pelanggan** | `PLG-02` | `nanan` | `rahasia456` | Nandhita |
   | **Pelanggan** | `PLG-03` | `lebahmadu` | `123456` | udin |

---

## Cara Menjalankan Pengujian Otomatis (28 Unit Test)

Pengujian otomatis menggunakan data *fixture* terisolasi di `tests/fixtures/data_awal/` sehingga transaksi atau pendaftaran akun baru melalui CLI pada folder `data/` tidak mengganggu hasil pengujian:

```bash
python3 -m unittest discover -s tests -v
```

Cakupan **28 skenario** meliputi: autentikasi 2 peran, normalisasi *username* & alamat berkarakter `|`, otorisasi menyeluruh sebelum login & antar-peran (`subTest`), isolasi resi pelanggan, simulasi tanpa mutasi file, perbandingan rute `DijkstraJarak` vs `DijkstraWaktu`, pengalihan rute saat jalur ditutup/dibuka & perubahan kemacetan, pelepasan muatan saat `Terkirim`, penolakan `NaN`/`Inf`, *rollback* kegagalan tulis, penulisan atomik, *snapshot* `total_ongkir` historis, deteksi invarian muatan rusak, ketahanan generator ID, serta alur menu & perataan kotak ANSI pada `AplikasiCLI`.
