from __future__ import annotations

from pathlib import Path

import pandas as pd


LOCATION_COLUMNS = ["id", "name", "x", "y", "type", "lng", "lat"]
EDGE_COLUMNS = [
    "from_id",
    "to_id",
    "distance_m",
    "road_type",
    "base_crowd",
    "morning_factor",
    "noon_factor",
    "evening_factor",
    "night_factor",
    "scenic_score",
]


DEFAULT_LOCATIONS = [
    ("south_gate", "杭电下沙校区-南门", 10, 10, "校门", 120.339050, 30.308480),
    ("north_gate", "杭电下沙校区-北门", 50, 95, "校门", 120.343250, 30.314260),
    ("east_gate", "杭电下沙校区-东门", 92, 45, "校门", 120.347660, 30.310860),
    ("west_gate", "杭电下沙校区-西门", 5, 48, "校门", 120.338525, 30.311064),
    ("library", "杭电下沙校区-图书馆", 45, 58, "学习", 120.342725, 30.311744),
    ("teaching_1", "杭电下沙校区-第一教学楼", 30, 72, "教学", 120.341150, 30.312696),
    ("teaching_2", "杭电下沙校区-第二教学楼", 55, 74, "教学", 120.343775, 30.312832),
    ("teaching_3", "杭电下沙校区-第三教学楼", 42, 78, "教学", 120.342410, 30.313104),
    ("lab_building", "杭电下沙校区-实验楼", 70, 66, "实验", 120.345350, 30.312288),
    ("automation_college", "杭电下沙校区-自动化学院楼", 76, 52, "学院", 120.345980, 30.311336),
    ("info_building", "杭电下沙校区-信息工程楼", 62, 46, "学院", 120.344510, 30.310928),
    ("electronics_building", "杭电下沙校区-电子信息楼", 68, 56, "学院", 120.345140, 30.311608),
    ("canteen_1", "杭电下沙校区-第一食堂", 25, 45, "生活", 120.340625, 30.310860),
    ("canteen_2", "杭电下沙校区-第二食堂", 66, 28, "生活", 120.344930, 30.309704),
    ("dorm_1", "杭州电子科技大学下沙校区学生生活区", 15, 32, "宿舍", 120.339575, 30.309976),
    ("dorm_2", "杭电下沙校区-学生生活区二区", 80, 22, "宿舍", 120.346400, 30.309296),
    ("dorm_3", "杭电下沙校区-研究生宿舍区", 84, 34, "宿舍", 120.346820, 30.310112),
    ("gym", "杭电下沙校区-体育馆", 36, 20, "运动", 120.341780, 30.309160),
    ("playground", "杭电下沙校区-操场", 50, 16, "运动", 120.343250, 30.308888),
    ("express_station", "杭电下沙校区-快递站", 20, 22, "生活", 120.340100, 30.309296),
    ("hospital", "杭电下沙校区-校医院", 82, 42, "生活", 120.346610, 30.310656),
    ("admin_building", "杭电下沙校区-行政楼", 42, 84, "行政", 120.342410, 30.313512),
    ("lake_square", "杭电下沙校区-湖边广场", 48, 41, "景观", 120.343040, 30.310588),
    ("student_center", "杭电下沙校区-学生活动中心", 32, 58, "活动", 120.341360, 30.311744),
    ("innovation_center", "杭电下沙校区-创新创业中心", 72, 84, "学习", 120.345560, 30.313512),
    ("metro_station", "文泽路地铁站-杭电出入口", 5, 5, "交通", 120.338525, 30.308140),
    ("lecture_hall", "杭电下沙校区-学术报告厅", 58, 62, "学习", 120.344090, 30.312016),
    ("sports_field_gate", "杭电下沙校区-体育场入口", 44, 22, "运动", 120.342620, 30.309296),
]


