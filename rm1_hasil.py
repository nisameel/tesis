"""RM1 - Menyimpan hasil komposit Sentinel-2 ke folder hasil/ (gambar, tabel, grafik).

Keluaran:
  hasil/tabel/RM1_tabel_kualitas_komposit.csv   statistik per tahun (daratan saja)
  hasil/gambar/RM1_<tahun>_warna_asli.png        peta warna asli (B4-B3-B2)
  hasil/gambar/RM1_<tahun>_warna_semu.png        peta warna semu (B11-B8-B4)
  hasil/gambar/RM1_<tahun>_ndvi.png              peta NDVI
  hasil/gambar/RM1_panel_warna_asli.png          panel 4 tahun untuk naskah tesis
  hasil/grafik/RM1_grafik_jumlah_citra.png       jumlah citra dan rata-rata n_obs
  hasil/grafik/RM1_grafik_indeks_spektral.png    rata-rata NDVI, NDBI, MNDWI daratan

Pemakaian:
  py rm1_hasil.py
  py rm1_hasil.py --level toa --aoi data/batas_kec_sumur.geojson
"""
import argparse
import csv
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

import rm1_s2_komposit_kemarau as rm1
from gee_init import ee

DIR = Path(__file__).resolve().parent / "hasil"
GAMBAR, TABEL, GRAFIK = DIR / "gambar", DIR / "tabel", DIR / "grafik"
LEBAR_PX = 1400

VIS = {
    "warna_asli": {"bands": ["B4", "B3", "B2"], "min": 0.02, "max": 0.18, "gamma": 1.2},
    "warna_semu": {"bands": ["B11", "B8", "B4"], "min": 0.02, "max": 0.35},
    "ndvi": {"bands": ["NDVI"], "min": -0.2, "max": 0.8,
             "palette": ["8c510a", "f6e8c3", "c7eae5", "35978f", "01665e"]},
}


def mask_daratan():
    """Daratan menurut ESA WorldCover 2021 (kelas 80 = badan air permanen)."""
    return ee.ImageCollection("ESA/WorldCover/v200").first().neq(80)


def statistik(img, n_citra, aoi):
    darat = img.updateMask(mask_daratan())
    red = ee.Reducer.mean().combine(ee.Reducer.min(), sharedInputs=True)
    s = darat.select(["n_obs", "NDVI", "NDBI", "MNDWI"]).reduceRegion(
        red, aoi, 30, maxPixels=1e10, bestEffort=True)
    return ee.Dictionary({"n_citra": n_citra}).combine(s).getInfo()


def simpan_thumbnail(img, vis, aoi, path):
    url = img.visualize(**vis).getThumbURL(
        {"region": aoi, "dimensions": LEBAR_PX, "format": "png", "crs": rm1.CRS})
    urllib.request.urlretrieve(url, path)


def grafik_citra(baris):
    tahun = [str(b["tahun"]) for b in baris]
    fig, ax1 = plt.subplots(figsize=(7, 4), dpi=200)
    ax1.bar(tahun, [b["n_citra"] for b in baris], color="#4c78a8", label="Jumlah citra")
    ax1.set_xlabel("Tahun")
    ax1.set_ylabel("Jumlah citra musim kemarau")
    ax2 = ax1.twinx()
    ax2.plot(tahun, [b["n_obs_rata2"] for b in baris], "o-", color="#e45756",
             label="Rata-rata pengamatan bebas awan per piksel")
    ax2.set_ylabel("n_obs (rata-rata daratan)")
    for i, b in enumerate(baris):
        ax1.annotate(b["level"], (i, b["n_citra"]), ha="center", va="bottom", fontsize=8)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.16),
               ncol=2, fontsize=8, frameon=False)
    ax1.set_ylim(0, max(b["n_citra"] for b in baris) * 1.15)
    ax1.set_title("Ketersediaan citra Sentinel-2 musim kemarau, Kecamatan Sumur")
    fig.tight_layout()
    fig.savefig(GRAFIK / "RM1_grafik_jumlah_citra.png")
    plt.close(fig)


