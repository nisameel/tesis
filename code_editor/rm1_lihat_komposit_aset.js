/**
 * RM1 - Menampilkan komposit Sentinel-2 musim kemarau yang sudah disimpan
 * sebagai aset di project vital-house-353209 (hasil rm1_s2_komposit_kemarau).
 * Lebih cepat daripada menghitung ulang komposit dari koleksi citra.
 */
var FOLDER = 'projects/vital-house-353209/assets/tesis_sumur/';
var ASET = [
  'S2_TOA_kemarau_2017_Sumur',
  'S2_SR_kemarau_2019_Sumur',
  'S2_SR_kemarau_2022_Sumur',
  'S2_SR_kemarau_2025_Sumur'
];

var visAsli = {bands: ['B4', 'B3', 'B2'], min: 0.02, max: 0.18, gamma: 1.2};
var visSemu = {bands: ['B11', 'B8', 'B4'], min: 0.02, max: 0.35};
var visNdvi = {min: -0.2, max: 0.8,
               palette: ['#8c510a', '#f6e8c3', '#c7eae5', '#35978f', '#01665e']};

Map.setOptions('SATELLITE');
ASET.forEach(function (nama, i) {
  var img = ee.Image(FOLDER + nama);
  var tahun = nama.split('_')[3];
  var terakhir = (i === ASET.length - 1);
  if (i === 0) Map.centerObject(img, 11);
  Map.addLayer(img, visAsli, tahun + ' warna asli', terakhir);
  Map.addLayer(img, visSemu, tahun + ' warna semu', false);
  Map.addLayer(img.select('NDVI'), visNdvi, tahun + ' NDVI', false);
  print(nama, img.bandNames(), img.get('level'));
});
