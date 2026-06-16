from __future__ import annotations

import plotly.graph_objects as go


def _edge_coordinates(graph, source, target):
    return [graph.nodes[source]["x"], graph.nodes[target]["x"]], [graph.nodes[source]["y"], graph.nodes[target]["y"]]


def create_campus_map(graph, route=None, start_id=None, end_id=None, waypoints=None):
    """使用 Plotly 绘制简化杭电校园地图和推荐路线。"""
    route = route or []
    waypoints = set(waypoints or [])
    fig = go.Figure()

    normal_x, normal_y, normal_text = [], [], []
    congested_x, congested_y, congested_text = [], [], []
    for source, target, attrs in graph.edges(data=True):
        x_values, y_values = _edge_coordinates(graph, source, target)
        text = (
            f"{graph.nodes[source]['name']} ↔ {graph.nodes[target]['name']}<br>"
            f"道路类型：{attrs.get('road_type', '')}<br>"
            f"距离：{attrs.get('distance_m', 0):.0f} m<br>"
            f"拥挤度：{attrs.get('crowd_level', attrs.get('base_crowd', 0)):.2f}<br>"
            f"舒适度：{attrs.get('scenic_score', 0):.2f}"
        )
        target_x = congested_x if attrs.get("crowd_level", attrs.get("base_crowd", 0)) >= 0.65 else normal_x
        target_y = congested_y if attrs.get("crowd_level", attrs.get("base_crowd", 0)) >= 0.65 else normal_y
        target_text = congested_text if attrs.get("crowd_level", attrs.get("base_crowd", 0)) >= 0.65 else normal_text
        target_x.extend([x_values[0], x_values[1], None])
        target_y.extend([y_values[0], y_values[1], None])
        target_text.extend([text, text, None])

    fig.add_trace(
        go.Scatter(
            x=normal_x,
            y=normal_y,
            mode="lines",
            line=dict(color="#CBD5E1", width=2),
            hoverinfo="text",
            text=normal_text,
            name="校园道路",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=congested_x,
            y=congested_y,
            mode="lines",
            line=dict(color="#FCA5A5", width=4),
            hoverinfo="text",
            text=congested_text,
            name="较拥挤道路",
        )
    )

    if len(route) >= 2:
        route_x, route_y = [], []
        for source, target in zip(route[:-1], route[1:]):
            x_values, y_values = _edge_coordinates(graph, source, target)
            route_x.extend([x_values[0], x_values[1], None])
            route_y.extend([y_values[0], y_values[1], None])
        fig.add_trace(
            go.Scatter(
                x=route_x,
                y=route_y,
                mode="lines",
                line=dict(color="#2563EB", width=7),
                hoverinfo="skip",
                name="推荐路线",
            )
        )

    node_x, node_y, node_text, node_color, node_size = [], [], [], [], []
    for node_id, attrs in graph.nodes(data=True):
        node_x.append(attrs["x"])
        node_y.append(attrs["y"])
        node_text.append(f"{attrs['name']}<br>类型：{attrs['type']}<br>ID：{node_id}")
        if node_id == start_id:
            node_color.append("#16A34A")
            node_size.append(15)
        elif node_id == end_id:
            node_color.append("#DC2626")
            node_size.append(15)
        elif node_id in waypoints:
            node_color.append("#F97316")
            node_size.append(13)
        else:
            node_color.append("#64748B")
            node_size.append(10)

    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            marker=dict(size=node_size, color=node_color, line=dict(color="white", width=1.5)),
            text=[graph.nodes[node]["name"] for node in graph.nodes],
            textposition="top center",
            textfont=dict(size=11, color="#111827"),
            hoverinfo="text",
            hovertext=node_text,
            name="校园地点",
        )
    )

    fig.update_layout(
        height=620,
        margin=dict(l=10, r=10, t=20, b=10),
        plot_bgcolor="#F8FAFC",
        paper_bgcolor="#FFFFFF",
        hovermode="closest",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        xaxis=dict(visible=False, range=[0, 100], scaleanchor="y", scaleratio=1),
        yaxis=dict(visible=False, range=[0, 100]),
    )
    return fig
