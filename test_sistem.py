import time
import pytest
from sqlalchemy import text
from db import engine, init_database
from validator import validasi_barang
from repository import (
    tambah_barang,
    ambil_semua_barang,
    proses_transaksi_stok,
    hapus_barang,
)


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    ok, _ = init_database()
    assert ok is True
    yield
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM barang WHERE kode_barang LIKE 'DIY-9%'"))


def test_01_validasi_aturan_bisnis():
    with pytest.raises(ValueError):
        validasi_barang("SALAH-01", "Tumbler", "Peralatan Minum", "10000", "20000", "5", "2")
    with pytest.raises(ValueError):
        validasi_barang("DIY-9991", "Boneka", "Gaya Hidup", "50000", "30000", "5", "2")


def test_02_crud_dan_transaksi_acid():
    data = validasi_barang("DIY-9991", "Tumbler Uji Coba", "Peralatan Minum", "20000", "35000", "10", "3")
    tambah_barang(data)

    # Uji penjualan valid (stok berkurang dari 10 ke 6)
    stok_sisa, _ = proses_transaksi_stok("DIY-9991", "KELUAR", 4, "Uji PyTest")
    assert stok_sisa == 6

    # Uji rollback otomatis saat stok kurang (minta 100 padahal sisa 6)
    with pytest.raises(ValueError):
        proses_transaksi_stok("DIY-9991", "KELUAR", 100, "Uji Rollback")

    # Uji restock massal +5.000 pcs
    stok_akhir, _ = proses_transaksi_stok("DIY-9991", "MASUK", 5000, "Uji Restock 5000")
    assert stok_akhir == 5006


def test_03_keamanan_sql_injection():
    payload_berbahaya = "' OR '1'='1; DROP TABLE barang; --"
    hasil = ambil_semua_barang(keyword=payload_berbahaya)
    assert isinstance(hasil, list)


def test_04_benchmark_5000_data():
    batch = [
        {
            "kode": f"DIY-9{i:04d}",
            "nama": f"Produk DIY Batch #{i}",
            "kat": "Alat Tulis & Kantor",
            "beli": 2000,
            "jual": 5000,
            "stok": 50,
            "min": 10,
        }
        for i in range(1, 5001)
    ]

    t0 = time.perf_counter()
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO barang (kode_barang, nama_barang, kategori, harga_beli, harga_jual, stok, stok_minimum)
                VALUES (:kode, :nama, :kat, :beli, :jual, :stok, :min)
                ON DUPLICATE KEY UPDATE stok = VALUES(stok)
            """),
            batch,
        )
    durasi_insert_ms = (time.perf_counter() - t0) * 1000

    t1 = time.perf_counter()
    hasil_cari = ambil_semua_barang(keyword="Batch #4500")
    durasi_search_ms = (time.perf_counter() - t1) * 1000

    print(f"\n[BENCHMARK] Insert 5.000 data: {durasi_insert_ms:.2f} ms | Pencarian: {durasi_search_ms:.2f} ms")
    assert len(hasil_cari) >= 1
    assert durasi_insert_ms < 5000