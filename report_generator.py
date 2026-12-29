import html
import os
from datetime import datetime
from pathlib import Path


DEFAULT_REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "laporan")


def _esc(val) -> str:
    return html.escape(str(val if val is not None else ""))


def _rp(val) -> str:
    return f"Rp{int(val or 0):,}"


def _base_css() -> str:
    return """
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
        font-family: "Montserrat", "Segoe UI", "Open Sans", Arial, sans-serif;
        background: #eef2f5;
        color: #1f2937;
        padding: 24px;
    }
    .toolbar {
        max-width: 960px;
        margin: 0 auto 16px auto;
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: #2c3238;
        color: #ffffff;
        padding: 12px 18px;
        border-radius: 10px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
    }
    .toolbar-info { font-size: 13px; color: #e5e7eb; }
    .btn-print {
        background: #85bd5d;
        color: #1a2e05;
        border: none;
        padding: 9px 18px;
        border-radius: 7px;
        font-size: 13px;
        font-weight: 700;
        cursor: pointer;
    }
    .btn-print:hover { background: #6fa34b; color: #ffffff; }
    .sheet {
        max-width: 960px;
        margin: 0 auto;
        background: #ffffff;
        padding: 36px 40px;
        border-radius: 10px;
        box-shadow: 0 4px 18px rgba(0, 0, 0, 0.08);
    }
    .header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        border-bottom: 3px solid #5c8c3a;
        padding-bottom: 16px;
        margin-bottom: 22px;
    }
    .brand { font-size: 22px; font-weight: 800; color: #2c3238; letter-spacing: 0.4px; }
    .subtitle { font-size: 13px; color: #5c8c3a; font-weight: 600; margin-top: 3px; }
    .meta { text-align: right; font-size: 12px; color: #6b7280; line-height: 1.5; }
    .section-title {
        font-size: 14px;
        font-weight: 700;
        color: #2c3238;
        margin: 22px 0 10px 0;
        padding-left: 10px;
        border-left: 4px solid #5c8c3a;
    }
    .cards {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
        margin-bottom: 14px;
    }
    .cards-3 {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 12px;
        margin-bottom: 14px;
    }
    .card {
        border: 1px solid #e5e7eb;
        border-left: 4px solid #85bd5d;
        border-radius: 8px;
        padding: 12px 14px;
        background: #fafcfb;
    }
    .card.blue { border-left-color: #3b82f6; }
    .card.teal { border-left-color: #2d8a8a; }
    .card.red { border-left-color: #dc2626; }
    .card-label { font-size: 11px; color: #6b7280; text-transform: uppercase; letter-spacing: 0.3px; }
    .card-val { font-size: 18px; font-weight: 800; color: #111827; margin-top: 4px; font-variant-numeric: tabular-nums; }
    table {
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 10px;
        font-size: 12.5px;
    }
    thead th {
        background: #2c3238;
        color: #ffffff;
        padding: 9px 10px;
        text-align: left;
        font-weight: 600;
    }
    tbody td {
        padding: 8px 10px;
        border-bottom: 1px solid #e5e7eb;
        font-variant-numeric: tabular-nums;
    }
    tbody tr:nth-child(even) { background: #f9fafb; }
    tbody tr.kritis { background: #fef2f2; color: #991b1b; }
    tbody tr.masuk td.jenis { color: #065f46; font-weight: 700; }
    tbody tr.keluar td.jenis { color: #1f2937; font-weight: 700; }
    .center { text-align: center; }
    .right { text-align: right; }
    .empty { font-size: 12.5px; color: #6b7280; font-style: italic; padding: 10px 0; }
    .filter-badges { margin-bottom: 14px; font-size: 12px; color: #4b5563; }
    .badge {
        display: inline-block;
        background: #e5e7eb;
        padding: 3px 9px;
        border-radius: 99px;
        margin-right: 6px;
        font-weight: 600;
    }
    .footer {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        margin-top: 34px;
        padding-top: 14px;
        border-top: 1px solid #e5e7eb;
        font-size: 12px;
        color: #6b7280;
    }
    .signature { text-align: center; min-width: 190px; }
    .sig-line { margin-top: 52px; border-top: 1px solid #374151; padding-top: 5px; font-weight: 600; color: #111827; }
    @page { size: A4; margin: 14mm; }
    @media print {
        body { background: #ffffff; padding: 0; }
        .no-print { display: none !important; }
        .sheet { box-shadow: none; padding: 0; max-width: 100%; border-radius: 0; }
        .card { background: #ffffff !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
        thead th { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
        tbody tr:nth-child(even), tbody tr.kritis { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    }
    """


