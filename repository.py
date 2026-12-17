import csv
import logging
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from db import engine


def catat_log(aksi: str, status: str, detail: str):
    sql = "INSERT INTO log_aktivitas (aksi, status, detail) VALUES (:aksi, :status, :detail)"
    try:
        with engine.begin() as conn:
            conn.execute(text(sql), {"aksi": aksi, "status": status, "detail": detail})
    except SQLAlchemyError as e:
        logging.error(f"Gagal menulis audit log: {e}")


def ambil_semua_barang(keyword: str = "", kategori: str = "Semua"):
    query = "SELECT * FROM barang WHERE 1=1"
    params = {}

    if keyword.strip():
        query += " AND (kode_barang LIKE :kw OR nama_barang LIKE :kw)"
        params["kw"] = f"%{keyword.strip()}%"

    if kategori and kategori != "Semua":
        query += " AND kategori = :kat"
        params["kat"] = kategori

    query += " ORDER BY id DESC"

    with engine.connect() as conn:
        return conn.execute(text(query), params).mappings().all()


def tambah_barang(data: dict):
    sql = """
    INSERT INTO barang (kode_barang, nama_barang, kategori, harga_beli, harga_jual, stok, stok_minimum)
    VALUES (:kode, :nama, :kategori, :beli, :jual, :stok, :stok_min)
    """
    try:
        with engine.begin() as conn:
            conn.execute(text(sql), data)
        catat_log("TAMBAH_BARANG", "BERHASIL", f"Menambah {data['kode']} - {data['nama']}")
    except IntegrityError:
        catat_log("TAMBAH_BARANG", "DITOLAK", f"Duplikat kode {data['kode']}")
        raise ValueError(f"Kode barang '{data['kode']}' sudah terdaftar.")


def ubah_barang(data: dict):
    sql = """
    UPDATE barang
    SET nama_barang = :nama,
        kategori = :kategori,
        harga_beli = :beli,
        harga_jual = :jual,
        stok_minimum = :stok_min,
        stok = :stok
    WHERE kode_barang = :kode
    """
    with engine.begin() as conn:
        res = conn.execute(text(sql), data)
        if res.rowcount == 0:
            raise ValueError(f"Kode barang '{data['kode']}' tidak ditemukan.")
    catat_log("UBAH_BARANG", "BERHASIL", f"Memperbarui info {data['kode']}")

def hapus_barang(kode: str):
    sql = "DELETE FROM barang WHERE UPPER(TRIM(kode_barang)) = :kode"
    with engine.begin() as conn:
        res = conn.execute(text(sql), {"kode": kode.strip().upper()})
        if res.rowcount == 0:
            raise ValueError(f"Kode barang '{kode}' tidak ditemukan.")
    catat_log("HAPUS_BARANG", "BERHASIL", f"Menghapus barang {kode}")


def hapus_banyak_barang(daftar_kode: list[str]) -> int:
    if not daftar_kode:
        return 0
    kode_bersih = [k.strip().upper() for k in daftar_kode if k.strip()]
    from sqlalchemy import bindparam
    sql = "DELETE FROM barang WHERE UPPER(TRIM(kode_barang)) IN :kodes"
    stmt = text(sql).bindparams(bindparam("kodes", expanding=True))
    with engine.begin() as conn:
        res = conn.execute(stmt, {"kodes": kode_bersih})
        jumlah = res.rowcount
    catat_log("HAPUS_MASSAL", "BERHASIL", f"Menghapus {jumlah} barang sekaligus")
    return jumlah

