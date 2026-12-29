import csv
import logging
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from db import engine
from auth import verifikasi_password


def autentikasi_user(username: str, password: str) -> dict | None:
    """Validasi kredensial login terhadap tabel users."""
    uname = username.strip().lower()
    if not uname or not password:
        return None
    sql = """
    SELECT id, username, nama_lengkap, password_hash, role, aktif
    FROM users
    WHERE LOWER(username) = :uname
    LIMIT 1
    """
    with engine.connect() as conn:
        row = conn.execute(text(sql), {"uname": uname}).mappings().first()

    if not row or not row["aktif"]:
        return None
    if not verifikasi_password(password, row["password_hash"]):
        return None

    return {
        "id": row["id"],
        "username": row["username"],
        "nama_lengkap": row["nama_lengkap"],
        "role": row["role"],
    }


def ambil_semua_users():
    sql = """
    SELECT id, username, nama_lengkap, role, aktif, created_at
    FROM users
    ORDER BY id ASC
    """
    with engine.connect() as conn:
        return conn.execute(text(sql)).mappings().all()


def catat_log(aksi: str, status: str, detail: str, user_id: int | None = None):
    sql = "INSERT INTO log_aktivitas (aksi, status, detail, user_id) VALUES (:aksi, :status, :detail, :uid)"
    try:
        with engine.begin() as conn:
            conn.execute(text(sql), {"aksi": aksi, "status": status, "detail": detail, "uid": user_id})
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


def tambah_barang(data: dict, user_id: int | None = None):
    sql = """
    INSERT INTO barang (kode_barang, nama_barang, kategori, harga_beli, harga_jual, stok, stok_minimum)
    VALUES (:kode, :nama, :kategori, :beli, :jual, :stok, :stok_min)
    """
    try:
        with engine.begin() as conn:
            conn.execute(text(sql), data)
        catat_log("TAMBAH_BARANG", "BERHASIL", f"Menambah {data['kode']} - {data['nama']}", user_id=user_id)
    except IntegrityError:
        catat_log("TAMBAH_BARANG", "DITOLAK", f"Duplikat kode {data['kode']}", user_id=user_id)
        raise ValueError(f"Kode barang '{data['kode']}' sudah terdaftar.")


def ubah_barang(data: dict, user_id: int | None = None):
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
    catat_log("UBAH_BARANG", "BERHASIL", f"Memperbarui info {data['kode']}", user_id=user_id)

def hapus_barang(kode: str, user_id: int | None = None):
    sql = "DELETE FROM barang WHERE UPPER(TRIM(kode_barang)) = :kode"
    with engine.begin() as conn:
        res = conn.execute(text(sql), {"kode": kode.strip().upper()})
        if res.rowcount == 0:
            raise ValueError(f"Kode barang '{kode}' tidak ditemukan.")
    catat_log("HAPUS_BARANG", "BERHASIL", f"Menghapus barang {kode}", user_id=user_id)


def hapus_banyak_barang(daftar_kode: list[str], user_id: int | None = None) -> int:
    if not daftar_kode:
        return 0
    kode_bersih = [k.strip().upper() for k in daftar_kode if k.strip()]
    from sqlalchemy import bindparam
    sql = "DELETE FROM barang WHERE UPPER(TRIM(kode_barang)) IN :kodes"
    stmt = text(sql).bindparams(bindparam("kodes", expanding=True))
    with engine.begin() as conn:
        res = conn.execute(stmt, {"kodes": kode_bersih})
        jumlah = res.rowcount
    catat_log("HAPUS_MASSAL", "BERHASIL", f"Menghapus {jumlah} barang sekaligus", user_id=user_id)
    return jumlah