def buat_laporan_rekap_html(
    rekap: dict,
    ringkasan_stok: dict,
    barang_kritis: list,
    output_dir: str = None,
    dicetak_oleh: str = "Admin / Pemilik Toko",
) -> str:
    target_dir = output_dir or DEFAULT_REPORT_DIR
    os.makedirs(target_dir, exist_ok=True)
    now = datetime.now()
    filename = f"rekap_laporan_{now.strftime('%Y%m%d_%H%M%S')}.html"
    filepath = os.path.join(target_dir, filename)

    ring = rekap["ringkasan"]
    terlaris = rekap["terlaris"]
    per_kat = rekap["per_kategori"]

    rows_terlaris = ""
    for idx, r in enumerate(terlaris, start=1):
        rows_terlaris += (
            f"<tr>"
            f"<td class='center'>{idx}</td>"
            f"<td class='center'>{_esc(r['kode_barang'])}</td>"
            f"<td>{_esc(r['nama_barang'])}</td>"
            f"<td>{_esc(r['kategori'])}</td>"
            f"<td class='center'>{int(r['total_terjual']):,}</td>"
            f"<td class='right'>{_rp(r['total_omzet'])}</td>"
            f"</tr>"
        )
    if not rows_terlaris:
        rows_terlaris = "<tr><td colspan='6' class='center empty'>Belum ada data penjualan.</td></tr>"

    rows_kat = ""
    for k in per_kat:
        rows_kat += (
            f"<tr>"
            f"<td>{_esc(k['kategori'])}</td>"
            f"<td class='center'>{k['total_sku']}</td>"
            f"<td class='center'>{k['total_stok']:,}</td>"
            f"<td class='right'>{_rp(k['nilai_aset'])}</td>"
            f"<td class='center'>{k['unit_terjual']:,}</td>"
            f"<td class='right'>{_rp(k['omzet'])}</td>"
            f"</tr>"
        )
    if not rows_kat:
        rows_kat = "<tr><td colspan='6' class='center empty'>Belum ada data kategori.</td></tr>"

    rows_kritis = ""
    for b in barang_kritis:
        defisit = max(0, int(b["stok_minimum"]) - int(b["stok"]))
        rows_kritis += (
            f"<tr class='kritis'>"
            f"<td class='center'>{_esc(b['kode_barang'])}</td>"
            f"<td>{_esc(b['nama_barang'])}</td>"
            f"<td>{_esc(b['kategori'])}</td>"
            f"<td class='center'>{int(b['stok']):,}</td>"
            f"<td class='center'>{int(b['stok_minimum']):,}</td>"
            f"<td class='center'>-{defisit:,}</td>"
            f"</tr>"
        )
    if not rows_kritis:
        kritis_html = "<p class='empty'>Tidak ada barang dengan stok kritis saat ini.</p>"
    else:
        kritis_html = f"""
        <table>
            <thead>
                <tr>
                    <th class="center">Kode</th>
                    <th>Nama Barang</th>
                    <th>Kategori</th>
                    <th class="center">Stok</th>
                    <th class="center">Minimum</th>
                    <th class="center">Defisit</th>
                </tr>
            </thead>
            <tbody>{rows_kritis}</tbody>
        </table>
        """

    doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <title>Laporan Rekapitulasi - Toko Perlengkapan DIY</title>
    <style>{_base_css()}</style>
