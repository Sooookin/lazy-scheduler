# -*- coding: utf-8 -*-
"""작업표시줄 알림영역(트레이) 아이콘. 창을 닫아도 여기서 바로 다시 열 수 있다."""
import os, threading, traceback

from desktop import paths

BASE = paths.RES_DIR
_icon = None
_title = None                   # 아이콘이 생기기 전에 받은 제목 (생기면 바로 얹는다)


def _tray_size():
    """Windows 가 알림영역에 쓰는 크기 (배율 100%%에서 16)."""
    try:
        import ctypes
        return ctypes.windll.user32.GetSystemMetrics(49) or 16   # SM_CXSMICON
    except Exception:
        return 16


def _image():
    """알림영역 아이콘. 필요한 크기로 "그려둔" 그림을 그대로 쓴다.

    큰 그림을 넣으면 Windows 가 16px 로 축소하면서 흐려진다. app.ico 에는
    크기별로 따로 그린 프레임이 들어 있으므로(gen_icon.py) 그중 맞는 것을 꺼낸다.
    """
    from PIL import Image
    n = _tray_size()
    try:
        ico = Image.open(paths.ICON)
        avail = sorted(ico.ico.sizes())
        pick = next((s for s in avail if s[0] >= n), avail[-1])
        ico.size = pick
        im = ico.convert("RGBA")
        return im if im.size == (n, n) else im.resize((n, n), Image.LANCZOS)
    except Exception:
        pass
    for name in (f"icon-{n}.png", "icon-16.png", "icon.png"):
        png = os.path.join(paths.WEB_DIR, name)
        if os.path.exists(png):
            im = Image.open(png).convert("RGBA")
            return im if im.size == (n, n) else im.resize((n, n), Image.LANCZOS)
    return Image.new("RGBA", (n, n), (13, 44, 54, 255))


def _quit(cb):
    """아이콘을 먼저 없애고 종료 (잔상 아이콘 방지)."""
    try:
        if _icon is not None:
            _icon.visible = False
    except Exception:
        pass
    cb()


def start(on_open, on_test, on_quit, subtitle=lambda: paths.APP_NAME):
    """트레이 아이콘을 별도 스레드에서 띄운다.

    실패를 조용히 넘기면 안 된다. 아이콘이 없으면 창을 닫았을 때 프로그램이
    살아 있다는 표시가 아무것도 남지 않아서 "그냥 꺼졌다" 로 보인다.
    """
    # 아이콘을 짓는 일(pystray · PIL 을 처음 불러오고 app.ico 를 푸는 데 0.2초)도
    # 트레이 스레드에서 한다. 예전에는 메인 스레드에서 해서 그만큼 앱 창이 늦게 떴다.
    threading.Thread(target=_run, args=(on_open, on_test, on_quit), daemon=True).start()


def _run(on_open, on_test, on_quit):
    global _icon
    try:
        import pystray
        from pystray import MenuItem as Item
    except Exception:
        paths.log("tray: pystray 임포트 실패" + chr(10) + traceback.format_exc())
        return

    menu = pystray.Menu(
        Item("열기", lambda: on_open(), default=True),
        pystray.Menu.SEPARATOR,
        Item("알림 미리보기", lambda: on_test()),
        pystray.Menu.SEPARATOR,
        Item("완전히 종료", lambda: _quit(on_quit)),
    )
    try:
        icon = pystray.Icon("lazyscheduler", _image(), _title or paths.APP_NAME, menu)
    except Exception:
        paths.log("tray: 아이콘 생성 실패" + chr(10) + traceback.format_exc())
        return
    _icon = icon
    try:
        icon.run()
    except Exception:
        # 스레드에서 터지면 빌드본은 stderr 가 없어 흔적도 없이 사라진다
        paths.log("tray: run 실패" + chr(10) + traceback.format_exc())


_base_image = None
_badge = 0


def _badge_image(base, n):
    """놓친 일의 수를 아이콘 오른쪽 위에 얹는다 - 빨간 네모에 흰 수 (XX: 빨강 하나, 모서리 0).
    크게 그린 뒤 줄여 16px 에서도 또렷하게."""
    from PIL import Image, ImageDraw, ImageFont
    from core import tokens
    size = base.width
    big = size * 4
    img = base.resize((big, big), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    r = int(big * 0.62)
    red = tokens.DAY["late"]
    d.rectangle((big - r, 0, big - 1, r - 1), fill=tuple(int(red[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    label = "9+" if n > 9 else str(n)
    font = None
    for path in paths.font_paths("LazyScheduler-Card-500.ttf"):
        try:
            font = ImageFont.truetype(path, int(r * (0.86 if len(label) == 1 else 0.62)))
            break
        except Exception:
            continue
    d.text((big - r / 2, r / 2), label, font=font, anchor="mm", fill=(255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


def set_badge(n):
    """알림영역 아이콘에 놓친 일의 수를 표시한다. 0 이면 원래 아이콘으로."""
    global _base_image, _badge
    if _icon is None or n == _badge:
        return
    try:
        if _base_image is None:
            _base_image = _image()
        _icon.icon = _badge_image(_base_image, n) if n else _base_image
        _badge = n
    except Exception:
        paths.log("tray: 배지 표시 실패" + chr(10) + traceback.format_exc())


def set_title(text):
    global _title
    _title = text
    text = text if len(text) <= 120 else text[:119] + "…"      # Windows 툴팁은 127자까지
    if _icon is not None:
        try:
            _icon.title = text
        except Exception:
            pass


def stop():
    """아이콘을 먼저 숨기고 멈춘다. 그냥 프로세스를 끝내면 알림영역에 잔상이 남는다."""
    if _icon is not None:
        try:
            _icon.visible = False
        except Exception:
            pass
        try:
            _icon.stop()
        except Exception:
            pass
