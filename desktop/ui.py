# -*- coding: utf-8 -*-
"""'LazyScheduler' 앱 창 (pywebview: Windows 는 WebView2, macOS 는 WKWebView). 서비스와 별도 프로세스로 뜬다.

창을 옮기고 · 늘리고 · 숨기고 · 확대하는 일은 운영체제마다 달라 platforms/<os>/window.py 가 한다.
"""
import hashlib, json, os, socket, sys, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import webview

from desktop import ipc
from desktop import paths
from core import tokens
from platforms import window

BASE = paths.APP_DIR
HOST, SERVICE_PORT = ipc.HOST, ipc.SERVICE_PORT
SERVICE_URL = f"http://{HOST}:{SERVICE_PORT}/"


class Api:
    """자체 타이틀바 버튼 (화면의 app.js 가 부른다)."""

    def minimize(self):
        window.minimize()

    def toggle_max(self):
        return window.toggle_max()

    def begin_move(self):
        window.begin_move()

    def is_max(self):
        return window.is_max()

    def begin_resize(self, edge):
        window.begin_resize(edge)

    def capture_done(self):
        """문장 칸 창에서 넣었거나 닫았다 - 숨기고 하던 창으로 돌려보낸다."""
        window.hide_capture(_CAP["back"])

    def capture_fit(self, h):
        window.fit_capture(max(56, min(560, int(h))))

    def fold(self, on, quiet=False):
        """계기판(왼쪽 열)을 접었다 · 폈다 (app.js 의 setFold). 창 자체가 그 폭만큼 좁아지고 넓어진다.

        접을 때는 화면의 판들이 먼저 왼쪽으로 옮겨 가고 창의 오른쪽 가장자리가 같은 곡선으로 조금 늦게 따라온다 -
        잘려 나가는 것은 판들이 떠난 빈 바닥뿐이다. 펼 때는 가장자리가 먼저 나가고 판들이 뒤따른다.
        창 움직임이 끝날 때까지 돌아오지 않는다 (다리 호출은 저마다 스레드라 기다려도 된다).
        돌려주는 값: 창이 실제로 움직였으면 True (최대화 중이면 False - 화면 안에서만 넓어진다).
        """
        return fold_to(bool(on), quiet=bool(quiet))

    def set_bg(self, color):
        """창 바탕색 (밤낮이 바뀌면 화면이 알려 온다). 창을 넓히는 순간 새로 드러난 곳이 그 빛으로 칠해져 번쩍이지 않게."""
        if isinstance(color, str) and len(color) == 7 and color[0] == "#" and hasattr(window, "set_bg"):
            window.set_bg(color)

    def set_badge(self, n):
        """작업 표시줄 단추에 놓친 일의 수 (화면이 그릴 때마다 알려 온다)."""
        if hasattr(window, "set_overlay"):
            window.set_overlay(n)

    def close(self):
        """창을 없애지 않고 숨긴다.

        창을 파괴하면 프로세스가 끝나고, 다시 열 때 WebView2 초기화를 처음부터
        해야 해서 몇 초가 걸린다. 숨겨두면 다음 열기가 즉시 끝난다.
        완전히 끄는 것은 트레이의 "완전히 종료" 가 담당한다.
        """
        hide()


