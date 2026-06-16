from __future__ import annotations

import json
from urllib.parse import urlencode
from urllib.request import urlopen

from src.amap_config import AMapConfig


AMAP_WALKING_URL = "https://restapi.amap.com/v3/direction/walking"


class AMapRouteError(RuntimeError):
    """高德路线规划调用或解析失败。"""


def format_lnglat(point: tuple[float, float]) -> str:
    """高德 Web 服务要求坐标格式为经度,纬度。"""
    lng, lat = point
    return f"{lng:.6f},{lat:.6f}"


def parse_polyline(polyline_text: str) -> list[tuple[float, float]]:
    """解析高德返回的折线字符串，并去除相邻重复坐标。"""
    coordinates: list[tuple[float, float]] = []
    for item in (polyline_text or "").split(";"):
        if not item:
            continue
        lng_text, lat_text = item.split(",", 1)
        point = (float(lng_text), float(lat_text))
        if not coordinates or coordinates[-1] != point:
            coordinates.append(point)
    return coordinates


def parse_walking_route_response(payload: dict, waypoint_names: list[str]) -> dict:
    """把高德步行路线响应转换为页面和测试使用的统一结构。"""
    if str(payload.get("status")) != "1":
        raise AMapRouteError(f"高德路线规划失败：{payload.get('info', 'UNKNOWN_ERROR')}")

    paths = payload.get("route", {}).get("paths", [])
    if not paths:
        raise AMapRouteError("高德路线规划没有返回可用路径")

    path = paths[0]
    polyline: list[tuple[float, float]] = []
    instructions: list[str] = []
    for step in path.get("steps", []):
        instruction = step.get("instruction")
        if instruction:
            instructions.append(instruction)
        for point in parse_polyline(step.get("polyline", "")):
            if not polyline or polyline[-1] != point:
                polyline.append(point)

    return {
        "available": True,
        "provider": "高德地图",
        "waypoint_names": waypoint_names,
        "distance_m": float(path.get("distance", 0) or 0),
        "duration_s": float(path.get("duration", 0) or 0),
        "polyline": polyline,
        "instructions": instructions,
        "raw_status": payload.get("info", "OK"),
    }


def plan_amap_route(
    origin: tuple[float, float],
    destination: tuple[float, float],
    waypoint_names: list[str],
    config: AMapConfig,
    timeout: int = 8,
) -> dict:
    """调用高德步行路径规划；未配置 Key 时返回不可用状态。"""
    if not config.has_web_service_key:
        return {
            "available": False,
            "provider": "高德地图",
            "reason": "missing_web_service_key",
            "message": "尚未配置 AMAP_WEB_SERVICE_KEY，已使用本地算法兜底。",
        }

    params = {
        "origin": format_lnglat(origin),
        "destination": format_lnglat(destination),
        "key": config.web_service_key,
        "output": "json",
    }
    url = f"{AMAP_WALKING_URL}?{urlencode(params)}"
    with urlopen(url, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return parse_walking_route_response(payload, waypoint_names)


def plan_amap_multi_stop_route(locations: dict, visit_order: list[str], config: AMapConfig) -> dict:
    """按访问顺序逐段调用高德步行规划，并拼接为完整路线。"""
    if len(visit_order) < 2:
        return {
            "available": False,
            "provider": "高德地图",
            "reason": "not_enough_points",
            "message": "至少需要起点和终点。",
        }

    if not config.has_web_service_key:
        return {
            "available": False,
            "provider": "高德地图",
            "reason": "missing_web_service_key",
            "message": "尚未配置 AMAP_WEB_SERVICE_KEY，已使用本地算法兜底。",
        }

    segments = []
    full_polyline: list[tuple[float, float]] = []
    total_distance = 0.0
    total_duration = 0.0
    instructions: list[str] = []

    for source_id, target_id in zip(visit_order[:-1], visit_order[1:]):
        source = locations[source_id]
        target = locations[target_id]
        segment = plan_amap_route(
            origin=(source["lng"], source["lat"]),
            destination=(target["lng"], target["lat"]),
            waypoint_names=[source["name"], target["name"]],
            config=config,
        )
        segments.append(segment)
        total_distance += segment["distance_m"]
        total_duration += segment["duration_s"]
        instructions.extend(segment["instructions"])
        for point in segment["polyline"]:
            if not full_polyline or full_polyline[-1] != point:
                full_polyline.append(point)

    return {
        "available": True,
        "provider": "高德地图",
        "segments": segments,
        "distance_m": total_distance,
        "duration_s": total_duration,
        "polyline": full_polyline,
        "instructions": instructions,
        "visit_order": visit_order,
        "waypoint_names": [locations[node_id]["name"] for node_id in visit_order],
    }
