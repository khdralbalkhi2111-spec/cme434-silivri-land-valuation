// =====================================================================
// CME434: Land Parcel Valuation, Silivri (İstanbul)
// Google Earth Engine Code Editor script (https://code.earthengine.google.com)
//  1) Shows a recent cloud-free Sentinel-2 RGB image of the study area
//     and prints / labels its acquisition date.
//  2) Exports every remote-sensing feature as a GeoTIFF (EPSG:32635, 30 m)
//     to Google Drive folder "CME434_rasters_v2". Download them into
//     data/layers/rasters/. The web app then never calls GEE.
// Group: Mohammed Al-Kubaisi, Ahmad Khedar, Ibrahim Lihebi
// Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab
// =====================================================================

// ---------- study area ----------
// FAO GAUL 2015 (shown in red for reference only) is an outdated, generalised outline: it
// misses the western and northern parts of today's district and parts of the coast. The
// export area is therefore the bounding box of the current OpenStreetMap district boundary
// (data/layers/boundary.gpkg: 27.9708 to 28.3955 E, 41.0321 to 41.3638 N) plus a ~3 km margin.
// The local pipeline clips to the OSM boundary.
var district = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM1_NAME', 'Istanbul'))
  .filter(ee.Filter.eq('ADM2_NAME', 'Silivri'));
var aoi = ee.Geometry.Rectangle([27.94, 41.00, 28.43, 41.40]);
Map.centerObject(aoi, 11);
Map.addLayer(ee.Image().paint(district, 0, 2), {palette: 'red'}, 'Silivri boundary');

// Collection period of the listings (edit to your real dates)
var START = '2026-06-01';
var END   = '2026-11-30';

// ---------- 1. Sentinel-2 RGB with date ----------
function maskS2(img) {
  var scl = img.select('SCL');
  var ok = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10)).and(scl.neq(11));
  return img.updateMask(ok).divide(10000).copyProperties(img, ['system:time_start']);
}
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi).filterDate(START, END)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20));

var best = ee.Image(s2.sort('CLOUDY_PIXEL_PERCENTAGE').first());
var bestTime = ee.Date(best.get('system:time_start'));
var bestDate = bestTime.format('YYYY-MM-dd');
// every tile from the same satellite pass, mosaicked, so the whole district is covered
var rgb = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(aoi)
  .filterDate(bestTime.advance(-1, 'hour'), bestTime.advance(1, 'hour')).mosaic();
print('Sentinel-2 RGB image date:', bestDate);
print('Cloud %:', best.get('CLOUDY_PIXEL_PERCENTAGE'));
Map.addLayer(rgb.clip(aoi), {bands: ['B4', 'B3', 'B2'], min: 0, max: 3000, gamma: 1.2},
             'Sentinel-2 RGB');

bestDate.evaluate(function (d) {
  var label = ui.Label('Sentinel-2 L2A true colour (B4/B3/B2), image date: ' + d,
                       {fontWeight: 'bold', fontSize: '14px'});
  Map.add(ui.Panel([label], null, {position: 'bottom-left'}));
});
Export.image.toDrive({
  image: rgb.select(['B4', 'B3', 'B2']).clip(aoi).visualize({min: 0, max: 3000, gamma: 1.2}),
  description: 'silivri_s2_rgb', folder: 'CME434_rasters_v2', region: aoi,
  scale: 10, crs: 'EPSG:32635', maxPixels: 1e10
});

// ---------- 2. Feature rasters ----------
var comp = s2.map(maskS2).median().clip(aoi);
var ndvi  = comp.normalizedDifference(['B8', 'B4']).rename('ndvi');
var ndbi  = comp.normalizedDifference(['B11', 'B8']).rename('ndbi');
var mndwi = comp.normalizedDifference(['B3', 'B11']).rename('mndwi');

var viirs = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG')
  .filterDate('2025-01-01', '2025-12-31').select('avg_rad').mean().rename('viirs');

var dem = ee.ImageCollection('COPERNICUS/DEM/GLO30').select('DEM')
  .filterBounds(aoi).mosaic().setDefaultProjection('EPSG:4326', null, 30);
var elevation = dem.rename('elevation');
var slope = ee.Terrain.slope(dem).rename('slope');

var wc = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map');
var landcover = wc.rename('landcover');
var builtup = wc.eq(50).rename('builtup');

var ghsl = ee.ImageCollection('JRC/GHSL/P2023A/GHS_BUILT_S');
var b2020 = ghsl.filter(ee.Filter.eq('system:index', '2020')).first().select('built_surface');
var b2015 = ghsl.filter(ee.Filter.eq('system:index', '2015')).first().select('built_surface');
var builtupChange = b2020.subtract(b2015).rename('builtup_change');

Map.addLayer(ndvi, {min: -0.2, max: 0.8, palette: ['brown', 'yellow', 'green']}, 'NDVI', false);
Map.addLayer(viirs.clip(aoi), {min: 0, max: 40}, 'VIIRS', false);

var layers = {ndvi: ndvi, ndbi: ndbi, mndwi: mndwi, viirs: viirs, elevation: elevation,
              slope: slope, builtup: builtup, builtup_change: builtupChange,
              landcover: landcover};
Object.keys(layers).forEach(function (name) {
  Export.image.toDrive({
    image: layers[name].toFloat().clip(aoi),
    description: name, fileNamePrefix: name, folder: 'CME434_rasters_v2',
    region: aoi.bounds().buffer(1000), scale: 30, crs: 'EPSG:32635',
    maxPixels: 1e10, fileFormat: 'GeoTIFF'
  });
});
// Run every task in the "Tasks" tab, then put the .tif files in data/layers/rasters/