# ── 화면 배율 ──
# 글자는 도안(기준 크기 BASE, 캔버스의 화면 그림)과 같은 크기 - 배율 1 이다. 창을 늘리면 글자가 아니라
# 보이는 것이 는다 (시간의 자의 시간 · 다가올 날의 날 · 이름의 길이). 2026-11 까지는 창에 비례해 커졌는데,
# 처음 뜬 창부터 도안의 1.09 배라 실제 화면이 도안보다 크고 성겨 보였고, 최대화하면 1.4 배가 되었다.
# 기준보다 작게 줄일 때만 줄어든다 - 가로 · 세로 중 더 줄어든 쪽을 따라, 넘치지 않게.
# 배율은 웹 보기 자체의 확대라서 글자 · 선이 흐려지지 않고 그 크기로 새로 그려진다 (window.set_zoom).
BASE_W, BASE_H = 960, 592
# 처음 뜨는 크기 (배율 1). 높이는 시간의 자에 하루(08 – 18시, 한 시간 = 한 줄 36)와 언제든 다섯 줄이 함께 들게:
# 머리 56 + 틈 8 + 오늘 머리 40 + 자 열두 줄 432 + 틈 8 + 언제든 220 + 틈 8 = 772 에서, 다가올 날이
# 줄 단위로 맞아떨어지는 760 (56 + 8 + 40 + 36 × 18 + 8). 가로는 이름이 덜 잘리게 960 에서 한 판에 80 씩.
# 1366×768 노트북에서는 작업 영역에 맞춰 줄어든다 (window.place_once).
# 2026-11 해시계 판: 1120 × 760 → 1200 × 700 → 1160 × 660 → 1100 × 620 (배율 0.92 - 화면 안은 1196 × 674 논리 px). 왼쪽 열(시계 칸 · 단추 · 해시계)의 위아래 빈 곳을 줄이고, 오늘 · 앞날을 넓힌다.
# 2026-12-06 → 1200 × 620 (화면 안 1304 × 674): 달력 칸에 일 이름이 덜 잘리게 (사용자)
DEFAULT_W, DEFAULT_H = 1200, 620
MIN_W, MIN_H = 720, 480
# 2026-11 해시계 판: 기본 배율 0.92 (사용자 - 글자 · 판이 함께 조금 더 작고 단정하게). 창을 키워도 0.92 그대로,
# 기준(BASE)보다 줄이면 0.75 까지 함께 줄어든다
ZOOM_MIN, ZOOM_MAX = 0.75, 0.92
# 지금 웹 보기에 걸린 배율. WebView2 는 1.0 으로 시작한다 - 예전에는 여기를 ZOOM_MAX(0.92)로 두어 "이미 0.92" 로 여기고
# 건너뛰는 바람에, 기본 크기의 창에서는 0.92 가 한 번도 걸리지 않았다 (2026-12-01 계기판 접기의 폭을 맞추다 찾음)
_zoom = [1.0]


# ── 계기판 접기 (2026-12-01 사용자: 접으면 창 자체가 준다) ──
# 접은 만큼(논리 px)을 기억해 둔다 - 배율은 그만큼 넓은 창으로 셈하고 (접어도 글자 크기가 그대로),
# 다음에 켤 때 처음부터 좁은 창으로 뜬다 (이 PC 에만: window.json). 화면에서는 왼쪽 열 240 이 띠 56 이 된다
# (2026-12-06 낮밤 스위치를 56 × 28 로 줄여 띠도 80 → 56). app.js 의 FOLD_CSS 와 짝.
FOLD_CSS = 240 - 56
_fold = [0]
_morphing = [False]
_FOLD_FILE = paths.WINDOW_FILE


def _bezier(x1, y1, x2, y2):
    """CSS 의 cubic-bezier 와 같은 곡선 (창 가장자리가 화면의 판들과 같은 걸음으로 움직이게)."""
    def at(t, a, b):
        return 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t * t * b + t ** 3

    def f(u):
        if u <= 0:
            return 0.0
        if u >= 1:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(24):
            t = (lo + hi) / 2
            if at(t, x1, x2) < u:
                lo = t
            else:
                hi = t
        return at((lo + hi) / 2, y1, y2)
    return f


MOVE = _bezier(.22, 1, .36, 1)          # style.css 의 --move


def _fold_load():
    try:
        with open(_FOLD_FILE, encoding="utf-8") as f:
            j = json.load(f)
        d = int(j.get("fold", 0))
        # 띠 폭이 바뀐 판에서 적은 값이면 지금 폭으로 옮긴다 (css 가 없으면 띠 80 시절 = 160)
        css = int(j.get("css", 160)) or FOLD_CSS
        if css != FOLD_CSS:
            d = int(round(d * FOLD_CSS / float(css)))
        return d if 0 < d < 600 else 0
    except Exception:
        return 0


def _fold_save():
    try:
        with open(_FOLD_FILE, "w", encoding="utf-8") as f:
            json.dump({"fold": _fold[0], "css": FOLD_CSS}, f)
    except Exception:
        pass


def fold_to(on, quiet=False):
    """접기(on) · 펴기. 화면의 움직임과 맞물린 시간표는 app.js 의 setFold 와 짝이다:
    접기 - 판들이 --move 460ms 로 떠나고, 가장자리는 30ms 뒤 같은 곡선 430ms 로 따라온다.
    펴기 - 가장자리가 곧바로 --move 400ms 로 나가고, 판들은 110ms 뒤에 (app.js 의 FOLD_LEAD) 따라 나온다."""
    if on == bool(_fold[0]):
        return False
    _morphing[0] = True                # 움직이는 동안 배율을 다시 셈하지 않는다 (웹 보기 폭은 그대로라 배율도 그대로여야 한다)
    try:
        return _fold_move(on, quiet)
    finally:
        _morphing[0] = False
        apply_zoom()


