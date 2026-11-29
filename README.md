# 🔥 BERTAHAN.ID

> **"Pencatat keuangan anak kos yang jujur. Terlalu jujur, malah."**  
> *"Karena budgeting itu self-care, bukan self-harm."*

![Python](https://img.shields.io/badge/Python-3.10%2B-black?style=for-the-badge&logo=python&logoColor=FFE156)
![Eel](https://img.shields.io/badge/UI-Eel%20%2B%20Neo--Brutalism-FF5C9D?style=for-the-badge)
![SQLite](https://img.shields.io/badge/Database-SQLite3-7CFF6B?style=for-the-badge&logo=sqlite&logoColor=black)
![License](https://img.shields.io/badge/License-MIT-82CFFF?style=for-the-badge)

**BERTAHAN.ID** adalah aplikasi desktop pencatat keuangan khusus anak kos yang tidak akan memanjakanmu dengan kalimat motivasi palsu. Setiap kali kamu mencatat pengeluaran konsumtif—seperti ngopi estetik, top-up gacha, beli skincare, atau checkout keranjang oren tengah malam—si **BRUTAL** akan langsung mengejek kebiasaanmu sesuai **persona** yang kamu pilih sendiri.

---

## ✨ Fitur Utama

- **🎭 Multi-Persona & Combo Roasting (`si BRUTAL`)**
  - Pilih satu atau borong beberapa persona sekaligus: *Perokok*, *Gamer*, *Anak Nongkrong*, *Skincare*, *Shopaholic*, *Anak Konser/Hiburan*, atau *Anak Kos Lurus-Lurus Aja*.
  - Sistem otomatis mendeteksi **penyakit lama yang kambuh**, **anak alim yang mulai terjerumus**, hingga **kombinasi maut** (misal: *Perokok + Anak Nongkrong* atau *borong 3+ persona*).
  - **Modifier Konteks Otomatis**: Ejekan ekstra kalau saldo tinggal ≤ Rp 100.000, transaksi di tanggal tua (≥ tanggal 20), kategori yang sama dibeli ≥ 3x sebulan, atau transaksi impulsif tengah malam.
  - *Tenang, pengeluaran wajib seperti Tagihan Kos, Tugas/Print, atau Kebutuhan Mandi tidak akan dituduh "jajan di tanggal tua".*

- **⏳ Indikator Bertahan Hidup (Target Tanggal Fleksibel)**
  - Tentukan tanggal target bertahan hidupmu (bisa diubah kapan saja langsung dari dashboard).
  - Status otomatis terbagi menjadi 4 kasta:
    - 👑 **Sultan Detected** — Sisa uang lebih dari cukup buat hidup mewah.
    - 😎 **Aman Bos** — Cukup untuk gaya hidup Nasi Padang tiap hari.
    - ⚠️ **Warning** — Waktunya turun kasta masak sendiri.
    - 🚨 **Kritis** — Siap-siap puasa Daud atau pinjam teman.

- **🔥 Audit Dosaku**
  - Memisahkan **pengeluaran wajib** (kos, token, tugas/print, mandi, kesehatan) dari **dosa konsumtif** sebenarnya.
  - Menemukan **Dosa Terbesar** (nominal terbanyak), **Bocor Halus** (sering beli tapi nggak kerasa), dan memberi **Vonis Persona** lengkap dengan status saldo akhir.

- **📜 CRUD Transaksi, Filter & Export CSV**
  - Tambah, Edit (`✏️`), Hapus (`🗑️` + saldo otomatis pulih), dan tambahkan catatan singkat di setiap transaksi.
  - Filter riwayat berdasarkan **Bulan** dan **Kategori**.
  - **📥 Export CSV** langsung dari dashboard (mendukung filter aktif dan format ramah Microsoft Excel).

- **🔐 Keamanan & Kenyamanan**
  - PIN di-hash menggunakan **SHA-256** di database SQLite lokal.
  - **Anti-Logout saat Refresh (`F5`)** selama sesi aplikasi masih berjalan.
  - **Reset Budget Bulanan** dengan pilihan hapus bersih riwayat atau arsipkan transaksi lama.

---

## 🛠️ Teknologi yang Digunakan

- **Backend**: Python 3 (`eel`, `sqlite3`, `hashlib`, `csv`)
- **Frontend**: HTML5, CSS3 (Tema **Neo-Brutalism**), Vanilla JavaScript
- **Database**: SQLite (`bertahan.db` dibuat otomatis secara lokal)

---

## 🚀 Cara Menjalankan Aplikasi

### Prasyarat
1. **Python 3.10+** sudah terinstal di sistem Anda.
2. **Google Chrome** terinstal (digunakan oleh Eel untuk menampilkan jendela aplikasi).

### Langkah Instalasi

1. **Clone repository ini:**
   ```bash
   git clone https://github.com/peter-art2/BERTAHAN.ID.git
   cd BERTAHAN.ID
   ```

2. **Install dependency:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Jalankan aplikasi:**
   ```bash
   python main.py
   ```
   > Database `bertahan.db` beserta 22 kategori bawaan anak kos akan dibuat otomatis saat aplikasi pertama kali dijalankan.

---

## 📦 Build Menjadi Aplikasi Desktop (`.exe` Windows)

Ingin membungkus aplikasi ini agar bisa dijalankan tanpa membuka terminal?

1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```
2. Jalankan perintah build (`--onedir` direkomendasikan agar startup instan dan database `bertahan.db` tersimpan aman di samping `.exe`):
   ```bash
   python -m eel main.py web --name "BERTAHAN" --onedir --noconsole --clean --noconfirm
   ```
3. Hasil aplikasi siap pakai akan tersedia di folder `dist/BERTAHAN/BERTAHAN.exe`.

---

## 📁 Struktur Proyek

```text
Projek_EApp/
├── main.py              # Entry point Eel & seluruh logika backend
├── database.py          # Inisialisasi & migrasi skema SQLite
├── requirements.txt     # Daftar dependency Python
├── .gitignore           # Pengecualian file lokal, DB, & build
└── web/
    ├── index.html       # Struktur antarmuka Auth & Dashboard
    ├── style.css        # Stylesheet tema Neo-Brutalism
    └── script.js        # Interaksi UI & jembatan Eel
```

---

## ⚠️ Disclaimer

Aplikasi ini dibuat untuk membantu anak kos sadar diri soal kondisi finansialnya dengan pendekatan humor sarkas. Jika kamu tersinggung oleh sindiran **si BRUTAL**, kemungkinan besar sindiran itu memang akurat. 😉

---

## 📄 Lisensi

Proyek ini dilisensikan di bawah **MIT License** — lihat file [LICENSE](LICENSE) untuk detailnya. Bebas dipakai, dimodifikasi, dan dibagikan ke sesama anak kos yang butuh tamparan realita.
