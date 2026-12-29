import os
import logging
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from auth import hash_password

logging.basicConfig(
    filename="sistem_diy.log",
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

load_dotenv()

db_url = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.getenv("DB_NAME", "mrdiy_db"),
    query={"charset": "utf8mb4"},
)

engine = create_engine(
    db_url,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)


def init_database():
    ddl_barang = """
    CREATE TABLE IF NOT EXISTS barang (
        id INT AUTO_INCREMENT PRIMARY KEY,
        kode_barang VARCHAR(20) NOT NULL UNIQUE,
        nama_barang VARCHAR(120) NOT NULL,
        kategori VARCHAR(50) NOT NULL,
        harga_beli INT NOT NULL,
        harga_jual INT NOT NULL,
        stok INT NOT NULL DEFAULT 0,
        stok_minimum INT NOT NULL DEFAULT 10,
        INDEX idx_nama (nama_barang),
        INDEX idx_kategori (kategori)
    ) ENGINE=InnoDB;
    """

    ddl_transaksi = """
    CREATE TABLE IF NOT EXISTS riwayat_transaksi (
        id INT AUTO_INCREMENT PRIMARY KEY,
        kode_barang VARCHAR(20) NOT NULL,
        nama_barang VARCHAR(120) NOT NULL,
        jenis_transaksi ENUM('MASUK', 'KELUAR') NOT NULL,
        jumlah INT NOT NULL,
        total_nilai BIGINT NOT NULL,
        keterangan VARCHAR(200),
        waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB;
    """

    ddl_users = """
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50) NOT NULL UNIQUE,
        nama_lengkap VARCHAR(100) NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        role ENUM('ADMIN', 'KASIR') NOT NULL DEFAULT 'KASIR',
        aktif TINYINT(1) NOT NULL DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB;
    """

    ddl_log = """
    CREATE TABLE IF NOT EXISTS log_aktivitas (
        id INT AUTO_INCREMENT PRIMARY KEY,
        aksi VARCHAR(50) NOT NULL,
        status ENUM('BERHASIL', 'DITOLAK', 'GAGAL') NOT NULL,
        detail TEXT,
        waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        user_id INT NULL
    ) ENGINE=InnoDB;
    """

    try:
        with engine.begin() as conn:
            conn.execute(text(ddl_barang))
            conn.execute(text(ddl_users))
            conn.execute(text(ddl_transaksi))
            conn.execute(text(ddl_log))

            # Pastikan kolom user_id ada pada tabel lama
            for tabel in ("riwayat_transaksi", "log_aktivitas"):
                cek = conn.execute(
                    text("""
                        SELECT COUNT(*) FROM information_schema.COLUMNS
                        WHERE TABLE_SCHEMA = DATABASE()
                          AND TABLE_NAME = :tabel
                          AND COLUMN_NAME = 'user_id'
                    """),
                    {"tabel": tabel},
                ).scalar()
                if not cek:
                    conn.execute(text(f"ALTER TABLE `{tabel}` ADD COLUMN user_id INT NULL, ADD INDEX (`user_id`)"))

            # Seed akun default bila tabel users masih kosong
            jumlah_user = conn.execute(text("SELECT COUNT(*) FROM users")).scalar()
            if jumlah_user == 0:
                seed = [
                    {
                        "username": "admin",
                        "nama_lengkap": "Administrator",
                        "password_hash": hash_password("admin123"),
                        "role": "ADMIN",
                    },
                    {
                        "username": "kasir",
                        "nama_lengkap": "Kasir Toko",
                        "password_hash": hash_password("kasir123"),
                        "role": "KASIR",
                    },
                ]
                conn.execute(
                    text("""
                        INSERT INTO users (username, nama_lengkap, password_hash, role, aktif)
                        VALUES (:username, :nama_lengkap, :password_hash, :role, 1)
                    """),
                    seed,
                )
        return True, "Database siap."
    except SQLAlchemyError as e:
        logging.error(f"Init DB gagal: {e}")
        return False, f"Gagal terhubung ke MySQL: {e}"