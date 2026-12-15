"""Phone camera link: the computer shows a QR code, the phone opens a small page and sends photos back.

Only on when OneTrip is started with `python app.py --phone` (or ONETRIP_PHONE=1). Then the app asks Gradio for a
temporary public link (https://...gradio.live, 72 hours, only while the app runs), so a phone on any network can
reach it. If Gradio can't make one, it falls back to the home network: the phone must be on the same Wi-Fi. Each computer page gets its own random pairing code;
a photo sent with that code waits here, in memory, until that page picks it up (about two seconds), and is
never written to disk. Codes expire after 30 minutes.
"""
import os
import secrets
import socket
import sys
import threading
import time

ENABLED = "--phone" in sys.argv or (os.environ.get("ONETRIP_PHONE") or os.environ.get("DROPDAY_PHONE")) == "1"
TTL = 30 * 60  # seconds a pairing code stays valid
MAX_WAITING = 12  # photos waiting for one computer page
MAX_SIDE = 1024  # photos are shrunk before they wait

_inbox = {}  # code -> {"t": created, "photos": [PIL images]}
public_url = None  # the Gradio share link (https://...gradio.live), when one could be made
_lock = threading.Lock()


def _expire(now):
    for code in [c for c, box in _inbox.items() if now - box["t"] > TTL]:
        del _inbox[code]


def new_code():
    """A fresh pairing code for one computer page."""
    code = secrets.token_urlsafe(9)
    with _lock:
        now = time.time()
        _expire(now)
        _inbox[code] = {"t": now, "photos": []}
    return code


def known(code):
    with _lock:
        _expire(time.time())
        return bool(code) and code in _inbox


def put(code, img):
    """Queue a photo for the computer page with this code. False if the code is unknown, expired or full."""
    img = img.copy()
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    with _lock:
        _expire(time.time())
        box = _inbox.get(code or "")
        if box is None or len(box["photos"]) >= MAX_WAITING:
            return False
        box["photos"].append(img)
        return True


def waiting(code):
    with _lock:
        box = _inbox.get(code or "")
        return len(box["photos"]) if box else 0


def take(code):
    """The oldest waiting photo for this code (removed from memory), or None."""
    with _lock:
        box = _inbox.get(code or "")
        return box["photos"].pop(0) if box and box["photos"] else None


def lan_address():
    """This computer's address on the home network, or None. (Opens no connection: UDP connect only picks a route.)"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()
    return None if ip.startswith("127.") else ip


def qr_svg(url):
    """An inline SVG QR code for the URL (dark modules on white, so phone cameras read it in dark mode too)."""
    import segno
    return segno.make(url, error="m").svg_inline(scale=6, border=4, omitsize=True, dark="#000000", light="#FFFFFF")
