"""A very small headless-Chrome driver (standard library only) for DropDay's page scripts.

It talks to Chrome over --remote-debugging-pipe, so no port is opened and nothing is installed.
Needs Google Chrome in /Applications.
"""
import base64
import json
import os
import subprocess
import tempfile
import time

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class Page:
    def __init__(self, url, width=1180, height=900, mobile=False, theme="light", reduced_motion=False):
        self.width = width
        r_in, w_in = os.pipe()    # chrome reads commands from fd 3
        r_out, w_out = os.pipe()  # chrome writes replies to fd 4

        def child():
            os.dup2(r_in, 3)
            os.dup2(w_out, 4)

        args = [CHROME, "--headless=new", "--remote-debugging-pipe", "--no-first-run", "--disable-gpu",
                f"--user-data-dir={tempfile.mkdtemp(prefix='cdp-')}", "about:blank"]
        self.proc = subprocess.Popen(args, pass_fds=(3, 4), preexec_fn=child,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(r_in)
        os.close(w_out)
        self._w, self._r = os.fdopen(w_in, "wb"), os.fdopen(r_out, "rb")
        self._buf, self._id, self._session = b"", 0, None
        target = self.send("Target.createTarget", {"url": "about:blank"})["targetId"]
        self._session = self.send("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        self.send("Emulation.setDeviceMetricsOverride",
                  {"width": width, "height": height, "deviceScaleFactor": 2, "mobile": mobile})
        self.send("Emulation.setEmulatedMedia", {"features": [
            {"name": "prefers-color-scheme", "value": theme},
            {"name": "prefers-reduced-motion", "value": "reduce" if reduced_motion else "no-preference"}]})
        self.send("Page.enable")
        self.send("Page.navigate", {"url": url})

    def send(self, method, params=None):
        self._id += 1
        msg = {"id": self._id, "method": method, "params": params or {}}
        if self._session:
            msg["sessionId"] = self._session
        self._w.write(json.dumps(msg).encode() + b"\0")
        self._w.flush()
        while True:
            while b"\0" not in self._buf:
                chunk = os.read(self._r.fileno(), 1 << 16)
                if not chunk:
                    raise RuntimeError("chrome closed")
                self._buf += chunk
            raw, self._buf = self._buf.split(b"\0", 1)
            reply = json.loads(raw)
            if reply.get("id") == self._id:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']}")
                return reply["result"]

    def js(self, expr):
        r = self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        if "exceptionDetails" in r:
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:800])
        return r["result"].get("value")

    def wait(self, expr, what, seconds=12):
        end = time.time() + seconds
        while time.time() < end:
            if self.js(f"!!({expr})"):
                return
            time.sleep(0.15)
        raise RuntimeError(f"timed out waiting for: {what}")

    def text(self, selector):
        return self.js(f"(document.querySelector({json.dumps(selector)}) || {{innerText: ''}}).innerText")

    def click(self, expr):
        self.js(f"({expr}).click()")

    def type_into(self, selector, text):
        """Focus a field and type over whatever it holds, the way a person would."""
        self.js(f"(() => {{ const e = document.querySelector({json.dumps(selector)}); e.focus(); e.select && e.select(); }})()")
        time.sleep(0.3)
        self.send("Input.insertText", {"text": text})

    def enter(self):
        key = {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}
        self.send("Input.dispatchKeyEvent", {"type": "keyDown", "text": "\r", **key})
        self.send("Input.dispatchKeyEvent", {"type": "keyUp", **key})

    def box(self, selector):
        """An element's box in page coordinates (the first match)."""
        return self.js("(el => { const r = el.getBoundingClientRect(); return {left: r.left + scrollX, "
                       "right: r.right + scrollX, top: r.top + scrollY, bottom: r.bottom + scrollY}; })"
                       f"(document.querySelector({json.dumps(selector)}))")

    def capture(self, clip=None):
        """PNG bytes of the whole page, or of clip = {x, y, width, height} in page coordinates."""
        if clip is None:
            clip = {"x": 0, "y": 0, "width": self.width,
                    "height": self.js("Math.ceil(document.documentElement.scrollHeight)")}
        data = self.send("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True,
                                                    "clip": {**clip, "scale": 1}})["data"]
        return base64.b64decode(data)

    def close(self):
        self.proc.kill()
