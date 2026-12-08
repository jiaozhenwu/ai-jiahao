"""命令行入口：读取分镜文件，生成各段视频并拼接成片。"""

import argparse
import json
from pathlib import Path

from .config import load_config
from .generator import ArkVideoGenerator
from .merge import merge


def load_storyboard(path: Path) -> dict:
    """读取分镜 JSON，素材路径相对分镜文件所在目录解析。"""
    data = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    for seg in data["segments"]:
        seg["images"] = [(base / p).resolve() for p in seg.get("images", [])]
        missing = [str(p) for p in seg["images"] if not p.exists()]
        if missing:
            raise SystemExit(f"素材不存在: {missing}")
    return data


def cmd_generate(args: argparse.Namespace) -> None:
    """逐段生成视频，已存在的片段默认跳过以支持断点续跑。"""
    cfg = load_config(args.config)
    video = cfg.get("video", {})
    board = load_storyboard(Path(args.storyboard))
    out_dir = Path(args.out or video.get("output_dir", "output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    gen = ArkVideoGenerator.from_config(cfg)
    clips = []
    for idx, seg in enumerate(board["segments"], 1):
        dest = out_dir / f"part{idx}.mp4"
        clips.append(dest)
        if dest.exists() and not args.force:
            print(f"[{idx}] 已存在，跳过 {dest}")
            continue
        total = len(board["segments"])
        print(f"[{idx}/{total}] 提交生成：{seg.get('title', '')}")
        task_id = gen.submit(seg["prompt"], seg["images"],
                             seg.get("duration", video.get("duration", 10)),
                             board.get("ratio", video.get("ratio", "9:16")),
                             board.get("resolution", video.get("resolution", "1080p")))
        print(f"  任务 ID {task_id}")
        gen.download(gen.wait(task_id, f"[{idx}/{total}]"), dest)
        print(f"[{idx}] 完成 {dest}")
    if not args.no_merge:
        final = merge(clips, out_dir / board.get("output", "final.mp4"), *_size(video))
        print(f"合成完成：{final}")


def _size(video: dict) -> tuple[int, int, int]:
    """取拼接统一的宽、高、帧率。"""
    return int(video.get("width", 1080)), int(video.get("height", 1920)), int(video.get("fps", 30))


def cmd_merge(args: argparse.Namespace) -> None:
    """仅拼接已有片段。"""
    video = load_config(args.config).get("video", {})
    final = merge([Path(c) for c in args.clips], Path(args.output), *_size(video))
    print(f"合成完成：{final}")


def main() -> None:
    """解析参数并分发子命令。"""
    parser = argparse.ArgumentParser(prog="orca_video", description="分镜提示词生成视频并拼接")
    parser.add_argument("-c", "--config", help="配置文件路径，默认项目根目录 config.toml")
    sub = parser.add_subparsers(required=True)

    g = sub.add_parser("generate", help="按分镜生成视频并拼接")
    g.add_argument("storyboard", help="分镜 JSON 路径")
    g.add_argument("--out", help="输出目录，默认取配置 [video].output_dir")
    g.add_argument("--force", action="store_true", help="重新生成已存在片段")
    g.add_argument("--no-merge", action="store_true", help="只生成不拼接")
    g.set_defaults(func=cmd_generate)

    m = sub.add_parser("merge", help="拼接已有片段")
    m.add_argument("clips", nargs="+")
    m.add_argument("-o", "--output", default="output/final.mp4")
    m.set_defaults(func=cmd_merge)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
