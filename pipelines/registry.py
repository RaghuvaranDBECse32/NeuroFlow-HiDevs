"""Load named pipeline configurations from YAML."""
from pathlib import Path
import yaml


def load_registry(path: str | Path = "configs/pipelines.yaml") -> dict:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    pipelines = data.get("pipelines")
    if not isinstance(pipelines, dict) or not pipelines:
        raise ValueError("pipeline registry must define a non-empty pipelines mapping")
    for name, config in pipelines.items():
        if not isinstance(name, str) or not isinstance(config, dict):
            raise ValueError("pipeline names and configurations must be mappings")
    return pipelines
