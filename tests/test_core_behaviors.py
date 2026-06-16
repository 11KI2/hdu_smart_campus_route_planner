import unittest
from pathlib import Path

import networkx as nx

from src.cost_model import calculate_edge_costs, calculate_crowd_level, update_graph_costs
from src.data_loader import load_edges, load_locations
from src.graph_builder import build_campus_graph
from src.location_info import get_location_intro
from src.route_algorithms import build_full_route, generate_candidate_routes
from src.utils import (
    add_waypoint_id,
    build_location_label,
    build_location_options,
    build_location_search_index,
    rank_location_matches,
    remove_waypoint_at,
    short_location_name,
    validate_user_selection,
)
from src.waypoint_optimizer import optimize_waypoints


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CorePlannerBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.locations = load_locations(PROJECT_ROOT / "data")
        self.edges = load_edges(PROJECT_ROOT / "data")
        graph = build_campus_graph(self.locations, self.edges)
        self.graph = update_graph_costs(graph, walking_speed=1.25, time_period="午饭高峰")

    def test_default_data_is_connected_and_large_enough(self):
        self.assertGreaterEqual(len(self.locations), 28)
        self.assertGreaterEqual(len(self.edges), 45)
        self.assertTrue(nx.is_connected(self.graph))
        self.assertIn("library", self.graph.nodes)
        self.assertIn("图书馆", self.graph.nodes["library"]["name"])

    def test_crowd_and_time_cost_follow_formula(self):
        edge = {
            "distance_m": 125,
            "base_crowd": 0.5,
            "morning_factor": 1.4,
            "noon_factor": 1.6,
            "evening_factor": 1.2,
            "night_factor": 0.5,
            "scenic_score": 0.8,
        }
        crowd = calculate_crowd_level(edge, "午饭高峰")
        costs = calculate_edge_costs(edge, walking_speed=1.25, time_period="午饭高峰")
        self.assertAlmostEqual(crowd, 0.8)
        self.assertAlmostEqual(costs["estimated_time"], 164.0)
        self.assertEqual(costs["distance_weight"], 125)
        self.assertGreater(costs["comprehensive_weight"], 0)

    def test_candidate_routes_include_all_modes_and_metrics(self):
        result = generate_candidate_routes(
            self.graph,
            start_id="dorm_1",
            end_id="teaching_2",
            waypoints=["canteen_1", "express_station", "library"],
            auto_optimize=True,
            selected_mode="综合推荐",
        )
        self.assertEqual(set(result["candidates"].keys()), {"最短距离", "最快到达", "避开拥堵", "综合推荐"})
        selected = result["selected_route"]
        self.assertEqual(selected["mode"], "综合推荐")
        self.assertEqual(selected["route"][0], "dorm_1")
        self.assertEqual(selected["route"][-1], "teaching_2")
        self.assertGreater(selected["metrics"]["total_distance"], 0)
        self.assertGreaterEqual(selected["metrics"]["recommendation_score"], 0)
        self.assertLessEqual(selected["metrics"]["recommendation_score"], 100)

    def test_candidate_routes_optimize_waypoints_per_mode(self):
        result = generate_candidate_routes(
            self.graph,
            start_id="dorm_1",
            end_id="teaching_2",
            waypoints=["canteen_1", "express_station", "library"],
            auto_optimize=True,
            selected_mode="综合推荐",
        )
        for mode, candidate in result["candidates"].items():
            self.assertIn("optimization", candidate, mode)
            self.assertEqual(candidate["optimization"]["optimized_order"], candidate["visit_order"])

    def test_location_label_uses_zone_and_short_name(self):
        row = self.locations.loc[self.locations["id"] == "library"].iloc[0].to_dict()
        self.assertEqual(build_location_label(row), "教学区-图书馆")
        dorm_row = self.locations.loc[self.locations["id"] == "dorm_1"].iloc[0].to_dict()
        self.assertTrue(build_location_label(dorm_row).startswith("生活区-"))

    def test_short_location_name_keeps_hdu_campus_prefixed_names(self):
        self.assertEqual(short_location_name("杭电下沙校区-学生生活区一区"), "学生生活区一区")
        self.assertEqual(short_location_name("文泽路地铁站-杭电出入口"), "文泽路地铁站-杭电出入口")

    def test_location_options_use_the_same_labels_as_default_ids(self):
        id_to_label, label_to_id, labels = build_location_options(self.locations)
        self.assertIn(id_to_label["dorm_1"], labels)
        self.assertEqual(label_to_id[id_to_label["dorm_1"]], "dorm_1")
        self.assertNotIn("x号楼", " ".join(labels))
        self.assertNotIn("27号楼", " ".join(labels))
        self.assertEqual(id_to_label["dorm_1"], "生活区-学生生活区")

    def test_rank_location_matches_returns_closest_labels(self):
        id_to_label, label_to_id, labels = build_location_options(self.locations)
        search_index = build_location_search_index(self.locations)
        matches = rank_location_matches("图书", labels, label_to_id, limit=3, search_index=search_index)
        self.assertEqual(matches[0], id_to_label["library"])
        hospital_matches = rank_location_matches("校医院", labels, label_to_id, limit=3, search_index=search_index)
        self.assertEqual(hospital_matches[0], id_to_label["hospital"])
        express_matches = rank_location_matches("菜鸟", labels, label_to_id, limit=3, search_index=search_index)
        self.assertEqual(express_matches[0], id_to_label["express_station"])
        dorm_matches = rank_location_matches("27号楼", labels, label_to_id, limit=5, search_index=search_index)
        self.assertEqual(dorm_matches[0], id_to_label["dorm_1"])

    def test_location_introductions_are_kept_for_result_cards(self):
        library_intro = get_location_intro("library", "图书馆", "学习")
        dorm_intro = get_location_intro("dorm_1", "学生生活区", "宿舍")

        self.assertIn("图书馆", library_intro)
        self.assertIn("学习", library_intro)
        self.assertIn("学生生活区", dorm_intro)
        self.assertGreater(len(library_intro), 40)

    def test_waypoint_optimizer_keeps_fixed_start_and_end(self):
        result = optimize_waypoints(
            self.graph,
            start_id="metro_station",
            end_id="automation_college",
            waypoints=["library", "lake_square", "canteen_2"],
            weight_key="comprehensive_weight",
        )
        self.assertEqual(result["optimized_order"][0], "metro_station")
        self.assertEqual(result["optimized_order"][-1], "automation_college")
        self.assertEqual(set(result["optimized_waypoints"]), {"library", "lake_square", "canteen_2"})
        self.assertLessEqual(result["optimized_cost"], result["original_cost"])

    def test_validation_rejects_same_start_and_end_and_filters_waypoints(self):
        valid, message, waypoints = validate_user_selection("library", "library", ["canteen_1"])
        self.assertFalse(valid)
        self.assertEqual(message, "起点和终点不能相同")
        valid, message, waypoints = validate_user_selection("dorm_1", "library", ["dorm_1", "library", "canteen_1"])
        self.assertTrue(valid)
        self.assertEqual(waypoints, ["canteen_1"])
        self.assertIn("已自动过滤", message)

    def test_waypoint_list_helpers_add_dedupe_and_remove(self):
        waypoints = add_waypoint_id(["canteen_1"], "library")
        self.assertEqual(waypoints, ["canteen_1", "library"])
        self.assertEqual(add_waypoint_id(waypoints, "library"), ["canteen_1", "library"])
        self.assertEqual(remove_waypoint_at(waypoints, 0), ["library"])
        self.assertEqual(remove_waypoint_at(waypoints, 99), waypoints)

    def test_full_route_removes_duplicate_segment_join_nodes(self):
        route = build_full_route(self.graph, ["dorm_1", "express_station", "canteen_1"], "distance_weight")
        self.assertEqual(route[0], "dorm_1")
        self.assertEqual(route[-1], "canteen_1")
        self.assertEqual(len(route), len(list(dict.fromkeys(route))))


if __name__ == "__main__":
    unittest.main()