def proses_transaksi_stok(kode: str, jenis: str, jumlah: int, keterangan: str = ""):
    """
    Transaksi ACID (COMMIT / ROLLBACK):
    Mengubah stok di tabel 'barang' sekaligus mencatat ke 'riwayat_transaksi'.
    """
    with engine.begin() as conn:
        row = conn.execute(
            text("SELECT nama_barang, harga_beli, harga_jual, stok FROM barang WHERE kode_barang = :kode FOR UPDATE"),
            {"kode": kode}
        ).mappings().first()

        if not row:
            raise ValueError(f"Barang dengan kode '{kode}' tidak ditemukan.")

        if jenis == "KELUAR":
            if row["stok"] < jumlah:
                catat_log("PENJUALAN", "DITOLAK", f"Stok {kode} tidak cukup (sisa {row['stok']}, minta {jumlah})")
                raise ValueError(f"Stok tidak mencukupi! Sisa stok {row['nama_barang']}: {row['stok']} pcs.")
            stok_baru = row["stok"] - jumlah
            total_nilai = row["harga_jual"] * jumlah
            ket_final = keterangan or "Penjualan Kasir"
        elif jenis == "MASUK":
            stok_baru = row["stok"] + jumlah
            total_nilai = row["harga_beli"] * jumlah
            ket_final = keterangan or "Restock Gudang"
        else:
            raise ValueError("Jenis transaksi tidak valid.")

        conn.execute(
            text("UPDATE barang SET stok = :stok WHERE kode_barang = :kode"),
            {"stok": stok_baru, "kode": kode}
        )

        conn.execute(
            text("""
                INSERT INTO riwayat_transaksi (kode_barang, nama_barang, jenis_transaksi, jumlah, total_nilai, keterangan)
                VALUES (:kode, :nama, :jenis, :jumlah, :total, :ket)
            """),
            {
                "kode": kode,
                "nama": row["nama_barang"],
                "jenis": jenis,
                "jumlah": jumlah,
                "total": total_nilai,
                "ket": ket_final,
            }
        )

    catat_log(f"TRANSAKSI_{jenis}", "BERHASIL", f"{kode} ({jumlah} pcs) - {ket_final}")
    return stok_baru, total_nilai


def import_csv_massal(filepath: str) -> int:
    """
    Membaca file CSV dan menyisipkan/memperbarui ribuan baris secara batch dalam satu transaksi ACID.
    Format kolom CSV: kode_barang,nama_barang,kategori,harga_beli,harga_jual,stok,stok_minimum
    """
    rows_to_insert = []
    with open(filepath, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows_to_insert.append({
                "kode": r["kode_barang"].strip().upper(),
                "nama": r["nama_barang"].strip(),
                "kat": r["kategori"].strip(),
                "beli": int(r["harga_beli"]),
                "jual": int(r["harga_jual"]),
                "stok": int(r["stok"]),
                "min": int(r.get("stok_minimum", 10)),
            })

    if not rows_to_insert:
        return 0

    sql = """
    INSERT INTO barang (kode_barang, nama_barang, kategori, harga_beli, harga_jual, stok, stok_minimum)
    VALUES (:kode, :nama, :kat, :beli, :jual, :stok, :min)
    ON DUPLICATE KEY UPDATE
        nama_barang = VALUES(nama_barang),
        kategori = VALUES(kategori),
        harga_beli = VALUES(harga_beli),
        harga_jual = VALUES(harga_jual),
        stok = stok + VALUES(stok)
    """
    with engine.begin() as conn:
        conn.execute(text(sql), rows_to_insert)

    catat_log("IMPORT_CSV", "BERHASIL", f"Berhasil impor {len(rows_to_insert)} baris dari CSV")
    return len(rows_to_insert)


def export_csv_barang(filepath: str) -> int:
    data = ambil_semua_barang()
    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["kode_barang", "nama_barang", "kategori", "harga_beli", "harga_jual", "stok", "stok_minimum"])
        for r in data:
            writer.writerow([r["kode_barang"], r["nama_barang"], r["kategori"], r["harga_beli"], r["harga_jual"], r["stok"], r["stok_minimum"]])
    return len(data)


def ambil_riwayat_transaksi(limit: int = 100):
    sql = "SELECT * FROM riwayat_transaksi ORDER BY id DESC LIMIT :lim"
    with engine.connect() as conn:
        return conn.execute(text(sql), {"lim": limit}).mappings().all()


def ambil_log_aktivitas(limit: int = 100):
    sql = "SELECT * FROM log_aktivitas ORDER BY id DESC LIMIT :lim"
    with engine.connect() as conn:
        return conn.execute(text(sql), {"lim": limit}).mappings().all()


def ringkasan_aset():
    sql = """
    SELECT
        COUNT(*) AS total_sku,
        COALESCE(SUM(stok), 0) AS total_unit,
        COALESCE(SUM(stok * harga_beli), 0) AS nilai_aset,
        COALESCE(SUM(CASE WHEN stok <= stok_minimum THEN 1 ELSE 0 END), 0) AS stok_kritis
    FROM barang
    """
    with engine.connect() as conn:
        return conn.execute(text(sql)).mappings().first()