def proses_transaksi_stok(kode: str, jenis: str, jumlah: int, keterangan: str = "", user_id: int | None = None):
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
                catat_log("PENJUALAN", "DITOLAK", f"Stok {kode} tidak cukup (sisa {row['stok']}, minta {jumlah})", user_id=user_id)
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
                INSERT INTO riwayat_transaksi (kode_barang, nama_barang, jenis_transaksi, jumlah, total_nilai, keterangan, user_id)
                VALUES (:kode, :nama, :jenis, :jumlah, :total, :ket, :uid)
            """),
            {
                "kode": kode,
                "nama": row["nama_barang"],
                "jenis": jenis,
                "jumlah": jumlah,
                "total": total_nilai,
                "ket": ket_final,
                "uid": user_id,
            }
        )

    catat_log(f"TRANSAKSI_{jenis}", "BERHASIL", f"{kode} ({jumlah} pcs) - {ket_final}", user_id=user_id)
    return stok_baru, total_nilai


def import_csv_massal(filepath: str, user_id: int | None = None) -> int:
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

    catat_log("IMPORT_CSV", "BERHASIL", f"Berhasil impor {len(rows_to_insert)} baris dari CSV", user_id=user_id)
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


def ambil_barang_kritis():
    sql = """
    SELECT * FROM barang
    WHERE stok <= stok_minimum
    ORDER BY (stok - stok_minimum) ASC, nama_barang ASC
    """
    with engine.connect() as conn:
        return conn.execute(text(sql)).mappings().all()


def proses_transaksi_keranjang(items: list[dict], keterangan: str = "", user_id: int | None = None):
    """
    Transaksi ACID multi-item untuk Kasir Penjualan.
    Seluruh item diproses dalam satu transaksi database: jika satu item stoknya
    tidak cukup atau tidak ditemukan, semua perubahan otomatis di-rollback.
    """
    if not items:
        raise ValueError("Keranjang belanja masih kosong.")

    gabung = {}
    for item in items:
        kode = str(item["kode"]).strip().upper()
        qty = int(item["jumlah"])
        if qty <= 0:
            raise ValueError(f"Jumlah untuk barang '{kode}' harus minimal 1 pcs.")
        gabung[kode] = gabung.get(kode, 0) + qty

    ket_final = keterangan.strip() or "Penjualan Kasir (Keranjang)"
    detail_items = []
    total_unit = 0
    total_nilai = 0

    try:
        with engine.begin() as conn:
            baris_terkunci = {}
            for kode in sorted(gabung.keys()):
                row = conn.execute(
                    text("SELECT kode_barang, nama_barang, harga_jual, stok FROM barang WHERE kode_barang = :kode FOR UPDATE"),
                    {"kode": kode},
                ).mappings().first()

                if not row:
                    raise ValueError(f"Barang dengan kode '{kode}' tidak ditemukan.")

                qty = gabung[kode]
                if row["stok"] < qty:
                    raise ValueError(
                        f"Stok tidak cukup untuk {row['nama_barang']} ({kode}). "
                        f"Sisa: {row['stok']} pcs, diminta: {qty} pcs. Seluruh transaksi dibatalkan."
                    )
                baris_terkunci[kode] = row

            for kode in sorted(gabung.keys()):
                row = baris_terkunci[kode]
                qty = gabung[kode]
                stok_baru = row["stok"] - qty
                subtotal = row["harga_jual"] * qty

                conn.execute(
                    text("UPDATE barang SET stok = :stok WHERE kode_barang = :kode"),
                    {"stok": stok_baru, "kode": kode},
                )
                conn.execute(
                    text("""
                        INSERT INTO riwayat_transaksi (kode_barang, nama_barang, jenis_transaksi, jumlah, total_nilai, keterangan, user_id)
                        VALUES (:kode, :nama, 'KELUAR', :jumlah, :total, :ket, :uid)
                    """),
                    {
                        "kode": kode,
                        "nama": row["nama_barang"],
                        "jumlah": qty,
                        "total": subtotal,
                        "ket": ket_final,
                        "uid": user_id,
                    },
                )
                detail_items.append(f"{kode}x{qty}")
                total_unit += qty
                total_nilai += subtotal
    except ValueError as ve:
        catat_log("PENJUALAN", "DITOLAK", f"Keranjang rollback: {ve}", user_id=user_id)
        raise

    catat_log(
        "TRANSAKSI_KELUAR",
        "BERHASIL",
        f"Keranjang ({', '.join(detail_items)}) total Rp{total_nilai:,} - {ket_final}",
        user_id=user_id,
    )
    return total_unit, total_nilai, len(gabung)


def ambil_riwayat_transaksi_filter(keyword: str = "", jenis: str = "Semua", periode: str = "Semua", limit: int = 500):
    query = """
    SELECT rt.*, COALESCE(u.nama_lengkap, '-') AS user_nama, COALESCE(u.username, '-') AS username
    FROM riwayat_transaksi rt
    LEFT JOIN users u ON u.id = rt.user_id
    WHERE 1=1
    """
    params = {"lim": limit}

    if keyword.strip():
        query += " AND (rt.kode_barang LIKE :kw OR rt.nama_barang LIKE :kw OR rt.keterangan LIKE :kw)"
        params["kw"] = f"%{keyword.strip()}%"

    if jenis in ("MASUK", "KELUAR"):
        query += " AND rt.jenis_transaksi = :jenis"
        params["jenis"] = jenis

    if periode == "Hari Ini":
        query += " AND DATE(rt.waktu) = CURDATE()"
    elif periode == "7 Hari":
        query += " AND rt.waktu >= DATE_SUB(NOW(), INTERVAL 7 DAY)"
    elif periode == "30 Hari":
        query += " AND rt.waktu >= DATE_SUB(NOW(), INTERVAL 30 DAY)"

    query += " ORDER BY rt.id DESC LIMIT :lim"

    with engine.connect() as conn:
        return conn.execute(text(query), params).mappings().all()


def export_csv_riwayat(filepath: str, keyword: str = "", jenis: str = "Semua", periode: str = "Semua", user_id: int | None = None) -> int:
    data = ambil_riwayat_transaksi_filter(keyword=keyword, jenis=jenis, periode=periode, limit=5000)
    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["waktu", "kode_barang", "nama_barang", "jenis_transaksi", "jumlah", "total_nilai", "petugas", "keterangan"])
        for r in data:
            writer.writerow([
                str(r["waktu"]),
                r["kode_barang"],
                r["nama_barang"],
                r["jenis_transaksi"],
                r["jumlah"],
                r["total_nilai"],
                r["user_nama"],
                r["keterangan"] or "",
            ])
    catat_log("EXPORT_CSV", "BERHASIL", f"Ekspor {len(data)} baris riwayat transaksi", user_id=user_id)
    return len(data)


def ambil_log_aktivitas(limit: int = 100):
    sql = "SELECT * FROM log_aktivitas ORDER BY id DESC LIMIT :lim"
    with engine.connect() as conn:
        return conn.execute(text(sql), {"lim": limit}).mappings().all()


def ambil_log_aktivitas_filter(status: str = "Semua", aksi: str = "Semua", limit: int = 500):
    query = """
    SELECT l.*, COALESCE(u.nama_lengkap, '-') AS user_nama, COALESCE(u.username, '-') AS username
    FROM log_aktivitas l
    LEFT JOIN users u ON u.id = l.user_id
    WHERE 1=1
    """
    params = {"lim": limit}

    if status in ("BERHASIL", "DITOLAK", "GAGAL"):
        query += " AND l.status = :status"
        params["status"] = status

    if aksi and aksi != "Semua":
        query += " AND l.aksi = :aksi"
        params["aksi"] = aksi

    query += " ORDER BY l.id DESC LIMIT :lim"

    with engine.connect() as conn:
        return conn.execute(text(query), params).mappings().all()


def ambil_daftar_aksi_log() -> list[str]:
    sql = "SELECT DISTINCT aksi FROM log_aktivitas ORDER BY aksi ASC"
    with engine.connect() as conn:
        return [r[0] for r in conn.execute(text(sql)).all()]


def ambil_rekap_laporan():
    sql_ringkasan = """
    SELECT
        COUNT(*) AS total_trx_keluar,
        COALESCE(SUM(rt.jumlah), 0) AS total_unit_terjual,
        COALESCE(SUM(rt.total_nilai), 0) AS omzet,
        COALESCE(SUM(CASE WHEN b.harga_beli IS NOT NULL THEN rt.jumlah * b.harga_beli ELSE 0 END), 0) AS estimasi_modal,
        COALESCE(SUM(CASE WHEN b.harga_beli IS NOT NULL THEN rt.total_nilai - (rt.jumlah * b.harga_beli) ELSE 0 END), 0) AS estimasi_laba
    FROM riwayat_transaksi rt
    LEFT JOIN barang b ON b.kode_barang = rt.kode_barang
    WHERE rt.jenis_transaksi = 'KELUAR'
    """

    sql_terlaris = """
    SELECT
        rt.kode_barang,
        MAX(rt.nama_barang) AS nama_barang,
        COALESCE(MAX(b.kategori), '-') AS kategori,
        SUM(rt.jumlah) AS total_terjual,
        SUM(rt.total_nilai) AS total_omzet
    FROM riwayat_transaksi rt
    LEFT JOIN barang b ON b.kode_barang = rt.kode_barang
    WHERE rt.jenis_transaksi = 'KELUAR'
    GROUP BY rt.kode_barang
    ORDER BY total_terjual DESC
    LIMIT 10
    """

    sql_kat_barang = """
    SELECT
        kategori,
        COUNT(*) AS total_sku,
        COALESCE(SUM(stok), 0) AS total_stok,
        COALESCE(SUM(stok * harga_beli), 0) AS nilai_aset,
        COALESCE(SUM(CASE WHEN stok <= stok_minimum THEN 1 ELSE 0 END), 0) AS stok_kritis
    FROM barang
    GROUP BY kategori
    ORDER BY kategori ASC
    """

    sql_kat_jual = """
    SELECT
        b.kategori,
        COALESCE(SUM(rt.jumlah), 0) AS unit_terjual,
        COALESCE(SUM(rt.total_nilai), 0) AS omzet
    FROM riwayat_transaksi rt
    INNER JOIN barang b ON b.kode_barang = rt.kode_barang
    WHERE rt.jenis_transaksi = 'KELUAR'
    GROUP BY b.kategori
    """

    with engine.connect() as conn:
        ringkasan = dict(conn.execute(text(sql_ringkasan)).mappings().first())
        terlaris = conn.execute(text(sql_terlaris)).mappings().all()
        kat_barang = conn.execute(text(sql_kat_barang)).mappings().all()
        kat_jual = {r["kategori"]: r for r in conn.execute(text(sql_kat_jual)).mappings().all()}

    per_kategori = []
    for k in kat_barang:
        j = kat_jual.get(k["kategori"])
        per_kategori.append({
            "kategori": k["kategori"],
            "total_sku": int(k["total_sku"]),
            "total_stok": int(k["total_stok"]),
            "nilai_aset": int(k["nilai_aset"]),
            "stok_kritis": int(k["stok_kritis"]),
            "unit_terjual": int(j["unit_terjual"]) if j else 0,
            "omzet": int(j["omzet"]) if j else 0,
        })

    return {
        "ringkasan": ringkasan,
        "terlaris": terlaris,
        "per_kategori": per_kategori,
    }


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