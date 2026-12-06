# -*- coding: utf-8 -*-
"""앱 창의 Windows 쪽: 테두리 없는 창을 옮기고 · 늘리고 · 숨기고 · 앞으로 부르고 · 확대한다.

창은 pywebview(WinForms + WebView2)가 만든다. 여기서는 그 창을 Win32 로 직접 다룬다.
공통 일(서비스와 이야기하기, 화면 새로 읽기)은 desktop/ui.py, macOS 쪽은 platforms/mac/window.py.
"""
import ctypes
import ctypes.wintypes
import os
import threading
import time
import traceback

from desktop import paths
from platforms.win import win32

# 창을 보이고 숨기는 일은 Win32 로 직접 한다.
# pywebview 의 show/restore 는 UI 스레드에서 부르도록 만들어져 있어서, 포커스
# 요청을 받은 HTTP 스레드에서 부르면 조용히 아무 일도 일어나지 않았다.
# (최소화된 창에 열기를 눌러도 그대로 최소화 상태로 남던 원인)
_U = ctypes.windll.user32
SW_HIDE, SW_MAXIMIZE, SW_SHOW, SW_RESTORE = 0, 3, 5, 9
MONITOR_DEFAULTTONEAREST = win32.MONITOR_DEFAULTTONEAREST
SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE = 0x0001, 0x0004, 0x0010


# 핸들을 돌려주는 함수는 restype 을 밝혀 둬야 한다. 기본값(c_int)이면
# 64비트에서 핸들 위쪽 절반이 잘려 엉뚱한 값이 된다.
_U.MonitorFromPoint.restype = ctypes.c_void_p
_U.MonitorFromWindow.restype = ctypes.c_void_p

_placed = [False]

_EDGES = ("l", "r", "t", "b", "tl", "tr", "bl", "br")
VK_LBUTTON = 0x01
# attach() 가 채운다: pywebview 창, 처음 크기, 가장 작은 크기 (논리 px)
_WIN = [None]
DEFAULT_W, DEFAULT_H = 1200, 620
MIN_W, MIN_H = 720, 480
# 창 테두리를 우리가 그린다 (화면의 .grip · 제목줄) - pywebview 의 끌기는 쓰지 않는다
CREATE_OPTS = dict(frameless=True, easy_drag=False)


def prepare():
    """창을 만들기 전에: 작업표시줄 묶음 이름, 모니터별 배율을 안다고 먼저 선언.

    pywebview 가 나중에 부르는 SetProcessDPIAware(시스템 배율)는 이미 정해졌으므로
    아무 일도 하지 않는다 (아래 "모니터마다 다른 배율").
    """
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LazyScheduler.App")
    except Exception:
        pass
    try:
        _U.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))     # PER_MONITOR_AWARE_V2
    except Exception:
        pass


def attach(win, size, min_size):
    """pywebview 창이 만들어졌다."""
    global DEFAULT_W, DEFAULT_H, MIN_W, MIN_H
    _WIN[0] = win
    DEFAULT_W, DEFAULT_H = size
    MIN_W, MIN_H = min_size


def watch():
    """뒤에서 도는 감시 (모니터를 옮겨 배율이 바뀌는 것)."""
    threading.Thread(target=watch_dpi, daemon=True).start()


def minimize():
    w = _WIN[0]
    if w is not None:
        w.minimize()


def toggle_max():
    """최대화 <-> 복원. 상태는 창에 직접 물어본다.

    예전에는 파이썬 쪽에 _maxed 를 기억해 뒀는데, Win+Up 이나 제목줄
    두 번 누르기로 최대화하면 그 값이 실제와 어긋나 버튼이 먹지 않았다.
    """
    h = hwnd()
    if not h:
        return False
    maxed = bool(_U.IsZoomed(h))
    if maxed:
        _restore(h)
    else:
        _normal[0] = _rect(h)
        _U.ShowWindow(h, SW_MAXIMIZE)
    return not maxed


def is_max():
    h = hwnd()
    return bool(h and _U.IsZoomed(h))


# ── 계기판 접기: 창 자체가 좁아지고 넓어진다 (desktop/ui.py 의 fold_to) ──
# 화면은 왼쪽에 붙어 그려지므로 오른쪽 가장자리만 움직인다 - 창 왼쪽이 옮겨 가면 WebView2 가 새로 그리기 전
# 한두 장 동안 옛 그림이 옮겨진 자리에 남아 화면 전체가 떨린다. 오른쪽에서 잘리는 것은 판들이 이미 떠난 빈 바닥이다.
_fold = [0]                 # 지금 접어서 줄인 폭 (논리 px) - 처음 놓을 때 · 가장 작은 크기에서 뺀다
_fold_gen = [0]


def fold_width(d):
    """창을 만들기 전에: 접어 둔 폭 (place_once · 가장 작은 크기가 이만큼 좁다)."""
    _fold[0] = max(0, int(d))


