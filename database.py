import sqlite3
import os
import sys

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_NAME = os.path.join(BASE_DIR, "bertahan.db")

def get_connection():
    """
    Membuka koneksi ke database SQLite dengan mengaktifkan Foreign Key support
    dan format hasil query berupa dictionary-like (sqlite3.Row).
    """
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """
    Membuat tabel users, kategori, dan transaksi jika belum ada (IF NOT EXISTS).
    Juga menginisialisasi kategori default dan migrasi kolom secara aman.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            pin TEXT NOT NULL,
            budget_bulanan REAL NOT NULL DEFAULT 0,
            sisa_saldo REAL NOT NULL DEFAULT 0,
            persona TEXT DEFAULT 'Anak Kos Lurus-Lurus Aja',
            target_tanggal TEXT,
            last_reset_at TEXT
        );
    """)

    cursor.execute("PRAGMA table_info(users);")
    user_columns = [col[1] for col in cursor.fetchall()]
    if "persona" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN persona TEXT DEFAULT 'Anak Kos Lurus-Lurus Aja';")
    if "target_tanggal" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN target_tanggal TEXT;")
    if "last_reset_at" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN last_reset_at TEXT;")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kategori (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_kategori TEXT NOT NULL UNIQUE,
            tipe TEXT NOT NULL DEFAULT 'pengeluaran'
        );
    """)

    cursor.execute("PRAGMA table_info(kategori);")
    kategori_columns = [col[1] for col in cursor.fetchall()]
    if "tipe" not in kategori_columns:
        cursor.execute("ALTER TABLE kategori ADD COLUMN tipe TEXT NOT NULL DEFAULT 'pengeluaran';")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            kategori_id INTEGER,
            nominal REAL NOT NULL,
            tipe TEXT NOT NULL CHECK (tipe IN ('pemasukan', 'pengeluaran')),
            tanggal TEXT NOT NULL,
            catatan TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (kategori_id) REFERENCES kategori(id) ON DELETE SET NULL
        );
    """)

    cursor.execute("PRAGMA table_info(transaksi);")
    tx_columns = [col[1] for col in cursor.fetchall()]
    if "catatan" not in tx_columns:
        cursor.execute("ALTER TABLE transaksi ADD COLUMN catatan TEXT;")

    if "path_foto_struk" in tx_columns:
        try:
            cursor.execute("ALTER TABLE transaksi DROP COLUMN path_foto_struk;")
        except Exception:
            pass

    kategori_default = [
        ("F&B", "pengeluaran"),
        ("Transport", "pengeluaran"),
        ("Gaya Hidup", "pengeluaran"),
        ("Sewa Kos & Tagihan", "pengeluaran"),
        ("Belanja Bulanan", "pengeluaran"),
        ("Kesehatan & Darurat", "pengeluaran"),
        ("Lain-lain", "pengeluaran"),
        ("Rokok/Vape", "pengeluaran"),
        ("Top-up Game", "pengeluaran"),
        ("Kopi/Nongkrong", "pengeluaran"),
        ("Skincare/Makeup", "pengeluaran"),
        ("Tugas/Print", "pengeluaran"),
        ("Kebutuhan Mandi", "pengeluaran"),
        ("Infrastruktur Kos (Sapu/Pel/Lampu)", "pengeluaran"),
        ("Tagihan (Token/Air/Galon)", "pengeluaran"),
        ("Kiriman Ortu", "pemasukan"),
        ("Hasil Proyek/Kerja", "pemasukan"),
        ("Ngutang/Pinjaman", "pemasukan"),
        ("Makan Berat", "pengeluaran"),
        ("Tagihan Kos", "pengeluaran"),
        ("Belanja Online", "pengeluaran"),
        ("Lainnya", "pemasukan"),
    ]

    for nama_kat, tipe_kat in kategori_default:
        cursor.execute("""
            INSERT OR IGNORE INTO kategori (nama_kategori, tipe)
            VALUES (?, ?);
        """, (nama_kat, tipe_kat))
        cursor.execute("""
            UPDATE kategori SET tipe = ? WHERE nama_kategori = ?;
        """, (tipe_kat, nama_kat))

    conn.commit()
    conn.close()
    print("Database BERTAHAN.ID berhasil diinisialisasi!")

if __name__ == "__main__":
    init_db()
