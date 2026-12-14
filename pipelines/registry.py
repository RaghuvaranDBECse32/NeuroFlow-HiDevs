"""Load named pipeline configurations from YAML."""
from pathlib import Path
import yaml


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def load_registry(path: str | Path = "configs/pipelines.yaml") -> dict:
    config_path = Path(path)
    if not config_path.is_absolute():
        config_path = REPOSITORY_ROOT / config_path
    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    pipelines = data.get("pipelines")
    if not isinstance(pipelines, dict) or not pipelines:
        raise ValueError("pipeline registry must define a non-empty pipelines mapping")
    for name, config in pipelines.items():
        if not isinstance(name, str) or not isinstance(config, dict):
            raise ValueError("pipeline names and configurations must be mappings")
    return pipelines
