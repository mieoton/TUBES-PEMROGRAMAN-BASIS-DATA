from PIL import Image, ImageDraw
import customtkinter as ctk

_SCALE = 4
_BASE = 64  # drawn on 64x64 canvas (with 4x supersampling -> 256x256 downsampled cleanly)


def _new_canvas():
    size = _BASE * _SCALE
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _pt(x, y):
    return (x * _SCALE, y * _SCALE)


def _box(x1, y1, x2, y2):
    return [x1 * _SCALE, y1 * _SCALE, x2 * _SCALE, y2 * _SCALE]


def _render_icon(name: str, color: str, display_size: int) -> Image.Image:
    img, d = _new_canvas()
    sw = 5 * _SCALE

    if name == "dashboard":
        # Grid asimetris 4 kotak ala referensi
        d.rounded_rectangle(_box(6, 6, 30, 38), radius=3 * _SCALE, fill=color)
        d.rounded_rectangle(_box(6, 44, 30, 58), radius=3 * _SCALE, fill=color)
        d.rounded_rectangle(_box(36, 6, 58, 22), radius=3 * _SCALE, fill=color)
        d.rounded_rectangle(_box(36, 28, 58, 58), radius=3 * _SCALE, fill=color)

    elif name == "chevron_up":
        pts = [_pt(12, 40), _pt(32, 22), _pt(52, 40)]
        d.line(pts, fill=color, width=6 * _SCALE, joint="curve")
        for x, y in [(12, 40), (32, 22), (52, 40)]:
            d.ellipse(_box(x - 3, y - 3, x + 3, y + 3), fill=color)

    elif name == "chevron_down":
        pts = [_pt(12, 24), _pt(32, 42), _pt(52, 24)]
        d.line(pts, fill=color, width=6 * _SCALE, joint="curve")
        for x, y in [(12, 24), (32, 42), (52, 24)]:
            d.ellipse(_box(x - 3, y - 3, x + 3, y + 3), fill=color)

    elif name == "daftar":
        for y in (16, 32, 48):
            d.ellipse(_box(8, y - 4, 16, y + 4), fill=color)
            d.rounded_rectangle(_box(23, y - 3.5, 56, y + 3.5), radius=3 * _SCALE, fill=color)

    elif name == "tambah":
        # Pensil diagonal sederhana + garis bawah
        d.polygon([_pt(14, 46), _pt(41, 13), _pt(50, 21), _pt(23, 54)], fill=color)
        d.polygon([_pt(14, 46), _pt(23, 54), _pt(11, 57)], fill=color)
        d.rounded_rectangle(_box(32, 51, 55, 57), radius=2.5 * _SCALE, fill=color)

    elif name == "kritis":
        # Segitiga peringatan dengan tanda seru berlubang transparan
        d.polygon([_pt(32, 7), _pt(59, 55), _pt(5, 55)], fill=color)
        d.rounded_rectangle(_box(29, 23, 35, 39), radius=3 * _SCALE, fill=(0, 0, 0, 0))
        d.ellipse(_box(28.5, 43, 35.5, 50), fill=(0, 0, 0, 0))

    elif name == "kasir":
        # Tas belanja minimalis
        d.arc(_box(20, 6, 44, 30), start=180, end=0, fill=color, width=5 * _SCALE)
        d.rounded_rectangle(_box(12, 20, 52, 56), radius=6 * _SCALE, fill=color)
        d.ellipse(_box(21, 27, 27, 33), fill=(0, 0, 0, 0))
        d.ellipse(_box(37, 27, 43, 33), fill=(0, 0, 0, 0))

    elif name == "opname":
        # Panah bolak-balik (penyesuaian/retur)
        d.rounded_rectangle(_box(10, 19, 44, 25), radius=2 * _SCALE, fill=color)
        d.polygon([_pt(40, 11), _pt(56, 22), _pt(40, 33)], fill=color)
        d.rounded_rectangle(_box(20, 39, 54, 45), radius=2 * _SCALE, fill=color)
        d.polygon([_pt(24, 31), _pt(8, 42), _pt(24, 53)], fill=color)

    elif name == "riwayat":
        # Jam / histori
        d.ellipse(_box(8, 8, 56, 56), outline=color, width=sw)
        d.line([_pt(32, 18), _pt(32, 33), _pt(43, 40)], fill=color, width=5 * _SCALE, joint="curve")
        for x, y in [(32, 18), (32, 33), (43, 40)]:
            d.ellipse(_box(x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=color)

    elif name == "log":
        # Dokumen log aktivitas
        d.rounded_rectangle(_box(12, 7, 52, 57), radius=5 * _SCALE, outline=color, width=sw)
        for y in (22, 32, 42):
            x_end = 42 if y != 42 else 34
            d.rounded_rectangle(_box(22, y - 2.5, x_end, y + 2.5), radius=2 * _SCALE, fill=color)

    elif name == "rekap":
        # Grafik batang 3 kolom
        d.rounded_rectangle(_box(8, 34, 20, 56), radius=3 * _SCALE, fill=color)
        d.rounded_rectangle(_box(26, 20, 38, 56), radius=3 * _SCALE, fill=color)
        d.rounded_rectangle(_box(44, 10, 56, 56), radius=3 * _SCALE, fill=color)

    return img.resize((display_size * 2, display_size * 2), Image.Resampling.LANCZOS)


def muat_ikon_sidebar(warna_gelap: str = "#1a2e05", warna_terang: str = "#ffffff") -> dict:
    """
    Mengembalikan dict:
      icons[nama]["dark"]  -> CTkImage warna gelap (item tidak aktif)
      icons[nama]["light"] -> CTkImage warna putih (item aktif)
    """
    specs = {
        "dashboard": 17,
        "chevron_up": 13,
        "chevron_down": 13,
        "daftar": 15,
        "tambah": 15,
        "kritis": 15,
        "kasir": 15,
        "opname": 15,
        "riwayat": 15,
        "log": 15,
        "rekap": 15,
    }
    hasil = {}
    for nama, sz in specs.items():
        img_dark = _render_icon(nama, warna_gelap, sz)
        img_light = _render_icon(nama, warna_terang, sz)
        hasil[nama] = {
            "dark": ctk.CTkImage(light_image=img_dark, dark_image=img_dark, size=(sz, sz)),
            "light": ctk.CTkImage(light_image=img_light, dark_image=img_light, size=(sz, sz)),
        }
    return hasil
