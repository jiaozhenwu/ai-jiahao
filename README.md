# ai-jiahao · 分镜提示词生成视频并拼接

按分镜 JSON 逐段调用火山方舟 Seedance 图生视频，下载后统一为 1080x1920 / 30fps 并拼接成片。
仓库只放代码；提示词、素材和产物放在 `workspace/`、`output/` 下（已加入 `.gitignore`）。

## 安装

```bash
command -v ffmpeg >/dev/null || (sudo apt update && sudo apt install -y ffmpeg)
pip install -r requirements.txt
cp config.example.toml config.toml   # 填写 [ark].api_key 等配置，config.toml 不入库
```

也可用 `-c 路径` 指定其他配置文件，例如 `python3 -m orca_video -c my.toml generate ...`。

## 分镜文件格式（workspace/storyboard.json）

```json
{
  "ratio": "9:16",
  "resolution": "1080p",
  "output": "final.mp4",
  "segments": [
    {"title": "段落名", "duration": 10, "images": ["assets/a.png"], "prompt": "……"}
  ]
}
```

`images` 路径相对分镜文件所在目录；多张图片时作为参考图传入。

## 使用

```bash
python3 -m orca_video generate workspace/storyboard.json --out output   # 生成 + 拼接
python3 -m orca_video merge part1.mp4 part2.mp4 part3.mp4 -o output/final.mp4  # 仅拼接
```

已生成的片段会自动跳过（断点续跑），加 `--force` 重新生成。