def _min_size(h, s):
    """WinForms 의 가장 작은 크기도 접은 만큼 줄인다 - 그대로면 SetWindowPos 가 그 아래로 줄어들지 않는다."""
    win = _WIN[0]
    form = getattr(win, "native", None) if win else None
    if form is None:
        return
    try:
        from System import Func, Type
        from System.Drawing import Size
        mw, mh = int((MIN_W - _fold[0]) * s), int(MIN_H * s)

        def _set():
            form.MinimumSize = Size(mw, mh)
        form.Invoke(Func[Type](_set))
    except Exception:
        paths.log("ui.fold 최소 크기 실패: " + traceback.format_exc())


# ── 접고 펴는 동안 웹 보기(WebView2)는 그대로, 창 테두리만 움직인다 (2026-12-02) ──
# 예전에는 걸음마다 창과 함께 웹 보기의 크기도 바뀌었다 - 그때마다 브라우저가 그림판(swap chain)을 새로 만들고 화면 전체를 다시
# 배치해, 실제 창에서 합성기가 40 ~ 55ms 씩 장을 놓쳤다 (가장자리가 덜컥거렸다). 이제 접힌 채로도 웹 보기는 펼친 폭 그대로 창 오른쪽
# 밖으로 뻗어 있고 (창이 잘라 낸다 - 화면은 body 를 --clip 만큼 좁혀 보이는 곳에만 놓는다), 접고 펴는 동안에는 웹 보기 폭을 넓은
# 쪽에 묶어 둔다 - 움직이는 것은 창 테두리(잘라 내는 틀) 하나뿐이고, 브라우저는 크기를 바꾸지도 다시 배치하지도 않는다.
# 테두리는 화면이 한 장 그려질 때마다 한 걸음 (DwmFlush) - 걸음 사이가 고르다.
_morph = [0]                # 접고 펴는 동안 웹 보기 폭 (장치 px, 0 = 묶지 않음)
_hooked = [False]


def _wv():
    win = _WIN[0]
    form = getattr(win, "native", None) if win else None
    br = getattr(form, "browser", None) if form is not None else None
    return form, getattr(br, "webview", None)


def _layout_child():
    """(창 스레드) 웹 보기를 창 왼쪽 위에, 폭 = 창 폭 + 접어 둔 폭 (최대화면 창 폭). 움직이는 동안은 _morph 폭."""
    form, wv = _wv()
    if wv is None:
        return
    from System.Windows.Forms import DockStyle, AnchorStyles, FormWindowState
    cs = form.ClientSize
    if _morph[0]:
        w = _morph[0]
    else:
        extra = 0 if form.WindowState == FormWindowState.Maximized else int(round(_fold[0] * _scale(hwnd() or 0)))
        w = cs.Width + extra
    none = getattr(DockStyle, "None")                 # 'None' 은 파이썬 낱말이라 getattr 로
    if wv.Dock != none:
        wv.Dock = none
        wv.Anchor = AnchorStyles.Top | AnchorStyles.Left
    if wv.Left != 0 or wv.Top != 0 or wv.Width != w or wv.Height != cs.Height:
        wv.SetBounds(0, 0, w, cs.Height)


def _on_ui(fn):
    form, _ = _wv()
    if form is None:
        return
    try:
        from System import Func, Type

        def run():
            fn()
        form.Invoke(Func[Type](run))
    except Exception:
        paths.log("ui 창 스레드 일 실패: " + traceback.format_exc())


def hook_child():
    """창이 생긴 뒤 한 번: 웹 보기를 직접 놓고, 창 크기가 바뀔 때마다 다시 놓는다 (사용자가 끌어 늘리기 · 최대화 · 배율)."""
    if _hooked[0]:
        _on_ui(_layout_child)
        return
    form, wv = _wv()
    if form is None or wv is None:
        return
    try:
        from System import EventHandler

        def hook():
            form.Resize += EventHandler(lambda s, e: _layout_child())
            _layout_child()
        _on_ui(hook)
        _hooked[0] = True
    except Exception:
        paths.log("ui.hook_child 실패: " + traceback.format_exc())


_dwm = [None]


def _vsync():
    """다음 합성(화면 한 장)까지 기다린다. DWM 이 없으면 4ms."""
    if _dwm[0] is None:
        try:
            _dwm[0] = ctypes.windll.dwmapi.DwmFlush
        except Exception:
            _dwm[0] = False
    if _dwm[0]:
        try:
            if _dwm[0]() == 0:
                return
        except Exception:
            _dwm[0] = False
    time.sleep(0.004)


_G = ctypes.windll.gdi32
_G.CreateRectRgn.restype = ctypes.c_void_p
_U.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool]


def _region(h, w, H):
    """창의 보이는 곳을 왼쪽 위에서 폭 w 로 자른다 (w = None: 자르지 않는다). 지역은 시스템이 가져가 지운다."""
    rg = _G.CreateRectRgn(0, 0, int(w), int(H)) if w is not None else None
    return _U.SetWindowRgn(ctypes.c_void_p(h), ctypes.c_void_p(rg) if rg else None, True)