DEFAULT_EDGES = [
    ("metro_station", "south_gate", 90, "校门通道", 0.55, 1.50, 1.00, 1.30, 0.55, 0.35),
    ("south_gate", "express_station", 180, "校门通道", 0.50, 1.35, 1.15, 1.20, 0.55, 0.45),
    ("south_gate", "gym", 260, "校门通道", 0.38, 1.15, 0.95, 1.00, 0.55, 0.55),
    ("south_gate", "dorm_1", 260, "宿舍区道路", 0.48, 1.35, 1.10, 1.05, 0.50, 0.45),
    ("express_station", "dorm_1", 120, "宿舍区道路", 0.62, 1.25, 1.40, 1.20, 0.55, 0.35),
    ("express_station", "canteen_1", 160, "生活区道路", 0.58, 1.15, 1.45, 1.10, 0.50, 0.42),
    ("express_station", "gym", 180, "运动区道路", 0.35, 1.05, 0.90, 1.00, 0.45, 0.55),
    ("dorm_1", "canteen_1", 180, "食堂周边", 0.70, 1.20, 1.80, 1.25, 0.50, 0.40),
    ("canteen_1", "student_center", 190, "校园主干道", 0.58, 1.25, 1.55, 1.20, 0.55, 0.55),
    ("canteen_1", "lake_square", 250, "湖边道路", 0.36, 1.00, 1.10, 1.10, 0.45, 0.88),
    ("canteen_1", "west_gate", 240, "校门通道", 0.45, 1.20, 1.10, 1.20, 0.55, 0.45),
    ("west_gate", "student_center", 260, "校园主干道", 0.44, 1.15, 0.95, 1.05, 0.50, 0.52),
    ("student_center", "library", 180, "教学区道路", 0.54, 1.30, 1.05, 1.45, 0.55, 0.68),
    ("student_center", "teaching_1", 190, "教学区道路", 0.63, 1.65, 1.00, 1.35, 0.55, 0.50),
    ("student_center", "teaching_3", 240, "教学区道路", 0.60, 1.55, 0.95, 1.35, 0.55, 0.52),
    ("library", "teaching_1", 190, "教学区道路", 0.62, 1.60, 0.95, 1.55, 0.55, 0.58),
    ("library", "teaching_2", 180, "教学区道路", 0.60, 1.55, 0.95, 1.55, 0.55, 0.60),
    ("library", "lecture_hall", 130, "教学区道路", 0.50, 1.25, 0.90, 1.35, 0.50, 0.65),
    ("library", "lake_square", 170, "湖边道路", 0.38, 1.00, 0.95, 1.25, 0.45, 0.94),
    ("teaching_1", "teaching_3", 120, "教学区道路", 0.58, 1.55, 0.90, 1.30, 0.50, 0.52),
    ("teaching_3", "teaching_2", 160, "教学区道路", 0.59, 1.55, 0.90, 1.35, 0.50, 0.52),
    ("teaching_3", "admin_building", 120, "校园主干道", 0.45, 1.25, 0.90, 1.05, 0.50, 0.50),
    ("admin_building", "north_gate", 180, "校门通道", 0.50, 1.45, 0.95, 1.25, 0.55, 0.46),
    ("teaching_2", "lecture_hall", 150, "教学区道路", 0.55, 1.45, 0.90, 1.35, 0.50, 0.58),
    ("lecture_hall", "lab_building", 160, "教学区道路", 0.48, 1.25, 0.90, 1.15, 0.50, 0.58),
    ("teaching_2", "lab_building", 200, "教学区道路", 0.52, 1.35, 0.90, 1.20, 0.50, 0.55),
    ("lab_building", "innovation_center", 220, "教学区道路", 0.42, 1.20, 0.85, 1.10, 0.50, 0.60),
    ("innovation_center", "north_gate", 280, "校园主干道", 0.38, 1.15, 0.85, 1.00, 0.50, 0.62),
    ("lab_building", "electronics_building", 140, "教学区道路", 0.48, 1.30, 0.90, 1.10, 0.50, 0.55),
    ("electronics_building", "automation_college", 120, "教学区道路", 0.50, 1.35, 0.90, 1.10, 0.50, 0.54),
    ("electronics_building", "info_building", 110, "教学区道路", 0.48, 1.30, 0.90, 1.10, 0.50, 0.54),
    ("info_building", "automation_college", 170, "校园主干道", 0.46, 1.20, 0.95, 1.05, 0.50, 0.58),
    ("automation_college", "hospital", 150, "校园主干道", 0.44, 1.10, 0.95, 1.00, 0.50, 0.50),
    ("hospital", "east_gate", 130, "校门通道", 0.48, 1.20, 0.95, 1.25, 0.55, 0.42),
    ("hospital", "dorm_3", 120, "宿舍区道路", 0.50, 1.15, 1.10, 1.15, 0.50, 0.45),
    ("dorm_3", "dorm_2", 150, "宿舍区道路", 0.56, 1.25, 1.15, 1.20, 0.50, 0.42),
    ("dorm_2", "canteen_2", 160, "食堂周边", 0.70, 1.10, 1.80, 1.20, 0.50, 0.38),
    ("canteen_2", "hospital", 190, "食堂周边", 0.64, 1.05, 1.65, 1.15, 0.50, 0.40),
    ("canteen_2", "info_building", 230, "校园主干道", 0.48, 1.20, 1.20, 1.05, 0.50, 0.55),
    ("canteen_2", "playground", 220, "运动区道路", 0.38, 1.00, 1.10, 1.05, 0.45, 0.62),
    ("playground", "sports_field_gate", 80, "运动区道路", 0.30, 0.90, 0.85, 0.95, 0.45, 0.68),
    ("sports_field_gate", "gym", 120, "运动区道路", 0.32, 0.95, 0.85, 1.00, 0.45, 0.66),
    ("gym", "playground", 170, "运动区道路", 0.34, 0.95, 0.85, 1.00, 0.45, 0.65),
    ("playground", "lake_square", 260, "林荫道", 0.32, 0.95, 0.85, 1.00, 0.45, 0.86),
    ("lake_square", "info_building", 160, "林荫道", 0.34, 0.95, 0.90, 1.05, 0.45, 0.84),
    ("lake_square", "electronics_building", 210, "湖边道路", 0.34, 0.95, 0.90, 1.05, 0.45, 0.90),
    ("lake_square", "lecture_hall", 190, "湖边道路", 0.36, 0.95, 0.90, 1.20, 0.45, 0.91),
    ("dorm_1", "gym", 230, "宿舍区道路", 0.42, 1.15, 1.00, 1.05, 0.50, 0.52),
    ("dorm_1", "west_gate", 210, "宿舍区道路", 0.42, 1.10, 1.00, 1.00, 0.50, 0.46),
    ("dorm_2", "east_gate", 270, "校门通道", 0.46, 1.20, 0.95, 1.25, 0.55, 0.44),
    ("automation_college", "east_gate", 210, "校门通道", 0.44, 1.20, 0.90, 1.20, 0.55, 0.45),
    ("innovation_center", "teaching_2", 210, "教学区道路", 0.44, 1.20, 0.85, 1.15, 0.50, 0.60),
    ("admin_building", "innovation_center", 300, "校园主干道", 0.36, 1.00, 0.85, 1.00, 0.50, 0.62),
]

