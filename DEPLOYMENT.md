# 部署说明

本文档说明如何把 HDU Smart Campus Route Planner 部署为可分享的 Streamlit 网页版。

## 1. 本地测试

安装依赖：

```bash
pip install -r requirements.txt
```

启动应用：

```bash
streamlit run app.py
```

检查内容：

- 页面标题是否正常显示。
- 地图模式是否可以在“高德真实地图”和“本地模拟地图”之间切换。
- 没有高德 Key 时，页面是否显示缺少配置并使用本地兜底。
- 起点、终点、途径点和路线模式是否可以正常选择。
- 点击“开始规划路线”后是否显示推荐路线、统计卡片和候选路线表。

## 2. 获取高德 Key

1. 访问高德开放平台：https://lbs.amap.com/
2. 注册并登录开发者账号。
3. 进入控制台，创建应用。
4. 在应用中添加 **Web 服务** Key，用于后端调用路径规划接口。
5. 在应用中添加 **Web 端（JS API）** Key，用于网页显示真实地图。
6. 记录 JS API 对应的安全密钥 `securityJsCode`。

需要保存三个配置：

```text
AMAP_WEB_SERVICE_KEY
AMAP_JS_API_KEY
AMAP_SECURITY_JSCODE
```

## 3. 本地配置 secrets

复制示例文件：

```bash
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
```

填写：

```toml
AMAP_WEB_SERVICE_KEY = "你的高德 Web 服务 Key"
AMAP_JS_API_KEY = "你的高德 JS API Key"
AMAP_SECURITY_JSCODE = "你的高德 JS API 安全密钥"
```

不要把 `.streamlit/secrets.toml` 上传到 GitHub。

## 4. 上传 GitHub

创建 GitHub 仓库并上传项目文件，确保仓库根目录包含：

- `app.py`
- `requirements.txt`
- `README.md`
- `DEPLOYMENT.md`
- `data/`
- `src/`
- `.streamlit/config.toml`
- `.streamlit/secrets.toml.example`

不要上传：

- `.streamlit/secrets.toml`
- `__pycache__/`
- `*.log`
- `*.pid`

## 5. Streamlit Community Cloud 部署

1. 登录 Streamlit Community Cloud。
2. 点击 New app。
3. 选择 GitHub 仓库。
4. Branch 选择主分支，例如 `main`。
5. Main file path 填写：

```text
app.py
```

6. 在 Advanced settings 或 App settings 中配置 Secrets：

```toml
AMAP_WEB_SERVICE_KEY = "你的高德 Web 服务 Key"
AMAP_JS_API_KEY = "你的高德 JS API Key"
AMAP_SECURITY_JSCODE = "你的高德 JS API 安全密钥"
```

7. 点击 Deploy。

## 6. 常见问题

### 没有 Key 能不能部署？

可以。页面会显示高德配置缺失提示，并使用本地模拟地图和 NetworkX 路线算法兜底。

### 高德地图不显示

检查：

- `AMAP_JS_API_KEY` 是否填写。
- `AMAP_SECURITY_JSCODE` 是否填写。
- JS API Key 类型是否是 Web 端。
- 浏览器控制台是否有高德 API 报错。

### 高德路线不显示

检查：

- `AMAP_WEB_SERVICE_KEY` 是否填写。
- Key 是否开通 Web 服务。
- 高德开放平台配额是否用尽。
- 起终点坐标是否在中国大陆有效范围内。

### 坐标不够准

当前 `data/locations.csv` 的 `lng/lat` 是校园范围内的近似点。可以使用高德开放平台坐标拾取器校准每个地点。
