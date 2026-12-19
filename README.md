# Catatan Pengeluaran

Aplikasi Android untuk mencatat pengeluaran **harian, mingguan, dan bulanan**.
Dibuat dengan **Python + Kivy**, data tersimpan lokal di **SQLite** (tanpa internet).
Tugas Pemrograman Mobile II.

Tema: Dark Blue `#1B242A` · Soft Cream `#F5E4C8` · Light Teal `#7EACB5`

## Fitur
- **Beranda**: kartu ringkasan (total, perbandingan dengan periode lalu, jumlah transaksi, rata-rata, terbesar), pilihan Harian/Mingguan/Bulanan, grafik batang interaktif (ketuk batang), transaksi terbaru.
- **Catat pengeluaran**: nominal (otomatis berformat 12.500), 8 kategori, tanggal, catatan.
- **Riwayat**: daftar per hari, navigasi periode (◀ ▶), ketuk untuk ubah atau hapus.
- **Statistik**: diagram donat dan rincian persentase per kategori.
- **Profil**: ganti nama, isi *data contoh* untuk demo, hapus semua data.

## Struktur
```
main.py        logika aplikasi & layar
ui.kv          tampilan (tema warna, komponen)
db.py          penyimpanan SQLite
utils.py       format rupiah, tanggal, periode
assets/        ikon, presplash, font ikon (Font Awesome Free, SIL OFL)
buildozer.spec konfigurasi build APK
```

## Menjalankan di komputer (untuk uji cepat)
```bash
pip install kivy
python main.py
```

## Membuat APK

### Cara 1 — GitHub Actions (paling mudah, tanpa install apa pun)
1. Buat repository GitHub, unggah seluruh isi folder ini (termasuk `.github/`).
2. Buka tab **Actions** → workflow **Build APK** → tunggu selesai (±15–30 menit pertama).
3. Unduh APK dari bagian **Artifacts**, kirim ke HP, lalu instal
   (izinkan *Install dari sumber tidak dikenal*).

### Cara 2 — Linux / WSL2 (Ubuntu)
```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool \
    pkg-config zlib1g-dev libncurses5-dev libffi-dev libssl-dev cmake
pip install --user buildozer cython==0.29.36
buildozer android debug          # hasil: bin/catatanpengeluaran-1.0.0-*-debug.apk
```
Build pertama mengunduh Android SDK/NDK (beberapa GB) dan butuh waktu lama.

## Catatan
- Data disimpan di penyimpanan privat aplikasi; menghapus aplikasi menghapus datanya.
- Tombol **Isi data contoh** di tab Profil berguna untuk demo ke dosen.