def get_project_root() -> Path:
    """返回项目根目录。"""
    return Path(__file__).resolve().parents[1]


def ensure_default_data(data_dir: Path) -> None:
    """当 CSV 缺失时生成默认杭电校园模拟数据。"""
    data_dir.mkdir(parents=True, exist_ok=True)
    locations_path = data_dir / "locations.csv"
    edges_path = data_dir / "edges.csv"
    if not locations_path.exists():
        pd.DataFrame(DEFAULT_LOCATIONS, columns=LOCATION_COLUMNS).to_csv(locations_path, index=False, encoding="utf-8-sig")
    if not edges_path.exists():
        pd.DataFrame(DEFAULT_EDGES, columns=EDGE_COLUMNS).to_csv(edges_path, index=False, encoding="utf-8-sig")


def _validate_columns(df: pd.DataFrame, required_columns: list[str], file_name: str) -> None:
    missing = [column for column in required_columns if column not in df.columns]
    if missing:
        raise ValueError(f"{file_name} 缺少字段: {', '.join(missing)}")


def load_locations(data_dir: Path | None = None) -> pd.DataFrame:
    """读取地点数据，并校验地点 id 唯一。"""
    data_path = data_dir or get_project_root() / "data"
    ensure_default_data(data_path)
    locations = pd.read_csv(data_path / "locations.csv")
    _validate_columns(locations, LOCATION_COLUMNS, "locations.csv")
    if locations["id"].duplicated().any():
        duplicated = locations.loc[locations["id"].duplicated(), "id"].tolist()
        raise ValueError(f"locations.csv 存在重复地点 id: {duplicated}")
    return locations


def load_edges(data_dir: Path | None = None) -> pd.DataFrame:
    """读取道路数据，并校验道路引用的地点存在。"""
    data_path = data_dir or get_project_root() / "data"
    ensure_default_data(data_path)
    locations = pd.read_csv(data_path / "locations.csv")
    edges = pd.read_csv(data_path / "edges.csv")
    _validate_columns(edges, EDGE_COLUMNS, "edges.csv")
    location_ids = set(locations["id"])
    referenced_ids = set(edges["from_id"]) | set(edges["to_id"])
    missing_ids = sorted(referenced_ids - location_ids)
    if missing_ids:
        raise ValueError(f"edges.csv 引用了不存在的地点 id: {missing_ids}")
    return edges
