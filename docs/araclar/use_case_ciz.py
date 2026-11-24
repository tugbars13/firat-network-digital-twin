"""Kampüs Ağı Dijital İkizi — UML 2.x Use Case diyagramını çizer.
Çıktı: docs/diagrams/use-case.png ve use-case.svg
Çalıştırma: python3 docs/araclar/use_case_ciz.py

İçerik docs/kullanim-durumlari.md ile aynıdır (kapsam: 24 Kasım 2026).
Gelecek çalışma olarak işaretlenen kullanım durumları (UC-06, 08, 09, 14)
diyagramda çizilmez; sistem kutusunun altında not olarak listelenir."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Circle

# Liberation Sans yoksa Arial/Helvetica, o da yoksa DejaVu Sans kullanılır
plt.rcParams["font.family"] = ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"]
INK, GRAY, LIGHT = "#111111", "#555555", "#F2F2F2"
W, H = 1100, 1900
fig = plt.figure(figsize=(W / 100, H / 100), dpi=150)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")

UCX, UCW, UCH = 610, 330, 64
GROUPS = [
    ("Görüntüleme", [("UC-01", "Kampüs ağını 3D görüntüle"), ("UC-02", "Kampüs ağını filtrele"),
                     ("UC-03", "Bina detayını incele"), ("UC-04", "Cihaz detayını incele"),
                     ("UC-05", "Hat detayını incele")]),
    ("Kampüs ve topoloji düzenleme", [("UC-15", "Kampüs oluştur"), ("UC-13", "Topolojiyi içe aktar"),
                                      ("UC-16", "Bina ekle, düzenle, sil"), ("UC-17", "Cihaz ekle, düzenle, sil"),
                                      ("UC-18", "Kablo ekle, düzenle, sil"),
                                      ("UC-20", "Taslağı karşılaştır ve onayla")]),
    ("Analiz ve öneri", [("UC-07", "Tasarım uyarılarını görüntüle"), ("UC-10", "Arıza senaryosu çalıştır"),
                         ("UC-11", "Yedeklilik analizini görüntüle"), ("UC-12", "Kapasite senaryosu çalıştır"),
                         ("UC-19", "Yedek hat önerisi al")]),
]
GELECEK = ["UC-06 Simüle edilmiş telemetriyi izle  ·  UC-08 Uyarıyı onayla",
           "UC-09 Geçmiş ağ durumunu tekrar oynat  ·  UC-14 Telemetri üret ve gönder"]
STEP, PAD_TOP, PAD_BOT, GAP = 76, 62, 22, 24
SYS_X0, SYS_X1, PK_X0, PK_X1 = 330, 890, 360, 860
PK_TAB = 250
ax.text(W / 2, 32, "Kampüs Ağı Dijital İkizi — Use Case Diyagramı (v3)", ha="center", va="center", fontsize=15, weight="bold", color=INK)

y = 110; pos = {}; boxes = []
for name, ucs in GROUPS:
    top = y; y += PAD_TOP
    for code, label in ucs:
        pos[code] = y; y += STEP
    bot = y - STEP + UCH / 2 + PAD_BOT
    boxes.append((name, top, bot)); y = bot + GAP
sys_top, sys_bot = 70, y + 6

ax.add_patch(Rectangle((SYS_X0, sys_top), SYS_X1 - SYS_X0, sys_bot - sys_top, fill=False, ec=INK, lw=2.2))
ax.text((SYS_X0 + SYS_X1) / 2, sys_top + 20, "Kampüs Ağı Dijital İkizi", ha="center", va="center", fontsize=13, weight="bold", color=INK)
for name, top, bot in boxes:
    ax.add_patch(Rectangle((PK_X0, top), PK_X1 - PK_X0, bot - top, fc=LIGHT, ec=GRAY, lw=1))
    ax.add_patch(Rectangle((PK_X0, top), PK_TAB, 26, fc="#E2E2E2", ec=GRAY, lw=1))
    ax.text(PK_X0 + 10, top + 13, name, ha="left", va="center", fontsize=11, weight="bold", color=INK)
for (code, label), yy in ((u, pos[u[0]]) for _, ucs in GROUPS for u in ucs):
    ax.add_patch(Ellipse((UCX, yy), UCW, UCH, fc="white", ec=INK, lw=1.2, zorder=3))
    ax.text(UCX, yy - 11, code, ha="center", va="center", fontsize=10.5, weight="bold", color=INK, zorder=4)
    ax.text(UCX, yy + 11, label, ha="center", va="center", fontsize=10.5, color=INK, zorder=4)


def actor(x, yc, name):
    ax.add_patch(Circle((x, yc - 38), 12, fc="white", ec=INK, lw=1.6, zorder=5))
    ax.plot([x, x], [yc - 26, yc + 12], color=INK, lw=1.6, zorder=5)
    ax.plot([x - 22, x + 22], [yc - 14, yc - 14], color=INK, lw=1.6, zorder=5)
    ax.plot([x, x - 18], [yc + 12, yc + 40], color=INK, lw=1.6, zorder=5)
    ax.plot([x, x + 18], [yc + 12, yc + 40], color=INK, lw=1.6, zorder=5)
    # Ad iki satıra bölünüp sola kaydırılır; böylece aşağı inen bağlantı çizgileri yazının üstünden geçmez
    ax.text(x - 18, yc + 78, name.replace(" ", "\n"), ha="center", va="center", fontsize=12, color=INK, linespacing=1.3)


def connect(ax_x, codes, yc, span):
    # Her bağlantı aktörün yanında ayrı bir noktadan başlar (tek noktada birleşmez)
    n = len(codes)
    for i, c in enumerate(codes):
        ay = yc - span / 2 + (span * i / (n - 1) if n > 1 else span / 2)
        ax.plot([ax_x, UCX - UCW / 2], [ay, pos[c]], color=INK, lw=1.0, zorder=2)


kodlar = [code for _, ucs in GROUPS for code, _ in ucs]
kodlar.sort(key=lambda c: pos[c])
ACTOR_X = 140
actor_y = (pos[kodlar[0]] + pos[kodlar[-1]]) / 2
actor(ACTOR_X, actor_y, "Ağ yöneticisi")
connect(ACTOR_X + 26, kodlar, actor_y - 6, 64)

ax.text(SYS_X0, sys_bot + 26, "Gelecek çalışma (bu sürümde yok, diyagramda çizilmedi):", ha="left", va="center",
        fontsize=10.5, weight="bold", color=GRAY)
for i, satir in enumerate(GELECEK):
    ax.text(SYS_X0, sys_bot + 48 + 20 * i, satir, ha="left", va="center", fontsize=10, color=GRAY)

alt = sys_bot + 92
ax.set_ylim(alt, 0)
fig.set_size_inches(W / 100, alt / 100)
OUT = Path(__file__).resolve().parents[2] / "docs" / "diagrams"  # docs/araclar/ -> depo kökü
fig.savefig(OUT / "use-case.png", dpi=150, facecolor="white")
fig.savefig(OUT / "use-case.svg", facecolor="white")