</head>
<body>
    <div class="toolbar no-print">
        <div class="toolbar-info">Pratinjau Laporan Siap Cetak &bull; Gunakan tombol di kanan untuk Print atau Simpan PDF</div>
        <button class="btn-print" onclick="window.print()">Cetak / Simpan PDF</button>
    </div>

    <div class="sheet">
        <div class="header">
            <div>
                <div class="brand">TOKO PERLENGKAPAN DIY</div>
                <div class="subtitle">Laporan Rekapitulasi Penjualan &amp; Inventaris</div>
            </div>
            <div class="meta">
                <div><strong>Tanggal Cetak:</strong> {now.strftime('%d/%m/%Y %H:%M')}</div>
                <div><strong>Dicetak Oleh:</strong> {_esc(dicetak_oleh)}</div>
                <div><strong>Sistem:</strong> DIY Inventory Management</div>
            </div>
        </div>

        <div class="section-title">Ringkasan Penjualan</div>
        <div class="cards">
            <div class="card teal">
                <div class="card-label">Total Omzet</div>
                <div class="card-val">{_rp(ring['omzet'])}</div>
            </div>
            <div class="card blue">
                <div class="card-label">Estimasi Modal Terjual</div>
                <div class="card-val">{_rp(ring['estimasi_modal'])}</div>
            </div>
            <div class="card">
                <div class="card-label">Estimasi Laba Kotor</div>
                <div class="card-val">{_rp(ring['estimasi_laba'])}</div>
            </div>
            <div class="card">
                <div class="card-label">Unit Terjual</div>
                <div class="card-val">{int(ring['total_unit_terjual']):,} pcs</div>
            </div>
        </div>

        <div class="section-title">Ringkasan Inventaris Saat Ini</div>
        <div class="cards">
            <div class="card">
                <div class="card-label">Total SKU</div>
                <div class="card-val">{int(ringkasan_stok['total_sku']):,}</div>
            </div>
            <div class="card teal">
                <div class="card-label">Total Unit Stok</div>
                <div class="card-val">{int(ringkasan_stok['total_unit']):,} pcs</div>
            </div>
            <div class="card blue">
                <div class="card-label">Nilai Aset Inventaris</div>
                <div class="card-val">{_rp(ringkasan_stok['nilai_aset'])}</div>
            </div>
            <div class="card red">
                <div class="card-label">Barang Stok Kritis</div>
                <div class="card-val">{int(ringkasan_stok['stok_kritis']):,}</div>
            </div>
        </div>

        <div class="section-title">Top 10 Barang Terlaris</div>
        <table>
            <thead>
                <tr>
                    <th class="center">No</th>
                    <th class="center">Kode</th>
                    <th>Nama Barang</th>
                    <th>Kategori</th>
                    <th class="center">Terjual</th>
                    <th class="right">Omzet</th>
                </tr>
            </thead>
            <tbody>{rows_terlaris}</tbody>
        </table>

        <div class="section-title">Performa &amp; Stok per Kategori</div>
        <table>
            <thead>
                <tr>
                    <th>Kategori</th>
                    <th class="center">SKU</th>
                    <th class="center">Stok</th>
                    <th class="right">Nilai Aset</th>
                    <th class="center">Terjual</th>
                    <th class="right">Omzet</th>
                </tr>
            </thead>
            <tbody>{rows_kat}</tbody>
        </table>

        <div class="section-title">Daftar Barang Stok Kritis</div>
        {kritis_html}

        <div class="footer">
            <div>Dicetak otomatis dari Sistem Manajemen Inventaris Toko DIY pada {now.strftime('%d/%m/%Y %H:%M:%S')}.</div>
            <div class="signature">
                <div>Mengetahui,</div>
                <div class="sig-line">{_esc(dicetak_oleh)}</div>
            </div>
        </div>
    </div>
