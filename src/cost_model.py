from __future__ import annotations

import networkx as nx


TIME_FACTOR_KEYS = {
    "早八高峰": "morning_factor",
    "上午平峰": None,
    "午饭高峰": "noon_factor",
    "下午平峰": None,
    "晚自习高峰": "evening_factor",
    "夜间低峰": "night_factor",
}


def _time_factor(edge_attrs: dict, time_period: str) -> float:
    factor_key = TIME_FACTOR_KEYS.get(time_period)
    if factor_key is None:
        return 0.85
    return float(edge_attrs.get(factor_key, 1.0))


def calculate_crowd_level(edge_attrs: dict, time_period: str) -> float:
    """根据基础拥挤度和出行时段计算当前拥挤度。"""
    base_crowd = float(edge_attrs.get("base_crowd", 0.0))
    return min(1.0, max(0.0, base_crowd * _time_factor(edge_attrs, time_period)))


def calculate_edge_costs(edge_attrs: dict, walking_speed: float, time_period: str) -> dict:
    """计算单条道路在指定时段下的距离、时间、拥挤和综合权重。"""
    distance = float(edge_attrs["distance_m"])
    speed = max(float(walking_speed), 0.5)
    scenic_score = min(1.0, max(0.0, float(edge_attrs.get("scenic_score", 0.5))))
    crowd_level = calculate_crowd_level(edge_attrs, time_period)
    base_time = distance / speed
    estimated_time = base_time * (1 + crowd_level * 0.8)

    # 使用稳定比例折算，避免全图归一化导致单条边更新时出现依赖顺序问题。
    normalized_distance = distance / 500
    normalized_time = estimated_time / 420
    crowd_cost = distance * (1 + crowd_level * 2.4)
    comprehensive_weight = (
        0.35 * normalized_distance
        + 0.40 * normalized_time
        + 0.20 * crowd_level
        + 0.05 * (1 - scenic_score)
    ) * 100

    return {
        "crowd_level": crowd_level,
        "base_time": base_time,
        "estimated_time": estimated_time,
        "distance_weight": distance,
        "time_weight": estimated_time,
        "crowd_weight": crowd_cost,
        "comprehensive_weight": comprehensive_weight,
    }


def update_graph_costs(graph: nx.Graph, walking_speed: float, time_period: str) -> nx.Graph:
    """复制图并更新每条边的动态成本字段。"""
    updated_graph = graph.copy()
    for from_id, to_id, attrs in updated_graph.edges(data=True):
        attrs.update(calculate_edge_costs(attrs, walking_speed, time_period))
    return updated_graph