def _fold_move(on, quiet):
    if on:
        size = window.client_size()          # 지금 걸린 배율이 아니라 이 창에 걸릴 배율로 (켜자마자는 아직 1.0 일 수 있다)
        z = round(zoom_for(size[0], size[1]), 3) if size else _zoom[0]
        d = int(round(FOLD_CSS * z))
        _fold[0] = d                   # 줄이기 전에 - 줄어드는 동안에도 배율이 그대로
        moved = window.fold(-d, quiet=quiet, ease=MOVE, delay=0.03, dur=0.43)
    else:
        d = _fold[0]
        moved = window.fold(d, quiet=quiet, ease=MOVE, delay=0.0, dur=0.40)
        _fold[0] = 0                   # 다 넓힌 뒤에 - 넓어지는 동안 배율이 줄었다 늘지 않게
    _fold_save()
    return moved


def zoom_for(w, h):
    """창 안쪽 크기(논리 px)에 맞는 화면 배율."""
    return max(ZOOM_MIN, min(ZOOM_MAX, min(w / float(BASE_W), h / float(BASE_H))))


def apply_zoom(w=None, h=None, force=False):
    """창 크기에 맞춰 화면 배율을 바꾼다. 거의 같으면 건드리지 않는다 (force: 페이지를 새로 읽었을 때 - 꼭 다시 건다)."""
    if w is None or h is None:
        size = window.client_size()
        if not size:
            return
        w, h = size
    if _morphing[0] and not force:
        return
    z = round(zoom_for(w + _fold[0], h), 3)
    if not force and abs(z - _zoom[0]) < 0.004:
        return
    _zoom[0] = z
    window.set_zoom(z)


def _tell_hidden():
    """서비스에 "창을 숨겼다" 고 알린다 (안내 카드를 한 번 띄우게)."""
    ipc.post(ipc.SERVICE_PORT, "/api/hidden", body={}, timeout=1.0)


def _tell_page_shown():
    """화면(웹 페이지)에 "다시 보인다" 고 알린다. 숨어 있는 동안 멈춰 둔 새로 읽기를 곧바로 한다.

    운영체제로 직접 숨기고 보이므로 페이지의 visibilitychange 가 오지 않을 수 있다.
    evaluate_js 는 창 스레드의 답을 기다리므로 부른 쪽(HTTP 스레드)을 묶지 않게 따로 돈다.
    """
    w = _WINDOW[0]
    if w is None:
        return

    def run():
        try:
            w.evaluate_js("window.__lsShown && window.__lsShown()")
        except Exception:
            pass                     # 페이지를 다시 읽는 중이면 그쪽이 어차피 새로 읽는다
    threading.Thread(target=run, daemon=True).start()


_CAP = {"win": None, "back": None}


def open_capture(back=None):
    """전역 단축키: 작은 문장 칸 창. 처음 한 번만 만들고 (WebView2 를 띄우는 데 1초쯤), 그 뒤로는 숨겼다 보인다."""
    _CAP["back"] = back
    if _CAP["win"] is None:
        _CAP["win"] = webview.create_window(
            window.CAPTURE_TITLE, SERVICE_URL + "#capture", js_api=Api(),
            width=window.CAPTURE_W, height=56, resizable=False, on_top=True, frameless=True, easy_drag=False,
            background_color=tokens.LIGHT["today"], hidden=True)
        _CAP["win"].events.loaded += lambda: (window.show_capture(_CAP["back"], 56), _cap_focus())
        return
    window.show_capture(back)
    _cap_focus()


def _cap_focus():
    w = _CAP["win"]
    if w is None:
        return

    def run():
        try:
            w.evaluate_js("window.__lsCapture && window.__lsCapture()")
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


def hide():
    if window.hide():
        threading.Thread(target=_tell_hidden, daemon=True).start()


def focus():
    """숨어 있거나 최소화된 창을 다시 보여준다."""
    window.focus()
    apply_zoom()
    _tell_page_shown()


def _destroy_all():
    """서비스가 종료를 알려왔을 때 창을 닫는다 → webview.start() 가 반환되며 프로세스 종료."""
    try:
        for w in list(webview.windows):
            w.destroy()
    except Exception:
        pass
    threading.Timer(1.5, lambda: os._exit(0)).start()   # 혹시 안 닫히면 강제


