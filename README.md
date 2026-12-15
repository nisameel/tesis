# Tesis: Defisit Waktu Evakuasi Tsunami & Dinamika Paparan Permukiman, Kecamatan Sumur

Kode Google Earth Engine (Python) untuk penelitian tesis S2 Teknologi Penginderaan, Unhan RI.

## Persiapan

```powershell
py -m pip install --user -r requirements.txt
earthengine authenticate          # sekali saja per laptop
earthengine set_project vital-house-353209
```

`gee_init.py` menginisialisasi Earth Engine dengan project `vital-house-353209`;
skrip lain cukup `from gee_init import ee`.

## RM1 – Langkah 1: komposit median Sentinel-2 musim kemarau

```powershell
py rm1_s2_komposit_kemarau.py                    # ringkasan kualitas per tahun
py rm1_s2_komposit_kemarau.py --export           # ekspor GeoTIFF ke Google Drive/GEE_Tesis_Sumur
py rm1_s2_komposit_kemarau.py --export-asset     # simpan sebagai aset GEE (tesis_sumur/)
py rm1_s2_komposit_kemarau.py --aoi data/batas_kec_sumur.geojson --export
```

### Melihat hasil di Code Editor GEE

Buka <https://code.earthengine.google.com>, pilih project `vital-house-353209`, lalu tempel salah satu skrip di folder `code_editor/`:

- `rm1_s2_komposit_kemarau.js` – menghitung komposit langsung dan menampilkan warna asli, warna semu, NDVI, dan `n_obs` per tahun.
- `rm1_lihat_komposit_aset.js` – menampilkan komposit yang sudah disimpan sebagai aset di
  `projects/vital-house-353209/assets/tesis_sumur/` (lebih cepat).

| Parameter | Nilai bawaan |
|---|---|
| Tahun | 2017, 2019, 2022, 2025 |
| Musim kemarau | 1 Juni – 30 September (`--musim MM-DD MM-DD`) |
| Masking awan | Cloud Score+ `cs_cdf ≥ 0,60` |
| Band keluaran | B2, B3, B4, B8, B11, B12 (reflektansi 0–1), NDVI, NDBI, MNDWI, `n_obs` |
| Proyeksi / resolusi | UTM 48S (EPSG:32748), 10 m |

**Level data.** Sentinel-2 L2A di GEE untuk Indonesia baru tersedia rutin sejak akhir 2018,
sehingga musim kemarau 2017 hanya tersedia sebagai L1C (TOA). Mode `--level auto` (bawaan)
memakai L2A dan beralih ke L1C bila citra L2A kurang dari 5; `--level toa` memakai L1C untuk
semua tahun agar konsisten antar-tahun.

**Batas wilayah.** Batas resmi Kecamatan Sumur belum tersedia di GEE. Selama file batas
RBI/BIG belum diberikan lewat `--aoi`, skrip memakai kotak batas sementara
(105,40–105,72 BT; 6,58–6,82 LS). Simpan batas resmi di `data/` (GeoJSON, EPSG:4326);
skrip menambahkan buffer 2 km sesuai Bab III.
