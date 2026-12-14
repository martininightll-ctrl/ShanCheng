# Hongyadong survey layers

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). These database layers are separate from the MIT-licensed program code.

| Layer | Frame | Use |
| --- | --- | --- |
| HYC_4326.geojson | Longitude, latitude (WGS84) | Local features and building outlines |
| backdrop_osm.geojson | Local engineering coordinates | Long-distance backdrop |
| horizon_buildings.geojson | Local metres | Skyline and occlusion |
| horizon_water.geojson | Local metres | Water and riverbank masks |
| geo_meta.json | Survey metadata | Origin, rotation and height datum |

The local coordinate files use GeoJSON geometry conventions in the project frame and should not be opened as longitude and latitude. See the projection in geo_meta.json and the conversion functions in Tools/site_frame.py. These are geometry-focused extracts. Contact information, business listings and account metadata were left out. The production heightfield, imagery and source PBF are separate inputs.
