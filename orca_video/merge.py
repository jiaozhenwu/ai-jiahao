"""视频拼接：统一分辨率、帧率与音轨后无损拼接为成片。"""

import subprocess
from pathlib import Path


def normalize(src: Path, dst: Path, width: int, height: int, fps: int) -> None:
    """缩放补边到目标尺寸，并补一条静音音轨保证各段可直接 concat。"""
    vf = (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
          f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(src),
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", vf, "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-shortest", str(dst),
    ], check=True)


def merge(clips: list[Path], output: Path, width: int = 1080, height: int = 1920,
          fps: int = 30) -> Path:
    """依次规范化所有片段后拼接输出。"""
    work = output.parent / ".norm"
    work.mkdir(parents=True, exist_ok=True)
    normalized = []
    for idx, clip in enumerate(clips, 1):
        dst = work / f"norm_{idx}.mp4"
        normalize(clip, dst, width, height, fps)
        normalized.append(dst)
    list_file = work / "concat_list.txt"
    list_file.write_text("\n".join(f"file '{p.resolve()}'" for p in normalized), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
                    "-c", "copy", str(output)], check=True)
    return output
