"""图生视频生成器：调用火山方舟 Seedance 异步任务接口，按分镜逐段生成视频片段。"""

import base64
import mimetypes
import time
from pathlib import Path

import requests

DEFAULT_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"


def image_to_data_url(path: Path) -> str:
    """把本地图片编码为 data URL，供接口直接引用素材。"""
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


class ArkVideoGenerator:
    """封装方舟视频生成任务的提交、轮询与下载。"""

    def __init__(self, api_key: str, model: str, base_url: str = DEFAULT_BASE_URL,
                 poll_interval: float = 10.0, timeout: float = 1800.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.poll_interval = poll_interval
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        })

    @classmethod
    def from_config(cls, cfg: dict) -> "ArkVideoGenerator":
        """从配置文件的 [ark] 段构建生成器。"""
        ark = cfg.get("ark", {})
        if not ark.get("api_key"):
            raise SystemExit("config.toml 中 [ark].api_key 未填写")
        return cls(
            api_key=ark["api_key"],
            model=ark.get("model", "doubao-seedance-1-0-lite-i2v-250428"),
            base_url=ark.get("base_url", DEFAULT_BASE_URL),
            poll_interval=float(ark.get("poll_interval", 10)),
            timeout=float(ark.get("timeout", 1800)),
        )

    def submit(self, prompt: str, images: list[Path], duration: int, ratio: str,
               resolution: str) -> str:
        """提交生成任务并返回任务 ID；多图时作为参考图传入。"""
        text = f"{prompt} --duration {duration} --ratio {ratio} --resolution {resolution}"
        content: list[dict] = [{"type": "text", "text": text}]
        for img in images:
            item = {"type": "image_url", "image_url": {"url": image_to_data_url(img)}}
            if len(images) > 1:
                item["role"] = "reference_image"
            content.append(item)
        resp = self.session.post(f"{self.base_url}/contents/generations/tasks",
                                 json={"model": self.model, "content": content}, timeout=120)
        if resp.status_code == 401:
            raise SystemExit("方舟鉴权失败(401)：请检查 config.toml 中 [ark].api_key 是否为火山方舟 Key")
        if not resp.ok:
            raise SystemExit(f"提交失败 HTTP {resp.status_code}：{resp.text[:500]}")
        return resp.json()["id"]

    def wait(self, task_id: str, label: str = "") -> str:
        """轮询任务直到成功，返回视频下载地址，并在同一行刷新状态与耗时。"""
        start = time.time()
        deadline = start + self.timeout
        while time.time() < deadline:
            resp = self.session.get(f"{self.base_url}/contents/generations/tasks/{task_id}",
                                    timeout=60)
            resp.raise_for_status()
            data = resp.json()
            status = data.get("status")
            elapsed = int(time.time() - start)
            print(f"\r  {label} 状态 {status:<10} 已等待 {elapsed // 60:02d}:{elapsed % 60:02d}",
                  end="", flush=True)
            if status == "succeeded":
                print()
                return data["content"]["video_url"]
            if status in ("failed", "cancelled", "expired"):
                print()
                raise RuntimeError(f"任务 {task_id} 状态 {status}: {data.get('error')}")
            time.sleep(self.poll_interval)
        raise TimeoutError(f"任务 {task_id} 超时")

    def download(self, url: str, dest: Path) -> None:
        """流式下载生成的视频到本地。"""
        with requests.get(url, stream=True, timeout=300) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("Content-Length", 0))
            done = 0
            with dest.open("wb") as fh:
                for chunk in resp.iter_content(1 << 20):
                    fh.write(chunk)
                    done += len(chunk)
                    pct = f"{done * 100 // total}%" if total else ""
                    print(f"\r  下载中 {done / 1e6:.1f} MB {pct}", end="", flush=True)
            print()
