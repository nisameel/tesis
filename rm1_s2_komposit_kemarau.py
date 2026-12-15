"""RM1 - Langkah 1: Komposit median Sentinel-2 musim kemarau, Kecamatan Sumur.

Tahun pengamatan : 2017 (prabencana), 2019 (pascabencana), 2022, 2025
Periode kemarau  : 1 Juni - 30 September (dapat diubah dengan --musim)
Masking awan     : Cloud Score+ (GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED), cs_cdf >= 0.60
Keluaran         : B2 B3 B4 B8 B11 B12 (reflektansi 0-1), NDVI, NDBI, MNDWI, n_obs
Proyeksi/resolusi: UTM 48S (EPSG:32748), 10 m

Catatan level data:
  Sentinel-2 L2A (reflektansi permukaan) di GEE untuk wilayah Indonesia baru
  tersedia rutin sejak akhir 2018; musim kemarau 2017 di Sumur hanya punya
  1 citra L2A. Mode --level:
    auto (bawaan) : pakai L2A; jika citra L2A < MIN_CITRA, pakai L1C (TOA)
    toa           : pakai L1C (TOA) untuk semua tahun (konsisten antar-tahun)
    sr            : paksa L2A untuk semua tahun

Pemakaian:
  py rm1_s2_komposit_kemarau.py                 # ringkasan kualitas saja
  py rm1_s2_komposit_kemarau.py --export        # + kirim ekspor GeoTIFF ke Google Drive
  py rm1_s2_komposit_kemarau.py --export-asset  # + simpan sebagai aset GEE (tesis_sumur/)
  py rm1_s2_komposit_kemarau.py --aoi data/batas_kec_sumur.geojson --export
  py rm1_s2_komposit_kemarau.py --level toa --tahun 2017 2025
"""
import argparse
import json
from pathlib import Path

from gee_init import ee

TAHUN = [2017, 2019, 2022, 2025]
MUSIM = ("06-01", "09-30")          # bulan-hari awal dan akhir musim kemarau
CS_THRESHOLD = 0.60                 # ambang Cloud Score+ (cs_cdf)
MIN_CITRA = 5                       # minimal citra L2A sebelum beralih ke L1C (mode auto)
CRS = "EPSG:32748"                  # WGS 84 / UTM zona 48S
SKALA = 10
FOLDER_DRIVE = "GEE_Tesis_Sumur"
FOLDER_ASET = "projects/vital-house-353209/assets/tesis_sumur"
BUFFER_M = 2000                     # perluasan area pemodelan (Bab III 3.2.1)

# Kotak batas SEMENTARA di sekitar Kecamatan Sumur (lon_min, lat_min, lon_max, lat_max).
# Ganti dengan batas resmi RBI/BIG melalui --aoi bila sudah tersedia.
AOI_SEMENTARA = (105.40, -6.82, 105.72, -6.58)

KOLEKSI = {
    "sr": "COPERNICUS/S2_SR_HARMONIZED",   # Level-2A
    "toa": "COPERNICUS/S2_HARMONIZED",     # Level-1C
}
CS_PLUS = "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
BAND = ["B2", "B3", "B4", "B8", "B11", "B12"]


def muat_aoi(path_atau_asset):
    """AOI dari file GeoJSON, asset GEE, atau kotak batas sementara."""
    if not path_atau_asset:
        return ee.Geometry.Rectangle(list(AOI_SEMENTARA)), "kotak batas sementara"
    p = Path(path_atau_asset)
    if p.exists():
        gj = json.loads(p.read_text(encoding="utf-8"))
        fc = ee.FeatureCollection(gj) if gj.get("type") == "FeatureCollection" \
            else ee.FeatureCollection([ee.Feature(ee.Geometry(gj.get("geometry", gj)))])
        return fc.geometry().buffer(BUFFER_M), f"{p.name} + buffer {BUFFER_M} m"
    fc = ee.FeatureCollection(path_atau_asset)
    return fc.geometry().buffer(BUFFER_M), f"asset {path_atau_asset} + buffer {BUFFER_M} m"


def koleksi_kemarau(level, tahun, aoi):
    awal, akhir = f"{tahun}-{MUSIM[0]}", f"{tahun}-{MUSIM[1]}"
    return (ee.ImageCollection(KOLEKSI[level])
            .filterBounds(aoi)
            .filterDate(awal, ee.Date(akhir).advance(1, "day")))


def pilih_level(mode, tahun, aoi):
    if mode in ("sr", "toa"):
        return mode
    n_sr = koleksi_kemarau("sr", tahun, aoi).size().getInfo()
    return "sr" if n_sr >= MIN_CITRA else "toa"


def mask_awan(img):
    clear = img.select("cs_cdf").gte(CS_THRESHOLD)
    return (img.select(BAND).updateMask(clear)
            .divide(10000).copyProperties(img, ["system:time_start"]))


