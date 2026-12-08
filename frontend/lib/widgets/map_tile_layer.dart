import 'package:flutter/widgets.dart';
import 'package:flutter_map/flutter_map.dart';

/// Web-friendly basemap: Esri World Street Map (OpenStreetMap data included).
///
/// OpenStreetMap's own tile servers block browser clients that cannot set a
/// custom User-Agent (Flutter Web), and CARTO's public raster tiles now return
/// "API KEY REQUIRED" placeholder images, so the app uses Esri's tile service,
/// which serves real tiles without a key. Esri's URL order is {z}/{y}/{x}.
const String kMapTileUrlTemplate =
    'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}';

/// Base map tile layer shared by every map in the app.
TileLayer buildBaseTileLayer(BuildContext context) {
  return TileLayer(
    urlTemplate: kMapTileUrlTemplate,
    userAgentPackageName: 'com.numl.ai_travel_planner',
    maxNativeZoom: 19,
  );
}

/// Attribution required by Esri (tiles) and OpenStreetMap (data).
Widget buildMapAttribution() {
  return const RichAttributionWidget(
    attributions: [
      TextSourceAttribution('Tiles © Esri'),
      TextSourceAttribution(
        'Esri, HERE, Garmin, © OpenStreetMap contributors, GIS user community',
      ),
    ],
  );
}
