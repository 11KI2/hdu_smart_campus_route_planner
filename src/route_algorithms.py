from __future__ import annotations

import networkx as nx

from src.utils import deduplicate_joined_route, route_ids_to_names
from src.waypoint_optimizer import optimize_waypoints


MODE_WEIGHT_KEYS = {
    "最短距离": "distance_weight",
    "最快到达": "time_weight",
    "避开拥堵": "crowd_weight",
    "综合推荐": "comprehensive_weight",
}


def find_segment_path(graph, start_id, end_id, weight_key) -> list[str]:
    """计算两点之间指定权重下的最优路径。"""
    return nx.shortest_path(graph, start_id, end_id, weight=weight_key)


def build_full_route(graph, visit_order, weight_key) -> list[str]:
    """按照访问顺序逐段规划，并拼接成完整路线。"""
    if len(visit_order) < 2:
        return list(visit_order)

    full_route: list[str] = []
    for index in range(len(visit_order) - 1):
        segment = find_segment_path(graph, visit_order[index], visit_order[index + 1], weight_key)
        if index > 0:
            segment = segment[1:]
        full_route.extend(segment)
    return deduplicate_joined_route(full_route)


def calculate_route_metrics(graph, route) -> dict:
    """汇总完整路线的距离、时间、拥挤度、舒适度和推荐指数。"""
    if len(route) < 2:
        return {
            "total_distance": 0.0,
            "total_time": 0.0,
            "average_crowd": 0.0,
            "average_scenic": 0.0,
            "node_count": len(route),
            "recommendation_score": 0.0,
        }

    total_distance = 0.0
    total_time = 0.0
    weighted_crowd = 0.0
    weighted_scenic = 0.0
    for source, target in zip(route[:-1], route[1:]):
        attrs = graph.edges[source, target]
        distance = float(attrs["distance_m"])
        total_distance += distance
        total_time += float(attrs.get("estimated_time", 0.0))
        weighted_crowd += float(attrs.get("crowd_level", 0.0)) * distance
        weighted_scenic += float(attrs.get("scenic_score", 0.0)) * distance

    average_crowd = weighted_crowd / total_distance if total_distance else 0.0
    average_scenic = weighted_scenic / total_distance if total_distance else 0.0
    score = 100 - min(40, total_distance / 35) - min(35, total_time / 45) - average_crowd * 18 + average_scenic * 12
    score = max(0.0, min(100.0, score))

    return {
        "total_distance": total_distance,
        "total_time": total_time,
        "average_crowd": average_crowd,
        "average_scenic": average_scenic,
        "node_count": len(route),
        "recommendation_score": score,
    }


def _rescore_candidates(candidates: dict) -> None:
    distances = [item["metrics"]["total_distance"] for item in candidates.values()]
    times = [item["metrics"]["total_time"] for item in candidates.values()]
    crowds = [item["metrics"]["average_crowd"] for item in candidates.values()]
    scenics = [item["metrics"]["average_scenic"] for item in candidates.values()]

    def benefit(value, values, reverse=False):
        low, high = min(values), max(values)
        if high == low:
            return 1.0
        ratio = (value - low) / (high - low)
        return ratio if reverse else 1 - ratio

    for item in candidates.values():
        metrics = item["metrics"]
        score = (
            0.30 * benefit(metrics["total_distance"], distances)
            + 0.35 * benefit(metrics["total_time"], times)
            + 0.20 * benefit(metrics["average_crowd"], crowds)
            + 0.15 * benefit(metrics["average_scenic"], scenics, reverse=True)
        ) * 100
        metrics["recommendation_score"] = round(max(0.0, min(100.0, score)), 1)


def generate_candidate_routes(graph, start_id, end_id, waypoints, auto_optimize, selected_mode) -> dict:
    """生成四类候选路线，并返回用户选择模式对应的推荐路线。"""
    waypoint_list = list(waypoints or [])

    candidates = {}
    for mode, weight_key in MODE_WEIGHT_KEYS.items():
        optimization = optimize_waypoints(graph, start_id, end_id, waypoint_list, weight_key)
        visit_order = optimization["optimized_order"] if auto_optimize else [start_id] + waypoint_list + [end_id]
        route = build_full_route(graph, visit_order, weight_key)
        metrics = calculate_route_metrics(graph, route)
        candidates[mode] = {
            "mode": mode,
            "weight_key": weight_key,
            "visit_order": visit_order,
            "route": route,
            "route_names": route_ids_to_names(graph, route),
            "optimization": optimization,
            "metrics": metrics,
        }
    _rescore_candidates(candidates)
    selected_route = candidates.get(selected_mode, candidates["综合推荐"])

    return {
        "candidates": candidates,
        "selected_route": selected_route,
        "optimization": selected_route["optimization"],
    }


def generate_route_explanation(route_result, time_period, selected_mode) -> str:
    """生成适合页面展示的自然语言推荐说明。"""
    metrics = route_result["metrics"]
    route_name = " → ".join(route_result["route_names"])
    context = {
        "早八高峰": "宿舍区到教学区、校门到教学区的人流更集中",
        "上午平峰": "校园整体通勤压力较低",
        "午饭高峰": "食堂和生活区周边道路更容易拥挤",
        "下午平峰": "教学区和生活区之间通勤较平稳",
        "晚自习高峰": "图书馆、教学楼和湖边广场附近人流增加",
        "夜间低峰": "整体拥挤度下降，路线选择更偏向距离和舒适度",
    }.get(time_period, "校园道路拥挤度会随时段变化")

    return (
        f"当前选择的是{time_period}，{context}。系统按“{selected_mode}”模式推荐路线：{route_name}。"
        f"该路线总距离约 {metrics['total_distance']:.0f} 米，预计用时 {metrics['total_time'] / 60:.1f} 分钟，"
        f"平均拥挤度为 {metrics['average_crowd']:.2f}，平均舒适度为 {metrics['average_scenic']:.2f}。"
        "推荐结果综合考虑了距离、时间、人流拥挤度和道路舒适度，适合课程答辩中展示动态路权建模。"
    )
