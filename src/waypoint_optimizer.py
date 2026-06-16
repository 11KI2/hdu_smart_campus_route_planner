from __future__ import annotations

import math

import networkx as nx


def build_cost_matrix(graph, points, weight_key) -> dict:
    """构造关键地点之间的最短路径成本矩阵。"""
    matrix = {}
    for source in points:
        matrix[source] = {}
        for target in points:
            if source == target:
                matrix[source][target] = 0.0
            else:
                matrix[source][target] = nx.shortest_path_length(graph, source, target, weight=weight_key)
    return matrix


def _order_cost(start_id: str, end_id: str, waypoint_order: list[str], cost_matrix: dict) -> float:
    order = [start_id] + list(waypoint_order) + [end_id]
    return sum(cost_matrix[order[index]][order[index + 1]] for index in range(len(order) - 1))


def nearest_neighbor_order(start_id, end_id, waypoints, cost_matrix) -> list[str]:
    """使用最近邻贪心算法生成途径点初始访问顺序。"""
    remaining = list(waypoints)
    current = start_id
    ordered = []
    while remaining:
        next_point = min(remaining, key=lambda point: cost_matrix[current][point] + 0.15 * cost_matrix[point][end_id])
        ordered.append(next_point)
        remaining.remove(next_point)
        current = next_point
    return ordered


def two_opt_order(start_id, end_id, waypoint_order, cost_matrix) -> list[str]:
    """使用 2-opt 局部优化改进途径点顺序。"""
    best_order = list(waypoint_order)
    best_cost = _order_cost(start_id, end_id, best_order, cost_matrix)
    improved = True

    while improved and len(best_order) >= 3:
        improved = False
        for i in range(len(best_order) - 1):
            for j in range(i + 2, len(best_order) + 1):
                candidate = best_order[:i] + list(reversed(best_order[i:j])) + best_order[j:]
                candidate_cost = _order_cost(start_id, end_id, candidate, cost_matrix)
                if candidate_cost + 1e-9 < best_cost:
                    best_order = candidate
                    best_cost = candidate_cost
                    improved = True
        if not improved:
            break
    return best_order


def optimize_waypoints(graph, start_id, end_id, waypoints, weight_key) -> dict:
    """固定起终点，优化中间途径点访问顺序。"""
    waypoint_list = list(waypoints or [])
    original_order = [start_id] + waypoint_list + [end_id]
    if len(waypoint_list) <= 1:
        points = [start_id] + waypoint_list + [end_id]
        matrix = build_cost_matrix(graph, points, weight_key)
        cost = _order_cost(start_id, end_id, waypoint_list, matrix)
        return {
            "original_order": original_order,
            "optimized_order": original_order,
            "original_waypoints": waypoint_list,
            "optimized_waypoints": waypoint_list,
            "original_cost": cost,
            "optimized_cost": cost,
            "message": "途径点数量为 0 或 1，不需要优化顺序。",
        }

    points = [start_id] + waypoint_list + [end_id]
    cost_matrix = build_cost_matrix(graph, points, weight_key)
    original_cost = _order_cost(start_id, end_id, waypoint_list, cost_matrix)
    greedy_order = nearest_neighbor_order(start_id, end_id, waypoint_list, cost_matrix)
    optimized_waypoints = two_opt_order(start_id, end_id, greedy_order, cost_matrix)
    optimized_cost = _order_cost(start_id, end_id, optimized_waypoints, cost_matrix)

    if optimized_cost > original_cost:
        optimized_waypoints = waypoint_list
        optimized_cost = original_cost

    return {
        "original_order": original_order,
        "optimized_order": [start_id] + optimized_waypoints + [end_id],
        "original_waypoints": waypoint_list,
        "optimized_waypoints": optimized_waypoints,
        "original_cost": original_cost if math.isfinite(original_cost) else 0.0,
        "optimized_cost": optimized_cost if math.isfinite(optimized_cost) else 0.0,
        "message": "已使用最近邻贪心算法和 2-opt 局部优化调整途径点顺序。",
    }
