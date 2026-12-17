import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from sqlalchemy.exc import SQLAlchemyError

from db import init_database
from validator import validasi_barang, validasi_jumlah_transaksi
from repository import (
    ambil_semua_barang,
    tambah_barang,
    ubah_barang,
    hapus_barang,
    hapus_banyak_barang,
    proses_transaksi_stok,
    import_csv_massal,
    export_csv_barang,
    ambil_riwayat_transaksi,
    ambil_log_aktivitas,
    ringkasan_aset,
    catat_log,
)

KATEGORI_LIST = [
    "Gaya Hidup & Boneka",
    "Peralatan Minum & Makan",
    "Alat Tulis & Kantor",
    "Perkakas & Otomotif",
    "Dekorasi & Aksesoris",
]


class AplikasiTokoDIY(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistem Manajemen Inventaris - Toko Perlengkapan DIY")
        self.geometry("1120x680")
        self.configure(bg="#f4f6f9")

        ok, msg = init_database()
        if not ok:
            messagebox.showerror("Koneksi Database Gagal", msg)

        self._bangun_header()
        self._bangun_tabs()
        self.muat_ulang_semua()

    def _bangun_header(self):
        header = tk.Frame(self, bg="#1e293b", pady=12, padx=16)
        header.pack(fill="x")

        tk.Label(
            header,
            text="TOKO PERLENGKAPAN DIY — MANAJEMEN INVENTARIS & KASIR",
            fg="white",
            bg="#1e293b",
            font=("Segoe UI", 13, "bold"),
        ).pack(side="left")

        self.lbl_ringkasan = tk.Label(
            header,
            text="SKU: 0 | Total Unit: 0 | Nilai Aset: Rp0 | Stok Kritis: 0",
            fg="#facc15",
            bg="#1e293b",
            font=("Segoe UI", 10, "bold"),
        )
        self.lbl_ringkasan.pack(side="right")

    def _bangun_tabs(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=10)

        self.tab_katalog = ttk.Frame(self.notebook)
        self.tab_transaksi = ttk.Frame(self.notebook)
        self.tab_riwayat = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_katalog, text="  1. Katalog & Manajemen Barang  ")
        self.notebook.add(self.tab_transaksi, text="  2. Transaksi Kasir & Restock Massal  ")
        self.notebook.add(self.tab_riwayat, text="  3. Riwayat Stok & Log Audit  ")

        self._isi_tab_katalog()
        self._isi_tab_transaksi()
        self._isi_tab_riwayat()

    # ---------------- TAB 1: KATALOG ----------------
    def _isi_tab_katalog(self):
        container = tk.Frame(self.tab_katalog, padx=10, pady=10)
        container.pack(fill="both", expand=True)

        # Panel Kiri: Form Input
        form = tk.LabelFrame(container, text="Form Master Barang DIY", padx=12, pady=10, font=("Segoe UI", 10, "bold"))
        form.pack(side="left", fill="y", padx=(0, 10))

        self.var_kode = tk.StringVar()
        self.var_nama = tk.StringVar()
        self.var_kat = tk.StringVar(value=KATEGORI_LIST[0])
        self.var_beli = tk.StringVar()
        self.var_jual = tk.StringVar()
        self.var_stok = tk.StringVar(value="0")
        self.var_min = tk.StringVar(value="10")

        fields = [
            ("Kode Barang (DIY-XXX):", self.var_kode),
            ("Nama Barang:", self.var_nama),
        ]
        for label, var in fields:
            tk.Label(form, text=label).pack(anchor="w", pady=(4, 0))
            tk.Entry(form, textvariable=var, width=28).pack(fill="x", pady=2)

        tk.Label(form, text="Kategori:").pack(anchor="w", pady=(4, 0))
        ttk.Combobox(form, textvariable=self.var_kat, values=KATEGORI_LIST, state="readonly", width=25).pack(fill="x", pady=2)

        num_fields = [
            ("Harga Beli / Modal (Rp):", self.var_beli),
            ("Harga Jual (Rp):", self.var_jual),
            ("Stok Awal (pcs):", self.var_stok),
            ("Batas Stok Minimum:", self.var_min),
        ]
        for label, var in num_fields:
            tk.Label(form, text=label).pack(anchor="w", pady=(4, 0))
            tk.Entry(form, textvariable=var, width=28).pack(fill="x", pady=2)

        btn_frame = tk.Frame(form, pady=10)
        btn_frame.pack(fill="x")

        tk.Button(btn_frame, text="Tambah Barang", bg="#16a34a", fg="white", command=self.aksi_tambah).pack(fill="x", pady=2)
        tk.Button(btn_frame, text="Simpan Perubahan", bg="#2563eb", fg="white", command=self.aksi_ubah).pack(fill="x", pady=2)
        tk.Button(btn_frame, text="Hapus Barang", bg="#dc2626", fg="white", command=self.aksi_hapus).pack(fill="x", pady=2)
        tk.Button(btn_frame, text="Bersihkan Form", command=self.bersihkan_form).pack(fill="x", pady=2)

        ttk.Separator(form, orient="horizontal").pack(fill="x", pady=8)
        tk.Button(form, text="Import Katalog CSV (Massal)", bg="#0f766e", fg="white", command=self.aksi_import_csv).pack(fill="x", pady=2)
        tk.Button(form, text="Export Data ke CSV", command=self.aksi_export_csv).pack(fill="x", pady=2)

        # Panel Kanan: Pencarian & Tabel
        right = tk.Frame(container)
        right.pack(side="right", fill="both", expand=True)

        search_bar = tk.Frame(right, pady=4)
        search_bar.pack(fill="x")

        tk.Label(search_bar, text="Cari Kode/Nama:").pack(side="left")
        self.var_cari = tk.StringVar()
        ent_cari = tk.Entry(search_bar, textvariable=self.var_cari, width=28)
        ent_cari.pack(side="left", padx=6)
        ent_cari.bind("<KeyRelease>", lambda e: self.muat_tabel_barang())

        tk.Label(search_bar, text="Filter Kategori:").pack(side="left", padx=(8, 0))
        self.var_filter_kat = tk.StringVar(value="Semua")
        cb_filter = ttk.Combobox(
            search_bar,
            textvariable=self.var_filter_kat,
            values=["Semua"] + KATEGORI_LIST,
            state="readonly",
            width=22,
        )
        cb_filter.pack(side="left", padx=6)
        cb_filter.bind("<<ComboboxSelected>>", lambda e: self.muat_tabel_barang())

        tk.Button(search_bar, text="Refresh", command=self.muat_ulang_semua).pack(side="right")

        cols = ("kode", "nama", "kategori", "beli", "jual", "stok", "min", "status")
        self.tree_barang = ttk.Treeview(right, columns=cols, show="headings", height=22)

        headers = {
            "kode": ("Kode", 85),
            "nama": ("Nama Barang DIY", 220),
            "kategori": ("Kategori", 145),
            "beli": ("Modal", 85),
            "jual": ("Harga Jual", 85),
            "stok": ("Stok", 65),
            "min": ("Min", 50),
            "status": ("Status Stok", 95),
        }
        for col, (title, width) in headers.items():
            self.tree_barang.heading(col, text=title)
            self.tree_barang.column(col, width=width, anchor="center" if col in ("kode", "stok", "min", "status") else "w")

        self.tree_barang.tag_configure("kritis", background="#fee2e2", foreground="#991b1b")
        self.tree_barang.pack(fill="both", expand=True, pady=(6, 0))
        self.tree_barang.bind("<<TreeviewSelect>>", self.pilih_baris_barang)

    # ---------------- TAB 2: KASIR & RESTOCK MASSAL ----------------
    def _isi_tab_transaksi(self):
        frame = tk.Frame(self.tab_transaksi, padx=20, pady=20)
        frame.pack(fill="both", expand=True)

        box = tk.LabelFrame(frame, text="Proses Penjualan Kasir / Restock Gudang (Transaksi ACID)", padx=20, pady=16, font=("Segoe UI", 10, "bold"))
        box.pack(anchor="w", padx=10, pady=10)

        tk.Label(box, text="Kode Barang (contoh: DIY-001):").grid(row=0, column=0, sticky="w", pady=6)
        self.var_trx_kode = tk.StringVar()
        tk.Entry(box, textvariable=self.var_trx_kode, width=30).grid(row=0, column=1, sticky="w", padx=10)

        tk.Label(box, text="Jenis Aktivitas:").grid(row=1, column=0, sticky="w", pady=6)
        self.var_trx_jenis = tk.StringVar(value="KELUAR")
        jenis_frame = tk.Frame(box)
        jenis_frame.grid(row=1, column=1, sticky="w", padx=10)
        tk.Radiobutton(jenis_frame, text="Penjualan Kasir (Stok Keluar)", variable=self.var_trx_jenis, value="KELUAR").pack(side="left")
        tk.Radiobutton(jenis_frame, text="Restock Supplier (Stok Masuk)", variable=self.var_trx_jenis, value="MASUK").pack(side="left", padx=10)

        tk.Label(box, text="Jumlah Unit (pcs):").grid(row=2, column=0, sticky="w", pady=6)
        self.var_trx_qty = tk.StringVar(value="1")
        tk.Entry(box, textvariable=self.var_trx_qty, width=30).grid(row=2, column=1, sticky="w", padx=10)

        tk.Label(box, text="Keterangan:").grid(row=3, column=0, sticky="w", pady=6)
        self.var_trx_ket = tk.StringVar()
        tk.Entry(box, textvariable=self.var_trx_ket, width=42).grid(row=3, column=1, sticky="w", padx=10)

        aksi_frame = tk.Frame(box, pady=12)
        aksi_frame.grid(row=4, column=0, columnspan=2, sticky="w")

        tk.Button(
            aksi_frame,
            text="Proses Transaksi Sekarang",
            bg="#2563eb",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=6,
            command=self.aksi_proses_transaksi,
        ).pack(side="left")

        tk.Button(
            aksi_frame,
            text="Restock Instan +5.000 pcs (1 Karton Besar)",
            bg="#7c3aed",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=6,
            command=self.aksi_restock_5000,
        ).pack(side="left", padx=12)

    # ---------------- TAB 3: RIWAYAT & AUDIT LOG ----------------
    def _isi_tab_riwayat(self):
        paned = tk.PanedWindow(self.tab_riwayat, orient="vertical")
        paned.pack(fill="both", expand=True, padx=10, pady=10)

        f_trx = tk.LabelFrame(paned, text="Riwayat Keluar-Masuk Stok (100 Terakhir)", padx=6, pady=6)
        cols_trx = ("waktu", "kode", "nama", "jenis", "jumlah", "total", "ket")
        self.tree_trx = ttk.Treeview(f_trx, columns=cols_trx, show="headings", height=10)
        for c, t, w in [
            ("waktu", "Waktu", 145),
            ("kode", "Kode", 85),
            ("nama", "Nama Barang", 200),
            ("jenis", "Jenis", 80),
            ("jumlah", "Jumlah", 80),
            ("total", "Total Nilai", 120),
            ("ket", "Keterangan", 220),
        ]:
            self.tree_trx.heading(c, text=t)
            self.tree_trx.column(c, width=w)
        self.tree_trx.pack(fill="both", expand=True)
        paned.add(f_trx)

        f_log = tk.LabelFrame(paned, text="Log Audit Aktivitas Sistem", padx=6, pady=6)
        cols_log = ("waktu", "aksi", "status", "detail")
        self.tree_log = ttk.Treeview(f_log, columns=cols_log, show="headings", height=8)
        for c, t, w in [
            ("waktu", "Waktu", 150),
            ("aksi", "Aksi", 150),
            ("status", "Status", 95),
            ("detail", "Detail Aktivitas", 520),
        ]:
            self.tree_log.heading(c, text=t)
            self.tree_log.column(c, width=w)
        self.tree_log.pack(fill="both", expand=True)
        paned.add(f_log)

    # ---------------- HANDLER AKSI ----------------
    def muat_ulang_semua(self):
        try:
            self.muat_tabel_barang()
            self.muat_tabel_riwayat()
            info = ringkasan_aset()
            self.lbl_ringkasan.config(
                text=f"SKU: {info['total_sku']} | Total Unit: {info['total_unit']:,} | Nilai Aset: Rp{info['nilai_aset']:,} | Stok Kritis: {info['stok_kritis']}"
            )
        except SQLAlchemyError as e:
            messagebox.showerror("Koneksi Terputus", f"Tidak dapat mengambil data dari MySQL:\n{e}")

    def muat_tabel_barang(self):
        for item in self.tree_barang.get_children():
            self.tree_barang.delete(item)

        data = ambil_semua_barang(self.var_cari.get(), self.var_filter_kat.get())
        for r in data:
            kritis = r["stok"] <= r["stok_minimum"]
            status = "STOK KRITIS" if kritis else "Aman"
            self.tree_barang.insert(
                "",
                "end",
                values=(
                    r["kode_barang"],
                    r["nama_barang"],
                    r["kategori"],
                    f"Rp{r['harga_beli']:,}",
                    f"Rp{r['harga_jual']:,}",
                    r["stok"],
                    r["stok_minimum"],
                    status,
                ),
                tags=("kritis",) if kritis else (),
            )

    def muat_tabel_riwayat(self):
        for item in self.tree_trx.get_children():
            self.tree_trx.delete(item)
        for r in ambil_riwayat_transaksi():
            self.tree_trx.insert(
                "",
                "end",
                values=(
                    str(r["waktu"]),
                    r["kode_barang"],
                    r["nama_barang"],
                    r["jenis_transaksi"],
                    f"{r['jumlah']:,} pcs",
                    f"Rp{r['total_nilai']:,}",
                    r["keterangan"],
                ),
            )

        for item in self.tree_log.get_children():
            self.tree_log.delete(item)
        for l in ambil_log_aktivitas():
            self.tree_log.insert("", "end", values=(str(l["waktu"]), l["aksi"], l["status"], l["detail"]))

    def pilih_baris_barang(self, event):
        selected = self.tree_barang.selection()
        if not selected:
            return
        vals = self.tree_barang.item(selected[0], "values")
        self.var_kode.set(vals[0])
        self.var_nama.set(vals[1])
        self.var_kat.set(vals[2])
        self.var_beli.set(vals[3].replace("Rp", "").replace(",", ""))
        self.var_jual.set(vals[4].replace("Rp", "").replace(",", ""))
        self.var_stok.set(vals[5])
        self.var_min.set(vals[6])
        self.var_trx_kode.set(vals[0])

    def bersihkan_form(self):
        self.var_kode.set("")
        self.var_nama.set("")
        self.var_beli.set("")
        self.var_jual.set("")
        self.var_stok.set("0")
        self.var_min.set("10")

    def aksi_tambah(self):
        try:
            data = validasi_barang(
                self.var_kode.get(),
                self.var_nama.get(),
                self.var_kat.get(),
                self.var_beli.get(),
                self.var_jual.get(),
                self.var_stok.get(),
                self.var_min.get(),
            )
            tambah_barang(data)
            messagebox.showinfo("Sukses", f"Barang {data['nama']} berhasil ditambahkan.")
            self.bersihkan_form()
            self.muat_ulang_semua()
        except ValueError as ve:
            catat_log("VALIDASI_INPUT", "DITOLAK", str(ve))
            messagebox.showwarning("Input Ditolak", str(ve))
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", f"Operasi gagal: {se}")

    def aksi_ubah(self):
        try:
            data = validasi_barang(
                self.var_kode.get(),
                self.var_nama.get(),
                self.var_kat.get(),
                self.var_beli.get(),
                self.var_jual.get(),
                self.var_stok.get() or "0",
                self.var_min.get(),
            )
            ubah_barang(data)
            messagebox.showinfo("Sukses", f"Data barang {data['kode']} diperbarui.")
            self.muat_ulang_semua()
        except ValueError as ve:
            messagebox.showwarning("Validasi Gagal", str(ve))
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", str(se))

    def aksi_hapus(self):
        selected = self.tree_barang.selection()
        daftar_kode = [str(self.tree_barang.item(item, "values")[0]).strip().upper() for item in selected]

        if not daftar_kode and self.var_kode.get().strip():
            daftar_kode = [self.var_kode.get().strip().upper()]

        if not daftar_kode:
            messagebox.showwarning("Pilih Barang", "Blok satu atau beberapa barang di tabel terlebih dahulu.")
            return

        pesan = (
            f"Yakin ingin menghapus permanen {len(daftar_kode)} barang yang dipilih?"
            if len(daftar_kode) > 1
            else f"Yakin ingin menghapus permanen barang '{daftar_kode[0]}'?"
        )
        if not messagebox.askyesno("Konfirmasi Hapus", pesan):
            return

        try:
            if len(daftar_kode) == 1:
                hapus_barang(daftar_kode[0])
                messagebox.showinfo("Terhapus", f"Barang '{daftar_kode[0]}' berhasil dihapus.")
            else:
                jumlah = hapus_banyak_barang(daftar_kode)
                messagebox.showinfo("Hapus Massal Berhasil", f"{jumlah} barang terpilih berhasil dihapus sekaligus.")

            self.bersihkan_form()
            self.var_cari.set("")
            self.muat_ulang_semua()
        except ValueError as ve:
            messagebox.showwarning("Gagal Menghapus", str(ve))
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", f"Gagal menghapus data:\n{se}")
    def aksi_proses_transaksi(self):
        kode = self.var_trx_kode.get().strip().upper()
        jenis = self.var_trx_jenis.get()
        ket = self.var_trx_ket.get().strip()
        try:
            qty = validasi_jumlah_transaksi(self.var_trx_qty.get())
            stok_baru, total = proses_transaksi_stok(kode, jenis, qty, ket)
            messagebox.showinfo(
                "Transaksi Berhasil",
                f"Transaksi {jenis} untuk {kode} sebanyak {qty:,} pcs berhasil.\nTotal Nilai: Rp{total:,}\nStok Terbaru: {stok_baru:,} pcs",
            )
            self.muat_ulang_semua()
        except ValueError as ve:
            messagebox.showwarning("Transaksi Ditolak", str(ve))
            self.muat_ulang_semua()
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", str(se))

    def aksi_restock_5000(self):
        kode = self.var_trx_kode.get().strip().upper()
        if not kode:
            messagebox.showwarning("Kode Kosong", "Masukkan atau pilih Kode Barang terlebih dahulu.")
            return
        try:
            stok_baru, total = proses_transaksi_stok(kode, "MASUK", 5000, "Restock Instan 1 Karton Besar (+5.000 pcs)")
            messagebox.showinfo(
                "Restock Massal Berhasil",
                f"Berhasil menambah +5.000 pcs ke {kode}.\nTotal Modal: Rp{total:,}\nStok Terbaru: {stok_baru:,} pcs",
            )
            self.muat_ulang_semua()
        except ValueError as ve:
            messagebox.showwarning("Gagal Restock", str(ve))
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", str(se))

    def aksi_import_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if not path:
            return
        try:
            jumlah = import_csv_massal(path)
            messagebox.showinfo("Import Sukses", f"Berhasil mengimpor {jumlah:,} baris data barang dari CSV.")
            self.muat_ulang_semua()
        except Exception as e:
            catat_log("IMPORT_CSV", "GAGAL", str(e))
            messagebox.showerror("Import CSV Gagal", f"Periksa format kolom CSV Anda:\n{e}")

    def aksi_export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
        if not path:
            return
        try:
            jumlah = export_csv_barang(path)
            messagebox.showinfo("Export Sukses", f"Berhasil mengekspor {jumlah:,} data barang ke CSV.")
        except Exception as e:
            messagebox.showerror("Export Gagal", str(e))


if __name__ == "__main__":
    app = AplikasiTokoDIY()
    app.mainloop()