def _morph_region(h, gen, L, T, W, H, L1, W1, flags, ease, delay, dur):
    """접고 펴는 움직임. 창 크기는 넓은 쪽에 그대로 두고 (WinForms 의 크기 바뀜 · 파이썬 콜백 · 웹 보기 크기 바꾸기가 한 번도 없다)
    보이는 곳만 창 지역(SetWindowRgn)으로 화면 한 장마다 한 걸음씩. 예전 걸음마다의 SetWindowPos 는 창 스레드가 크기 바뀜을 처리하느라
    가끔 14 ~ 28ms 씩 걸려 가장자리가 한두 장을 건너뛰었다 (실제 창 측정, 2026-12-02).
    펴기: 시작에 창을 한 번 넓히되(보이는 곳은 지역으로 그대로 - 아무것도 바뀌어 보이지 않는다) 지역을 넓혀 간다.
    접기: 지역을 좁혀 간 뒤 끝에 창을 한 번 줄인다. 화면 끝이라 왼쪽으로 옮겨야 하면 옮기기만 (크기는 그대로) 걸음마다."""
    Wmax = max(W, W1)
    if not _region(h, W, H):                          # 지역을 쓸 수 없으면 예전 방법 (크기를 걸음마다)
        _morph_resize(h, gen, L, T, W, H, L1, W1, flags, ease, delay, dur)
        return
    if W1 > W:
        _U.SetWindowPos(h, None, L, T, Wmax, H, flags)  # 한 번 넓힌다 - 보이는 곳은 지역이 붙든다
    end = time.perf_counter() + delay
    while time.perf_counter() < end - .002:
        time.sleep(.001)
    t0, last = time.perf_counter(), None
    trace = [] if os.environ.get("LS_FOLD_TRACE") else None
    try:
        while gen == _fold_gen[0]:
            ta = time.perf_counter()
            u = min(1.0, (ta - t0) / dur)
            e = ease(u) if ease else u
            x, w = int(round(L + (L1 - L) * e)), int(round(W + (W1 - W) * e))
            if (x, w) != last:
                if last is None or x != last[0]:
                    _U.SetWindowPos(h, None, x, T, 0, 0, flags | SWP_NOSIZE)      # 옮기기만 (화면 끝에서 펼 때)
                _region(h, w, H)
                last = (x, w)
            tb = time.perf_counter()
            if u >= 1:
                break
            _vsync()                                  # 화면 한 장에 한 걸음
            if trace is not None:
                trace.append((round((ta - t0) * 1000, 1), round((tb - ta) * 1000, 2), round((time.perf_counter() - tb) * 1000, 1)))
        if trace:
            paths.log("fold 걸음 (시각, 지역 바꾸기, 기다림 ms): %s" % trace)
    finally:
        if gen == _fold_gen[0]:
            if W1 < W:
                # 접기의 끝: 창을 제 크기로 한 번 줄인다. 보이는 곳은 이미 그 폭이라 아무것도 바뀌어 보이지 않지만, 웹 보기는 창 크기가
                # 바뀐 것을 한 번 받아 한 장을 놓친다 - 화면의 판들이 다 옮겨 간 뒤에 (가장자리와 판들은 같은 때 끝난다)
                time.sleep(0.12)
            if gen == _fold_gen[0]:
                _U.SetWindowPos(h, None, L1, T, W1, H, flags)
                _region(h, None, H)


def _morph_resize(h, gen, L, T, W, H, L1, W1, flags, ease, delay, dur):
    """지역을 못 쓸 때: 창 크기를 걸음마다 (화면 한 장에 한 걸음)."""
    end = time.perf_counter() + delay
    while time.perf_counter() < end - .002:
        time.sleep(.001)
    t0, last = time.perf_counter(), None
    while gen == _fold_gen[0]:
        u = min(1.0, (time.perf_counter() - t0) / dur)
        e = ease(u) if ease else u
        box = (int(round(L + (L1 - L) * e)), int(round(W + (W1 - W) * e)))
        if box != last:
            last = box
            _U.SetWindowPos(h, None, box[0], T, box[1], H, flags)
        if u >= 1:
            break
        _vsync()


