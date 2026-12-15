"""Inisialisasi Google Earth Engine untuk proyek tesis (Semester IV).

Pemakaian di skrip lain dalam folder ini:

    from gee_init import ee   # Earth Engine sudah terhubung ke project tesis

Jalankan dengan launcher `py` (Python 3.15), misalnya:  py nama_skrip.py
"""
import ee

GEE_PROJECT = "vital-house-353209"

ee.Initialize(project=GEE_PROJECT)

if __name__ == "__main__":
    n = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
         .filterBounds(ee.Geometry.Point([105.58, -6.65]))
         .filterDate("2025-01-01", "2026-01-01")
         .size().getInfo())
    print(f"Terhubung ke Earth Engine (project: {GEE_PROJECT}). "
          f"Citra Sentinel-2 L2A 2025 di titik uji Sumur: {n}")
