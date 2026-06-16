# HDU Smart Campus Route Planner

杭州电子科技大学校园智慧通勤与路线推荐系统

## 项目简介

本项目是“Python 与算法设计实验”的课程大作业，面向杭州电子科技大学下沙校区学生的日常校园通勤场景。系统支持起点、终点和多个途径点，能进行途径点顺序优化，并提供路线统计、候选路线对比和地图可视化。

新版项目支持两种地图模式：

- **高德真实地图**：配置高德 Key 后，使用高德 JS API 显示真实地图底图，并调用高德 Web 服务步行路径规划。
- **本地模拟地图**：没有 Key 或网络不可用时，继续使用本地 CSV + NetworkX 算法兜底，保证课程答辩可运行。

## 功能特点

- 以杭州电子科技大学下沙校区为背景。
- 地点数据包含二维模拟坐标 `x/y` 和真实经纬度 `lng/lat`。
- 支持高德真实地图底图与真实步行路径规划。
- 支持无 Key 时本地算法兜底。
- 支持起点、终点和多个途径点。
- 支持途径点访问顺序自动优化。
- 同时生成最短距离、最快到达、避开拥堵、综合推荐四类本地候选路线。
- 支持早八高峰、午饭高峰、晚自习高峰等动态拥挤度建模。
- 适合本地运行和 Streamlit Community Cloud 部署。

## 技术栈

- Python 3.10+
- Streamlit
- NetworkX
- Plotly
- pandas
- numpy
- 高德地图 JS API 2.0
- 高德 Web 服务步行路径规划 API

## 项目结构

```text
hdu_smart_campus_route_planner/
├── app.py
├── requirements.txt
├── README.md
├── DEPLOYMENT.md
├── .gitignore
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
├── data/
│   ├── locations.csv
│   └── edges.csv
├── src/
│   ├── amap_client.py
│   ├── amap_config.py
│   ├── amap_visualization.py
│   ├── cost_model.py
│   ├── data_loader.py
│   ├── graph_builder.py
│   ├── route_algorithms.py
│   ├── utils.py
│   ├── visualization.py
│   └── waypoint_optimizer.py
└── tests/
    ├── test_amap_integration.py
    └── test_core_behaviors.py
```

## 本地运行

安装依赖：

```bash
pip install -r requirements.txt
```

启动应用：

```bash
streamlit run app.py
```

没有高德 Key 时也可以运行，页面会提示缺少配置，并自动使用本地算法和模拟地图兜底。

## 高德 Key 配置

本地开发时，复制示例文件：

```bash
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
```

然后填写：

```toml
AMAP_WEB_SERVICE_KEY = "你的高德 Web 服务 Key"
AMAP_JS_API_KEY = "你的高德 JS API Key"
AMAP_SECURITY_JSCODE = "你的高德 JS API 安全密钥"
```

注意：`.streamlit/secrets.toml` 已被 `.gitignore` 忽略，不要上传到 GitHub。

## 如何申请高德 Key

1. 打开高德开放平台：https://lbs.amap.com/
2. 注册并登录开发者账号。
3. 进入“控制台”。
4. 创建一个应用，例如 `HDU Smart Campus Route Planner`。
5. 在应用下添加 **Web 服务** 类型 Key，用于 Python 调用步行路径规划接口。
6. 在应用下添加 **Web 端（JS API）** 类型 Key，用于页面加载高德真实地图。
7. 如果页面要求安全密钥，记录对应的 `securityJsCode`。
8. 将三个值填入 `.streamlit/secrets.toml` 或 Streamlit Cloud Secrets。

高德官方文档：

- Web 服务路径规划：https://lbs.amap.com/api/webservice/guide/api/direction
- JS API 安全密钥：https://lbs.amap.com/api/javascript-api-v2/guide/abc/jscode

## 核心算法说明

### 高德真实路线

配置 `AMAP_WEB_SERVICE_KEY` 后，系统会按访问顺序逐段调用高德步行路径规划接口：

```text
起点 -> 途径点1 -> 途径点2 -> ... -> 终点
```

每一段返回真实步行距离、预计时间、路线折线和导航指令，系统再拼接为完整路线。

### 本地候选路线

本地算法仍然保留，用于课程算法展示和高德 API 兜底：

- 地点是图节点。
- 道路是无向边。
- NetworkX Dijkstra 计算最优路径。
- 不同偏好模式使用不同权重。
- 途径点优化使用最近邻贪心 + 2-opt。

## 推荐测试用例

1. 起点：学生生活区一区；终点：第一教学楼；途径点：无；时段：早八高峰；模式：最快到达。
2. 起点：学生生活区一区；终点：第二教学楼；途径点：第一食堂、快递站、图书馆；时段：午饭高峰；模式：综合推荐；开启自动优化。
3. 起点：地铁/公交站；终点：自动化学院楼；途径点：图书馆、湖边广场；时段：晚自习高峰；模式：避开拥堵。
4. 起点：南门；终点：体育馆；途径点：第二食堂、操场；时段：夜间低峰；模式：最短距离。
5. 起点：学生生活区二区；终点：实验楼；途径点：校医院、信息工程楼；时段：上午平峰；模式：综合推荐。

## 说明

`data/locations.csv` 中的 `lng/lat` 是杭电下沙校区范围内的近似经纬度点。为了更贴合真实校园，可在拿到高德 Key 后使用高德坐标拾取器逐个校准。