def fold(delta, quiet=False, ease=None, delay=0.0, dur=0.4):
    """오른쪽 가장자리를 delta(논리 px, 음수 = 당김)만큼. 움직임이 끝날 때까지 기다린다. 창이 움직였으면 True."""
    _fold[0] = max(0, _fold[0] - int(delta))
    _fold_gen[0] += 1
    gen = _fold_gen[0]
    h = hwnd()
    if not h:
        return False
    s = _scale(h)
    dw = int(round(delta * s))
    if _U.IsZoomed(h):
        # 최대화 중에는 화면 안에서만 넓어진다. 되돌아갈 크기만 맞춰 둔다
        n = _normal[0]
        if n:
            _normal[0] = (n[0], n[1], n[2] + dw, n[3])
        _min_size(h, s)
        _on_ui(_layout_child)
        return False
    if delta < 0:
        _min_size(h, s)              # 줄이기 전에
    L, T, W, H = _rect(h)
    W1, L1 = W + dw, L
    if dw > 0:
        # 넓히다 화면 밖으로 나가면 창을 그만큼 왼쪽으로 (함께 옮겨지므로 화면은 떨리지 않는다)
        try:
            mi = win32.monitor_info(_U.MonitorFromWindow(h, MONITOR_DEFAULTTONEAREST))
            if mi is not None and L + W1 > mi.rcWork.right:
                L1 = max(mi.rcWork.left, mi.rcWork.right - W1)
        except Exception:
            pass
    rc = ctypes.wintypes.RECT()
    _U.GetClientRect(h, ctypes.byref(rc))
    _morph[0] = max(rc.right, rc.right + dw)          # 웹 보기는 넓은 쪽에 묶는다 (접힌 채라면 이미 그 폭이다)
    _on_ui(_layout_child)
    flags = SWP_NOZORDER | SWP_NOACTIVATE | 0x0100    # SWP_NOCOPYBITS: 옛 그림을 옮겨 붙이지 않는다
    try:
        if quiet or not _U.IsWindowVisible(h) or not dur:
            _U.SetWindowPos(h, None, L1, T, W1, H, flags)
        else:
            _busy[0] = True
            wm = ctypes.windll.winmm
            wm.timeBeginPeriod(1)                     # 기다림을 1ms 단위로
            try:
                _morph_region(h, gen, L, T, W, H, L1, W1, flags, ease, delay, dur)
            finally:
                wm.timeEndPeriod(1)
                _busy[0] = False
    finally:
        if gen == _fold_gen[0]:
            _morph[0] = 0
            _on_ui(_layout_child)                     # 접힌 채면 창 폭 + 접은 폭 = 그대로, 펼쳤으면 창 폭 = 그대로
    if delta > 0:
        _min_size(h, s)              # 넓힌 뒤에
    return True


def set_bg(color):
    """창 바탕 (WinForms 와 WebView2 가 새 그림 전에 칠하는 빛)."""
    win = _WIN[0]
    form = getattr(win, "native", None) if win else None
    if form is None:
        return
    try:
        from System import Func, Type
        from System.Drawing import Color
        r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)

        def _set():
            form.BackColor = Color.FromArgb(255, r, g, b)
            form.browser.webview.DefaultBackgroundColor = Color.FromArgb(255, r, g, b)
        form.Invoke(Func[Type](_set))
    except Exception:
        paths.log("ui.set_bg 실패: " + traceback.format_exc())


def begin_move():
    """제목줄을 눌렀다. 마우스를 뗄 때까지 창이 따라온다 (최대화 중이면 먼저 복원)."""
    threading.Thread(target=_move_loop, daemon=True).start()


def begin_resize(edge):
    """창 가장자리를 눌렀다 (화면의 .grip). 마우스를 뗄 때까지 창 크기를 따라 바꾼다."""
    if edge in _EDGES:
        threading.Thread(target=_resize_loop, args=(edge,), daemon=True).start()


# ── 창 크기 조절 ──
# 테두리 없는 창(frameless)이라 Windows 가 주는 크기 조절 테두리가 없다. 화면이
# 가장자리에 보이지 않는 손잡이(.grip)를 깔아 두고, 누르면 여기서 마우스를 따라
# 창 크기를 바꾼다. 손을 뗄 때까지만 돈다.
#
# 화면은 창 크기에 비례해서 커지고 작아진다. 기준 크기(BASE)에서 배율 1 이고,
# 가로 · 세로 중 덜 늘어난 쪽을 따른다 - 그래야 어느 쪽으로 늘려도 넘치지 않고,
# 더 늘어난 쪽은 목록 · 달력이 넓어지는 데 쓰인다. 배율은 WebView2 자체의
# 확대(ZoomFactor)라서 글자 · 선 · 하늘이 흐려지지 않고 그 크기로 새로 그려진다.
def _scale(h):
    try:
        return (_U.GetDpiForWindow(h) or 96) / 96.0
    except Exception:
        return 1.0


def _rect(h):
    r = ctypes.wintypes.RECT()
    _U.GetWindowRect(h, ctypes.byref(r))
    return (r.left, r.top, r.right - r.left, r.bottom - r.top)


# 최대화하기 직전의 창 자리와 크기. 복원할 때 Windows 에 맡기지 않고 여기로 되돌린다 -
# 테두리 없는 창은 창 틀(WinForms)이 기억하는 복원 크기가 실제와 어긋나는 때가 있다.
_normal = [None]
_busy = [False]          # 끌어서 옮기거나 크기를 바꾸는 중 (배율 감시가 끼어들지 않게)


def _restore(h, keep_pos=True):
    _U.ShowWindow(h, SW_RESTORE)
    n = _normal[0]
    if n:
        x, y, w, ht = n
        if not keep_pos:
            x, y = _rect(h)[:2]
        _U.SetWindowPos(h, None, x, y, w, ht, SWP_NOZORDER | SWP_NOACTIVATE)