def build_stamp():
    """지금 디스크에 있는 화면 파일들의 지문 (이름 · 크기 · 고친 때)."""
    h = hashlib.sha1()
    seen = 0
    try:
        for root, dirs, files in os.walk(paths.WEB_DIR):
            dirs.sort()
            for name in sorted(files):
                st = os.stat(os.path.join(root, name))
                rel = os.path.relpath(os.path.join(root, name), paths.WEB_DIR)
                h.update(("%s|%d|%d;" % (rel, st.st_size, st.st_mtime_ns)).encode("utf-8", "replace"))
                seen += 1
    except OSError:
        return None
    # 폴더가 없어도 os.walk 는 성을 내지 않고 아무 것도 내놓지 않는다. 업데이트가
    # 지우고 다시 넣는 사이에 부르면 "파일 0개" 라는 멀쩡한 지문이 나오고, 창은
    # 그것을 바뀐 것으로 알고 텅 빈 화면을 읽는다. 하나도 못 봤으면 모른다고 한다.
    return h.hexdigest() if seen else None


_STAMP = [None]
_WINDOW = [None]


def refresh_if_stale():
    """화면 파일이 바뀌었으면 페이지를 다시 읽는다.

    창은 한 번 읽은 페이지를 계속 들고 있다. 그 사이 업데이트가 web/ 를 갈아
    끼우면 서비스는 새 파일을 내보내는데 창만 예전 화면에 머문다. × 를 눌러도
    창 프로세스는 살아 있고, 트레이를 눌러도 app.open_window() 가 focus_ui() 로
    그 창을 앞으로 부를 뿐이다. 결국 창 프로세스를 직접 끝내야만 바뀌었다.

    앞으로 불려 나올 때마다 파일이 바뀐 것을 알아채고 스스로 다시 읽는다.
    """
    now = build_stamp()
    if _WINDOW[0] is None or now is None or _STAMP[0] is None or now == _STAMP[0]:
        return False
    _STAMP[0] = now
    try:
        _WINDOW[0].load_url(SERVICE_URL)
        paths.log("ui: 화면 파일이 바뀌었다 - 페이지를 다시 읽는다")
        return True
    except Exception:
        paths.log("ui: 다시 읽기 실패: " + traceback.format_exc())
        return False


class FocusHandler(BaseHTTPRequestHandler):
    """서비스가 창을 앞으로 부르거나(/focus) 닫을 때(/quit) 쓴다.

    127.0.0.1 포트는 이 PC 의 웹 페이지도 두드릴 수 있으므로 Host 와 비밀값을 확인한다.
    (예전에는 아무 사이트나 이 주소를 불러 창을 닫을 수 있었다)
    """
    def log_message(self, *a):
        pass

    def _reply(self, code, text):
        body = text.encode("ascii")
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def do_POST(self):
        port = self.server.server_address[1]
        host = (self.headers.get("Host") or "").lower()
        if (host not in ("127.0.0.1:%d" % port, "localhost:%d" % port)
                or self.headers.get("Origin") is not None
                or not paths.token_ok(self.headers.get(ipc.TOKEN_HEADER))):
            return self._reply(403, "forbidden")
        path = self.path.split("?")[0]
        if path == "/focus":
            refresh_if_stale()
            focus()
            return self._reply(200, "ok")
        if path == "/capture":
            q = self.path.split("back=")[-1] if "back=" in self.path else ""
            open_capture(int(q) if q.isdigit() else None)
            return self._reply(200, "ok")
        if path == "/reload":
            # 알림 카드에서 완료했다 - 떠 있는 화면이 45초짜리 다음 차례를
            # 기다리는 동안 다 한 일을 안 한 것처럼 보이고 있을 수 있다.
            _tell_page_shown()
            return self._reply(200, "ok")
        if path == "/quit":
            self._reply(200, "ok")
            threading.Timer(0.1, _destroy_all).start()
            return
        self._reply(404, "not found")

    def do_GET(self):
        self._reply(405, "use POST")


# 개발용. LS_DEV 가 켜져 있을 때만 돈다 - 배포본에서는 이 스레드가 아예 뜨지 않는다.
DEV_POLL_S = 1.5


def watch_web():
    """화면 파일이 바뀌면 창이 스스로 다시 읽는다 (고치고 저장하면 그걸로 끝).

    평소에는 앞으로 불려 나올 때(/focus)만 확인한다. 고치는 동안에는 그 한 번을
    사람이 눌러 줘야 해서, 한 줄 고칠 때마다 트레이를 누르게 된다.
    파일 지문만 보므로 바뀐 것이 없으면 아무 일도 하지 않는다.
    """
    paths.log("ui: 개발 모드 - 화면 파일을 %.1f초마다 살핀다" % DEV_POLL_S)
    while True:
        time.sleep(DEV_POLL_S)
        try:
            refresh_if_stale()
        except Exception:
            pass


