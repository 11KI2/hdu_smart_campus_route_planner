from __future__ import annotations

import os

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.amap_config import AMapConfig
from src.amap_visualization import create_amap_html
from src.data_loader import get_project_root, load_edges, load_locations
from src.graph_builder import build_campus_graph
from src.location_info import get_location_intro
from src.utils import (
    build_location_options,
    build_location_search_index,
    rank_location_matches,
    validate_user_selection,
)
from src.visualization import create_campus_map


TIME_PERIODS = ["早八高峰", "上午平峰", "午饭高峰", "下午平峰", "晚自习高峰", "夜间低峰"]
TIME_FACTORS = {
    "早八高峰": 1.25,
    "上午平峰": 1.00,
    "午饭高峰": 1.20,
    "下午平峰": 1.05,
    "晚自习高峰": 1.15,
    "夜间低峰": 0.90,
}
ROUTE_MODES = ["推荐路线", "最快到达", "最短距离"]
TRAVEL_MODES = ["步行", "骑行"]


st.set_page_config(
    page_title="杭电校园智慧通勤",
    page_icon="HDU",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_data():
    """缓存读取本地 CSV 数据。"""
    data_dir = get_project_root() / "data"
    return load_locations(data_dir), load_edges(data_dir)


def read_amap_config() -> AMapConfig:
    """从 Streamlit secrets 和环境变量读取高德配置。"""
    values = {}
    for key in ["AMAP_WEB_SERVICE_KEY", "AMAP_JS_API_KEY", "AMAP_SECURITY_JSCODE"]:
        value = os.environ.get(key, "")
        try:
            value = st.secrets.get(key, value)
        except Exception:
            pass
        values[key] = value
    return AMapConfig.from_mapping(values)


def build_route_points(location_records: dict, visit_order: list[str]) -> list[dict]:
    """把访问顺序转换为高德 JS 路线规划需要的经纬度点。"""
    return [
        {
            "id": node_id,
            "name": location_records[node_id]["name"],
            "displayName": location_records[node_id]["display_name"],
            "amapName": location_records[node_id]["amap_name"],
            "type": location_records[node_id]["type"],
            "intro": location_records[node_id]["intro"],
            "lng": location_records[node_id]["lng"],
            "lat": location_records[node_id]["lat"],
        }
        for node_id in visit_order
    ]


def build_location_records(locations_df: pd.DataFrame) -> dict:
    """将地点 DataFrame 转为按 id 索引的字典。"""
    return {
        row.id: {
            "id": row.id,
            "name": row.name,
            "display_name": getattr(row, "display_name", row.name),
            "amap_name": getattr(row, "amap_name", row.name),
            "type": row.type,
            "intro": get_location_intro(row.id, getattr(row, "display_name", row.name), row.type),
            "lng": float(row.lng),
            "lat": float(row.lat),
        }
        for row in locations_df.itertuples(index=False)
    }


def choose_location(label: str, text_key: str, select_key: str) -> str | None:
    """使用关键词搜索并从最近匹配中选择地点；初始状态不默认选择。"""
    query = st.text_input(f"搜索{label}", value="", key=text_key)
    matches = rank_location_matches(query, name_options, name_to_id, limit=8, search_index=location_search_index)
    return st.selectbox(label, matches, index=None, placeholder=f"请选择{label}", key=select_key)


locations_df, edges_df = load_data()
amap_config = read_amap_config()
id_to_name, name_to_id, name_options = build_location_options(locations_df)
location_search_index = build_location_search_index(locations_df)
location_records = build_location_records(locations_df)

st.title("杭州电子科技大学校园智慧通勤与路线推荐系统")
st.caption("基于高德地图的杭电下沙校区路线规划与天气提醒工具")

with st.sidebar:
    st.header("路线规划")
    start_name = choose_location("起点", "start_query", "start_select")
    end_name = choose_location("终点", "end_query", "end_select")
    travel_mode = st.selectbox("出行方式", TRAVEL_MODES, index=0)
    time_period = st.selectbox("当前出行时段", TIME_PERIODS, index=2)
    selected_mode = st.selectbox("路线偏好模式", ROUTE_MODES, index=0)
    plan_clicked = st.button("开始规划路线", type="primary", use_container_width=True)
    if st.button("重置选择", use_container_width=True):
        st.session_state.clear()
        st.rerun()

start_id = name_to_id.get(start_name) if start_name else None
end_id = name_to_id.get(end_name) if end_name else None
if start_id and end_id:
    valid, message, _ = validate_user_selection(start_id, end_id, [])
else:
    valid, message = False, "请先选择起点和终点"

amap_route_points = []

if plan_clicked:
    st.session_state["has_planned"] = True

if st.session_state.get("has_planned", False):
    if not valid:
        st.error(message)
    else:
        if message:
            st.warning(message)
        visit_order = [start_id, end_id]
        amap_route_points = build_route_points(location_records, visit_order)

locations_for_map = list(location_records.values())
components.html(
    create_amap_html(
        amap_config,
        locations_for_map,
        route_points=amap_route_points,
        start_id=start_id,
        end_id=end_id,
        time_period=time_period,
        time_factor=TIME_FACTORS[time_period],
        selected_mode=selected_mode,
        travel_mode=travel_mode,
    ),
    height=1500,
)
if not amap_config.has_js_map_keys:
    graph = build_campus_graph(locations_df, edges_df)
    st.plotly_chart(
        create_campus_map(graph, route=None, start_id=start_id, end_id=end_id, waypoints=[]),
        use_container_width=True,
    )

if not st.session_state.get("has_planned", False):
    st.subheader("使用说明")
    st.write("选择起点、终点、出行方式、时段和路线偏好后，点击“开始规划路线”。路线、距离和基础时间由高德计算；系统会结合当前天气给出出行提醒，并用时段系数修正预计时间。")
