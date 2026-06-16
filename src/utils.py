from __future__ import annotations

from difflib import SequenceMatcher

import pandas as pd


TYPE_TO_ZONE = {
    "宿舍": "生活区",
    "生活": "生活区",
    "教学": "教学区",
    "学习": "教学区",
    "实验": "教学区",
    "学院": "教学区",
    "行政": "行政区",
    "活动": "活动区",
    "运动": "运动区",
    "景观": "公共区",
    "校门": "校门",
    "交通": "交通",
}


def format_distance(meters: float) -> str:
    """格式化距离文本。"""
    if meters >= 1000:
        return f"{meters / 1000:.2f} km"
    return f"{meters:.0f} m"


def format_time(seconds: float) -> str:
    """格式化预计通勤时间。"""
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.1f} 分钟"
    hours = int(minutes // 60)
    remain_minutes = int(round(minutes % 60))
    return f"{hours} 小时 {remain_minutes} 分钟"


def deduplicate_joined_route(nodes: list[str]) -> list[str]:
    """移除路线拼接时产生的连续重复节点。"""
    deduplicated: list[str] = []
    for node in nodes:
        if not deduplicated or deduplicated[-1] != node:
            deduplicated.append(node)
    return deduplicated


def route_ids_to_names(graph, route: list[str]) -> list[str]:
    """把地点 id 路线转换为中文地点名称。"""
    return [graph.nodes[node_id].get("name", node_id) for node_id in route]


def short_location_name(name: str) -> str:
    """把高德/学校前缀去掉，保留具体地点名。"""
    prefixes = ["杭电下沙校区-", "杭州电子科技大学下沙校区-", "杭州电子科技大学-"]
    short_name = str(name)
    for prefix in prefixes:
        if short_name.startswith(prefix):
            return short_name.removeprefix(prefix)
    return short_name


def build_location_label(location: dict) -> str:
    """生成侧边栏使用的二级目录标签，例如 教学区-图书馆。"""
    zone = location.get("zone") or TYPE_TO_ZONE.get(location.get("type"), "校园")
    display_name = location.get("display_name") or short_location_name(location.get("name", "未命名地点"))
    return f"{zone}-{display_name}"


def build_location_options(locations_df: pd.DataFrame) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """生成地点 id、二级目录标签和下拉框选项，确保三者使用同一套标签。"""
    id_to_label = {}
    for row in locations_df.to_dict(orient="records"):
        id_to_label[row["id"]] = build_location_label(row)
    label_to_id = {label: location_id for location_id, label in id_to_label.items()}
    labels = list(id_to_label.values())
    return id_to_label, label_to_id, labels


def build_location_search_index(locations_df: pd.DataFrame) -> dict[str, str]:
    """生成标签到搜索文本的索引，包含官方名称、高德名称和别名。"""
    search_index = {}
    for row in locations_df.to_dict(orient="records"):
        label = build_location_label(row)
        values = [
            label,
            row.get("id", ""),
            row.get("name", ""),
            row.get("display_name", ""),
            row.get("amap_name", ""),
            row.get("search_aliases", ""),
        ]
        search_index[label] = " ".join(str(value) for value in values if pd.notna(value)).lower()
    return search_index


def rank_location_matches(
    query: str,
    labels: list[str],
    label_to_id: dict[str, str],
    limit: int = 8,
    search_index: dict[str, str] | None = None,
) -> list[str]:
    """根据用户输入返回最接近的地点标签。"""
    query_text = str(query or "").strip().lower()
    if not query_text:
        return labels[:limit]

    scored = []
    for label in labels:
        location_id = label_to_id[label]
        haystack = (search_index or {}).get(label, f"{label} {location_id}".lower())
        score = SequenceMatcher(None, query_text, haystack).ratio()
        if query_text in haystack:
            score += 1.0
        label_tail = label.split("-", 1)[-1].lower()
        if query_text in label_tail:
            score += 0.5
        if "号楼" in query_text and "生活区" in label:
            score += 0.25
        scored.append((score, label))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [label for _, label in scored[:limit]]


def add_waypoint_id(current_waypoints: list[str], waypoint_id: str | None) -> list[str]:
    """向途径点列表追加一个地点，自动忽略空值和重复项。"""
    waypoints = list(current_waypoints or [])
    if waypoint_id and waypoint_id not in waypoints:
        waypoints.append(waypoint_id)
    return waypoints


def remove_waypoint_at(current_waypoints: list[str], index: int) -> list[str]:
    """按下标移除途径点；越界时保持原列表不变。"""
    waypoints = list(current_waypoints or [])
    if 0 <= index < len(waypoints):
        return waypoints[:index] + waypoints[index + 1 :]
    return waypoints


def validate_user_selection(start_id, end_id, waypoints) -> tuple[bool, str, list[str]]:
    """校验用户输入，并过滤与起终点重复的途径点。"""
    waypoint_list = list(waypoints or [])
    if start_id == end_id:
        return False, "起点和终点不能相同", waypoint_list

    filtered_waypoints = []
    removed = []
    for waypoint in waypoint_list:
        if waypoint in {start_id, end_id}:
            removed.append(waypoint)
        elif waypoint not in filtered_waypoints:
            filtered_waypoints.append(waypoint)

    if removed:
        return True, "已自动过滤与起点或终点重复的途径点", filtered_waypoints
    return True, "", filtered_waypoints
