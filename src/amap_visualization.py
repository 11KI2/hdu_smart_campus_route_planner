from __future__ import annotations

import html
import json
from string import Template

from src.amap_config import AMapConfig


def create_amap_html(
    config: AMapConfig,
    locations: list[dict],
    route_points: list[dict] | None = None,
    start_id: str | None = None,
    end_id: str | None = None,
    time_period: str = "上午平峰",
    time_factor: float = 1.0,
    selected_mode: str = "推荐路线",
    travel_mode: str = "步行",
) -> str:
    """生成可嵌入 Streamlit 的高德 JS API 地图 HTML。"""
    if not config.has_js_map_keys:
        missing = ", ".join(config.missing_keys())
        return (
            "<div style='height:520px;padding:24px;border:1px solid #dbe3ef;border-radius:8px;"
            "background:#f8fafc;color:#111827;font-family:sans-serif'>"
            "<h3>尚未配置高德地图 JS API</h3>"
            f"<p>缺少：{html.escape(missing)}</p>"
            "<p>配置后这里会显示真实高德地图底图、路线规划和杭州天气提醒。</p>"
            "</div>"
        )

    markers = []
    for item in locations:
        role = "normal"
        if item["id"] == start_id:
            role = "start"
        elif item["id"] == end_id:
            role = "end"
        markers.append({**item, "role": role})

    center = next((item for item in markers if item["id"] == start_id), markers[0])
    template = Template(
        r"""
<div style="width:100%;font-family:Inter,Arial,'Microsoft YaHei',sans-serif;color:#111827;">
  <div style="position:relative;width:100%;height:620px;border-radius:8px;overflow:hidden;">
    <div id="amap-container" style="width:100%;height:620px;"></div>
    <div id="route-status" style="position:absolute;left:12px;top:12px;z-index:999;
      background:rgba(255,255,255,.94);border:1px solid #dbe3ef;border-radius:6px;
      padding:8px 10px;color:#111827;font-size:13px;box-shadow:0 2px 10px rgba(15,23,42,.12);">
      等待路线规划
    </div>
  </div>
  <div id="weather-panel" style="margin-top:14px;border:1px solid #dbe3ef;border-radius:8px;padding:14px 16px;background:#f8fafc;"></div>
  <div id="location-intros" style="margin-top:12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;"></div>
  <div id="route-summary" style="margin-top:12px;border:1px solid #dbe3ef;border-radius:8px;padding:14px 16px;background:#ffffff;"></div>
</div>
<script>
  window._AMapSecurityConfig = {
    securityJsCode: "$security_js_code"
  };
</script>
<script src="https://webapi.amap.com/maps?v=2.0&key=$js_api_key&plugin=AMap.Walking,AMap.Riding,AMap.PlaceSearch,AMap.Scale,AMap.ToolBar,AMap.Weather"></script>
<script>
  const markers = $marker_json;
  const routePoints = $route_points_json;
  const startId = $start_id_json;
  const endId = $end_id_json;
  const timePeriod = $time_period_json;
  const timeFactor = Number($time_factor_json);
  const selectedMode = $selected_mode_json;
  const travelMode = $travel_mode_json;
  const roleStyles = {
    start: { color: "#16A34A", label: "起" },
    end: { color: "#DC2626", label: "终" },
    normal: { color: "#2563EB", label: "" }
  };

  const map = new AMap.Map("amap-container", {
    zoom: 16,
    center: [$center_lng, $center_lat],
    viewMode: "2D"
  });
  const statusBox = document.getElementById("route-status");
  const weatherBox = document.getElementById("weather-panel");
  const summaryBox = document.getElementById("route-summary");
  const introBox = document.getElementById("location-intros");

  try {
    map.addControl(new AMap.Scale());
    map.addControl(new AMap.ToolBar({ position: "RT" }));
  } catch (error) {
    statusBox.innerText = "高德控件插件加载失败，请检查 JS API Key 绑定服务";
    console.error("AMap control plugin failed", error);
  }
  if (!AMap.Walking || !AMap.Riding || !AMap.PlaceSearch) {
    statusBox.innerText = "高德路线插件未加载，请检查 Key 的 Web端 JS API 服务";
    throw new Error("AMap route plugins are not loaded");
  }

  const placeSearch = new AMap.PlaceSearch({
    city: "杭州",
    citylimit: false,
    pageSize: 1
  });

  const escapeHtml = (value) => String(value || "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  }[char]));
  const formatDistance = (meters) => meters >= 1000 ? (meters / 1000).toFixed(2) + " km" : Math.round(meters) + " m";
  const formatTime = (seconds) => {
    const minutes = seconds / 60;
    if (minutes < 60) {
      return minutes.toFixed(1) + " 分钟";
    }
    return Math.floor(minutes / 60) + " 小时 " + Math.round(minutes % 60) + " 分钟";
  };
  const normalizePoint = (point) => {
    if (point && typeof point.getLng === "function") {
      return point;
    }
    if (Array.isArray(point)) {
      return new AMap.LngLat(Number(point[0]), Number(point[1]));
    }
    return new AMap.LngLat(Number(point.lng), Number(point.lat));
  };
  const samePoint = (a, b) => (
    a && b && Math.abs(a.getLng() - b.getLng()) < 0.000001 && Math.abs(a.getLat() - b.getLat()) < 0.000001
  );
  const appendPathPoint = (path, point) => {
    point = normalizePoint(point);
    const lastPoint = path[path.length - 1];
    if (path.length === 0 || !samePoint(lastPoint, point)) {
      path.push(point);
    }
  };

  const selectedItems = routePoints.map((item, index, items) => ({
    ...item,
    role: index === 0 ? "start" : (index === items.length - 1 ? "end" : "normal")
  }));

  const resolveRoutePoint = (item) => new Promise((resolve, reject) => {
    const keyword = item.amapName || item.name;
    if (!keyword) {
      reject(new Error("地点缺少高德官方名称，无法规划路线。"));
      return;
    }
    placeSearch.search(keyword, (status, result) => {
      const pois = result && result.poiList && result.poiList.pois ? result.poiList.pois : [];
      if (status === "complete" && pois.length > 0 && pois[0].location) {
        resolve({ ...item, position: pois[0].location, resolvedBy: "amapPoi", poiName: pois[0].name });
      } else {
        console.warn("AMap.PlaceSearch failed", keyword, status, result);
        reject(new Error("高德无法匹配地点 “" + keyword + "”，请检查地点官方名称。"));
      }
    });
  });

  const planRoute = (fromItem, toItem) => new Promise((resolve) => {
    const ServiceClass = travelMode === "骑行" ? AMap.Riding : AMap.Walking;
    const service = new ServiceClass({ hideMarkers: true });
    service.search(fromItem.position, toItem.position, (status, result) => {
      if (status === "complete" && result.routes && result.routes.length > 0) {
        const route = result.routes[0];
        const steps = route.steps || route.rides || [];
        const path = [];
        steps.forEach((step) => {
          (step.path || []).forEach((point) => appendPathPoint(path, point));
        });
        const stepDistance = steps.reduce((sum, step) => sum + Number(step.distance || 0), 0);
        const stepDuration = steps.reduce((sum, step) => sum + Number(step.time || step.duration || 0), 0);
        if (path.length > 1) {
          resolve({
            ok: true,
            path,
            distance: Number(route.distance || stepDistance || 0),
            duration: Number(route.time || route.duration || stepDuration || 0)
          });
        } else {
          resolve({ ok: false, path: [], distance: Number.POSITIVE_INFINITY, duration: Number.POSITIVE_INFINITY, message: "empty_path" });
        }
      } else {
        console.warn("AMap route failed", travelMode, status, result);
        resolve({
          ok: false,
          path: [],
          distance: Number.POSITIVE_INFINITY,
          duration: Number.POSITIVE_INFINITY,
          message: result && result.info ? result.info : String(status || "no_data")
        });
      }
    });
  });

  const weatherAdvice = (live) => {
    const weather = String((live && live.weather) || "");
    const temp = Number(live && live.temperature);
    const humidity = Number(live && live.humidity);
    const windPower = String((live && live.windPower) || "");
    const tips = [];
    if (/雨|雪|雷|阵雨|暴雨/.test(weather)) {
      tips.push(travelMode === "骑行" ? "今天路面可能湿滑，骑行请放慢速度，带好雨具。" : "今天可能有降水，建议带伞，路上注意地面湿滑。");
    }
    if (/雾|霾/.test(weather)) {
      tips.push("能见度可能不太好，过路口和骑行时都要多观察周围。");
    }
    if (!Number.isNaN(temp) && temp >= 32) {
      tips.push("气温偏高，建议带水，尽量避开长时间暴晒。");
    } else if (!Number.isNaN(temp) && temp <= 5) {
      tips.push("气温偏低，出门多穿一点，骑行时注意手部保暖。");
    }
    if (!Number.isNaN(humidity) && humidity >= 85) {
      tips.push("湿度较高，体感可能闷一些，通勤时间可以稍微放宽。");
    }
    if (/[4-9]/.test(windPower)) {
      tips.push("风力偏明显，骑行和过桥、开阔路段时注意稳定。");
    }
    if (tips.length === 0) {
      tips.push("当前天气对校园通勤影响不大，按正常节奏出发即可。");
    }
    return tips.join(" ");
  };

  const renderWeather = () => {
    if (!AMap.Weather) {
      weatherBox.innerHTML = '<span style="color:#64748b;">天气插件加载中，如一直不显示请检查高德 Key 服务配置。</span>';
      return;
    }
    const weather = new AMap.Weather();
    weather.getLive("杭州市", (liveErr, liveData) => {
      weather.getForecast("杭州市", (forecastErr, forecastData) => {
        if (liveErr || !liveData) {
          weatherBox.innerHTML = '<span style="color:#b91c1c;">天气获取失败，请检查高德天气服务是否可用。</span>';
          return;
        }
        const forecasts = forecastData && forecastData.forecasts ? forecastData.forecasts.slice(0, 3) : [];
        const forecastHtml = forecasts.map((item) =>
          '<div style="font-size:13px;color:#334155;">' +
          escapeHtml(item.date || "") + "：" + escapeHtml(item.dayWeather || "") +
          "，" + escapeHtml(item.nightTemp || "") + "-" + escapeHtml(item.dayTemp || "") + "℃" +
          '</div>'
        ).join("");
        weatherBox.innerHTML =
          '<div style="font-weight:700;margin-bottom:8px;">杭州天气与出行提醒</div>' +
          '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-bottom:10px;">' +
          '<div><div style="font-size:12px;color:#64748b;">当前天气</div><div style="font-size:18px;font-weight:700;">' + escapeHtml(liveData.weather) + '</div></div>' +
          '<div><div style="font-size:12px;color:#64748b;">气温</div><div style="font-size:18px;font-weight:700;">' + escapeHtml(liveData.temperature) + '℃</div></div>' +
          '<div><div style="font-size:12px;color:#64748b;">风力</div><div style="font-size:18px;font-weight:700;">' + escapeHtml(liveData.windDirection) + '风 ' + escapeHtml(liveData.windPower) + '级</div></div>' +
          '<div><div style="font-size:12px;color:#64748b;">湿度</div><div style="font-size:18px;font-weight:700;">' + escapeHtml(liveData.humidity) + '%</div></div>' +
          '</div>' +
          '<div style="font-size:14px;line-height:1.7;color:#0f172a;margin-bottom:8px;">' + escapeHtml(weatherAdvice(liveData)) + '</div>' +
          forecastHtml +
          '<div style="font-size:12px;color:#64748b;margin-top:8px;">发布时间：' + escapeHtml(liveData.reportTime || "") + '</div>';
      });
    });
  };

  const drawSelectedMarker = (item, index, total) => {
    const role = index === 0 ? "start" : (index === total - 1 ? "end" : "normal");
    const style = roleStyles[role];
    const content = '<div style="background:' + style.color + ';color:white;border-radius:16px;min-width:24px;height:24px;line-height:24px;text-align:center;padding:0 6px;box-shadow:0 2px 8px rgba(15,23,42,.24);font-size:12px;font-weight:700;">' + style.label + '</div>';
    const marker = new AMap.Marker({
      position: item.position,
      title: item.name,
      content: content,
      offset: new AMap.Pixel(-12, -24)
    });
    marker.setMap(map);
    marker.on("click", () => {
      const position = marker.getPosition();
      new AMap.InfoWindow({
        content: "<strong>" + escapeHtml(item.name) + "</strong><br/>高德匹配：" + escapeHtml(item.poiName || "高德官方地点") + "<br/>经纬度：" + position.getLng().toFixed(6) + ", " + position.getLat().toFixed(6),
        offset: new AMap.Pixel(0, -24)
      }).open(map, marker.getPosition());
    });
    return marker;
  };

  const renderSummary = (orderedItems, totals) => {
    const adjustedDuration = totals.duration * timeFactor;
    const orderedNames = orderedItems.map((item) => escapeHtml(item.name)).join(" → ");
    summaryBox.innerHTML =
      '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:12px;">' +
      '<div><div style="color:#64748b;font-size:12px;">高德' + escapeHtml(travelMode) + '距离</div><div style="font-size:22px;font-weight:700;">' + formatDistance(totals.distance) + '</div></div>' +
      '<div><div style="color:#64748b;font-size:12px;">高德基础时间</div><div style="font-size:22px;font-weight:700;">' + formatTime(totals.duration) + '</div></div>' +
      '<div><div style="color:#64748b;font-size:12px;">' + escapeHtml(timePeriod) + '修正时间</div><div style="font-size:22px;font-weight:700;">' + formatTime(adjustedDuration) + '</div></div>' +
      '<div><div style="color:#64748b;font-size:12px;">出行方式</div><div style="font-size:22px;font-weight:700;">' + escapeHtml(travelMode) + '</div></div>' +
      '</div>' +
      '<div style="font-size:14px;line-height:1.7;"><strong>' + escapeHtml(selectedMode) + '</strong><br/>' +
      '路线顺序：' + orderedNames +
      '<br/><span style="color:#64748b;">时段系数：' + timeFactor.toFixed(2) + '，用于把高德基础时间修正成更贴近校园人流的预计时间。</span></div>';
  };

  const renderIntroductions = (orderedItems) => {
    if (orderedItems.length === 0) {
      introBox.innerHTML = "";
      return;
    }
    introBox.innerHTML = '<div style="grid-column:1/-1;font-weight:700;font-size:16px;margin-top:2px;">地点介绍</div>' +
      orderedItems.map((item) => {
      return '<div style="border:1px solid #dbe3ef;border-radius:8px;padding:12px;background:#fff;">' +
        '<div style="font-weight:700;margin-bottom:6px;">' + escapeHtml(item.name) + '</div>' +
        '<div style="font-size:13px;line-height:1.6;color:#334155;">' + escapeHtml(item.intro || "这是校园里的常用地点，可以作为认识校区道路和建筑分布的参照。") + '</div>' +
        '</div>';
    }).join("");
  };

  const drawRoute = async () => {
    renderWeather();
    if (selectedItems.length === 0) {
      statusBox.innerText = "未开始路线规划：请选择起点和终点后点击开始规划路线";
      summaryBox.innerHTML = '<span style="color:#64748b;">选择起点、终点、出行方式和时段后，点击开始规划路线。</span>';
      return;
    }
    if (selectedItems.length !== 2) {
      throw new Error("当前版本只支持起点到终点路线规划。");
    }
    renderIntroductions(selectedItems);
    statusBox.innerText = "正在匹配高德官方地点";
    const resolvedItems = await Promise.all(selectedItems.map(resolveRoutePoint));
    statusBox.innerText = "正在计算高德" + travelMode + "路线";
    const route = await planRoute(resolvedItems[0], resolvedItems[1]);
    if (!route || !route.ok) {
      throw new Error("高德无法规划 “" + resolvedItems[0].name + "” 到 “" + resolvedItems[1].name + "” 的" + travelMode + "路线，请更换地点或出行方式。");
    }

    resolvedItems.forEach((item, index) => drawSelectedMarker(item, index, resolvedItems.length));
    const routeLine = new AMap.Polyline({
      path: route.path,
      strokeColor: travelMode === "骑行" ? "#0D9488" : "#2563EB",
      strokeWeight: 7,
      strokeOpacity: 0.92,
      lineJoin: "round",
      lineCap: "round"
    });
    map.add(routeLine);
    map.setFitView([routeLine]);
    renderSummary(resolvedItems, route);
    renderIntroductions(resolvedItems);
    statusBox.innerText = "已绘制高德" + travelMode + "路线";
  };

  drawRoute().catch((error) => {
    console.error("Route rendering failed", error);
    statusBox.innerText = "路线规划失败，请检查地点名称或高德 Key 配置";
    summaryBox.innerHTML = '<span style="color:#b91c1c;">路线规划失败：' + escapeHtml(error.message || error) + '</span>';
  });
</script>
"""
    )
    return template.safe_substitute(
        security_js_code=html.escape(config.security_js_code),
        js_api_key=html.escape(config.js_api_key),
        marker_json=json.dumps(markers, ensure_ascii=False),
        route_points_json=json.dumps(route_points or [], ensure_ascii=False),
        start_id_json=json.dumps(start_id, ensure_ascii=False),
        end_id_json=json.dumps(end_id, ensure_ascii=False),
        time_period_json=json.dumps(time_period, ensure_ascii=False),
        time_factor_json=json.dumps(float(time_factor), ensure_ascii=False),
        selected_mode_json=json.dumps(selected_mode, ensure_ascii=False),
        travel_mode_json=json.dumps(travel_mode, ensure_ascii=False),
        center_lng=float(center["lng"]),
        center_lat=float(center["lat"]),
    )
