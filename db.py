import os
import logging
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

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

    ddl_log = """
    CREATE TABLE IF NOT EXISTS log_aktivitas (
        id INT AUTO_INCREMENT PRIMARY KEY,
        aksi VARCHAR(50) NOT NULL,
        status ENUM('BERHASIL', 'DITOLAK', 'GAGAL') NOT NULL,
        detail TEXT,
        waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB;
    """

    try:
        with engine.begin() as conn:
            conn.execute(text(ddl_barang))
            conn.execute(text(ddl_transaksi))
            conn.execute(text(ddl_log))
        return True, "Database siap."
    except SQLAlchemyError as e:
        logging.error(f"Init DB gagal: {e}")
        return False, f"Gagal terhubung ke MySQL: {e}"