def grafik_indeks(baris):
    tahun = [b["tahun"] for b in baris]
    fig, ax = plt.subplots(figsize=(7, 4), dpi=200)
    for kunci, warna in (("NDVI", "#54a24b"), ("NDBI", "#e45756"), ("MNDWI", "#4c78a8")):
        ax.plot(tahun, [b[f"{kunci}_rata2"] for b in baris], "o-", color=warna, label=kunci)
    ax.axvline(2018.97, color="grey", ls="--", lw=1)
    ax.text(2019.05, ax.get_ylim()[1], " tsunami 22 Des 2018", va="top", fontsize=8, color="grey")
    ax.set_xticks(tahun)
    ax.set_xlabel("Tahun")
    ax.set_ylabel("Rata-rata indeks (daratan)")
    ax.set_title("Indeks spektral komposit musim kemarau, Kecamatan Sumur")
    ax.legend(fontsize=8, frameon=False)
    fig.text(0.01, 0.01, "Catatan: 2017 = L1C (TOA); tahun lain L2A (SR) bila --level auto.",
             fontsize=7, color="grey")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(GRAFIK / "RM1_grafik_indeks_spektral.png")
    plt.close(fig)


def panel_warna_asli(baris):
    fig, axs = plt.subplots(2, 2, figsize=(10, 8.5), dpi=200)
    for ax, b in zip(axs.flat, baris):
        ax.imshow(mpimg.imread(GAMBAR / f"RM1_{b['tahun']}_warna_asli.png"))
        ax.set_title(f"{b['tahun']} ({b['level']}, {b['n_citra']} citra)", fontsize=10)
        ax.axis("off")
    fig.suptitle("Komposit median Sentinel-2 musim kemarau (Jun–Sep), Kecamatan Sumur",
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(GAMBAR / "RM1_panel_warna_asli.png")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tahun", type=int, nargs="+", default=rm1.TAHUN)
    ap.add_argument("--level", choices=["auto", "sr", "toa"], default="auto")
    ap.add_argument("--aoi", help="GeoJSON batas kecamatan atau ID asset GEE")
    args = ap.parse_args()

    for d in (GAMBAR, TABEL, GRAFIK):
        d.mkdir(parents=True, exist_ok=True)

    aoi, ket_aoi = rm1.muat_aoi(args.aoi)
    print(f"AOI: {ket_aoi}")
    baris = []
    for th in args.tahun:
        level = rm1.pilih_level(args.level, th, aoi)
        img, n = rm1.komposit(th, level, aoi)
        s = statistik(img, n, aoi)
        b = {
            "tahun": th, "level": level.upper(), "n_citra": s["n_citra"],
            "n_obs_rata2": round(s["n_obs_mean"], 2), "n_obs_min": s["n_obs_min"],
            "NDVI_rata2": round(s["NDVI_mean"], 4), "NDBI_rata2": round(s["NDBI_mean"], 4),
            "MNDWI_rata2": round(s["MNDWI_mean"], 4),
            "musim": f"{rm1.MUSIM[0]}..{rm1.MUSIM[1]}", "cs_threshold": rm1.CS_THRESHOLD,
            "aoi": ket_aoi,
        }
        baris.append(b)
        for nama, vis in VIS.items():
            simpan_thumbnail(img, vis, aoi, GAMBAR / f"RM1_{th}_{nama}.png")
        print(f"{th}: {b['level']}, {b['n_citra']} citra, NDVI daratan {b['NDVI_rata2']}")

    with open(TABEL / "RM1_tabel_kualitas_komposit.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(baris[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(baris)

    grafik_citra(baris)
    grafik_indeks(baris)
    panel_warna_asli(baris)
    print(f"\nHasil tersimpan di {DIR}")


if __name__ == "__main__":
    main()