def watch_service():
    """서비스가 죽었으면 창도 닫는다. 서버 없는 빈 창이 남지 않게."""
    misses = 0
    while True:
        time.sleep(15)
        try:
            with socket.create_connection((HOST, SERVICE_PORT), 1.0):
                misses = 0
        except OSError:
            misses += 1
            if misses >= 3:            # 45초 연속 응답 없음
                _destroy_all()
                return


def already_open():
    """창이 이미 떠 있으면 그 창을 앞으로 불러오고 True."""
    return ipc.post(ipc.UI_PORT, "/focus", timeout=0.4) is not None


def main():
    if already_open():
        return
    window.prepare()

    try:
        guard = ThreadingHTTPServer((ipc.HOST, ipc.UI_PORT), FocusHandler)
        threading.Thread(target=guard.serve_forever, daemon=True).start()
        threading.Thread(target=watch_service, daemon=True).start()
        window.watch()
        if os.environ.get("LS_DEV"):
            threading.Thread(target=watch_web, daemon=True).start()
    except OSError:
        return

    _STAMP[0] = build_stamp()
    _fold[0] = _fold_load()           # 접어 둔 채 껐으면 처음부터 좁은 창으로
    window.fold_width(_fold[0])
    _WINDOW[0] = webview.create_window(
        paths.APP_NAME, SERVICE_URL, js_api=Api(),
        # 처음 크기는 위의 DEFAULT (배율 1). 가장자리를 끌어 늘리면 보이는 것이 늘고,
        # 기준(BASE)보다 줄이면 화면이 같은 비율로 줄어든다 (apply_zoom).
        width=DEFAULT_W - _fold[0], height=DEFAULT_H, min_size=(MIN_W - _fold[0], MIN_H),
        background_color=tokens.LIGHT["base"],     # 첫 그림 전의 빈 창도 구멍 판의 빛 (흰 번쩍임이 없게)
        hidden="--hidden" in sys.argv or "--capture" in sys.argv,      # 자동 실행 때 미리 만들어만 둔다
        **window.CREATE_OPTS,
    )
    window.attach(_WINDOW[0], (DEFAULT_W, DEFAULT_H), (MIN_W, MIN_H))
    # 최대화 · Win+방향키 · 가장자리 끌기 - 어떻게 바뀌든 크기가 바뀌면 배율을 맞춘다.
    # 페이지를 새로 읽어도 배율은 창에 남지만, 처음 한 번은 읽은 뒤에 맞춘다.
    _WINDOW[0].events.resized += lambda width, height: apply_zoom(width, height)
    _WINDOW[0].events.loaded += lambda: apply_zoom(force=True)
    # 웹 보기를 창이 직접 놓는다 (접은 채면 창 오른쪽 밖으로 접은 폭만큼 더 - window.hook_child). macOS 는 할 일이 없다
    if hasattr(window, "hook_child"):
        _WINDOW[0].events.loaded += lambda: window.hook_child()
        _WINDOW[0].events.shown += lambda: window.hook_child()
    if "--capture" in sys.argv:
        # 창 프로세스가 없을 때 전역 단축키를 눌렀다 - 큰 창은 숨긴 채로 두고 문장 칸만
        def _first_capture():
            for _ in range(40):
                if window.ready():
                    open_capture(None)
                    return
                time.sleep(0.25)
        threading.Thread(target=_first_capture, daemon=True).start()
    if "--hidden" not in sys.argv and "--capture" not in sys.argv:
        # 부모 프로세스의 표시 상태가 딸려와 최소화된 채로 뜨는 때가 있다.
        # 창이 만들어진 뒤 한 번 앞으로 불러온다. 창이 생기는 시점이 일정하지
        # 않으므로 잠깐 기다려 준다 (예전엔 너무 일찍 불러 로그만 남았다).
        def _first_focus():
            for _ in range(20):
                if window.ready():
                    focus()
                    return
                time.sleep(0.25)
        threading.Thread(target=_first_focus, daemon=True).start()

    icon = paths.ICON
    # 사생활 모드를 끈다 (2026-12-01). pywebview 의 기본은 사생활 모드라 화면의 localStorage 가 켤 때마다 비워져,
    # 이 PC 에만 두는 것 - 언제든 칸의 줄 수(ls.shelf), 아침 · 저녁 인사를 오늘 이미 보였는지(ls.morn · ls.eve) - 를
    # 껐다 켜면 잊었다 (같은 날 다시 켜면 인사가 또 떴다). 웹 보기의 저장소는 데이터 폴더 안 webview\ 에 둔다.
    store = os.path.join(paths.DATA_DIR, "webview")
    try:
        webview.start(icon=icon if os.path.exists(icon) else None, private_mode=False, storage_path=store)
    except TypeError:
        webview.start()


if __name__ == "__main__":
    main()
