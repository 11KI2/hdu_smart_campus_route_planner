from __future__ import annotations

import networkx as nx
import pandas as pd


def build_campus_graph(locations_df: pd.DataFrame, edges_df: pd.DataFrame) -> nx.Graph:
    """使用地点和道路 CSV 数据构建无向校园路网图。"""
    graph = nx.Graph()

    for row in locations_df.itertuples(index=False):
        graph.add_node(row.id, name=row.name, x=float(row.x), y=float(row.y), type=row.type)

    for row in edges_df.itertuples(index=False):
        graph.add_edge(
            row.from_id,
            row.to_id,
            distance_m=float(row.distance_m),
            road_type=row.road_type,
            base_crowd=float(row.base_crowd),
            morning_factor=float(row.morning_factor),
            noon_factor=float(row.noon_factor),
            evening_factor=float(row.evening_factor),
            night_factor=float(row.night_factor),
            scenic_score=float(row.scenic_score),
        )

    return graph
