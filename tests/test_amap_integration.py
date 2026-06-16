import unittest

from src.amap_client import AMapRouteError, parse_walking_route_response, plan_amap_route
from src.amap_config import AMapConfig
from src.amap_visualization import create_amap_html
from src.data_loader import load_locations


class AMapIntegrationTests(unittest.TestCase):
    def test_config_reports_missing_keys(self):
        config = AMapConfig.from_mapping({})

        self.assertFalse(config.has_web_service_key)
        self.assertFalse(config.has_js_map_keys)
        self.assertIn("AMAP_WEB_SERVICE_KEY", config.missing_keys())

    def test_locations_include_real_lng_lat_columns(self):
        locations = load_locations()

        self.assertIn("lng", locations.columns)
        self.assertIn("lat", locations.columns)
        library = locations.loc[locations["id"] == "library"].iloc[0]
        self.assertGreater(library["lng"], 120.0)
        self.assertGreater(library["lat"], 30.0)

    def test_parse_walking_response_extracts_metrics_and_polyline(self):
        payload = {
            "status": "1",
            "info": "OK",
            "route": {
                "paths": [
                    {
                        "distance": "320",
                        "duration": "255",
                        "steps": [
                            {"instruction": "向东步行", "polyline": "120.340001,30.315001;120.341000,30.315500"},
                            {"instruction": "到达目的地", "polyline": "120.341000,30.315500;120.342000,30.316000"},
                        ],
                    }
                ]
            },
        }

        route = parse_walking_route_response(payload, ["起点", "终点"])

        self.assertEqual(route["provider"], "高德地图")
        self.assertEqual(route["distance_m"], 320.0)
        self.assertEqual(route["duration_s"], 255.0)
        self.assertEqual(len(route["polyline"]), 3)
        self.assertEqual(route["instructions"], ["向东步行", "到达目的地"])

    def test_parse_walking_response_raises_for_api_error(self):
        payload = {"status": "0", "info": "INVALID_USER_KEY"}

        with self.assertRaises(AMapRouteError):
            parse_walking_route_response(payload, ["起点", "终点"])

    def test_plan_route_without_key_returns_not_configured(self):
        config = AMapConfig(web_service_key="", js_api_key="", security_js_code="")

        result = plan_amap_route(
            origin=(120.340001, 30.315001),
            destination=(120.342000, 30.316000),
            waypoint_names=["起点", "终点"],
            config=config,
        )

        self.assertFalse(result["available"])
        self.assertEqual(result["reason"], "missing_web_service_key")

    def test_amap_html_uses_route_and_weather_plugins_for_web_key(self):
        config = AMapConfig(web_service_key="", js_api_key="js-key", security_js_code="security")
        html = create_amap_html(
            config,
            locations=[
                {"id": "start", "name": "杭电下沙校区-南门", "type": "校门", "lng": 120.3401, "lat": 30.3091},
                {"id": "end", "name": "杭电下沙校区-图书馆", "type": "学习", "lng": 120.3421, "lat": 30.3122},
            ],
            route_points=[
                {"id": "start", "name": "杭电下沙校区-南门", "amapName": "杭电下沙校区-南门", "lng": 120.3401, "lat": 30.3091},
                {"id": "end", "name": "杭电下沙校区-图书馆", "amapName": "杭电下沙校区-图书馆", "lng": 120.3421, "lat": 30.3122},
            ],
            start_id="start",
            end_id="end",
            travel_mode="骑行",
        )

        self.assertIn("AMap.Walking", html)
        self.assertIn("AMap.Riding", html)
        self.assertIn("AMap.Weather", html)
        self.assertIn("AMap.PlaceSearch", html)
        self.assertIn("AMap.Scale", html)
        self.assertIn("AMap.ToolBar", html)
        self.assertIn("plugin=AMap.Walking,AMap.Riding,AMap.PlaceSearch,AMap.Scale,AMap.ToolBar,AMap.Weather", html)
        self.assertIn("resolveRoutePoint", html)
        self.assertIn("route-status", html)
        self.assertIn("weather-panel", html)
        self.assertIn("weatherAdvice", html)
        self.assertIn("getLive(\"杭州市\"", html)
        self.assertIn("getForecast(\"杭州市\"", html)
        self.assertIn("杭电下沙校区-图书馆", html)
        self.assertIn("selectedItems", html)
        self.assertIn("drawSelectedMarker", html)
        self.assertIn("pageSize: 1", html)
        self.assertNotIn("chooseBestPoi", html)
        self.assertIn("travelMode === \"骑行\" ? AMap.Riding : AMap.Walking", html)
        self.assertIn("service.search(fromItem.position, toItem.position", html)
        self.assertIn("poiName: pois[0].name", html)
        self.assertNotIn("resolvedBy: \"localFallback\"", html)
        self.assertNotIn("坐标兜底", html)
        self.assertIn("Number.POSITIVE_INFINITY", html)
        self.assertNotIn("path: [fromItem.position, toItem.position]", html)
        self.assertNotIn("optimizeWaypointOrder", html)
        self.assertIn("route-summary", html)
        self.assertIn("location-intros", html)
        self.assertLess(html.index('id="location-intros"'), html.index('id="route-summary"'))
        self.assertIn("renderIntroductions(selectedItems)", html)
        self.assertLess(html.index("renderIntroductions(selectedItems)"), html.index("selectedItems.map(resolveRoutePoint)"))
        self.assertIn("timeFactor", html)
        self.assertIn("planRoute", html)
        self.assertIn("高德基础时间", html)
        self.assertIn("修正时间", html)
        self.assertNotIn("markers.forEach((item)", html)
        self.assertNotIn('const role = index === 0 ? "起点"', html)
        self.assertNotIn("途径点", html)

    def test_amap_html_does_not_auto_plan_without_route_points(self):
        config = AMapConfig(web_service_key="", js_api_key="js-key", security_js_code="security")
        html = create_amap_html(
            config,
            locations=[
                {"id": "start", "name": "杭电下沙校区-南门", "type": "校门", "lng": 120.3401, "lat": 30.3091},
                {"id": "waypoint", "name": "杭电下沙校区-第一餐厅", "type": "生活", "lng": 120.3411, "lat": 30.3101},
                {"id": "end", "name": "杭电下沙校区-图书馆", "type": "学习", "lng": 120.3421, "lat": 30.3122},
            ],
            route_points=[],
            start_id="start",
            end_id="end",
        )

        self.assertIn("const selectedItems = routePoints", html)
        self.assertNotIn("markers.filter((item) => item.role !== \"normal\")", html)
        self.assertIn("未开始路线规划：请选择起点和终点后点击开始规划路线", html)


if __name__ == "__main__":
    unittest.main()
