from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from crypto_quant.common.config import load_yaml


@dataclass(frozen=True)
class FactorInstance:
    group_id: str
    group_name: str
    instance_id: str
    params: dict[str, Any]
    category: str
    formula: str
    status: str
    enabled: bool
    direction: str
    description: str
    intervals: list[str]
    tags: list[str]


def load_factor_registry(path: str = "config/factor.yaml") -> dict[str, Any]:
    return load_yaml(path)


def expand_factor_instances(config: dict[str, Any] | None = None, enabled_only: bool = True) -> list[FactorInstance]:
    cfg = config or load_factor_registry()
    instances: list[FactorInstance] = []
    for group in cfg.get("factor_groups", []):
        enabled = bool(group.get("enabled", True))
        if enabled_only and not enabled:
            continue
        params = group.get("params", {}) or {}
        n_values = params.get("N", [None])
        for n in n_values:
            if n is None:
                instance_id = str(group["id"])
                instance_params = {}
            else:
                instance_id = f"{group['id']}_{n}"
                instance_params = {"N": n}
            instances.append(
                FactorInstance(
                    group_id=str(group["id"]),
                    group_name=str(group.get("name", group["id"])),
                    instance_id=instance_id,
                    params=instance_params,
                    category=str(group.get("category", "未分类")),
                    formula=str(group.get("formula", "")),
                    status=str(group.get("status", "active")),
                    enabled=enabled,
                    direction=str(group.get("direction", "unknown")),
                    description=str(group.get("description", "")),
                    intervals=list(group.get("intervals", [])),
                    tags=list(group.get("tags", [])),
                )
            )
    return instances


def enabled_factor_columns(config: dict[str, Any] | None = None) -> list[str]:
    return [item.instance_id for item in expand_factor_instances(config, enabled_only=True)]


def factor_library_rows(config: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    cfg = config or load_factor_registry()
    rows = []
    for group in cfg.get("factor_groups", []):
        params = group.get("params", {}) or {}
        instances = expand_factor_instances({"factor_groups": [group]}, enabled_only=False)
        rows.append(
            {
                "因子ID": group.get("id"),
                "名称": group.get("name", group.get("id")),
                "分类": group.get("category", "未分类"),
                "公式": group.get("formula", ""),
                "参数": ", ".join(f"{k}={v}" for k, v in params.items()),
                "实例": ", ".join(i.instance_id for i in instances),
                "状态": group.get("status", "active"),
                "启用": bool(group.get("enabled", True)),
                "方向": group.get("direction", "unknown"),
                "说明": group.get("description", ""),
            }
        )
    return rows
