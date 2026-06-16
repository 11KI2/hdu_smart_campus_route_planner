from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class AMapConfig:
    """高德地图配置，支持从环境变量或 Streamlit secrets 风格映射读取。"""

    web_service_key: str = ""
    js_api_key: str = ""
    security_js_code: str = ""

    @classmethod
    def from_mapping(cls, values: Mapping | None) -> "AMapConfig":
        values = values or {}
        return cls(
            web_service_key=str(values.get("AMAP_WEB_SERVICE_KEY", "") or ""),
            js_api_key=str(values.get("AMAP_JS_API_KEY", "") or ""),
            security_js_code=str(values.get("AMAP_SECURITY_JSCODE", "") or ""),
        )

    @classmethod
    def from_environment(cls) -> "AMapConfig":
        return cls.from_mapping(os.environ)

    @property
    def has_web_service_key(self) -> bool:
        return bool(self.web_service_key.strip())

    @property
    def has_js_map_keys(self) -> bool:
        return bool(self.js_api_key.strip() and self.security_js_code.strip())

    def missing_keys(self) -> list[str]:
        missing = []
        if not self.web_service_key.strip():
            missing.append("AMAP_WEB_SERVICE_KEY")
        if not self.js_api_key.strip():
            missing.append("AMAP_JS_API_KEY")
        if not self.security_js_code.strip():
            missing.append("AMAP_SECURITY_JSCODE")
        return missing
