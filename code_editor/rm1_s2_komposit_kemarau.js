/**
 * RM1 - Langkah 1: Komposit median Sentinel-2 musim kemarau, Kecamatan Sumur
 * (versi Code Editor Google Earth Engine; padanan rm1_s2_komposit_kemarau.py)
 *
 * Cara pakai: buka https://code.earthengine.google.com, pilih project
 * vital-house-353209, tempel skrip ini, lalu klik Run.
 *  - Peta menampilkan komposit warna asli, warna semu, dan NDVI tiap tahun.
 *  - Console menampilkan jumlah citra dan level data per tahun.
 *  - Ubah EKSPOR_ASET / EKSPOR_DRIVE menjadi true untuk membuat tugas ekspor
 *    (jalankan dari tab Tasks).
 */

// ------------------------------- Parameter -------------------------------
var TAHUN = [2017, 2019, 2022, 2025];
var MUSIM = ['06-01', '09-30'];        // musim kemarau (bulan-hari)
var CS_THRESHOLD = 0.60;               // ambang Cloud Score+ (cs_cdf)
var MIN_CITRA = 5;                     // < MIN_CITRA citra L2A -> pakai L1C
var LEVEL = 'auto';                    // 'auto' | 'sr' | 'toa'
var CRS = 'EPSG:32748';                // UTM 48S
var SKALA = 10;
var FOLDER_ASET = 'projects/vital-house-353209/assets/tesis_sumur';
var EKSPOR_ASET = false;
var EKSPOR_DRIVE = false;

// Kotak batas SEMENTARA sekitar Kecamatan Sumur; ganti dengan batas RBI/BIG
// (misalnya ee.FeatureCollection('projects/.../batas_kec_sumur').geometry().buffer(2000)).
var aoi = ee.Geometry.Rectangle([105.40, -6.82, 105.72, -6.58]);

var KOLEKSI = {
  sr: 'COPERNICUS/S2_SR_HARMONIZED',   // Level-2A
  toa: 'COPERNICUS/S2_HARMONIZED'      // Level-1C
};
var CS_PLUS = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');
var BAND = ['B2', 'B3', 'B4', 'B8', 'B11', 'B12'];

// ------------------------------- Fungsi ----------------------------------
function koleksiKemarau(level, tahun) {
  var awal = ee.Date(tahun + '-' + MUSIM[0]);
  var akhir = ee.Date(tahun + '-' + MUSIM[1]).advance(1, 'day');
  return ee.ImageCollection(KOLEKSI[level]).filterBounds(aoi).filterDate(awal, akhir);
}

function pilihLevel(tahun) {
  if (LEVEL !== 'auto') return LEVEL;
  var nSr = koleksiKemarau('sr', tahun).size().getInfo();
  return nSr >= MIN_CITRA ? 'sr' : 'toa';
}

function maskAwan(img) {
  return img.select(BAND)
    .updateMask(img.select('cs_cdf').gte(CS_THRESHOLD))
    .divide(10000)
    .copyProperties(img, ['system:time_start']);
}

function komposit(tahun, level) {
  var col = koleksiKemarau(level, tahun)
    .linkCollection(CS_PLUS, ['cs_cdf'])
    .map(maskAwan);
  var med = col.median();
  var ndvi = med.normalizedDifference(['B8', 'B4']).rename('NDVI');
  var ndbi = med.normalizedDifference(['B11', 'B8']).rename('NDBI');
  var mndwi = med.normalizedDifference(['B3', 'B11']).rename('MNDWI');
  var nObs = col.select('B4').count().rename('n_obs').toFloat();
  var img = med.addBands([ndvi, ndbi, mndwi, nObs]).clip(aoi).toFloat()
    .set({tahun: tahun, level: level, musim: MUSIM.join('..'),
          cs_threshold: CS_THRESHOLD});
  return {img: img, n: col.size()};
}

// ------------------------------- Proses ----------------------------------
Map.centerObject(aoi, 11);
Map.setOptions('SATELLITE');

TAHUN.forEach(function (tahun) {
  var level = pilihLevel(tahun);
  var hasil = komposit(tahun, level);
  var img = hasil.img;
  var tampil = (tahun === TAHUN[TAHUN.length - 1]);

  print('Tahun ' + tahun + ' | level ' + level.toUpperCase() + ' | jumlah citra:', hasil.n);

  Map.addLayer(img, {bands: ['B4', 'B3', 'B2'], min: 0.02, max: 0.18, gamma: 1.2},
               tahun + ' warna asli', tampil);
  Map.addLayer(img, {bands: ['B11', 'B8', 'B4'], min: 0.02, max: 0.35},
               tahun + ' warna semu (SWIR-NIR-Red)', false);
  Map.addLayer(img.select('NDVI'), {min: -0.2, max: 0.8,
               palette: ['#8c510a', '#f6e8c3', '#c7eae5', '#35978f', '#01665e']},
               tahun + ' NDVI', false);
  Map.addLayer(img.select('n_obs'), {min: 0, max: 20, palette: ['#d7191c', '#ffffbf', '#1a9641']},
               tahun + ' n_obs (pengamatan bebas awan)', false);

  var nama = 'S2_' + level.toUpperCase() + '_kemarau_' + tahun + '_Sumur';
  if (EKSPOR_ASET) {
    Export.image.toAsset({image: img, description: nama + '_aset',
      assetId: FOLDER_ASET + '/' + nama, region: aoi, scale: SKALA, crs: CRS,
      maxPixels: 1e10});
  }
  if (EKSPOR_DRIVE) {
    Export.image.toDrive({image: img, description: nama, folder: 'GEE_Tesis_Sumur',
      fileNamePrefix: nama, region: aoi, scale: SKALA, crs: CRS, maxPixels: 1e10});
  }
});

Map.addLayer(ee.Image().paint(aoi, 0, 2), {palette: ['yellow']}, 'AOI (sementara)');
