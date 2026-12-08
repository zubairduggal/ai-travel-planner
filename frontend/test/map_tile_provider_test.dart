import 'package:flutter_test/flutter_test.dart';
import 'package:ai_travel_planner/widgets/map_tile_layer.dart';

void main() {
  test('map tiles use CARTO Voyager, never tile.openstreetmap.org', () {
    expect(kMapTileUrlTemplate, contains('basemaps.cartocdn.com'));
    expect(kMapTileUrlTemplate, contains('{s}'));
    expect(kMapTileUrlTemplate, isNot(contains('tile.openstreetmap.org')));
    expect(kMapTileSubdomains, ['a', 'b', 'c', 'd']);
  });
}