def _move_loop():
    """제목줄 끌기. pywebview 의 끌기(pywebview-drag-region)는 페이지 좌표로 창
    자리를 셈하는데 화면 배율(ZoomFactor)을 모른다 - 배율이 1 이 아니면 끄는 순간
    창이 튀었고, 최대화(배율 1.8) 상태에서 끌면 최대화 크기 그대로 엉뚱한 자리로
    옮겨져 이상한 창이 됐다. 여기서는 마우스 자리(화면 픽셀)만 본다.

    최대화 중에 끌면 Windows 처럼 먼저 원래 크기로 돌아오고, 누른 자리가 제목줄의
    같은 비율 위치에 오도록 창이 마우스 아래로 온다."""
    h = hwnd()
    if not h:
        return
    p = ctypes.wintypes.POINT()
    if not _U.GetCursorPos(ctypes.byref(p)):
        return
    x0, y0 = p.x, p.y
    L, T, w, ht = _rect(h)
    maxed = bool(_U.IsZoomed(h))
    _busy[0] = True
    try:
        while _U.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
            if _U.GetCursorPos(ctypes.byref(p)):
                dx, dy = p.x - x0, p.y - y0
                if maxed:
                    if abs(dx) + abs(dy) >= 6:              # 두 번 누르기와 구별한다
                        fx = (x0 - L) / float(max(1, w))
                        _restore(h, keep_pos=False)
                        _, _, w, ht = _rect(h)
                        L, T = p.x - int(fx * w), p.y - (y0 - T)
                        x0, y0 = p.x, p.y
                        _U.SetWindowPos(h, None, L, T, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
                        maxed = False
                elif dx or dy:
                    _U.SetWindowPos(h, None, L + dx, T + dy, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
            time.sleep(0.008)
    finally:
        _busy[0] = False
    _fit_dpi(h)


# ── 모니터마다 다른 배율 ──
# 창 프로세스는 모니터별 배율을 안다고 선언한다 (Per-Monitor v2, main 에서). 예전의
# "시스템 배율" 모드에서는 배율이 다른 모니터로 옮기면 Windows 가 원래 배율로 그린
# 그림을 늘려서 보여 줘 곡선 · 글자가 뿌옇게 됐다. 이제 WebView2 가 옮겨 간 모니터의
# 배율로 새로 그린다. 창 크기는 Windows 가 바꿔 주지 않으므로, 배율이 바뀌면 여기서
# 같은 논리 크기가 되도록 맞춘다 (100% 모니터의 1050px 창이 150% 모니터에서도 1050).
_dpi = [0]


def _fit_dpi(h=None):
    h = h or hwnd()
    if not h:
        return
    d = _U.GetDpiForWindow(h) or 96
    old, _dpi[0] = _dpi[0], d
    if not old or old == d or _U.IsZoomed(h):
        return
    x, y, w, ht = _rect(h)
    k = d / float(old)
    nw, nh = int(round(w * k)), int(round(ht * k))
    # 마우스가 있던 자리(보통 제목줄)를 기준으로 줄이고 늘린다 - 창이 손에서 빠져나가지 않게
    p = ctypes.wintypes.POINT()
    if _U.GetCursorPos(ctypes.byref(p)) and x <= p.x <= x + w and y <= p.y <= y + ht:
        x = p.x - int((p.x - x) * k)
        y = p.y - int((p.y - y) * k)
    _U.SetWindowPos(h, None, x, y, nw, nh, SWP_NOZORDER | SWP_NOACTIVATE)
    paths.log("ui: 모니터 배율 %d → %d, 창을 %dx%d 로 맞췄다" % (old, d, nw, nh))


def watch_dpi():
    """Win+Shift+방향키처럼 끌지 않고 모니터를 옮기는 때도 잡는다 (0.5초마다 본다)."""
    while True:
        time.sleep(0.5)
        try:
            if not _busy[0]:
                _fit_dpi()
        except Exception:
            pass


def _resize_loop(edge):
    h = hwnd()
    if not h or _U.IsZoomed(h):
        return
    r, p = ctypes.wintypes.RECT(), ctypes.wintypes.POINT()
    if not (_U.GetWindowRect(h, ctypes.byref(r)) and _U.GetCursorPos(ctypes.byref(p))):
        return
    L, T, R, B, x0, y0 = r.left, r.top, r.right, r.bottom, p.x, p.y
    s = _scale(h)
    mw, mh = int((MIN_W - _fold[0]) * s), int(MIN_H * s)
    last = None
    _busy[0] = True
    try:
        _resize_drag(h, edge, L, T, R, B, x0, y0, mw, mh, p, last)
    finally:
        _busy[0] = False


def _resize_drag(h, edge, L, T, R, B, x0, y0, mw, mh, p, last):
    while _U.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
        if _U.GetCursorPos(ctypes.byref(p)):
            dx, dy = p.x - x0, p.y - y0
            l, t, rr, b = L, T, R, B
            if "l" in edge:
                l = min(L + dx, R - mw)
            if "r" in edge:
                rr = max(R + dx, L + mw)
            if "t" in edge:
                t = min(T + dy, B - mh)
            if "b" in edge:
                b = max(B + dy, T + mh)
            if (l, t, rr, b) != last:
                last = (l, t, rr, b)
                _U.SetWindowPos(h, None, l, t, rr - l, b - t, SWP_NOZORDER | SWP_NOACTIVATE)
        time.sleep(0.012)


def client_size():
    """창 안쪽 크기 (논리 px). 모르면 None."""
    hh = hwnd()
    rc = ctypes.wintypes.RECT()
    if not hh or not _U.GetClientRect(hh, ctypes.byref(rc)):
        return None
    s = _scale(hh)
    return rc.right / s, rc.bottom / s


def set_zoom(z):
    """화면 배율 = WebView2 자체의 확대(ZoomFactor). 글자 · 선 · 하늘이 흐려지지 않고 그 크기로 새로 그려진다."""
    win = _WIN[0]
    form = getattr(win, "native", None) if win else None
    if form is None:
        return
    try:
        from System import Func, Type        # pythonnet - pywebview 가 이미 불러 두었다

        def _set():
            form.browser.webview.ZoomFactor = z
        form.Invoke(Func[Type](_set))
    except Exception:
        paths.log("ui.set_zoom 실패: " + traceback.format_exc())


def place_once():
    """창을 처음 보일 때 지금 쓰고 있는 모니터 한가운데에 놓는다.

    pywebview 는 핸들이 생긴 뒤에야 StartPosition 을 CenterScreen 으로 바꾼다.
    WinForms 는 그 값을 창을 처음 보일 때 한 번만 보므로 이미 늦었고, 창은
    기본 자리(156,156)에 그대로 남는다. 그래서 직접 놓는다.

    주 모니터가 아니라 마우스가 있는 모니터에 놓는다. 모니터가 둘일 때
    주 모니터에 고정하면 "늘 왼쪽 화면에서 열린다" 가 된다.

    한 번만 한다. 사용자가 옮겨 둔 창을 숨겼다 다시 열 때 제자리로 끌어오면
    옮긴 뜻을 무시하는 것이다.
    """
    if _placed[0]:
        return
    h = hwnd()
    if not h:
        return
    _placed[0] = True
    try:
        if _U.IsZoomed(h):                     # 최대화해 둔 창은 건드리지 않는다
            return
        pt = ctypes.wintypes.POINT()
        mon = None
        if _U.GetCursorPos(ctypes.byref(pt)):
            mon = _U.MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)
        if not mon:
            mon = _U.MonitorFromWindow(h, MONITOR_DEFAULTTONEAREST)
        mi = win32.monitor_info(mon)
        if mi is None:
            return
        # 크기도 여기서 바로잡는다. pywebview(WinForms)는 배율 125% 에서 요청한 크기보다
        # 6% 가량 작은 창을 만든다 (900×560 을 달라 했는데 885×522 로 떠 있었다).
        s = _scale(h)
        wide, high = int(round((DEFAULT_W - _fold[0]) * s)), int(round(DEFAULT_H * s))
        work = mi.rcWork
        x = work.left + (work.right - work.left - wide) // 2
        y = work.top + (work.bottom - work.top - high) // 2
        # 창이 모니터보다 크면 가운데로 두었을 때 제목줄이 화면 밖으로 나간다
        x = max(work.left, min(x, work.right - wide))
        y = max(work.top, min(y, work.bottom - high))
        wide, high = min(wide, work.right - work.left), min(high, work.bottom - work.top)
        _U.SetWindowPos(h, None, x, y, wide, high, SWP_NOZORDER | SWP_NOACTIVATE)
        paths.log("ui.place_once: %dx%d 창을 (%d, %d) 에 놓았다" % (wide, high, x, y))
    except Exception:
        paths.log("ui.place_once 실패: " + traceback.format_exc())
_hwnd_cache = None


def hwnd():
    """이 프로세스가 가진 우리 앱의 최상위 창 핸들.

    제목으로 찾는다. 짓는 쪽(아래 create_window)과 찾는 쪽이 같은 값을
    봐야 하므로 둘 다 paths.APP_NAME 을 쓴다 - 예전에는 양쪽에 문자열을
    따로 적어 둬서, 한쪽만 고치면 창을 영영 못 찾는다.
    """
    global _hwnd_cache
    if _hwnd_cache and _U.IsWindow(_hwnd_cache):
        return _hwnd_cache
    from ctypes import wintypes
    me = os.getpid()
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        pid = wintypes.DWORD()
        _U.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value != me:
            return True
        n = _U.GetWindowTextLengthW(h)
        if n:
            b = ctypes.create_unicode_buffer(n + 1)
            _U.GetWindowTextW(h, b, n + 1)
            if b.value == paths.APP_NAME:
                r = wintypes.RECT()
                _U.GetWindowRect(h, ctypes.byref(r))
                found.append((r.right - r.left, h))
        return True

    _U.EnumWindows(cb, 0)
    if not found:
        return None
    _hwnd_cache = max(found)[1]          # 트레이 툴팁 같은 작은 창을 피한다
    return _hwnd_cache


def _memory(low):
    """숨은 동안 WebView2 에 메모리를 덜 쓰라고 한다 (MemoryUsageTargetLevel). 트레이 앱이라 창은 대개 숨어 있다 -
    그동안 렌더러 · GPU 가 쥐고 있던 그림 조각을 내려놓는다. 보이기 직전에 되돌린다 (2026-12-01, 가볍게)."""
    win = _WIN[0]
    form = getattr(win, "native", None) if win else None
    if form is None:
        return
    try:
        from System import Func, Type
        from Microsoft.Web.WebView2.Core import CoreWebView2MemoryUsageTargetLevel as Level

        def _set():
            core = form.browser.webview.CoreWebView2
            if core is not None:
                core.MemoryUsageTargetLevel = Level.Low if low else Level.Normal
        form.Invoke(Func[Type](_set))
    except Exception:
        paths.log("ui.memory 실패: " + traceback.format_exc())


def hide():
    """숨겼으면 True."""
    h = hwnd()
    if h:
        _U.ShowWindow(h, SW_HIDE)
        _memory(True)
        return True
    return False


def focus():
    """숨어 있거나 최소화된 창을 다시 보여준다."""
    h = hwnd()
    if not h:
        paths.log("ui.focus: 창 핸들을 찾지 못했다")
        return
    place_once()                 # 보이기 전에 자리를 잡는다 (처음 한 번만)
    _memory(False)
    _U.ShowWindow(h, SW_SHOW)
    # SW_RESTORE 를 무조건 부르면 최대화해 둔 창이 원래 크기로 줄어든다.
    # 최소화된 것만 되돌린다.
    if _U.IsIconic(h):
        _U.ShowWindow(h, SW_RESTORE)
    _U.SetForegroundWindow(h)
    _U.BringWindowToTop(h)
    _nudge(h)


def _nudge(h):
    """숨김·최소화에서 돌아오면 WebView2 가 내용을 다시 그리지 않는 때가 있다.
    창 크기를 1px 흔들어 강제로 다시 그리게 한다."""
    from ctypes import wintypes
    r = wintypes.RECT()
    if not _U.GetWindowRect(h, ctypes.byref(r)):
        return
    w, ht = r.right - r.left, r.bottom - r.top
    SWP_NOZORDER = 0x0004
    _U.SetWindowPos(h, None, r.left, r.top, w - 1, ht - 1, SWP_NOZORDER)
    _U.SetWindowPos(h, None, r.left, r.top, w, ht, SWP_NOZORDER)




def ready():
    """창이 실제로 만들어졌는지 (처음 앞으로 부를 때를 잰다)."""
    return bool(hwnd())


# ---------------- 작업 표시줄 단추의 수 (놓친 일) ----------------
# ITaskbarList3::SetOverlayIcon. 창이 다른 창 뒤에 있어도 작업 표시줄에서 빨간 수가 보인다 -
# 창을 열지 않아도 확인할 일이 있는지 안다. COM 은 ctypes 로 직접 부른다 (vtable 18 번).
_overlay = [None, -1]          # [쓰지 않음, 지금 수]


def _taskbar():
    """ITaskbarList3 를 그때그때 만든다 (부르는 스레드가 매번 다를 수 있다 - COM 은 만든 스레드에서 써야 한다)."""
    ole = ctypes.windll.ole32
    ole.CoInitialize(None)
    clsid = (ctypes.c_byte * 16).from_buffer_copy(bytes.fromhex("44f3fd566dfdd011958a006097c9a090"))   # CLSID_TaskbarList
    iid = (ctypes.c_byte * 16).from_buffer_copy(bytes.fromhex("91fb1aea289e864b90e99e9f8a5eefaf"))     # IID_ITaskbarList3
    p = ctypes.c_void_p()
    if ole.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(p)) != 0 or not p:
        return None
    vt = ctypes.cast(ctypes.cast(p, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt[3])(p)                      # HrInit
    return p, vt


def _hicon(img):
    """PIL RGBA 그림 → HICON (32비트 알파)."""
    g = ctypes.windll.gdi32
    w, h = img.size

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                    ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32), ("biYPelsPerMeter", ctypes.c_int32),
                    ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32)]

    class ICONINFO(ctypes.Structure):
        _fields_ = [("fIcon", ctypes.c_int), ("xHotspot", ctypes.c_uint32), ("yHotspot", ctypes.c_uint32),
                    ("hbmMask", ctypes.c_void_p), ("hbmColor", ctypes.c_void_p)]

    bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    g.CreateDIBSection.restype = ctypes.c_void_p
    color = g.CreateDIBSection(None, ctypes.byref(bih), 0, ctypes.byref(bits), None, 0)
    r, gg, b, a = img.split()
    from PIL import Image
    raw = Image.merge("RGBA", (b, gg, r, a)).tobytes()
    ctypes.memmove(bits, raw, len(raw))
    g.CreateBitmap.restype = ctypes.c_void_p
    mask = g.CreateBitmap(w, h, 1, 1, None)
    ii = ICONINFO(1, 0, 0, mask, color)
    _U.CreateIconIndirect.restype = ctypes.c_void_p
    hi = _U.CreateIconIndirect(ctypes.byref(ii))
    g.DeleteObject(ctypes.c_void_p(color)); g.DeleteObject(ctypes.c_void_p(mask))
    return hi


