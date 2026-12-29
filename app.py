import customtkinter as ctk
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk, messagebox, filedialog
from sqlalchemy.exc import SQLAlchemyError
import matplotlib
matplotlib.use("TkAgg")
from matplotlib import font_manager
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from db import init_database
from validator import validasi_barang, validasi_jumlah_transaksi
from report_generator import buat_laporan_rekap_html, buat_laporan_riwayat_html
from sidebar_icons import muat_ikon_sidebar
from login import DialogLogin
from repository import (
    ambil_semua_barang,
    ambil_barang_kritis,
    tambah_barang,
    ubah_barang,
    hapus_barang,
    hapus_banyak_barang,
    proses_transaksi_stok,
    proses_transaksi_keranjang,
    import_csv_massal,
    export_csv_barang,
    export_csv_riwayat,
    ambil_riwayat_transaksi,
    ambil_riwayat_transaksi_filter,
    ambil_log_aktivitas_filter,
    ambil_daftar_aksi_log,
    ambil_rekap_laporan,
    ringkasan_aset,
    catat_log,
)

# ==============================================================================
# 1. PENGATURAN TEMA, WARNA, & FONT
# ==============================================================================
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

KATEGORI_LIST = [
    "Gaya Hidup & Boneka",
    "Peralatan Minum & Makan",
    "Alat Tulis & Kantor",
    "Perkakas & Otomotif",
    "Dekorasi & Aksesoris",
]

WARNA_SIDEBAR = "#85bd5d"        # Hijau utama sidebar & tombol
WARNA_SIDEBAR_HOVER = "#6fa34b"  # Hijau saat hover
WARNA_SIDEBAR_AKTIF = "#5c8c3a"  # Hijau gelap menu aktif
WARNA_HEADER = "#2c3238"         # Abu-abu gelap navbar atas
WARNA_BG_UTAMA = "#f5f7f9"       # Latar belakang area konten
WARNA_KARTU = "#ffffff"          # Latar belakang kartu & form
WARNA_TEKS_GELAP = "#2c3238"
WARNA_TEKS_ABU = "#6b7280"
WARNA_TEKS_TOMBOL = "#1a2e05"

FONT_FAMILY = "Montserrat"

# Daftarkan font Montserrat ke Matplotlib bila file font tersedia
for _nama_file in (
    "Montserrat-Regular.ttf",
    "Montserrat-Medium.ttf",
    "Montserrat-SemiBold.ttf",
    "Montserrat-Bold.ttf",
):
    _font_path = fr"C:\Windows\Fonts\{_nama_file}"
    try:
        import os as _os
        if _os.path.exists(_font_path):
            font_manager.fontManager.addfont(_font_path)
    except Exception:
        pass
if any(f.name == FONT_FAMILY for f in font_manager.fontManager.ttflist):
    matplotlib.rcParams["font.family"] = FONT_FAMILY


