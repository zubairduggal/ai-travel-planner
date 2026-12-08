import 'package:flutter_test/flutter_test.dart';
import 'package:ai_travel_planner/widgets/map_tile_layer.dart';

void main() {
  test('map tiles use Esri World Street Map, not blocked/keyed providers', () {
    expect(kMapTileUrlTemplate, contains('server.arcgisonline.com'));
    expect(kMapTileUrlTemplate, endsWith('/tile/{z}/{y}/{x}'));
    expect(kMapTileUrlTemplate, isNot(contains('tile.openstreetmap.org')));
    expect(kMapTileUrlTemplate, isNot(contains('cartocdn.com')));
  });
}