def badge_image(n, size):
    """빨간 네모 위에 흰 수 (XX: 빨강 하나, 모서리 0). 크게 그려 줄인다."""
    from PIL import Image, ImageDraw, ImageFont
    from core import tokens
    big = size * 4
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    red = tokens.DAY["late"]
    d.rectangle((0, 0, big - 1, big - 1), fill=tuple(int(red[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    label = "9+" if n > 9 else str(n)
    font = None
    for path in paths.font_paths("LazyScheduler-Card-500.ttf"):
        try:
            font = ImageFont.truetype(path, int(big * (0.78 if len(label) == 1 else 0.6)))
            break
        except Exception:
            continue
    d.text((big / 2, big / 2), label, font=font, anchor="mm", fill=(255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


def set_overlay(n):
    """작업 표시줄 단추에 놓친 일의 수. 0 이면 지운다."""
    n = max(0, int(n or 0))
    if n == _overlay[1]:
        return
    h = hwnd()
    if not h:
        return
    try:
        tb = _taskbar()
        if tb is None:
            return
        p, vt = tb
        icon = _hicon(badge_image(n, 32)) if n else None
        f = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p)(vt[18])
        f(p, ctypes.c_void_p(h), ctypes.c_void_p(icon) if icon else None, "놓친 일 %d" % n if n else None)
        if icon:
            _U.DestroyIcon(ctypes.c_void_p(icon))
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(p)                 # Release
        _overlay[1] = n
    except Exception:
        paths.log("작업 표시줄 수 표시 실패" + chr(10) + traceback.format_exc())


# ---------------- 어디서든 문장 칸 (전역 단축키) ----------------
# 작은 창 하나 (제목 CAPTURE_TITLE). 지금 보고 있는 화면의 가운데 위 (높이의 1/5)에 뜨고, 넣거나 닫으면
# 숨기고 원래 앞에 있던 창으로 돌려보낸다.
CAPTURE_TITLE = paths.APP_NAME + " · 문장 칸"
CAPTURE_W = 640


def _titled(title):
    from ctypes import wintypes
    me, found = os.getpid(), []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        pid = wintypes.DWORD()
        _U.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == me:
            n = _U.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(n + 1)
            _U.GetWindowTextW(h, b, n + 1)
            if b.value == title:
                found.append(h)
        return True
    _U.EnumWindows(cb, 0)
    return found[0] if found else None


def show_capture(back=None, height=None):
    """문장 칸 창을 앞에 있던 창의 화면 위쪽 가운데에 띄운다."""
    h = _titled(CAPTURE_TITLE)
    if not h:
        return False
    from platforms.win import win32
    mon = _U.MonitorFromWindow(ctypes.c_void_p(back), MONITOR_DEFAULTTONEAREST) if back else None
    mi = win32.monitor_info(mon) if mon else None
    if mi is None:
        mi = win32.monitor_info(_U.MonitorFromPoint(ctypes.wintypes.POINT(0, 0), 1))
    s = _scale(h)
    r = ctypes.wintypes.RECT()
    _U.GetWindowRect(h, ctypes.byref(r))
    w = int(CAPTURE_W * s)
    ht = int(height * s) if height else (r.bottom - r.top)
    if mi is not None:
        wk = mi.rcWork
        x = wk.left + ((wk.right - wk.left) - w) // 2
        y = wk.top + (wk.bottom - wk.top) // 5
        HWND_TOPMOST = ctypes.c_void_p(-1)
        _U.SetWindowPos(h, HWND_TOPMOST, x, y, w, ht, 0)
    _U.ShowWindow(h, SW_SHOW)
    _U.SetForegroundWindow(h)
    _U.BringWindowToTop(h)
    return True


def fit_capture(height):
    """내용의 높이(논리 px)에 맞춰 문장 칸 창의 높이만 바꾼다."""
    h = _titled(CAPTURE_TITLE)
    if not h:
        return
    r = ctypes.wintypes.RECT()
    _U.GetWindowRect(h, ctypes.byref(r))
    _U.SetWindowPos(h, None, r.left, r.top, r.right - r.left, int(height * _scale(h)), SWP_NOZORDER | SWP_NOACTIVATE)


def hide_capture(back=None):
    h = _titled(CAPTURE_TITLE)
    if h:
        _U.ShowWindow(h, SW_HIDE)
    if back:
        try:
            _U.SetForegroundWindow(ctypes.c_void_p(back))
        except Exception:
            pass
