import 'package:flutter/widgets.dart';
import 'package:flutter_map/flutter_map.dart';

/// Web-friendly free basemap (CARTO Voyager, OpenStreetMap data).
///
/// OpenStreetMap's own tile servers block browser clients that cannot set a
/// custom User-Agent (Flutter Web), so the app uses CARTO's public raster
/// tiles, which are intended for this kind of use. Attribution is required.
const String kMapTileUrlTemplate =
    'https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png';
const List<String> kMapTileSubdomains = ['a', 'b', 'c', 'd'];

/// Base map tile layer shared by every map in the app.
TileLayer buildBaseTileLayer(BuildContext context) {
  return TileLayer(
    urlTemplate: kMapTileUrlTemplate,
    subdomains: kMapTileSubdomains,
    userAgentPackageName: 'com.numl.ai_travel_planner',
    retinaMode: RetinaMode.isHighDensity(context),
    maxNativeZoom: 20,
  );
}

/// Attribution required by OpenStreetMap (data) and CARTO (tiles).
Widget buildMapAttribution() {
  return const RichAttributionWidget(
    attributions: [
      TextSourceAttribution('© OpenStreetMap contributors'),
      TextSourceAttribution('© CARTO'),
    ],
  );
}