class AplikasiTokoDIY(ctk.CTk):
    def __init__(self, current_user: dict | None = None):
        super().__init__()
        self.title("Sistem Manajemen Inventaris - Toko Perlengkapan DIY")
        lebar, tinggi = 1260, 780
        self.minsize(1100, 680)
        self.configure(fg_color=WARNA_BG_UTAMA)

        # Pusatkan jendela utama di tengah layar
        self.update_idletasks()
        sx = max(0, (self.winfo_screenwidth() - lebar) // 2)
        sy = max(0, (self.winfo_screenheight() - tinggi) // 2 - 20)
        self.geometry(f"{lebar}x{tinggi}+{sx}+{sy}")

        ok, msg = init_database()
        if not ok:
            messagebox.showerror("Koneksi Database Gagal", msg)

        self.current_user = current_user or {
            "id": None,
            "username": "admin",
            "nama_lengkap": "Administrator",
            "role": "ADMIN",
        }
        self.is_admin = self.current_user["role"] == "ADMIN"
        self.minta_logout = False

        # Cache data & state
        self.canvas_grafik_kiri = None
        self.canvas_grafik_kanan = None
        self.barang_map = {}         # kode -> row dict
        self.opsi_barang = []        # ["DIY-001 - Nama", ...]
        self.keranjang = []          # [{"kode", "nama", "harga", "stok", "jumlah"}]

        self._atur_style_treeview()
        self._bangun_layout_utama()
        self._bangun_halaman_dashboard()
        self._bangun_halaman_katalog()
        self._bangun_halaman_transaksi()
        self._bangun_halaman_riwayat()

        self.tampilkan_halaman("dashboard")
        self.muat_ulang_semua()

    @property
    def _uid(self) -> int | None:
        return self.current_user.get("id")

    def _cek_admin(self) -> bool:
        if not self.is_admin:
            messagebox.showwarning("Akses Ditolak", "Fitur ini hanya dapat diakses oleh role ADMIN.")
            return False
        return True

    # ==========================================================================
    # 2. STYLE TABEL (TREEVIEW) & KOMPONEN BANTU
    # ==========================================================================
    def _atur_style_treeview(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Treeview",
            background="#ffffff",
            foreground="#1f2937",
            rowheight=29,
            fieldbackground="#ffffff",
            font=(FONT_FAMILY, 9),
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#e5e7eb",
            foreground="#111827",
            font=(FONT_FAMILY, 9, "bold"),
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", WARNA_SIDEBAR)],
            foreground=[("selected", "#ffffff")],
        )

    def _buat_kartu_stat(self, parent, col, judul, warna_aksen, height=92, ukuran_nilai=22, ukuran_judul=13, total_cols=4):
        card = ctk.CTkFrame(parent, fg_color=WARNA_KARTU, corner_radius=10, height=height)
        card.grid(
            row=0,
            column=col,
            sticky="ew",
            padx=(0 if col == 0 else 6, 0 if col == total_cols - 1 else 6),
        )
        card.grid_propagate(False)

        aksen = ctk.CTkFrame(card, width=5, fg_color=warna_aksen, corner_radius=3)
        aksen.pack(side="left", fill="y", padx=(14, 12), pady=16)

        teks_frame = ctk.CTkFrame(card, fg_color="transparent")
        teks_frame.pack(side="left", fill="both", expand=True, pady=14)

        lbl_nilai = ctk.CTkLabel(
            teks_frame,
            text="0",
            font=ctk.CTkFont(family=FONT_FAMILY, size=ukuran_nilai, weight="bold"),
            text_color=WARNA_TEKS_GELAP,
            anchor="w",
        )
        lbl_nilai.pack(fill="x", anchor="w")

        lbl_sub = ctk.CTkLabel(
            teks_frame,
            text=judul,
            font=ctk.CTkFont(family=FONT_FAMILY, size=ukuran_judul),
            text_color=WARNA_TEKS_ABU,
            anchor="w",
        )
        lbl_sub.pack(fill="x", anchor="w", pady=(2, 0))
        return lbl_nilai

    def _ekstrak_kode_opsi(self, teks: str) -> str:
        if not teks or teks == "Belum ada barang":
            return ""
        return teks.split(" - ")[0].strip().upper()

    # ==========================================================================
    # 3. GAMBAR LOGO KUBUS
    # ==========================================================================
    def _gambar_logo_unity(self, parent):
        canvas = tk.Canvas(
            parent,
            width=30,
            height=30,
            bg=WARNA_HEADER,
            highlightthickness=0,
            bd=0,
        )
        canvas.create_polygon(15, 3, 26, 9, 15, 15, 4, 9, fill="#ffffff", outline="")
        canvas.create_polygon(4, 10.5, 14, 16, 14, 27, 4, 21, fill="#cbd5e1", outline="")
        canvas.create_polygon(26, 10.5, 16, 16, 16, 27, 26, 21, fill=WARNA_SIDEBAR, outline="")
        canvas.create_polygon(15, 9, 20.5, 12, 15, 15, 9.5, 12, fill=WARNA_HEADER, outline="")
        return canvas

    # ==========================================================================
    # 4. LAYOUT UTAMA: NAVBAR ATAS & SIDEBAR KIRI
    # ==========================================================================
    def _bangun_layout_utama(self):
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        self.navbar = ctk.CTkFrame(self, height=60, corner_radius=0, border_width=0, fg_color=WARNA_HEADER)
        self.navbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.navbar.grid_propagate(False)

        self.brand_frame = ctk.CTkFrame(self.navbar, width=240, height=60, corner_radius=0, fg_color="transparent")
        self.brand_frame.pack(side="left", fill="y")
        self.brand_frame.pack_propagate(False)

        logo_container = ctk.CTkFrame(self.brand_frame, fg_color="transparent")
        logo_container.pack(side="left", padx=(18, 0))

        self.logo_canvas = self._gambar_logo_unity(logo_container)
        self.logo_canvas.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            logo_container,
            text="DIY INVENTORY",
            font=(FONT_FAMILY, 14, "bold"),
            text_color="#ffffff",
        ).pack(side="left")

        # ---> [PANEL USER DI NAVBAR KANAN]
        user_panel = ctk.CTkFrame(self.navbar, fg_color="transparent")
        user_panel.pack(side="right", fill="y", padx=(0, 16))

        nama_user = self.current_user.get("nama_lengkap") or self.current_user.get("username", "User")
        role_user = self.current_user.get("role", "KASIR")
        bagian_nama = nama_user.split()
        inisial = (bagian_nama[0][0] + (bagian_nama[1][0] if len(bagian_nama) > 1 else bagian_nama[0][1:2])).upper()
        warna_avatar = WARNA_SIDEBAR_AKTIF if role_user == "ADMIN" else "#2d8a8a"

        avatar = ctk.CTkFrame(user_panel, width=36, height=36, corner_radius=18, fg_color=warna_avatar)
        avatar.pack(side="left", pady=12, padx=(0, 10))
        avatar.pack_propagate(False)
        ctk.CTkLabel(
            avatar,
            text=inisial,
            font=(FONT_FAMILY, 11, "bold"),
            text_color="#ffffff",
        ).pack(expand=True)

        info_box = ctk.CTkFrame(user_panel, fg_color="transparent")
        info_box.pack(side="left", pady=(12, 4), padx=(0, 14))
        ctk.CTkLabel(
            info_box,
            text=nama_user,
            font=(FONT_FAMILY, 11, "bold"),
            text_color="#ffffff",
            anchor="w",
            height=18,
        ).pack(anchor="w", pady=(6, 0))
        ctk.CTkLabel(
            info_box,
            text=role_user,
            font=(FONT_FAMILY, 9, "bold"),
            text_color="#a7f3d0" if role_user == "ADMIN" else "#93c5fd",
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkButton(
            user_panel,
            text="Logout",
            width=76,
            height=30,
            corner_radius=7,
            fg_color="#3f4750",
            hover_color="#dc2626",
            text_color="#ffffff",
            font=(FONT_FAMILY, 11, "bold"),
            command=self.aksi_logout,
        ).pack(side="left", pady=15)

        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, border_width=0, fg_color=WARNA_SIDEBAR)
        self.sidebar.grid(row=1, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        self.ikon_sidebar = muat_ikon_sidebar(warna_gelap=WARNA_TEKS_TOMBOL, warna_terang="#ffffff")
        if self.is_admin:
            self.menu_config = [
                ("dashboard", "Dashboard", []),
                ("katalog", "Katalog & Barang", ["Daftar Barang", "Tambah / Edit", "Stok Kritis & CSV"]),
                ("transaksi", "Transaksi Kasir", ["Kasir (Penjualan)", "Opname & Retur"]),
                ("riwayat", "Riwayat & Log", ["Riwayat Transaksi", "Log Aktivitas", "Rekap Laporan"]),
            ]
        else:
            # Pembatasan akses (RBAC) untuk role KASIR
            self.menu_config = [
                ("dashboard", "Dashboard", []),
                ("katalog", "Katalog & Barang", ["Daftar Barang"]),
                ("transaksi", "Transaksi Kasir", ["Kasir (Penjualan)"]),
                ("riwayat", "Riwayat & Log", ["Riwayat Transaksi"]),
            ]
        self.sub_icon_map = {
            "Daftar Barang": "daftar",
            "Tambah / Edit": "tambah",
            "Stok Kritis & CSV": "kritis",
            "Kasir (Penjualan)": "kasir",
            "Opname & Retur": "opname",
            "Riwayat Transaksi": "riwayat",
            "Log Aktivitas": "log",
            "Rekap Laporan": "rekap",
        }
        self.menu_labels = {k: lbl for k, lbl, _ in self.menu_config}
        self.menu_subs = {k: subs for k, _, subs in self.menu_config}
        self.nav_rows = {}
        self.nav_labels = {}
        self.nav_chevrons = {}
        self.btn_sub_nav = {}
        self.sub_nav_frames = {}
        self.menu_aktif = "dashboard"
        self.menu_terbuka = set()
        self.sub_aktif = {
            "katalog": "Daftar Barang",
            "transaksi": "Kasir (Penjualan)",
            "riwayat": "Riwayat Transaksi",
        }

        nav_container = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_container.pack(fill="x", pady=18, padx=10)

        for key, text_label, subs in self.menu_config:
            group = ctk.CTkFrame(nav_container, fg_color="transparent")
            group.pack(fill="x", pady=3)

            row = ctk.CTkFrame(group, height=42, corner_radius=8, fg_color="transparent", cursor="hand2")
            row.pack(fill="x")
            row.pack_propagate(False)

            if not subs:
                icon_lbl = ctk.CTkLabel(
                    row,
                    text="",
                    image=self.ikon_sidebar["dashboard"]["dark"],
                    cursor="hand2",
                )
                icon_lbl.pack(side="left", padx=(14, 10))
                txt_lbl = ctk.CTkLabel(
                    row,
                    text=text_label,
                    font=(FONT_FAMILY, 12, "bold"),
                    text_color=WARNA_TEKS_TOMBOL,
                    anchor="w",
                    cursor="hand2",
                )
                txt_lbl.pack(side="left", fill="x", expand=True)
                self.nav_labels[key] = (txt_lbl, icon_lbl)
                self.nav_chevrons[key] = None
                click_widgets = (row, icon_lbl, txt_lbl)
            else:
                txt_lbl = ctk.CTkLabel(
                    row,
                    text=text_label,
                    font=(FONT_FAMILY, 12, "bold"),
                    text_color=WARNA_TEKS_TOMBOL,
                    anchor="w",
                    cursor="hand2",
                )
                txt_lbl.pack(side="left", padx=(14, 6), fill="x", expand=True)
                chev_lbl = ctk.CTkLabel(
                    row,
                    text="",
                    image=self.ikon_sidebar["chevron_down"]["dark"],
                    cursor="hand2",
                )
                chev_lbl.pack(side="right", padx=(0, 14))
                self.nav_labels[key] = (txt_lbl, None)
                self.nav_chevrons[key] = chev_lbl
                click_widgets = (row, txt_lbl, chev_lbl)

            for w in click_widgets:
                w.bind("<Button-1>", lambda e, k=key: self._klik_menu_utama(k))
                w.bind("<Enter>", lambda e, k=key: self._hover_menu_utama(k, True))
                w.bind("<Leave>", lambda e, k=key: self._hover_menu_utama(k, False))
            self.nav_rows[key] = row

            if subs:
                # Tanpa kotak latar belakang gelap, langsung menyatu rapi di sidebar
                sub_frame = ctk.CTkFrame(group, fg_color="transparent")
                self.sub_nav_frames[key] = sub_frame
                self.btn_sub_nav[key] = {}
                for sub_name in subs:
                    ik_key = self.sub_icon_map[sub_name]
                    sbtn = ctk.CTkButton(
                        sub_frame,
                        text=f"  {sub_name}",
                        image=self.ikon_sidebar[ik_key]["dark"],
                        compound="left",
                        anchor="w",
                        height=36,
                        corner_radius=8,
                        font=(FONT_FAMILY, 11, "bold"),
                        fg_color="transparent",
                        text_color=WARNA_TEKS_TOMBOL,
                        hover_color=WARNA_SIDEBAR_HOVER,
                        command=lambda k=key, s=sub_name: self.tampilkan_halaman(k, s),
                    )
                    sbtn.pack(fill="x", padx=(18, 2), pady=2)
                    self.btn_sub_nav[key][sub_name] = sbtn

        ctk.CTkButton(
            self.sidebar,
            text="Refresh Data",
            height=40,
            corner_radius=8,
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 12, "bold"),
            command=self.muat_ulang_semua,
        ).pack(side="bottom", fill="x", padx=12, pady=16)

        self.area_utama = ctk.CTkFrame(self, corner_radius=0, fg_color=WARNA_BG_UTAMA)
        self.area_utama.grid(row=1, column=1, sticky="nsew", padx=18, pady=14)
        self.area_utama.grid_rowconfigure(1, weight=1)
        self.area_utama.grid_columnconfigure(0, weight=1)

        self.lbl_judul_halaman = ctk.CTkLabel(
            self.area_utama,
            text="Dashboard",
            font=(FONT_FAMILY, 18, "bold"),
            text_color=WARNA_TEKS_GELAP,
            anchor="w",
        )
        self.lbl_judul_halaman.grid(row=0, column=0, sticky="w", pady=(0, 10))

        self.konten = ctk.CTkFrame(self.area_utama, corner_radius=0, fg_color="transparent")
        self.konten.grid(row=1, column=0, sticky="nsew")
        self.konten.grid_rowconfigure(0, weight=1)
        self.konten.grid_columnconfigure(0, weight=1)

        self.pages = {}

    def _klik_menu_utama(self, nama_halaman: str):
        subs = self.menu_subs.get(nama_halaman, [])
        if not subs:
            self.tampilkan_halaman(nama_halaman)
            return

        if nama_halaman in self.menu_terbuka:
            # Klik menu yang sudah terbuka -> tutup submenu menu ini saja
            self.menu_terbuka.discard(nama_halaman)
            self._segarkan_tampilan_sidebar()
        else:
            # Buka menu ini tanpa menutup submenu menu lain
            self.menu_terbuka.add(nama_halaman)
            self.tampilkan_halaman(nama_halaman, self.sub_aktif.get(nama_halaman, subs[0]))

    def _hover_menu_utama(self, key: str, masuk: bool):
        if key == self.menu_aktif and not self.menu_subs.get(key):
            return
        if key == self.menu_aktif and self.menu_subs.get(key):
            self.nav_rows[key].configure(fg_color="#659e40" if masuk else "transparent")
            return
        self.nav_rows[key].configure(fg_color=WARNA_SIDEBAR_HOVER if masuk else "transparent")

    def _segarkan_tampilan_sidebar(self):
        for key, label, subs in self.menu_config:
            is_active = key == self.menu_aktif
            is_open = key in self.menu_terbuka
            txt_lbl, icon_lbl = self.nav_labels[key]
            chev_lbl = self.nav_chevrons[key]

            if subs:
                sub_frame = self.sub_nav_frames[key]
                if is_open:
                    sub_frame.pack(fill="x", pady=(4, 6))
                else:
                    sub_frame.pack_forget()

                # Parent dengan submenu tetap bersih (chevron kanan atas/bawah ala referensi)
                self.nav_rows[key].configure(fg_color="transparent")
                txt_lbl.configure(text_color=WARNA_TEKS_TOMBOL)
                chev_name = "chevron_up" if is_open else "chevron_down"
                chev_lbl.configure(image=self.ikon_sidebar[chev_name]["dark"])

                for sub_name, sbtn in self.btn_sub_nav[key].items():
                    ik_key = self.sub_icon_map[sub_name]
                    if is_active and sub_name == self.sub_aktif.get(key):
                        sbtn.configure(
                            fg_color=WARNA_SIDEBAR_AKTIF,
                            text_color="#ffffff",
                            image=self.ikon_sidebar[ik_key]["light"],
                        )
                    else:
                        sbtn.configure(
                            fg_color="transparent",
                            text_color=WARNA_TEKS_TOMBOL,
                            image=self.ikon_sidebar[ik_key]["dark"],
                        )
            else:
                # Dashboard: sorot penuh saat aktif dengan ikon & teks putih
                if is_active:
                    self.nav_rows[key].configure(fg_color=WARNA_SIDEBAR_AKTIF)
                    txt_lbl.configure(text_color="#ffffff")
                    if icon_lbl:
                        icon_lbl.configure(image=self.ikon_sidebar["dashboard"]["light"])
                else:
                    self.nav_rows[key].configure(fg_color="transparent")
                    txt_lbl.configure(text_color=WARNA_TEKS_TOMBOL)
                    if icon_lbl:
                        icon_lbl.configure(image=self.ikon_sidebar["dashboard"]["dark"])

    def tampilkan_halaman(self, nama_halaman: str, nama_submenu: str = None):
        self.menu_aktif = nama_halaman
        subs = self.menu_subs.get(nama_halaman, [])

        if subs:
            self.menu_terbuka.add(nama_halaman)
            target_sub = nama_submenu or self.sub_aktif.get(nama_halaman, subs[0])
            self.sub_aktif[nama_halaman] = target_sub
            self.lbl_judul_halaman.configure(text=f"{self.menu_labels[nama_halaman]}  /  {target_sub}")
        else:
            target_sub = None
            self.lbl_judul_halaman.configure(text="Dashboard")

        for key, frame in self.pages.items():
            if key == nama_halaman:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()

        if nama_halaman == "katalog" and target_sub:
            self._ganti_sub_katalog(target_sub, sinkron_sidebar=False)
        elif nama_halaman == "transaksi" and target_sub:
            self._ganti_sub_trx(target_sub, sinkron_sidebar=False)
        elif nama_halaman == "riwayat" and target_sub:
            self._ganti_sub_riwayat(target_sub, sinkron_sidebar=False)

        self._segarkan_tampilan_sidebar()

    # ==========================================================================
    # 5. MENU 1: DASHBOARD (TANPA SUBMENU)
    # ==========================================================================
    def _bangun_halaman_dashboard(self):
        page = ctk.CTkFrame(self.konten, fg_color="transparent")
        self.pages["dashboard"] = page
        page.grid_rowconfigure(1, weight=1)
        page.grid_columnconfigure(0, weight=1)

        grid_kartu = ctk.CTkFrame(page, fg_color="transparent")
        grid_kartu.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        for i in range(4):
            grid_kartu.grid_columnconfigure(i, weight=1, uniform="kartu")

        self.lbl_dash_sku = self._buat_kartu_stat(grid_kartu, 0, "Total SKU", WARNA_SIDEBAR, height=96, ukuran_nilai=24, ukuran_judul=14)
        self.lbl_dash_unit = self._buat_kartu_stat(grid_kartu, 1, "Total Unit", "#2d8a8a", height=96, ukuran_nilai=24, ukuran_judul=14)
        self.lbl_dash_aset = self._buat_kartu_stat(grid_kartu, 2, "Nilai Aset", "#3b82f6", height=96, ukuran_nilai=22, ukuran_judul=14)
        self.lbl_dash_kritis = self._buat_kartu_stat(grid_kartu, 3, "Stok Kritis", "#ef4444", height=96, ukuran_nilai=24, ukuran_judul=14)

        grid_grafik = ctk.CTkFrame(page, fg_color="transparent")
        grid_grafik.grid(row=1, column=0, sticky="nsew")
        grid_grafik.grid_rowconfigure(0, weight=1)
        grid_grafik.grid_columnconfigure(0, weight=1)
        grid_grafik.grid_columnconfigure(1, weight=1)

        self.card_grafik_kiri = ctk.CTkFrame(grid_grafik, fg_color=WARNA_KARTU, corner_radius=10)
        self.card_grafik_kiri.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(
            self.card_grafik_kiri,
            text="Distribusi Stok per Kategori",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=WARNA_TEKS_GELAP,
        ).pack(anchor="w", padx=16, pady=(14, 4))
        self.frame_plot_kiri = ctk.CTkFrame(self.card_grafik_kiri, fg_color="transparent")
        self.frame_plot_kiri.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.card_grafik_kanan = ctk.CTkFrame(grid_grafik, fg_color=WARNA_KARTU, corner_radius=10)
        self.card_grafik_kanan.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(
            self.card_grafik_kanan,
            text="Jumlah Unit Transaksi Terbaru",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=WARNA_TEKS_GELAP,
        ).pack(anchor="w", padx=16, pady=(14, 4))
        self.frame_plot_kanan = ctk.CTkFrame(self.card_grafik_kanan, fg_color="transparent")
        self.frame_plot_kanan.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _perbarui_grafik_dashboard(self, semua_barang):
        if self.canvas_grafik_kiri:
            self.canvas_grafik_kiri.get_tk_widget().destroy()
        if self.canvas_grafik_kanan:
            self.canvas_grafik_kanan.get_tk_widget().destroy()

        stok_per_kat = {kat: 0 for kat in KATEGORI_LIST}
        for b in semua_barang:
            stok_per_kat[b["kategori"]] = stok_per_kat.get(b["kategori"], 0) + b["stok"]

        label_kat = [k.split()[0] for k in stok_per_kat.keys()]
        nilai_kat = list(stok_per_kat.values())

        fig1 = Figure(figsize=(5, 3.2), dpi=100, facecolor=WARNA_KARTU)
        ax1 = fig1.add_subplot(111)
        ax1.set_facecolor(WARNA_KARTU)
        ax1.plot(label_kat, nilai_kat, color="#2d8a8a", marker="o", linewidth=2, markersize=6, markerfacecolor="#ffffff", markeredgewidth=2)
        ax1.fill_between(range(len(label_kat)), nilai_kat, color="#2d8a8a", alpha=0.12)
        ax1.set_xticks(range(len(label_kat)))
        ax1.set_xticklabels(label_kat, fontsize=8, color=WARNA_TEKS_ABU)
        ax1.tick_params(axis="y", labelsize=8, colors=WARNA_TEKS_ABU)
        ax1.grid(axis="y", linestyle="--", alpha=0.4, color="#cbd5e1")
        for spine in ["top", "right"]:
            ax1.spines[spine].set_visible(False)
        ax1.spines["left"].set_color("#e5e7eb")
        ax1.spines["bottom"].set_color("#e5e7eb")
        fig1.tight_layout()

        self.canvas_grafik_kiri = FigureCanvasTkAgg(fig1, master=self.frame_plot_kiri)
        self.canvas_grafik_kiri.draw()
        self.canvas_grafik_kiri.get_tk_widget().pack(fill="both", expand=True)

        trx_list = list(reversed(ambil_riwayat_transaksi(limit=7)))
        if trx_list:
            label_trx = [t["kode_barang"] for t in trx_list]
            nilai_trx = [t["jumlah"] for t in trx_list]
        else:
            label_trx = ["-"]
            nilai_trx = [0]

        fig2 = Figure(figsize=(5, 3.2), dpi=100, facecolor=WARNA_KARTU)
        ax2 = fig2.add_subplot(111)
        ax2.set_facecolor(WARNA_KARTU)
        ax2.plot(range(len(label_trx)), nilai_trx, color=WARNA_SIDEBAR_AKTIF, marker="o", linewidth=2, markersize=6, markerfacecolor="#ffffff", markeredgewidth=2)
        ax2.fill_between(range(len(label_trx)), nilai_trx, color=WARNA_SIDEBAR, alpha=0.2)
        ax2.set_xticks(range(len(label_trx)))
        ax2.set_xticklabels(label_trx, fontsize=8, color=WARNA_TEKS_ABU)
        ax2.tick_params(axis="y", labelsize=8, colors=WARNA_TEKS_ABU)
        ax2.grid(axis="y", linestyle="--", alpha=0.4, color="#cbd5e1")
        for spine in ["top", "right"]:
            ax2.spines[spine].set_visible(False)
        ax2.spines["left"].set_color("#e5e7eb")
        ax2.spines["bottom"].set_color("#e5e7eb")
        fig2.tight_layout()

        self.canvas_grafik_kanan = FigureCanvasTkAgg(fig2, master=self.frame_plot_kanan)
        self.canvas_grafik_kanan.draw()
        self.canvas_grafik_kanan.get_tk_widget().pack(fill="both", expand=True)

    # ==========================================================================
    # 6. MENU 2: KATALOG & BARANG (3 SUBMENU)
    # ==========================================================================
    def _bangun_halaman_katalog(self):
        page = ctk.CTkFrame(self.konten, fg_color="transparent")
        self.pages["katalog"] = page
        page.grid_rowconfigure(0, weight=1)
        page.grid_columnconfigure(0, weight=1)

        self.sub_katalog_tabs = ["Daftar Barang", "Tambah / Edit", "Stok Kritis & CSV"]

        self.katalog_container = ctk.CTkFrame(page, fg_color="transparent")
        self.katalog_container.grid(row=0, column=0, sticky="nsew")
        self.katalog_container.grid_rowconfigure(0, weight=1)
        self.katalog_container.grid_columnconfigure(0, weight=1)

        self.sub_katalog_frames = {}
        self._bangun_sub_katalog_daftar()
        self._bangun_sub_katalog_form()
        self._bangun_sub_katalog_kritis_csv()
        self._ganti_sub_katalog("Daftar Barang", sinkron_sidebar=False)

    def _ganti_sub_katalog(self, nama_tab: str, sinkron_sidebar: bool = True):
        self.sub_aktif["katalog"] = nama_tab
        for key, frame in self.sub_katalog_frames.items():
            if key == nama_tab:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()
        if sinkron_sidebar:
            self.lbl_judul_halaman.configure(text=f"{self.menu_labels['katalog']}  /  {nama_tab}")
            self._segarkan_tampilan_sidebar()

    def _bangun_sub_katalog_daftar(self):
        frame = ctk.CTkFrame(self.katalog_container, fg_color=WARNA_KARTU, corner_radius=10)
        self.sub_katalog_frames["Daftar Barang"] = frame
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # Toolbar pencarian + filter + aksi cepat
        toolbar = ctk.CTkFrame(frame, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=14, pady=12)

        ctk.CTkLabel(toolbar, text="Cari:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(side="left")
        self.var_cari = ctk.StringVar()
        ent_cari = ctk.CTkEntry(toolbar, textvariable=self.var_cari, width=190, height=32, placeholder_text="Kode / nama barang...", font=(FONT_FAMILY, 11))
        ent_cari.pack(side="left", padx=(6, 12))
        ent_cari.bind("<KeyRelease>", lambda e: self.muat_tabel_barang())

        ctk.CTkLabel(toolbar, text="Kategori:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(side="left")
        self.var_filter_kat = ctk.StringVar(value="Semua")
        ctk.CTkComboBox(
            toolbar,
            variable=self.var_filter_kat,
            values=["Semua"] + KATEGORI_LIST,
            state="readonly",
            width=190,
            height=32,
            font=(FONT_FAMILY, 11),
            command=lambda val: self.muat_tabel_barang(),
        ).pack(side="left", padx=(6, 12))

        self.lbl_info_katalog = ctk.CTkLabel(toolbar, text="0 barang", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_ABU)
        self.lbl_info_katalog.pack(side="left")

        if self.is_admin:
            ctk.CTkButton(
                toolbar,
                text="Hapus Terpilih",
                fg_color="#dc2626",
                hover_color="#b91c1c",
                text_color="#ffffff",
                font=(FONT_FAMILY, 11, "bold"),
                height=32,
                width=110,
                command=self.aksi_hapus,
            ).pack(side="right", padx=(6, 0))

            ctk.CTkButton(
                toolbar,
                text="+ Tambah Stok",
                fg_color=WARNA_SIDEBAR_AKTIF,
                hover_color="#4a732e",
                text_color="#ffffff",
                font=(FONT_FAMILY, 11, "bold"),
                height=32,
                width=115,
                command=lambda: self.buka_dialog_tambah_stok(self.tree_barang),
            ).pack(side="right", padx=(6, 0))

            ctk.CTkButton(
                toolbar,
                text="Edit Terpilih",
                fg_color=WARNA_SIDEBAR_AKTIF,
                hover_color="#4a732e",
                text_color="#ffffff",
                font=(FONT_FAMILY, 11, "bold"),
                height=32,
                width=105,
                command=self.aksi_edit_dari_tabel,
            ).pack(side="right")

        # Tabel penuh
        table_frame = ctk.CTkFrame(frame, fg_color="transparent")
        table_frame.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        cols = ("kode", "nama", "kategori", "beli", "jual", "stok", "min", "status")
        self.tree_barang = ttk.Treeview(table_frame, columns=cols, show="headings")
        headers = {
            "kode": ("Kode", 95),
            "nama": ("Nama Barang DIY", 270),
            "kategori": ("Kategori", 175),
            "beli": ("Harga Modal", 105),
            "jual": ("Harga Jual", 105),
            "stok": ("Stok", 75),
            "min": ("Min", 60),
            "status": ("Status Stok", 110),
        }
        for col, (title, width) in headers.items():
            self.tree_barang.heading(col, text=title)
            self.tree_barang.column(col, width=width, anchor="center" if col in ("kode", "stok", "min", "status") else "w")

        scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree_barang.yview)
        self.tree_barang.configure(yscrollcommand=scroll_y.set)
        self.tree_barang.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")

        self.tree_barang.tag_configure("kritis", background="#fee2e2", foreground="#991b1b")
        self.tree_barang.bind("<<TreeviewSelect>>", self.pilih_baris_barang)
        self.tree_barang.bind("<Double-1>", lambda e: self.aksi_edit_dari_tabel())

    def _bangun_sub_katalog_form(self):
        frame = ctk.CTkFrame(self.katalog_container, fg_color="transparent")
        self.sub_katalog_frames["Tambah / Edit"] = frame
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        card = ctk.CTkFrame(frame, fg_color=WARNA_KARTU, corner_radius=12)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_columnconfigure(1, weight=1)
        card.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            card,
            text="Form Master Barang DIY",
            font=(FONT_FAMILY, 16, "bold"),
            text_color=WARNA_TEKS_GELAP,
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=28, pady=(24, 4))

        ctk.CTkLabel(
            card,
            text="Gunakan 'Tambah Barang Baru' untuk SKU baru, atau pilih barang di Daftar Barang lalu klik Edit.",
            font=(FONT_FAMILY, 12),
            text_color=WARNA_TEKS_ABU,
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=28, pady=(0, 14))

        ctk.CTkFrame(card, height=1, fg_color="#e5e7eb").grid(row=2, column=0, columnspan=2, sticky="ew", padx=28, pady=(0, 18))

        self.var_kode = ctk.StringVar()
        self.var_nama = ctk.StringVar()
        self.var_kat = ctk.StringVar(value=KATEGORI_LIST[0])
        self.var_beli = ctk.StringVar()
        self.var_jual = ctk.StringVar()
        self.var_stok = ctk.StringVar(value="0")
        self.var_min = ctk.StringVar(value="10")

        # Kolom Kiri (full stretch)
        left_col = ctk.CTkFrame(card, fg_color="transparent")
        left_col.grid(row=3, column=0, sticky="new", padx=(28, 20), pady=4)

        ctk.CTkLabel(left_col, text="Kode Barang (DIY-XXX):", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", pady=(6, 4))
        ctk.CTkEntry(left_col, textvariable=self.var_kode, height=38, placeholder_text="Contoh: DIY-011", font=(FONT_FAMILY, 12)).pack(fill="x")

        ctk.CTkLabel(left_col, text="Nama Barang:", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", pady=(16, 4))
        ctk.CTkEntry(left_col, textvariable=self.var_nama, height=38, placeholder_text="Minimal 3 karakter", font=(FONT_FAMILY, 12)).pack(fill="x")

        ctk.CTkLabel(left_col, text="Kategori:", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", pady=(16, 4))
        ctk.CTkComboBox(left_col, variable=self.var_kat, values=KATEGORI_LIST, state="readonly", height=38, font=(FONT_FAMILY, 12)).pack(fill="x")

        # Kolom Kanan (full stretch)
        right_col = ctk.CTkFrame(card, fg_color="transparent")
        right_col.grid(row=3, column=1, sticky="new", padx=(20, 28), pady=4)

        for idx, (label, var, ph) in enumerate([
            ("Harga Beli / Modal (Rp):", self.var_beli, "Contoh: 15000"),
            ("Harga Jual (Rp):", self.var_jual, "Harus >= harga beli"),
            ("Stok (pcs):", self.var_stok, "Contoh: 25"),
            ("Batas Stok Minimum:", self.var_min, "Contoh: 10"),
        ]):
            ctk.CTkLabel(right_col, text=label, font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", pady=(6 if idx == 0 else 14, 4))
            ctk.CTkEntry(right_col, textvariable=var, height=38, placeholder_text=ph, font=(FONT_FAMILY, 12)).pack(fill="x")

        btn_bar = ctk.CTkFrame(card, fg_color="transparent")
        btn_bar.grid(row=5, column=0, columnspan=2, sticky="ew", padx=28, pady=(16, 26))

        ctk.CTkButton(
            btn_bar,
            text="Tambah Barang Baru",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 12, "bold"),
            height=40,
            width=190,
            command=self.aksi_tambah,
        ).pack(side="left")

        ctk.CTkButton(
            btn_bar,
            text="Simpan Perubahan",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 12, "bold"),
            height=40,
            width=180,
            command=self.aksi_ubah,
        ).pack(side="left", padx=12)

        ctk.CTkButton(
            btn_bar,
            text="Bersihkan Form",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 12, "bold"),
            height=40,
            width=150,
            command=self.bersihkan_form,
        ).pack(side="left")

    def _bangun_sub_katalog_kritis_csv(self):
        frame = ctk.CTkFrame(self.katalog_container, fg_color="transparent")
        self.sub_katalog_frames["Stok Kritis & CSV"] = frame
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # Panel atas: Import/Export CSV
        csv_card = ctk.CTkFrame(frame, fg_color=WARNA_KARTU, corner_radius=10)
        csv_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        info_csv = ctk.CTkFrame(csv_card, fg_color="transparent")
        info_csv.pack(side="left", padx=16, pady=14)
        ctk.CTkLabel(
            info_csv,
            text="Import & Export Katalog CSV Massal",
            font=(FONT_FAMILY, 13, "bold"),
            text_color=WARNA_TEKS_GELAP,
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            info_csv,
            text="Kolom CSV: kode_barang, nama_barang, kategori, harga_beli, harga_jual, stok, stok_minimum",
            font=(FONT_FAMILY, 11),
            text_color=WARNA_TEKS_ABU,
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        btn_csv = ctk.CTkFrame(csv_card, fg_color="transparent")
        btn_csv.pack(side="right", padx=16, pady=14)
        ctk.CTkButton(
            btn_csv,
            text="Import Katalog CSV",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 11, "bold"),
            height=34,
            command=self.aksi_import_csv,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            btn_csv,
            text="Export Data ke CSV",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 11, "bold"),
            height=34,
            command=self.aksi_export_csv,
        ).pack(side="left")

        # Tabel barang stok kritis
        kritis_card = ctk.CTkFrame(frame, fg_color=WARNA_KARTU, corner_radius=10)
        kritis_card.grid(row=1, column=0, sticky="nsew")
        kritis_card.grid_rowconfigure(1, weight=1)
        kritis_card.grid_columnconfigure(0, weight=1)

        head = ctk.CTkFrame(kritis_card, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=14, pady=12)

        self.lbl_jml_kritis = ctk.CTkLabel(
            head,
            text="Daftar Barang Stok Kritis (0 item)",
            font=(FONT_FAMILY, 13, "bold"),
            text_color="#991b1b",
        )
        self.lbl_jml_kritis.pack(side="left")

        ctk.CTkButton(
            head,
            text="+ Tambah Stok Barang Terpilih",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 11, "bold"),
            height=32,
            command=lambda: self.buka_dialog_tambah_stok(self.tree_kritis),
        ).pack(side="right")

        t_frame = ctk.CTkFrame(kritis_card, fg_color="transparent")
        t_frame.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        t_frame.grid_rowconfigure(0, weight=1)
        t_frame.grid_columnconfigure(0, weight=1)

        cols = ("kode", "nama", "kategori", "stok", "min", "kurang", "beli")
        self.tree_kritis = ttk.Treeview(t_frame, columns=cols, show="headings")
        for c, t, w in [
            ("kode", "Kode", 95),
            ("nama", "Nama Barang", 280),
            ("kategori", "Kategori", 180),
            ("stok", "Sisa Stok", 85),
            ("min", "Minimum", 85),
            ("kurang", "Defisit", 85),
            ("beli", "Harga Modal", 110),
        ]:
            self.tree_kritis.heading(c, text=t)
            self.tree_kritis.column(c, width=w, anchor="center" if c in ("kode", "stok", "min", "kurang") else "w")

        scroll = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree_kritis.yview)
        self.tree_kritis.configure(yscrollcommand=scroll.set)
        self.tree_kritis.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree_kritis.tag_configure("kritis", background="#fee2e2", foreground="#991b1b")

    # ==========================================================================
    # 7. MENU 3: TRANSAKSI KASIR (2 SUBMENU, TANPA RESTOCK)
    # ==========================================================================
    def _bangun_halaman_transaksi(self):
        page = ctk.CTkFrame(self.konten, fg_color="transparent")
        self.pages["transaksi"] = page
        page.grid_rowconfigure(0, weight=1)
        page.grid_columnconfigure(0, weight=1)

        self.sub_trx_tabs = ["Kasir (Penjualan)", "Opname & Retur"]

        self.trx_container = ctk.CTkFrame(page, fg_color="transparent")
        self.trx_container.grid(row=0, column=0, sticky="nsew")
        self.trx_container.grid_rowconfigure(0, weight=1)
        self.trx_container.grid_columnconfigure(0, weight=1)

        self.sub_trx_frames = {}
        self._bangun_sub_trx_kasir()
        self._bangun_sub_trx_opname()
        self._ganti_sub_trx("Kasir (Penjualan)", sinkron_sidebar=False)

    def _ganti_sub_trx(self, nama_tab: str, sinkron_sidebar: bool = True):
        self.sub_aktif["transaksi"] = nama_tab
        for key, frame in self.sub_trx_frames.items():
            if key == nama_tab:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()
        if sinkron_sidebar:
            self.lbl_judul_halaman.configure(text=f"{self.menu_labels['transaksi']}  /  {nama_tab}")
            self._segarkan_tampilan_sidebar()

    def _bangun_sub_trx_kasir(self):
        frame = ctk.CTkFrame(self.trx_container, fg_color="transparent")
        self.sub_trx_frames["Kasir (Penjualan)"] = frame
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=0)
        frame.grid_columnconfigure(1, weight=1)

        # Panel Kiri: Pilih barang & preview
        left = ctk.CTkFrame(frame, width=360, fg_color=WARNA_KARTU, corner_radius=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.grid_propagate(False)

        ctk.CTkLabel(
            left,
            text="Tambah Item Penjualan",
            font=(FONT_FAMILY, 14, "bold"),
            text_color=WARNA_TEKS_GELAP,
        ).pack(anchor="w", padx=18, pady=(16, 10))

        ctk.CTkLabel(left, text="Pilih Barang:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", padx=18, pady=(4, 2))
        self.var_kasir_barang = ctk.StringVar()
        self.cb_kasir_barang = ctk.CTkComboBox(
            left,
            variable=self.var_kasir_barang,
            values=["Belum ada barang"],
            state="readonly",
            height=34,
            font=(FONT_FAMILY, 11),
            command=lambda val: self._update_preview_kasir(),
        )
        self.cb_kasir_barang.pack(fill="x", padx=18)

        # Mini Preview Info Barang
        preview = ctk.CTkFrame(left, fg_color="#f3f6f1", corner_radius=8)
        preview.pack(fill="x", padx=18, pady=(14, 10))

        self.lbl_prev_nama = ctk.CTkLabel(preview, text="Barang: -", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP, anchor="w", wraplength=290, justify="left")
        self.lbl_prev_nama.pack(fill="x", padx=12, pady=(10, 4))
        self.lbl_prev_stok = ctk.CTkLabel(preview, text="Stok Tersisa: - pcs", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_ABU, anchor="w")
        self.lbl_prev_stok.pack(fill="x", padx=12, pady=2)
        self.lbl_prev_harga = ctk.CTkLabel(preview, text="Harga Satuan: Rp0", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_ABU, anchor="w")
        self.lbl_prev_harga.pack(fill="x", padx=12, pady=2)
        self.lbl_prev_sub = ctk.CTkLabel(preview, text="Estimasi Subtotal: Rp0", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_SIDEBAR_AKTIF, anchor="w")
        self.lbl_prev_sub.pack(fill="x", padx=12, pady=(4, 10))

        ctk.CTkLabel(left, text="Jumlah Beli (pcs):", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", padx=18, pady=(6, 2))
        self.var_kasir_qty = ctk.StringVar(value="1")
        ent_qty = ctk.CTkEntry(left, textvariable=self.var_kasir_qty, height=34, font=(FONT_FAMILY, 11))
        ent_qty.pack(fill="x", padx=18)
        ent_qty.bind("<KeyRelease>", lambda e: self._update_preview_kasir())

        ctk.CTkButton(
            left,
            text="+ Tambah ke Keranjang",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 12, "bold"),
            height=38,
            command=self.aksi_tambah_keranjang,
        ).pack(fill="x", padx=18, pady=(16, 8))

        ctk.CTkLabel(
            left,
            text="Semua item di keranjang diproses dalam\n1 transaksi ACID (rollback otomatis jika\nsalah satu item stoknya tidak cukup).",
            font=(FONT_FAMILY, 10),
            text_color=WARNA_TEKS_ABU,
            justify="left",
        ).pack(anchor="w", padx=18, pady=(4, 10))

        # Panel Kanan: Keranjang Belanja & Checkout
        right = ctk.CTkFrame(frame, fg_color=WARNA_KARTU, corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        cart_head = ctk.CTkFrame(right, fg_color="transparent")
        cart_head.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))

        ctk.CTkLabel(
            cart_head,
            text="Keranjang Belanja (Multi-Item ACID)",
            font=(FONT_FAMILY, 14, "bold"),
            text_color=WARNA_TEKS_GELAP,
        ).pack(side="left")

        ctk.CTkButton(
            cart_head,
            text="Kosongkan",
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color=WARNA_TEKS_GELAP,
            font=(FONT_FAMILY, 11, "bold"),
            height=30,
            width=90,
            command=self.aksi_kosongkan_keranjang,
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            cart_head,
            text="Hapus Item",
            fg_color="#fee2e2",
            hover_color="#fecaca",
            text_color="#991b1b",
            font=(FONT_FAMILY, 11, "bold"),
            height=30,
            width=90,
            command=self.aksi_hapus_item_keranjang,
        ).pack(side="right")

        cart_table = ctk.CTkFrame(right, fg_color="transparent")
        cart_table.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 8))
        cart_table.grid_rowconfigure(0, weight=1)
        cart_table.grid_columnconfigure(0, weight=1)

        cols = ("kode", "nama", "harga", "qty", "subtotal")
        self.tree_keranjang = ttk.Treeview(cart_table, columns=cols, show="headings")
        for c, t, w in [
            ("kode", "Kode", 90),
            ("nama", "Nama Barang", 220),
            ("harga", "Harga", 95),
            ("qty", "Qty", 60),
            ("subtotal", "Subtotal", 110),
        ]:
            self.tree_keranjang.heading(c, text=t)
            self.tree_keranjang.column(c, width=w, anchor="center" if c in ("kode", "qty") else "w")
        self.tree_keranjang.grid(row=0, column=0, sticky="nsew")

        scroll_cart = ttk.Scrollbar(cart_table, orient="vertical", command=self.tree_keranjang.yview)
        self.tree_keranjang.configure(yscrollcommand=scroll_cart.set)
        scroll_cart.grid(row=0, column=1, sticky="ns")

        # Footer checkout
        checkout = ctk.CTkFrame(right, fg_color="#f5f7f9", corner_radius=8)
        checkout.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 16))
        checkout.grid_columnconfigure(0, weight=1)
        checkout.grid_columnconfigure(1, weight=1)

        self.var_kasir_ket = ctk.StringVar()
        ctk.CTkLabel(checkout, text="Catatan / Keterangan (opsional):", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_GELAP).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 2))
        ctk.CTkEntry(checkout, textvariable=self.var_kasir_ket, height=32, placeholder_text="Misal: Pembelian pelanggan #12", font=(FONT_FAMILY, 11)).grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))

        self.var_kasir_bayar = ctk.StringVar()
        ctk.CTkLabel(checkout, text="Uang Bayar (Rp, opsional):", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_GELAP).grid(row=0, column=1, sticky="w", padx=14, pady=(10, 2))
        ent_bayar = ctk.CTkEntry(checkout, textvariable=self.var_kasir_bayar, height=32, placeholder_text="Hitung kembalian otomatis", font=(FONT_FAMILY, 11))
        ent_bayar.grid(row=1, column=1, sticky="ew", padx=14, pady=(0, 8))
        ent_bayar.bind("<KeyRelease>", lambda e: self._update_total_keranjang())

        total_bar = ctk.CTkFrame(checkout, fg_color="transparent")
        total_bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 12))

        lbl_box = ctk.CTkFrame(total_bar, fg_color="transparent")
        lbl_box.pack(side="left")
        self.lbl_keranjang_total = ctk.CTkLabel(lbl_box, text="Total: Rp0", font=(FONT_FAMILY, 18, "bold"), text_color=WARNA_SIDEBAR_AKTIF)
        self.lbl_keranjang_total.pack(anchor="w")
        self.lbl_keranjang_kembali = ctk.CTkLabel(lbl_box, text="Kembalian: -", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_ABU)
        self.lbl_keranjang_kembali.pack(anchor="w")

        ctk.CTkButton(
            total_bar,
            text="Proses & Simpan Transaksi",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 13, "bold"),
            height=42,
            width=230,
            command=self.aksi_checkout_keranjang,
        ).pack(side="right")

    def _bangun_sub_trx_opname(self):
        frame = ctk.CTkFrame(self.trx_container, fg_color="transparent")
        self.sub_trx_frames["Opname & Retur"] = frame
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        box = ctk.CTkFrame(frame, fg_color=WARNA_KARTU, corner_radius=12)
        box.grid(row=0, column=0, sticky="nsew")
        box.grid_columnconfigure(0, weight=0, minsize=220)
        box.grid_columnconfigure(1, weight=1)
        box.grid_rowconfigure(8, weight=1)

        ctk.CTkLabel(
            box,
            text="Opname, Koreksi Stok & Retur Barang",
            font=(FONT_FAMILY, 16, "bold"),
            text_color=WARNA_TEKS_GELAP,
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=28, pady=(24, 4))

        ctk.CTkLabel(
            box,
            text="Catat barang rusak, hilang, selisih hitung fisik, atau retur dari pembeli agar stok & log tetap akurat.",
            font=(FONT_FAMILY, 12),
            text_color=WARNA_TEKS_ABU,
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=28, pady=(0, 14))

        ctk.CTkFrame(box, height=1, fg_color="#e5e7eb").grid(row=2, column=0, columnspan=2, sticky="ew", padx=28, pady=(0, 18))

        ctk.CTkLabel(box, text="Pilih Barang:", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).grid(row=3, column=0, sticky="w", padx=(28, 12), pady=12)
        self.var_opname_barang = ctk.StringVar()
        self.cb_opname_barang = ctk.CTkComboBox(
            box,
            variable=self.var_opname_barang,
            values=["Belum ada barang"],
            state="readonly",
            height=38,
            font=(FONT_FAMILY, 12),
            command=lambda val: self._update_preview_opname(),
        )
        self.cb_opname_barang.grid(row=3, column=1, sticky="ew", padx=(12, 28), pady=12)

        ctk.CTkLabel(box, text="Jenis Penyesuaian:", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).grid(row=4, column=0, sticky="w", padx=(28, 12), pady=12)
        self.var_opname_jenis = ctk.StringVar(value="KELUAR")
        jenis_frame = ctk.CTkFrame(box, fg_color="transparent")
        jenis_frame.grid(row=4, column=1, sticky="w", padx=(12, 28), pady=12)
        ctk.CTkRadioButton(
            jenis_frame,
            text="Rusak / Hilang / Selisih (- Stok)",
            variable=self.var_opname_jenis,
            value="KELUAR",
            font=(FONT_FAMILY, 12),
            fg_color=WARNA_SIDEBAR_AKTIF,
            command=self._update_preview_opname,
        ).pack(side="left")
        ctk.CTkRadioButton(
            jenis_frame,
            text="Retur Pembeli (+ Stok)",
            variable=self.var_opname_jenis,
            value="MASUK",
            font=(FONT_FAMILY, 12),
            fg_color=WARNA_SIDEBAR_AKTIF,
            command=self._update_preview_opname,
        ).pack(side="left", padx=(24, 0))

        ctk.CTkLabel(box, text="Jumlah Unit (pcs):", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).grid(row=5, column=0, sticky="w", padx=(28, 12), pady=12)
        self.var_opname_qty = ctk.StringVar(value="1")
        ent_op_qty = ctk.CTkEntry(box, textvariable=self.var_opname_qty, height=38, font=(FONT_FAMILY, 12))
        ent_op_qty.grid(row=5, column=1, sticky="ew", padx=(12, 28), pady=12)
        ent_op_qty.bind("<KeyRelease>", lambda e: self._update_preview_opname())

        self.lbl_opname_preview = ctk.CTkLabel(
            box,
            text="Simulasi stok: -",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=WARNA_SIDEBAR_AKTIF,
        )
        self.lbl_opname_preview.grid(row=6, column=1, sticky="w", padx=(12, 28), pady=(0, 8))

        ctk.CTkLabel(box, text="Alasan / Keterangan (Wajib):", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).grid(row=7, column=0, sticky="w", padx=(28, 12), pady=12)
        self.var_opname_ket = ctk.StringVar()
        ctk.CTkEntry(
            box,
            textvariable=self.var_opname_ket,
            height=38,
            placeholder_text="Misal: Tutup botol pecah / retur pelanggan",
            font=(FONT_FAMILY, 12),
        ).grid(row=7, column=1, sticky="ew", padx=(12, 28), pady=12)

        ctk.CTkButton(
            box,
            text="Simpan Penyesuaian Stok",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 12, "bold"),
            height=42,
            width=240,
            command=self.aksi_proses_opname,
        ).grid(row=9, column=0, columnspan=2, sticky="w", padx=28, pady=(16, 26))

    # ==========================================================================
    # 8. MENU 4: RIWAYAT & LOG (3 SUBMENU)
    # ==========================================================================
    def _bangun_halaman_riwayat(self):
        page = ctk.CTkFrame(self.konten, fg_color="transparent")
        self.pages["riwayat"] = page
        page.grid_rowconfigure(0, weight=1)
        page.grid_columnconfigure(0, weight=1)

        self.sub_riwayat_tabs = ["Riwayat Transaksi", "Log Aktivitas", "Rekap Laporan"]

        self.riwayat_container = ctk.CTkFrame(page, fg_color="transparent")
        self.riwayat_container.grid(row=0, column=0, sticky="nsew")
        self.riwayat_container.grid_rowconfigure(0, weight=1)
        self.riwayat_container.grid_columnconfigure(0, weight=1)

        self.sub_riwayat_frames = {}
        self._bangun_sub_riwayat_trx()
        self._bangun_sub_riwayat_log()
        self._bangun_sub_riwayat_rekap()
        self._ganti_sub_riwayat("Riwayat Transaksi", sinkron_sidebar=False)

    def _ganti_sub_riwayat(self, nama_tab: str, sinkron_sidebar: bool = True):
        self.sub_aktif["riwayat"] = nama_tab
        for key, frame in self.sub_riwayat_frames.items():
            if key == nama_tab:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()
        if sinkron_sidebar:
            self.lbl_judul_halaman.configure(text=f"{self.menu_labels['riwayat']}  /  {nama_tab}")
            self._segarkan_tampilan_sidebar()

    def _bangun_sub_riwayat_trx(self):
        frame = ctk.CTkFrame(self.riwayat_container, fg_color="transparent")
        self.sub_riwayat_frames["Riwayat Transaksi"] = frame
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # 3 kartu ringkasan sesuai filter
        stat_grid = ctk.CTkFrame(frame, fg_color="transparent")
        stat_grid.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for i in range(3):
            stat_grid.grid_columnconfigure(i, weight=1, uniform="rstat")

        self.lbl_trx_masuk = self._buat_kartu_stat(stat_grid, 0, "Total Unit Masuk", WARNA_SIDEBAR, height=82, ukuran_nilai=20, ukuran_judul=12, total_cols=3)
        self.lbl_trx_keluar = self._buat_kartu_stat(stat_grid, 1, "Total Unit Keluar", "#3b82f6", height=82, ukuran_nilai=20, ukuran_judul=12, total_cols=3)
        self.lbl_trx_nilai = self._buat_kartu_stat(stat_grid, 2, "Total Nilai (Terfilter)", "#2d8a8a", height=82, ukuran_nilai=20, ukuran_judul=12, total_cols=3)

        card = ctk.CTkFrame(frame, fg_color=WARNA_KARTU, corner_radius=10)
        card.grid(row=1, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        fbar = ctk.CTkFrame(card, fg_color="transparent")
        fbar.grid(row=0, column=0, sticky="ew", padx=14, pady=12)

        ctk.CTkLabel(fbar, text="Cari:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(side="left")
        self.var_trx_cari = ctk.StringVar()
        ent_tc = ctk.CTkEntry(fbar, textvariable=self.var_trx_cari, width=180, height=32, placeholder_text="Kode / nama / catatan", font=(FONT_FAMILY, 11))
        ent_tc.pack(side="left", padx=(6, 12))
        ent_tc.bind("<KeyRelease>", lambda e: self.muat_tabel_riwayat())

        ctk.CTkLabel(fbar, text="Jenis:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(side="left")
        self.var_trx_filter_jenis = ctk.StringVar(value="Semua")
        ctk.CTkComboBox(
            fbar,
            variable=self.var_trx_filter_jenis,
            values=["Semua", "KELUAR", "MASUK"],
            state="readonly",
            width=110,
            height=32,
            font=(FONT_FAMILY, 11),
            command=lambda v: self.muat_tabel_riwayat(),
        ).pack(side="left", padx=(6, 12))

        ctk.CTkLabel(fbar, text="Periode:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(side="left")
        self.var_trx_periode = ctk.StringVar(value="Semua")
        ctk.CTkComboBox(
            fbar,
            variable=self.var_trx_periode,
            values=["Semua", "Hari Ini", "7 Hari", "30 Hari"],
            state="readonly",
            width=115,
            height=32,
            font=(FONT_FAMILY, 11),
            command=lambda v: self.muat_tabel_riwayat(),
        ).pack(side="left", padx=(6, 12))

        ctk.CTkButton(
            fbar,
            text="Cetak / PDF",
            fg_color=WARNA_HEADER,
            hover_color="#1f2429",
            text_color="#ffffff",
            font=(FONT_FAMILY, 11, "bold"),
            height=32,
            width=105,
            command=self.aksi_cetak_riwayat,
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            fbar,
            text="Export CSV",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 11, "bold"),
            height=32,
            width=105,
            command=self.aksi_export_riwayat,
        ).pack(side="right")

        t_frame = ctk.CTkFrame(card, fg_color="transparent")
        t_frame.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        t_frame.grid_rowconfigure(0, weight=1)
        t_frame.grid_columnconfigure(0, weight=1)

        cols_trx = ("waktu", "kode", "nama", "jenis", "jumlah", "total", "petugas", "ket")
        self.tree_trx = ttk.Treeview(t_frame, columns=cols_trx, show="headings")
        for c, t, w in [
            ("waktu", "Waktu", 140),
            ("kode", "Kode", 85),
            ("nama", "Nama Barang", 195),
            ("jenis", "Jenis", 75),
            ("jumlah", "Jumlah", 85),
            ("total", "Total Nilai", 115),
            ("petugas", "Petugas", 115),
            ("ket", "Keterangan", 200),
        ]:
            self.tree_trx.heading(c, text=t)
            self.tree_trx.column(c, width=w, anchor="center" if c in ("kode", "jenis", "jumlah") else "w")

        scroll = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree_trx.yview)
        self.tree_trx.configure(yscrollcommand=scroll.set)
        self.tree_trx.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.tree_trx.tag_configure("masuk", background="#ecfdf5", foreground="#065f46")
        self.tree_trx.tag_configure("keluar", background="#ffffff", foreground="#1f2937")

    def _bangun_sub_riwayat_log(self):
        frame = ctk.CTkFrame(self.riwayat_container, fg_color=WARNA_KARTU, corner_radius=10)
        self.sub_riwayat_frames["Log Aktivitas"] = frame
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        fbar = ctk.CTkFrame(frame, fg_color="transparent")
        fbar.grid(row=0, column=0, sticky="ew", padx=14, pady=12)

        ctk.CTkLabel(fbar, text="Status:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(side="left")
        self.var_log_status = ctk.StringVar(value="Semua")
        ctk.CTkComboBox(
            fbar,
            variable=self.var_log_status,
            values=["Semua", "BERHASIL", "DITOLAK", "GAGAL"],
            state="readonly",
            width=120,
            height=32,
            font=(FONT_FAMILY, 11),
            command=lambda v: self.muat_tabel_log(),
        ).pack(side="left", padx=(6, 12))

        ctk.CTkLabel(fbar, text="Aksi:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(side="left")
        self.var_log_aksi = ctk.StringVar(value="Semua")
        self.cb_log_aksi = ctk.CTkComboBox(
            fbar,
            variable=self.var_log_aksi,
            values=["Semua"],
            state="readonly",
            width=190,
            height=32,
            font=(FONT_FAMILY, 11),
            command=lambda v: self.muat_tabel_log(),
        )
        self.cb_log_aksi.pack(side="left", padx=(6, 12))

        self.lbl_info_log = ctk.CTkLabel(fbar, text="0 log", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_ABU)
        self.lbl_info_log.pack(side="left")

        ctk.CTkButton(
            fbar,
            text="Muat Ulang Log",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 11, "bold"),
            height=32,
            width=120,
            command=self.muat_tabel_log,
        ).pack(side="right")

        t_frame = ctk.CTkFrame(frame, fg_color="transparent")
        t_frame.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        t_frame.grid_rowconfigure(0, weight=1)
        t_frame.grid_columnconfigure(0, weight=1)

        cols_log = ("waktu", "aksi", "status", "user", "detail")
        self.tree_log = ttk.Treeview(t_frame, columns=cols_log, show="headings")
        for c, t, w in [
            ("waktu", "Waktu", 145),
            ("aksi", "Aksi", 150),
            ("status", "Status", 90),
            ("user", "Petugas", 120),
            ("detail", "Detail Aktivitas", 480),
        ]:
            self.tree_log.heading(c, text=t)
            self.tree_log.column(c, width=w, anchor="center" if c == "status" else "w")

        scroll = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree_log.yview)
        self.tree_log.configure(yscrollcommand=scroll.set)
        self.tree_log.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.tree_log.tag_configure("BERHASIL", background="#ecfdf5", foreground="#065f46")
        self.tree_log.tag_configure("DITOLAK", background="#fffbeb", foreground="#92400e")
        self.tree_log.tag_configure("GAGAL", background="#fef2f2", foreground="#991b1b")

    def _bangun_sub_riwayat_rekap(self):
        frame = ctk.CTkFrame(self.riwayat_container, fg_color="transparent")
        self.sub_riwayat_frames["Rekap Laporan"] = frame
        frame.grid_rowconfigure(2, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # Toolbar aksi cetak laporan
        top_bar = ctk.CTkFrame(frame, fg_color=WARNA_KARTU, corner_radius=10)
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        ctk.CTkLabel(
            top_bar,
            text="Rekapitulasi Penjualan, Laba & Inventaris  •  Siap dicetak A4 atau disimpan ke PDF",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=WARNA_TEKS_GELAP,
        ).pack(side="left", padx=16, pady=12)

        ctk.CTkButton(
            top_bar,
            text="Cetak / Simpan PDF",
            fg_color=WARNA_HEADER,
            hover_color="#1f2429",
            text_color="#ffffff",
            font=(FONT_FAMILY, 12, "bold"),
            height=34,
            width=170,
            command=self.aksi_cetak_rekap,
        ).pack(side="right", padx=16, pady=10)

        stat_grid = ctk.CTkFrame(frame, fg_color="transparent")
        stat_grid.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for i in range(3):
            stat_grid.grid_columnconfigure(i, weight=1, uniform="rek")

        self.lbl_rek_omzet = self._buat_kartu_stat(stat_grid, 0, "Total Omzet Penjualan", "#2d8a8a", height=84, ukuran_nilai=20, ukuran_judul=12, total_cols=3)
        self.lbl_rek_modal = self._buat_kartu_stat(stat_grid, 1, "Estimasi Modal Terjual", "#3b82f6", height=84, ukuran_nilai=20, ukuran_judul=12, total_cols=3)
        self.lbl_rek_laba = self._buat_kartu_stat(stat_grid, 2, "Estimasi Laba Kotor", WARNA_SIDEBAR_AKTIF, height=84, ukuran_nilai=20, ukuran_judul=12, total_cols=3)

        body = ctk.CTkFrame(frame, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        # Kiri: Top 10 Barang Terlaris
        card_top = ctk.CTkFrame(body, fg_color=WARNA_KARTU, corner_radius=10)
        card_top.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        card_top.grid_rowconfigure(1, weight=1)
        card_top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card_top, text="Top 10 Barang Terlaris", font=(FONT_FAMILY, 13, "bold"), text_color=WARNA_TEKS_GELAP).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        t1 = ctk.CTkFrame(card_top, fg_color="transparent")
        t1.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        t1.grid_rowconfigure(0, weight=1)
        t1.grid_columnconfigure(0, weight=1)

        self.tree_terlaris = ttk.Treeview(t1, columns=("kode", "nama", "qty", "omzet"), show="headings")
        for c, t, w in [
            ("kode", "Kode", 85),
            ("nama", "Nama Barang", 200),
            ("qty", "Terjual", 70),
            ("omzet", "Omzet", 115),
        ]:
            self.tree_terlaris.heading(c, text=t)
            self.tree_terlaris.column(c, width=w, anchor="center" if c in ("kode", "qty") else "w")
        self.tree_terlaris.grid(row=0, column=0, sticky="nsew")

        # Kanan: Performa per Kategori
        card_kat = ctk.CTkFrame(body, fg_color=WARNA_KARTU, corner_radius=10)
        card_kat.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        card_kat.grid_rowconfigure(1, weight=1)
        card_kat.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card_kat, text="Performa & Stok per Kategori", font=(FONT_FAMILY, 13, "bold"), text_color=WARNA_TEKS_GELAP).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))

        t2 = ctk.CTkFrame(card_kat, fg_color="transparent")
        t2.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        t2.grid_rowconfigure(0, weight=1)
        t2.grid_columnconfigure(0, weight=1)

        self.tree_rekap_kat = ttk.Treeview(t2, columns=("kategori", "sku", "stok", "terjual", "omzet"), show="headings")
        for c, t, w in [
            ("kategori", "Kategori", 165),
            ("sku", "SKU", 50),
            ("stok", "Stok", 70),
            ("terjual", "Terjual", 70),
            ("omzet", "Omzet", 115),
        ]:
            self.tree_rekap_kat.heading(c, text=t)
            self.tree_rekap_kat.column(c, width=w, anchor="center" if c in ("sku", "stok", "terjual") else "w")
        self.tree_rekap_kat.grid(row=0, column=0, sticky="nsew")

    # ==========================================================================
    # 9. PEMUATAN DATA & SINKRONISASI UI
    # ==========================================================================
    def muat_ulang_semua(self):
        try:
            semua_barang = ambil_semua_barang()
            self.barang_map = {b["kode_barang"]: dict(b) for b in semua_barang}
            self.opsi_barang = [f"{b['kode_barang']} - {b['nama_barang']}" for b in sorted(semua_barang, key=lambda x: x["kode_barang"])]

            opsi_tampil = self.opsi_barang if self.opsi_barang else ["Belum ada barang"]
            for cb, var in [(self.cb_kasir_barang, self.var_kasir_barang), (self.cb_opname_barang, self.var_opname_barang)]:
                current = var.get()
                cb.configure(values=opsi_tampil)
                if current not in opsi_tampil:
                    var.set(opsi_tampil[0])

            self.muat_tabel_barang()
            self.muat_tabel_kritis()
            self.muat_tabel_riwayat()
            self.muat_tabel_log()
            self.muat_rekap_laporan()

            info = ringkasan_aset()
            self.lbl_dash_sku.configure(text=f"{info['total_sku']}")
            self.lbl_dash_unit.configure(text=f"{info['total_unit']:,}")
            self.lbl_dash_aset.configure(text=f"Rp{info['nilai_aset']:,}")
            self.lbl_dash_kritis.configure(text=f"{info['stok_kritis']}")
            self._perbarui_grafik_dashboard(semua_barang)
            self._update_preview_kasir()
            self._update_preview_opname()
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
        self.lbl_info_katalog.configure(text=f"Menampilkan {len(data)} barang")

    def muat_tabel_kritis(self):
        for item in self.tree_kritis.get_children():
            self.tree_kritis.delete(item)

        data = ambil_barang_kritis()
        self.lbl_jml_kritis.configure(text=f"Daftar Barang Stok Kritis ({len(data)} item)")
        for r in data:
            defisit = max(0, r["stok_minimum"] - r["stok"])
            self.tree_kritis.insert(
                "",
                "end",
                values=(
                    r["kode_barang"],
                    r["nama_barang"],
                    r["kategori"],
                    r["stok"],
                    r["stok_minimum"],
                    f"-{defisit}" if defisit > 0 else "0",
                    f"Rp{r['harga_beli']:,}",
                ),
                tags=("kritis",),
            )

    def muat_tabel_riwayat(self):
        for item in self.tree_trx.get_children():
            self.tree_trx.delete(item)

        data = ambil_riwayat_transaksi_filter(
            keyword=self.var_trx_cari.get(),
            jenis=self.var_trx_filter_jenis.get(),
            periode=self.var_trx_periode.get(),
        )
        total_masuk = 0
        total_keluar = 0
        total_nilai = 0

        for r in data:
            jenis = r["jenis_transaksi"]
            if jenis == "MASUK":
                total_masuk += r["jumlah"]
            else:
                total_keluar += r["jumlah"]
            total_nilai += r["total_nilai"]

            self.tree_trx.insert(
                "",
                "end",
                values=(
                    str(r["waktu"]),
                    r["kode_barang"],
                    r["nama_barang"],
                    jenis,
                    f"{r['jumlah']:,} pcs",
                    f"Rp{r['total_nilai']:,}",
                    r.get("user_nama") or "-",
                    r["keterangan"] or "",
                ),
                tags=("masuk" if jenis == "MASUK" else "keluar",),
            )

        self.lbl_trx_masuk.configure(text=f"{total_masuk:,} pcs")
        self.lbl_trx_keluar.configure(text=f"{total_keluar:,} pcs")
        self.lbl_trx_nilai.configure(text=f"Rp{total_nilai:,}")

    def muat_tabel_log(self):
        daftar_aksi = ["Semua"] + ambil_daftar_aksi_log()
        self.cb_log_aksi.configure(values=daftar_aksi)
        if self.var_log_aksi.get() not in daftar_aksi:
            self.var_log_aksi.set("Semua")

        for item in self.tree_log.get_children():
            self.tree_log.delete(item)

        data = ambil_log_aktivitas_filter(
            status=self.var_log_status.get(),
            aksi=self.var_log_aksi.get(),
        )
        for l in data:
            self.tree_log.insert(
                "",
                "end",
                values=(str(l["waktu"]), l["aksi"], l["status"], l.get("user_nama") or "-", l["detail"] or ""),
                tags=(l["status"],),
            )
        self.lbl_info_log.configure(text=f"Menampilkan {len(data)} log")

    def muat_rekap_laporan(self):
        rekap = ambil_rekap_laporan()
        ring = rekap["ringkasan"]
        self.lbl_rek_omzet.configure(text=f"Rp{int(ring['omzet']):,}")
        self.lbl_rek_modal.configure(text=f"Rp{int(ring['estimasi_modal']):,}")
        self.lbl_rek_laba.configure(text=f"Rp{int(ring['estimasi_laba']):,}")

        for item in self.tree_terlaris.get_children():
            self.tree_terlaris.delete(item)
        for r in rekap["terlaris"]:
            self.tree_terlaris.insert(
                "",
                "end",
                values=(
                    r["kode_barang"],
                    r["nama_barang"],
                    f"{int(r['total_terjual']):,}",
                    f"Rp{int(r['total_omzet']):,}",
                ),
            )

        for item in self.tree_rekap_kat.get_children():
            self.tree_rekap_kat.delete(item)
        for k in rekap["per_kategori"]:
            self.tree_rekap_kat.insert(
                "",
                "end",
                values=(
                    k["kategori"],
                    k["total_sku"],
                    f"{k['total_stok']:,}",
                    f"{k['unit_terjual']:,}",
                    f"Rp{k['omzet']:,}",
                ),
            )

    # ==========================================================================
    # 10. AKSI KATALOG & DIALOG TAMBAH STOK
    # ==========================================================================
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

    def aksi_logout(self):
        if not messagebox.askyesno("Logout", f"Keluar dari akun '{self.current_user['username']}'?"):
            return
        catat_log("LOGOUT", "BERHASIL", f"{self.current_user['nama_lengkap']} ({self.current_user['role']}) keluar dari sistem", user_id=self._uid)
        self.minta_logout = True
        self.destroy()

    def aksi_edit_dari_tabel(self):
        if not self._cek_admin():
            return
        selected = self.tree_barang.selection()
        if not selected:
            messagebox.showwarning("Pilih Barang", "Pilih satu barang dari tabel terlebih dahulu.")
            return
        self.pilih_baris_barang(None)
        self._ganti_sub_katalog("Tambah / Edit")

    def bersihkan_form(self):
        self.var_kode.set("")
        self.var_nama.set("")
        self.var_beli.set("")
        self.var_jual.set("")
        self.var_stok.set("0")
        self.var_min.set("10")

    def aksi_tambah(self):
        if not self._cek_admin():
            return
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
            tambah_barang(data, user_id=self._uid)
            messagebox.showinfo("Sukses", f"Barang {data['nama']} berhasil ditambahkan.")
            self.bersihkan_form()
            self.muat_ulang_semua()
            self._ganti_sub_katalog("Daftar Barang")
        except ValueError as ve:
            catat_log("VALIDASI_INPUT", "DITOLAK", str(ve), user_id=self._uid)
            messagebox.showwarning("Input Ditolak", str(ve))
            self.muat_tabel_log()
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", f"Operasi gagal: {se}")

    def aksi_ubah(self):
        if not self._cek_admin():
            return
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
            ubah_barang(data, user_id=self._uid)
            messagebox.showinfo("Sukses", f"Data barang {data['kode']} diperbarui.")
            self.muat_ulang_semua()
            self._ganti_sub_katalog("Daftar Barang")
        except ValueError as ve:
            messagebox.showwarning("Validasi Gagal", str(ve))
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", str(se))

    def aksi_hapus(self):
        if not self._cek_admin():
            return
        selected = self.tree_barang.selection()
        daftar_kode = [str(self.tree_barang.item(item, "values")[0]).strip().upper() for item in selected]

        if not daftar_kode:
            messagebox.showwarning("Pilih Barang", "Pilih satu atau beberapa barang di tabel terlebih dahulu.")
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
                hapus_barang(daftar_kode[0], user_id=self._uid)
                messagebox.showinfo("Terhapus", f"Barang '{daftar_kode[0]}' berhasil dihapus.")
            else:
                jumlah = hapus_banyak_barang(daftar_kode, user_id=self._uid)
                messagebox.showinfo("Hapus Massal Berhasil", f"{jumlah} barang terpilih berhasil dihapus sekaligus.")

            self.bersihkan_form()
            self.var_cari.set("")
            self.muat_ulang_semua()
        except ValueError as ve:
            messagebox.showwarning("Gagal Menghapus", str(ve))
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", f"Gagal menghapus data:\n{se}")

    def buka_dialog_tambah_stok(self, tree_sumber: ttk.Treeview):
        if not self._cek_admin():
            return
        selected = tree_sumber.selection()
        if not selected:
            messagebox.showwarning("Pilih Barang", "Pilih barang di tabel yang ingin ditambah stoknya.")
            return
        kode = str(tree_sumber.item(selected[0], "values")[0]).strip().upper()
        barang = self.barang_map.get(kode)
        if not barang:
            return

        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Tambah Stok - {kode}")
        dlg.geometry("380x270")
        dlg.resizable(False, False)
        dlg.configure(fg_color=WARNA_KARTU)
        dlg.transient(self)
        dlg.grab_set()

        # Pusatkan di atas jendela utama
        self.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 380) // 2
        y = self.winfo_y() + (self.winfo_height() - 270) // 2
        dlg.geometry(f"+{x}+{y}")

        ctk.CTkLabel(dlg, text=f"{barang['kode_barang']} - {barang['nama_barang']}", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP, wraplength=330, justify="left").pack(anchor="w", padx=20, pady=(18, 4))
        ctk.CTkLabel(dlg, text=f"Stok saat ini: {barang['stok']} pcs (min: {barang['stok_minimum']} pcs)", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_ABU).pack(anchor="w", padx=20, pady=(0, 12))

        ctk.CTkLabel(dlg, text="Jumlah Tambahan (pcs):", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", padx=20)
        var_qty = ctk.StringVar(value="10")
        ent_qty = ctk.CTkEntry(dlg, textvariable=var_qty, height=34, font=(FONT_FAMILY, 11))
        ent_qty.pack(fill="x", padx=20, pady=(2, 10))

        ctk.CTkLabel(dlg, text="Keterangan:", font=(FONT_FAMILY, 11, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", padx=20)
        var_ket = ctk.StringVar(value="Penambahan stok dari Katalog")
        ctk.CTkEntry(dlg, textvariable=var_ket, height=34, font=(FONT_FAMILY, 11)).pack(fill="x", padx=20, pady=(2, 14))

        def simpan():
            try:
                qty = validasi_jumlah_transaksi(var_qty.get())
                stok_baru, total = proses_transaksi_stok(kode, "MASUK", qty, var_ket.get().strip(), user_id=self._uid)
                dlg.destroy()
                messagebox.showinfo("Stok Ditambahkan", f"{kode} ditambah +{qty:,} pcs.\nTotal Modal: Rp{total:,}\nStok Terbaru: {stok_baru:,} pcs")
                self.muat_ulang_semua()
            except ValueError as ve:
                messagebox.showwarning("Input Ditolak", str(ve), parent=dlg)
            except SQLAlchemyError as se:
                messagebox.showerror("Error Database", str(se), parent=dlg)

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(fill="x", padx=20)
        ctk.CTkButton(btn_row, text="Simpan Stok", fg_color=WARNA_SIDEBAR_AKTIF, hover_color="#4a732e", text_color="#ffffff", font=(FONT_FAMILY, 11, "bold"), height=34, command=simpan).pack(side="right")
        ctk.CTkButton(btn_row, text="Batal", fg_color="#e5e7eb", hover_color="#d1d5db", text_color=WARNA_TEKS_GELAP, font=(FONT_FAMILY, 11, "bold"), height=34, width=80, command=dlg.destroy).pack(side="right", padx=(0, 8))
        ent_qty.focus_set()

    def aksi_import_csv(self):
        if not self._cek_admin():
            return
        path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if not path:
            return
        try:
            jumlah = import_csv_massal(path, user_id=self._uid)
            messagebox.showinfo("Import Sukses", f"Berhasil mengimpor {jumlah:,} baris data barang dari CSV.")
            self.muat_ulang_semua()
        except Exception as e:
            catat_log("IMPORT_CSV", "GAGAL", str(e), user_id=self._uid)
            messagebox.showerror("Import CSV Gagal", f"Periksa format kolom CSV Anda:\n{e}")
            self.muat_tabel_log()

    def aksi_export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
        if not path:
            return
        try:
            jumlah = export_csv_barang(path)
            messagebox.showinfo("Export Sukses", f"Berhasil mengekspor {jumlah:,} data barang ke CSV.")
        except Exception as e:
            messagebox.showerror("Export Gagal", str(e))

    def aksi_export_riwayat(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")], initialfile="riwayat_transaksi.csv")
        if not path:
            return
        try:
            jumlah = export_csv_riwayat(
                path,
                keyword=self.var_trx_cari.get(),
                jenis=self.var_trx_filter_jenis.get(),
                periode=self.var_trx_periode.get(),
                user_id=self._uid,
            )
            messagebox.showinfo("Export Sukses", f"Berhasil mengekspor {jumlah:,} baris riwayat transaksi.")
            self.muat_tabel_log()
        except Exception as e:
            messagebox.showerror("Export Gagal", str(e))

    def aksi_cetak_rekap(self):
        if not self._cek_admin():
            return
        try:
            rekap = ambil_rekap_laporan()
            stok_info = ringkasan_aset()
            kritis = ambil_barang_kritis()
            dicetak_oleh = f"{self.current_user['nama_lengkap']} ({self.current_user['role']})"
            path = buat_laporan_rekap_html(rekap, stok_info, kritis, dicetak_oleh=dicetak_oleh)
            catat_log("CETAK_LAPORAN", "BERHASIL", f"Membuka pratinjau cetak Rekap Laporan ({Path(path).name})", user_id=self._uid)
            webbrowser.open(Path(path).as_uri())
            self.muat_tabel_log()
            messagebox.showinfo(
                "Siap Dicetak",
                f"Pratinjau laporan telah dibuka di browser.\nKlik tombol 'Cetak / Simpan PDF' di halaman tersebut.\n\nFile tersimpan di:\n{path}",
            )
        except Exception as e:
            catat_log("CETAK_LAPORAN", "GAGAL", str(e), user_id=self._uid)
            messagebox.showerror("Gagal Membuat Laporan", str(e))
            self.muat_tabel_log()

    def aksi_cetak_riwayat(self):
        try:
            kw = self.var_trx_cari.get()
            jenis = self.var_trx_filter_jenis.get()
            periode = self.var_trx_periode.get()
            data = ambil_riwayat_transaksi_filter(keyword=kw, jenis=jenis, periode=periode, limit=5000)
            dicetak_oleh = f"{self.current_user['nama_lengkap']} ({self.current_user['role']})"
            path = buat_laporan_riwayat_html(data, {"keyword": kw, "jenis": jenis, "periode": periode}, dicetak_oleh=dicetak_oleh)
            catat_log("CETAK_LAPORAN", "BERHASIL", f"Membuka pratinjau cetak Riwayat Transaksi ({len(data)} baris)", user_id=self._uid)
            webbrowser.open(Path(path).as_uri())
            self.muat_tabel_log()
            messagebox.showinfo(
                "Siap Dicetak",
                f"Pratinjau riwayat ({len(data)} baris) telah dibuka di browser.\nKlik tombol 'Cetak / Simpan PDF' di halaman tersebut.\n\nFile tersimpan di:\n{path}",
            )
        except Exception as e:
            catat_log("CETAK_LAPORAN", "GAGAL", str(e), user_id=self._uid)
            messagebox.showerror("Gagal Membuat Laporan", str(e))
            self.muat_tabel_log()

    # ==========================================================================
    # 11. AKSI KASIR (KERANJANG ACID) & OPNAME / RETUR
    # ==========================================================================
    def _update_preview_kasir(self):
        kode = self._ekstrak_kode_opsi(self.var_kasir_barang.get())
        barang = self.barang_map.get(kode)
        if not barang:
            self.lbl_prev_nama.configure(text="Barang: -")
            self.lbl_prev_stok.configure(text="Stok Tersisa: - pcs")
            self.lbl_prev_harga.configure(text="Harga Satuan: Rp0")
            self.lbl_prev_sub.configure(text="Estimasi Subtotal: Rp0")
            return

        self.lbl_prev_nama.configure(text=f"Barang: {barang['nama_barang']}")
        warna_stok = "#dc2626" if barang["stok"] <= barang["stok_minimum"] else WARNA_TEKS_ABU
        self.lbl_prev_stok.configure(text=f"Stok Tersisa: {barang['stok']:,} pcs", text_color=warna_stok)
        self.lbl_prev_harga.configure(text=f"Harga Satuan: Rp{barang['harga_jual']:,}")

        try:
            qty = int(self.var_kasir_qty.get())
            subtotal = max(0, qty) * barang["harga_jual"]
            self.lbl_prev_sub.configure(text=f"Estimasi Subtotal: Rp{subtotal:,}")
        except ValueError:
            self.lbl_prev_sub.configure(text="Estimasi Subtotal: Rp0")

    def _update_preview_opname(self):
        kode = self._ekstrak_kode_opsi(self.var_opname_barang.get())
        barang = self.barang_map.get(kode)
        if not barang:
            self.lbl_opname_preview.configure(text="Simulasi stok: -")
            return
        try:
            qty = int(self.var_opname_qty.get())
            if qty <= 0:
                raise ValueError
            if self.var_opname_jenis.get() == "MASUK":
                hasil = barang["stok"] + qty
                self.lbl_opname_preview.configure(text=f"Simulasi stok: {barang['stok']} -> {hasil} pcs (+{qty})", text_color=WARNA_SIDEBAR_AKTIF)
            else:
                hasil = barang["stok"] - qty
                warna = "#dc2626" if hasil < 0 else WARNA_SIDEBAR_AKTIF
                self.lbl_opname_preview.configure(text=f"Simulasi stok: {barang['stok']} -> {hasil} pcs (-{qty})", text_color=warna)
        except ValueError:
            self.lbl_opname_preview.configure(text="Simulasi stok: masukkan angka bulat >= 1", text_color=WARNA_TEKS_ABU)

    def _render_keranjang(self):
        for item in self.tree_keranjang.get_children():
            self.tree_keranjang.delete(item)
        for row in self.keranjang:
            subtotal = row["harga"] * row["jumlah"]
            self.tree_keranjang.insert(
                "",
                "end",
                values=(
                    row["kode"],
                    row["nama"],
                    f"Rp{row['harga']:,}",
                    row["jumlah"],
                    f"Rp{subtotal:,}",
                ),
            )
        self._update_total_keranjang()

    def _update_total_keranjang(self):
        total = sum(r["harga"] * r["jumlah"] for r in self.keranjang)
        self.lbl_keranjang_total.configure(text=f"Total: Rp{total:,}")

        bayar_str = self.var_kasir_bayar.get().strip().replace(",", "").replace(".", "")
        if not bayar_str:
            self.lbl_keranjang_kembali.configure(text="Kembalian: -", text_color=WARNA_TEKS_ABU)
            return
        try:
            bayar = int(bayar_str)
            kembali = bayar - total
            if kembali < 0:
                self.lbl_keranjang_kembali.configure(text=f"Kurang: Rp{abs(kembali):,}", text_color="#dc2626")
            else:
                self.lbl_keranjang_kembali.configure(text=f"Kembalian: Rp{kembali:,}", text_color=WARNA_SIDEBAR_AKTIF)
        except ValueError:
            self.lbl_keranjang_kembali.configure(text="Kembalian: input angka", text_color="#dc2626")

    def aksi_tambah_keranjang(self):
        kode = self._ekstrak_kode_opsi(self.var_kasir_barang.get())
        barang = self.barang_map.get(kode)
        if not barang:
            messagebox.showwarning("Barang Tidak Valid", "Pilih barang dari daftar terlebih dahulu.")
            return
        try:
            qty = validasi_jumlah_transaksi(self.var_kasir_qty.get())
        except ValueError as ve:
            messagebox.showwarning("Jumlah Tidak Valid", str(ve))
            return

        for item in self.keranjang:
            if item["kode"] == kode:
                total_baru = item["jumlah"] + qty
                if total_baru > barang["stok"]:
                    messagebox.showwarning("Stok Tidak Cukup", f"Stok {barang['nama_barang']} hanya {barang['stok']} pcs (di keranjang sudah {item['jumlah']} pcs).")
                    return
                item["jumlah"] = total_baru
                self._render_keranjang()
                return

        if qty > barang["stok"]:
            messagebox.showwarning("Stok Tidak Cukup", f"Stok {barang['nama_barang']} hanya tersisa {barang['stok']} pcs.")
            return

        self.keranjang.append({
            "kode": kode,
            "nama": barang["nama_barang"],
            "harga": barang["harga_jual"],
            "stok": barang["stok"],
            "jumlah": qty,
        })
        self.var_kasir_qty.set("1")
        self._update_preview_kasir()
        self._render_keranjang()

    def aksi_hapus_item_keranjang(self):
        selected = self.tree_keranjang.selection()
        if not selected:
            return
        kode = str(self.tree_keranjang.item(selected[0], "values")[0])
        self.keranjang = [r for r in self.keranjang if r["kode"] != kode]
        self._render_keranjang()

    def aksi_kosongkan_keranjang(self):
        self.keranjang.clear()
        self.var_kasir_bayar.set("")
        self._render_keranjang()

    def aksi_checkout_keranjang(self):
        if not self.keranjang:
            messagebox.showwarning("Keranjang Kosong", "Tambahkan minimal 1 barang ke keranjang terlebih dahulu.")
            return

        total_belanja = sum(r["harga"] * r["jumlah"] for r in self.keranjang)
        bayar_str = self.var_kasir_bayar.get().strip().replace(",", "").replace(".", "")
        if bayar_str:
            try:
                bayar = int(bayar_str)
                if bayar < total_belanja:
                    messagebox.showwarning("Pembayaran Kurang", f"Uang bayar Rp{bayar:,} kurang dari total Rp{total_belanja:,}.")
                    return
            except ValueError:
                messagebox.showwarning("Pembayaran Tidak Valid", "Nominal uang bayar harus berupa angka bulat.")
                return

        try:
            total_unit, total_nilai, jml_sku = proses_transaksi_keranjang(self.keranjang, self.var_kasir_ket.get(), user_id=self._uid)
            info_kembali = ""
            if bayar_str:
                info_kembali = f"\nKembalian: Rp{int(bayar_str) - total_nilai:,}"
            messagebox.showinfo(
                "Transaksi Berhasil",
                f"Transaksi {jml_sku} jenis barang ({total_unit:,} pcs) berhasil disimpan.\nTotal Belanja: Rp{total_nilai:,}{info_kembali}",
            )
            self.keranjang.clear()
            self.var_kasir_ket.set("")
            self.var_kasir_bayar.set("")
            self._render_keranjang()
            self.muat_ulang_semua()
        except ValueError as ve:
            messagebox.showwarning("Transaksi Ditolak (Rollback)", str(ve))
            self.muat_ulang_semua()
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", str(se))

    def aksi_proses_opname(self):
        if not self._cek_admin():
            return
        kode = self._ekstrak_kode_opsi(self.var_opname_barang.get())
        if not kode:
            messagebox.showwarning("Pilih Barang", "Pilih barang terlebih dahulu.")
            return
        jenis = self.var_opname_jenis.get()
        ket = self.var_opname_ket.get().strip()
        if len(ket) < 3:
            messagebox.showwarning("Alasan Wajib", "Tuliskan alasan opname / retur minimal 3 karakter agar tercatat jelas di log.")
            return

        label_jenis = "RETUR" if jenis == "MASUK" else "OPNAME"
        try:
            qty = validasi_jumlah_transaksi(self.var_opname_qty.get())
            stok_baru, total = proses_transaksi_stok(kode, jenis, qty, f"[{label_jenis}] {ket}", user_id=self._uid)
            messagebox.showinfo(
                "Penyesuaian Berhasil",
                f"Penyesuaian {label_jenis} untuk {kode} ({qty:,} pcs) berhasil.\nNilai Tercatat: Rp{total:,}\nStok Terbaru: {stok_baru:,} pcs",
            )
            self.var_opname_qty.set("1")
            self.var_opname_ket.set("")
            self.muat_ulang_semua()
        except ValueError as ve:
            messagebox.showwarning("Penyesuaian Ditolak", str(ve))
            self.muat_ulang_semua()
        except SQLAlchemyError as se:
            messagebox.showerror("Error Database", str(se))


if __name__ == "__main__":
    while True:
        login = DialogLogin()
        login.mainloop()
        if not login.user_terpilih:
            break
        app = AplikasiTokoDIY(current_user=login.user_terpilih)
        app.mainloop()
        if not app.minta_logout:
            break
