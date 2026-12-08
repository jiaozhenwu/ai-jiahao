"""集中配置：从 config.toml 读取平台凭据、模型与输出参数。"""

import tomllib
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config.toml"


def load_config(path: str | Path | None = None) -> dict:
    """读取 TOML 配置文件，缺失时提示从示例复制。"""
    cfg_path = Path(path) if path else DEFAULT_PATH
    if not cfg_path.exists():
        raise SystemExit(f"配置文件不存在：{cfg_path}，请复制 config.example.toml 为 config.toml 并填写")
    with cfg_path.open("rb") as fh:
        return tomllib.load(fh)
