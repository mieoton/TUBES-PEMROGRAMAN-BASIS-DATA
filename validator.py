import re


def validasi_barang(kode: str, nama: str, kategori: str, beli_str: str, jual_str: str, stok_str: str, min_str: str):
    kode = kode.strip().upper()
    nama = nama.strip()
    kategori = kategori.strip()

    if not re.match(r"^DIY-\d{3,6}$", kode):
        raise ValueError("Format Kode Barang wajib DIY-XXX (contoh: DIY-001 atau DIY-0001).")

    if len(nama) < 3:
        raise ValueError("Nama barang minimal 3 karakter.")

    if not kategori:
        raise ValueError("Kategori wajib dipilih.")

    try:
        beli = int(beli_str)
        jual = int(jual_str)
        stok = int(stok_str)
        stok_min = int(min_str)
    except ValueError:
        raise ValueError("Harga, stok, dan stok minimum wajib berupa angka bulat.")

    if beli <= 0 or jual <= 0:
        raise ValueError("Harga beli dan harga jual harus lebih dari 0.")

    if jual < beli:
        raise ValueError("Harga jual tidak boleh lebih rendah dari harga beli.")

    if stok < 0 or stok_min < 0:
        raise ValueError("Stok dan stok minimum tidak boleh bernilai negatif.")

    return {
        "kode": kode,
        "nama": nama,
        "kategori": kategori,
        "beli": beli,
        "jual": jual,
        "stok": stok,
        "stok_min": stok_min,
    }


def validasi_jumlah_transaksi(qty_str: str) -> int:
    try:
        qty = int(qty_str)
    except ValueError:
        raise ValueError("Jumlah transaksi wajib berupa angka bulat.")
    if qty <= 0:
        raise ValueError("Jumlah transaksi harus minimal 1 pcs.")
    return qty