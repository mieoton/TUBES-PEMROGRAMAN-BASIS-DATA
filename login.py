import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from sqlalchemy.exc import SQLAlchemyError

from db import init_database
from repository import autentikasi_user, catat_log

# Pengaturan tema & warna panel login (selaras dengan app.py)
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

WARNA_SIDEBAR = "#85bd5d"
WARNA_SIDEBAR_AKTIF = "#5c8c3a"
WARNA_HEADER = "#2c3238"
WARNA_BG_UTAMA = "#f5f7f9"
WARNA_KARTU = "#ffffff"
WARNA_TEKS_GELAP = "#2c3238"
WARNA_TEKS_ABU = "#6b7280"
FONT_FAMILY = "Montserrat"


class DialogLogin(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Login - DIY Inventory")
        self.geometry("460x580")
        self.resizable(False, False)
        self.configure(fg_color=WARNA_BG_UTAMA)
        self.user_terpilih = None
        self._focus_after_id = None

        ok, msg = init_database()
        if not ok:
            messagebox.showerror("Koneksi Database Gagal", msg)

        # Pusatkan jendela login di tengah layar
        self.update_idletasks()
        sx = (self.winfo_screenwidth() - 460) // 2
        sy = (self.winfo_screenheight() - 580) // 2
        self.geometry(f"460x580+{sx}+{sy}")

        header = ctk.CTkFrame(self, height=132, corner_radius=0, fg_color=WARNA_HEADER)
        header.pack(fill="x")
        header.pack_propagate(False)

        brand_row = ctk.CTkFrame(header, fg_color="transparent")
        brand_row.pack(expand=True)

        # Logo kubus isometrik proporsional (54x54)
        logo = tk.Canvas(brand_row, width=54, height=54, bg=WARNA_HEADER, highlightthickness=0, bd=0)
        logo.create_polygon(27, 4, 49, 16, 27, 28, 5, 16, fill="#ffffff", outline="")
        logo.create_polygon(5, 19, 25, 30, 25, 50, 5, 39, fill="#cbd5e1", outline="")
        logo.create_polygon(49, 19, 29, 30, 29, 50, 49, 39, fill=WARNA_SIDEBAR, outline="")
        logo.create_polygon(27, 15.5, 38, 21.5, 27, 27.5, 16, 21.5, fill=WARNA_HEADER, outline="")
        logo.pack(side="left", padx=(0, 14))

        title_box = ctk.CTkFrame(brand_row, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(title_box, text="DIY INVENTORY", font=(FONT_FAMILY, 19, "bold"), text_color="#ffffff").pack(anchor="w")
        ctk.CTkLabel(title_box, text="Sistem Manajemen Inventaris", font=(FONT_FAMILY, 12), text_color="#cbd5e1").pack(anchor="w", pady=(2, 0))

        card = ctk.CTkFrame(self, fg_color=WARNA_KARTU, corner_radius=12, height=400)
        card.pack(fill="x", padx=26, pady=24)
        card.pack_propagate(False)

        ctk.CTkLabel(card, text="Masuk ke Akun", font=(FONT_FAMILY, 16, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", padx=26, pady=(24, 4))
        ctk.CTkLabel(card, text="Silakan login untuk melanjutkan.", font=(FONT_FAMILY, 11), text_color=WARNA_TEKS_ABU).pack(anchor="w", padx=26, pady=(0, 16))

        ctk.CTkLabel(card, text="Username:", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", padx=26, pady=(4, 4))
        self.var_user = ctk.StringVar()
        self.ent_user = ctk.CTkEntry(card, textvariable=self.var_user, height=42, placeholder_text="Masukkan username", font=(FONT_FAMILY, 12))
        self.ent_user.pack(fill="x", padx=26)

        ctk.CTkLabel(card, text="Password:", font=(FONT_FAMILY, 12, "bold"), text_color=WARNA_TEKS_GELAP).pack(anchor="w", padx=26, pady=(14, 4))
        self.var_pass = ctk.StringVar()
        self.ent_pass = ctk.CTkEntry(card, textvariable=self.var_pass, height=42, show="•", placeholder_text="Masukkan password", font=(FONT_FAMILY, 12))
        self.ent_pass.pack(fill="x", padx=26)

        self.lbl_err = ctk.CTkLabel(card, text="", font=(FONT_FAMILY, 11), text_color="#dc2626")
        self.lbl_err.pack(anchor="w", padx=26, pady=(8, 4))

        ctk.CTkButton(
            card,
            text="Masuk",
            fg_color=WARNA_SIDEBAR_AKTIF,
            hover_color="#4a732e",
            text_color="#ffffff",
            font=(FONT_FAMILY, 14, "bold"),
            height=48,
            corner_radius=10,
            command=self._proses_login,
        ).pack(fill="x", padx=26, pady=(6, 12))


        self.ent_user.bind("<Return>", lambda e: self.ent_pass.focus_set())
        self.ent_pass.bind("<Return>", lambda e: self._proses_login())
        self._focus_after_id = self.after(150, self._fokus_username)

    def _fokus_username(self):
        self._focus_after_id = None
        if self.winfo_exists():
            self.ent_user.focus_set()

    def destroy(self):
        if self._focus_after_id is not None:
            try:
                self.after_cancel(self._focus_after_id)
            except Exception:
                pass
            self._focus_after_id = None
        super().destroy()

    def _proses_login(self):
        username = self.var_user.get().strip()
        password = self.var_pass.get()
        if not username or not password:
            self.lbl_err.configure(text="Username dan password wajib diisi.")
            return
        try:
            user = autentikasi_user(username, password)
        except SQLAlchemyError as e:
            self.lbl_err.configure(text="Gagal terhubung ke database.")
            messagebox.showerror("Error Database", str(e))
            return

        if not user:
            catat_log("LOGIN", "DITOLAK", f"Percobaan login gagal untuk username '{username}'")
            self.lbl_err.configure(text="Username atau password salah.")
            self.var_pass.set("")
            self.ent_pass.focus_set()
            return

        catat_log("LOGIN", "BERHASIL", f"{user['nama_lengkap']} ({user['role']}) masuk ke sistem", user_id=user["id"])
        self.user_terpilih = user
        self.destroy()


if __name__ == "__main__":
    dlg = DialogLogin()
    dlg.mainloop()