</body>
</html>
"""
    Path(filepath).write_text(doc, encoding="utf-8")
    return filepath


def buat_laporan_riwayat_html(
    data: list,
    filter_info: dict,
    output_dir: str = None,
    dicetak_oleh: str = "Admin / Pemilik Toko",
) -> str:
    target_dir = output_dir or DEFAULT_REPORT_DIR
    os.makedirs(target_dir, exist_ok=True)
    now = datetime.now()
    filename = f"laporan_riwayat_{now.strftime('%Y%m%d_%H%M%S')}.html"
    filepath = os.path.join(target_dir, filename)

    total_masuk = sum(int(r["jumlah"]) for r in data if r["jenis_transaksi"] == "MASUK")
    total_keluar = sum(int(r["jumlah"]) for r in data if r["jenis_transaksi"] == "KELUAR")
    total_nilai = sum(int(r["total_nilai"]) for r in data)

    rows = ""
    for r in data:
        cls = "masuk" if r["jenis_transaksi"] == "MASUK" else "keluar"
        rows += (
            f"<tr class='{cls}'>"
            f"<td>{_esc(r['waktu'])}</td>"
            f"<td class='center'>{_esc(r['kode_barang'])}</td>"
            f"<td>{_esc(r['nama_barang'])}</td>"
            f"<td class='center jenis'>{_esc(r['jenis_transaksi'])}</td>"
            f"<td class='center'>{int(r['jumlah']):,}</td>"
            f"<td class='right'>{_rp(r['total_nilai'])}</td>"
            f"<td>{_esc(r.get('user_nama') or '-')}</td>"
            f"<td>{_esc(r['keterangan'] or '-')}</td>"
            f"</tr>"
        )
    if not rows:
        rows = "<tr><td colspan='8' class='center empty'>Tidak ada transaksi sesuai filter.</td></tr>"

    kw = filter_info.get("keyword") or "-"
    jenis = filter_info.get("jenis") or "Semua"
    periode = filter_info.get("periode") or "Semua"

    doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <title>Laporan Riwayat Transaksi - Toko Perlengkapan DIY</title>
    <style>{_base_css()}</style>
</head>
<body>
    <div class="toolbar no-print">
        <div class="toolbar-info">Pratinjau Riwayat Transaksi ({len(data)} baris) &bull; Siap Print atau Simpan PDF</div>
        <button class="btn-print" onclick="window.print()">Cetak / Simpan PDF</button>
    </div>

    <div class="sheet">
        <div class="header">
            <div>
                <div class="brand">TOKO PERLENGKAPAN DIY</div>
                <div class="subtitle">Laporan Riwayat Keluar-Masuk Stok</div>
            </div>
            <div class="meta">
                <div><strong>Tanggal Cetak:</strong> {now.strftime('%d/%m/%Y %H:%M')}</div>
                <div><strong>Dicetak Oleh:</strong> {_esc(dicetak_oleh)}</div>
                <div><strong>Jumlah Baris:</strong> {len(data)} transaksi</div>
            </div>
        </div>

        <div class="filter-badges">
            Filter aktif:
            <span class="badge">Jenis: {_esc(jenis)}</span>
            <span class="badge">Periode: {_esc(periode)}</span>
            <span class="badge">Kata kunci: {_esc(kw)}</span>
        </div>

        <div class="cards-3">
            <div class="card">
                <div class="card-label">Total Unit Masuk</div>
                <div class="card-val">{total_masuk:,} pcs</div>
            </div>
            <div class="card blue">
                <div class="card-label">Total Unit Keluar</div>
                <div class="card-val">{total_keluar:,} pcs</div>
            </div>
            <div class="card teal">
                <div class="card-label">Total Nilai Tercatat</div>
                <div class="card-val">{_rp(total_nilai)}</div>
            </div>
        </div>

        <table>
            <thead>
                <tr>
                    <th>Waktu</th>
                    <th class="center">Kode</th>
                    <th>Nama Barang</th>
                    <th class="center">Jenis</th>
                    <th class="center">Jumlah</th>
                    <th class="right">Total Nilai</th>
                    <th>Petugas</th>
                    <th>Keterangan</th>
                </tr>
            </thead>
            <tbody>{rows}</tbody>
        </table>

        <div class="footer">
            <div>Dicetak otomatis dari Sistem Manajemen Inventaris Toko DIY pada {now.strftime('%d/%m/%Y %H:%M:%S')}.</div>
            <div class="signature">
                <div>Mengetahui,</div>
                <div class="sig-line">{_esc(dicetak_oleh)}</div>
            </div>
        </div>
    </div>
</body>
</html>
"""
    Path(filepath).write_text(doc, encoding="utf-8")
    return filepath