def komposit(tahun, level, aoi):
    col = (koleksi_kemarau(level, tahun, aoi)
           .linkCollection(ee.ImageCollection(CS_PLUS), ["cs_cdf"])
           .map(mask_awan))
    med = col.median()
    ndvi = med.normalizedDifference(["B8", "B4"]).rename("NDVI")
    ndbi = med.normalizedDifference(["B11", "B8"]).rename("NDBI")
    mndwi = med.normalizedDifference(["B3", "B11"]).rename("MNDWI")
    n_obs = col.select("B4").count().rename("n_obs").toFloat()
    img = (med.addBands([ndvi, ndbi, mndwi, n_obs])
           .clip(aoi)
           .set({"tahun": tahun, "level": level,
                 "musim": f"{MUSIM[0]}..{MUSIM[1]}",
                 "cs_threshold": CS_THRESHOLD}))
    return img, col.size()


def ringkasan(img, n_citra, aoi):
    stat = img.select(["n_obs", "NDVI"]).reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.min(), sharedInputs=True),
        geometry=aoi, scale=100, maxPixels=1e9, bestEffort=True)
    cakupan = img.select("n_obs").gt(0).unmask(0).reduceRegion(
        ee.Reducer.mean(), aoi, 100, maxPixels=1e9, bestEffort=True).get("n_obs")
    return ee.Dictionary({"n_citra": n_citra, "cakupan_valid": cakupan}).combine(stat).getInfo()


def ekspor(img, tahun, level, aoi):
    nama = f"S2_{level.upper()}_kemarau_{tahun}_Sumur"
    task = ee.batch.Export.image.toDrive(
        image=img.toFloat(), description=nama, folder=FOLDER_DRIVE,
        fileNamePrefix=nama, region=aoi, scale=SKALA, crs=CRS,
        maxPixels=1e10, fileFormat="GeoTIFF")
    task.start()
    return nama, task.id


def pastikan_folder_aset():
    try:
        ee.data.getAsset(FOLDER_ASET)
    except ee.EEException:
        ee.data.createAsset({"type": "FOLDER"}, FOLDER_ASET)


def ekspor_aset(img, tahun, level, aoi):
    nama = f"S2_{level.upper()}_kemarau_{tahun}_Sumur"
    asset_id = f"{FOLDER_ASET}/{nama}"
    task = ee.batch.Export.image.toAsset(
        image=img.toFloat(), description=f"{nama}_aset", assetId=asset_id,
        region=aoi, scale=SKALA, crs=CRS, maxPixels=1e10)
    task.start()
    return asset_id, task.id


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tahun", type=int, nargs="+", default=TAHUN)
    ap.add_argument("--level", choices=["auto", "sr", "toa"], default="auto")
    ap.add_argument("--aoi", help="GeoJSON batas kecamatan atau ID asset GEE")
    ap.add_argument("--musim", nargs=2, metavar=("MM-DD", "MM-DD"),
                    help="awal dan akhir musim kemarau, bawaan 06-01 09-30")
    ap.add_argument("--export", action="store_true", help="kirim ekspor ke Google Drive")
    ap.add_argument("--export-asset", action="store_true",
                    help=f"simpan komposit sebagai aset GEE di {FOLDER_ASET}")
    args = ap.parse_args()
    if args.export_asset:
        pastikan_folder_aset()

    global MUSIM
    if args.musim:
        MUSIM = tuple(args.musim)

    aoi, ket_aoi = muat_aoi(args.aoi)
    print(f"AOI: {ket_aoi} | musim kemarau {MUSIM[0]} s.d. {MUSIM[1]} | "
          f"Cloud Score+ >= {CS_THRESHOLD}\n")
    print(f"{'Tahun':<6}{'Level':<6}{'Citra':>6}{'Valid%':>8}{'n_obs':>7}{'n_min':>6}{'NDVI':>7}")

    for th in args.tahun:
        level = pilih_level(args.level, th, aoi)
        img, n = komposit(th, level, aoi)
        s = ringkasan(img, n, aoi)
        print(f"{th:<6}{level.upper():<6}{s['n_citra']:>6}"
              f"{100 * (s['cakupan_valid'] or 0):>7.1f}%"
              f"{(s.get('n_obs_mean') or 0):>7.1f}{(s.get('n_obs_min') or 0):>6.0f}"
              f"{(s.get('NDVI_mean') or 0):>7.2f}")
        if args.export:
            nama, tid = ekspor(img, th, level, aoi)
            print(f"      -> ekspor dikirim: {nama} (task {tid}) ke Drive/{FOLDER_DRIVE}")
        if args.export_asset:
            aid, tid = ekspor_aset(img, th, level, aoi)
            print(f"      -> ekspor aset dikirim: {aid} (task {tid})")

    if args.export or args.export_asset:
        print("\nPantau ekspor di https://code.earthengine.google.com/tasks "
              "atau dengan: earthengine task list")


if __name__ == "__main__":
    main()
