"""Điều khiển Chrome/Edge không giao diện qua Chrome DevTools Protocol.

Dùng chung cho các công cụ làm tài liệu: xuất sơ đồ HTML ra PNG, chụp giao diện web,
quay video demo. Chỉ cần thư viện `websockets` (đã có sẵn cùng uvicorn[standard]).
"""

import asyncio
import base64
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

BROWSER_CANDIDATES = [
    os.environ.get("TLU_CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    for path in BROWSER_CANDIDATES:
        if path and Path(path).is_file():
            return path
    raise FileNotFoundError("Không tìm thấy Chrome hoặc Edge. Đặt biến TLU_CHROME trỏ tới chrome.exe.")


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Browser:
    """Một tab Chrome không giao diện với kích thước khung nhìn cố định."""

    def __init__(self, width: int = 1440, height: int = 900, scale: float = 1.0):
        self.width, self.height, self.scale = width, height, scale
        self._next_id = 0
        self._pending: dict[int, asyncio.Future] = {}
        self._listeners: dict[str, list] = {}

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, *exc):
        await self.close()

    async def start(self):
        port = free_port()
        self.profile = tempfile.mkdtemp(prefix="tlu_cdp_")
        self.proc = subprocess.Popen(
            [find_browser(), "--headless=new", f"--remote-debugging-port={port}",
             f"--user-data-dir={self.profile}", "--no-first-run", "--no-default-browser-check",
             "--disable-extensions", "--disable-sync", "--hide-scrollbars", "--mute-audio",
             "--force-color-profile=srgb", "--lang=vi-VN", "--disable-features=Translate",
             f"--window-size={self.width},{self.height}", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 20
        targets = []
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as resp:
                    targets = [t for t in json.load(resp) if t.get("type") == "page"]
                if targets:
                    break
            except OSError:
                pass
            await asyncio.sleep(0.2)
        if not targets:
            raise RuntimeError("Trình duyệt không khởi động được.")
        self.ws = await websockets.connect(targets[0]["webSocketDebuggerUrl"], max_size=None)
        self._reader = asyncio.create_task(self._read())
        await self.send("Page.enable")
        await self.send("Runtime.enable")
        await self.resize(self.width, self.height, self.scale)

    async def resize(self, width: int, height: int, scale: float, mobile: bool = False):
        self.width, self.height, self.scale = width, height, scale
        await self.send("Emulation.setDeviceMetricsOverride", width=width, height=height,
                        deviceScaleFactor=scale, mobile=mobile)

    async def close(self):
        try:
            await self.ws.close()
        except Exception:
            pass
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        shutil.rmtree(self.profile, ignore_errors=True)

    async def _read(self):
        async for raw in self.ws:
            msg = json.loads(raw)
            if "id" in msg:
                future = self._pending.pop(msg["id"], None)
                if future and not future.done():
                    if "error" in msg:
                        future.set_exception(RuntimeError(f"{msg['error']}"))
                    else:
                        future.set_result(msg.get("result", {}))
            else:
                for handler in list(self._listeners.get(msg.get("method"), [])):
                    handler(msg.get("params", {}))

    def on(self, method: str, handler):
        self._listeners.setdefault(method, []).append(handler)

    def off(self, method: str, handler):
        self._listeners.get(method, []).remove(handler)

    async def send(self, method: str, **params) -> dict:
        self._next_id += 1
        future = asyncio.get_running_loop().create_future()
        self._pending[self._next_id] = future
        await self.ws.send(json.dumps({"id": self._next_id, "method": method, "params": params}))
        return await asyncio.wait_for(future, timeout=60)

    async def eval(self, expression: str):
        result = await self.send("Runtime.evaluate", expression=expression, awaitPromise=True,
                                 returnByValue=True, userGesture=True)
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"].get("exception", {}).get("description")
                               or result["exceptionDetails"].get("text"))
        return result.get("result", {}).get("value")

    async def goto(self, url: str, settle: float = 0.8):
        loaded = asyncio.get_running_loop().create_future()

        def done(_):
            if not loaded.done():
                loaded.set_result(True)

        self.on("Page.loadEventFired", done)
        try:
            await self.send("Page.navigate", url=url)
            await asyncio.wait_for(loaded, timeout=30)
        finally:
            self.off("Page.loadEventFired", done)
        await self.eval("document.fonts.ready.then(() => true)")
        await asyncio.sleep(settle)

    async def wait_for(self, expression: str, timeout: float = 15):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if await self.eval(f"!!({expression})"):
                return
            await asyncio.sleep(0.2)
        raise TimeoutError(expression)

    async def rect(self, selector: str) -> dict:
        rect = await self.eval(
            f"(() => {{ const el = document.querySelector({json.dumps(selector)}); if (!el) return null;"
            " const r = el.getBoundingClientRect();"
            " return {x: r.left, y: r.top, width: r.width, height: r.height,"
            " pageX: r.left + scrollX, pageY: r.top + scrollY}; })()")
        if rect is None:
            raise LookupError(selector)
        return rect

    async def mouse(self, kind: str, x: float, y: float):
        params = {"type": kind, "x": x, "y": y, "button": "left"}
        if kind in ("mousePressed", "mouseReleased"):
            params["clickCount"] = 1
        else:
            params["button"] = "none"
        await self.send("Input.dispatchMouseEvent", **params)

    async def click_at(self, x: float, y: float):
        await self.mouse("mouseMoved", x, y)
        await self.mouse("mousePressed", x, y)
        await self.mouse("mouseReleased", x, y)

    async def click(self, selector: str) -> tuple[float, float]:
        await self.eval(f"document.querySelector({json.dumps(selector)}).scrollIntoView({{block: 'nearest'}})")
        r = await self.rect(selector)
        x, y = r["x"] + r["width"] / 2, r["y"] + r["height"] / 2
        await self.click_at(x, y)
        return x, y

    async def type_text(self, text: str, delay: float = 0.0):
        for char in text:
            await self.send("Input.insertText", text=char)
            if delay:
                await asyncio.sleep(delay)

    async def screenshot(self, path: Path, selector: str | None = None, full_page: bool = False,
                         padding: int = 0, fmt: str = "png", quality: int = 92):
        params = {"format": fmt}
        if fmt == "jpeg":
            params["quality"] = quality
        saved = (self.width, self.height, self.scale)
        if selector or full_page:
            # Nới khung nhìn bằng cả trang rồi chụp: trang tự vẽ lại đầy đủ (biểu đồ, ảnh)
            # thay vì chụp tràn ra ngoài khung nhìn.
            await self.eval("window.scrollTo(0, 0); true")
            height = await self.eval("document.documentElement.scrollHeight")
            if height > self.height:
                await self.resize(self.width, height, self.scale)
                await asyncio.sleep(1.2)
        if selector:
            r = await self.rect(selector)
            params["clip"] = {"x": max(r["pageX"] - padding, 0), "y": max(r["pageY"] - padding, 0),
                              "width": r["width"] + 2 * padding, "height": r["height"] + 2 * padding,
                              "scale": 1}
        data = (await self.send("Page.captureScreenshot", **params))["data"]
        if (self.width, self.height, self.scale) != saved:
            await self.resize(*saved)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(data))
        return path
