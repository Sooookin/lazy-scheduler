# -*- coding: utf-8 -*-
"""원본 TTF 에서 창 화면이 쓸 woff2 를 만든다.

    python tools/build_fonts.py
    python tools/build_fonts.py --check    다시 만들어야 하면 1 로 끝난다

글꼴이 두 벌 필요하다.

    Paperlogy-*.ttf        알림 카드(toast.py)와 트레이(tray.py)가 PIL 로 직접
                           그릴 때 쓴다. PIL 은 woff2 를 읽지 못한다.
    web/fonts/*.woff2      창 화면(WebView2)이 쓴다. TTF 를 그대로 물리면
                           한 벌에 660KB 라 첫 그림이 늦다. woff2 는 160KB.

글자를 추려내지 않는다. 일정 제목에는 어떤 한글이든 들어올 수 있고, 없는
글자는 조용히 네모로 나온다. 한글 11,172자를 통째로 담고 압축만 한다.

예전에는 이 변환을 그때그때 손으로 했다. 무엇으로 만들었는지 남지 않아
Bold 를 더할 때 앞의 두 벌과 같은 방법인지 확인할 길이 없었다.

숫자 · 영문 글자 · 문장 부호(공백과 가운뎃점은 빼고)는 Manrope 로 쓴다 (2026-11-30, 견본판에서 사용자가 골랐다.
그 전에는 영문만 Inter, 숫자는 Paperlogy). 한글은 Paperlogy 그대로.
Manrope 의 기본 숫자는 너비가 제각각이라 시각 열이 흔들린다. 그래서 tnum(같은 너비 숫자)의 글리프를 기본 자리에
박아 넣는다 - CSS 의 font-variant-numeric 을 모르는 canvas(시계의 광학 간격 OPT)도 같은 숫자를 잰다.
창 화면에만 쓰므로 이 글자들만 추려 담고, 굵기는 축 그대로 300-500 을 남긴다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "web", "fonts")

# (원본, 내놓을 이름, CSS 의 font-weight)
FACES = [
    ("Paperlogy-3Light.ttf",   "paperlogy-300.woff2", 300),
    ("Paperlogy-4Regular.ttf", "paperlogy-400.woff2", 400),
    ("Paperlogy-5Medium.ttf",  "paperlogy-500.woff2", 500),
]


# 숫자 · 영문 한 벌: (원본, 내놓을 이름). 글자는 LATIN_RANGE 만 - style.css 의 unicode-range 와 같아야 한다
LATIN = ("Manrope[wght].ttf", "manrope-latin.woff2")
LATIN_RANGE = [(0x21, 0x7E), (0xC0, 0xD6), (0xD8, 0xF6), (0xF8, 0xFF)]


def convert(src, dst):
    from fontTools.ttLib import TTFont
    f = TTFont(src)
    f.flavor = "woff2"
    f.save(dst)
    f.close()


def convert_latin(src, dst):
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    from fontTools import subset
    f = TTFont(src)
    f = instancer.instantiateVariableFont(f, {"wght": (300, 500)})
    tabular_digits(f)
    # 한 번 써서 다시 읽는다: 갓 잘라 낸 가변 글꼴의 gvar 는 변화가 없는 글리프를 빼먹어 subset 이 넘어진다
    import io
    buf = io.BytesIO()
    f.save(buf)
    buf.seek(0)
    f = TTFont(buf)
    opt = subset.Options()
    # liga · calt 는 뺀다: Manrope 는 "->" 같은 것을 화살표로 이어 붙인다 (일정 이름은 친 그대로 보여야 한다)
    opt.layout_features = ["kern", "ccmp", "locl", "mark", "mkmk"]
    opt.name_IDs = ["*"]
    opt.flavor = "woff2"
    sub = subset.Subsetter(opt)
    sub.populate(unicodes=[c for a, b in LATIN_RANGE for c in range(a, b + 1)])
    sub.subset(f)
    f.flavor = "woff2"
    f.save(dst)
    f.close()


def tabular_digits(f):
    """0-9 의 기본 글리프를 tnum 의 같은 너비 글리프로 바꿔 단다 (cmap 만 고친다)."""
    sub = {}
    gsub = f["GSUB"].table
    for rec in gsub.FeatureList.FeatureRecord:
        if rec.FeatureTag != "tnum":
            continue
        for i in rec.Feature.LookupListIndex:
            for st in gsub.LookupList.Lookup[i].SubTable:
                st = getattr(st, "ExtSubTable", st)
                sub.update(getattr(st, "mapping", {}) or {})
    for t in f["cmap"].tables:
        if not t.isUnicode():
            continue
        for c in range(0x30, 0x3A):
            g = t.cmap.get(c)
            if g in sub:
                t.cmap[c] = sub[g]
    cm = f.getBestCmap()
    widths = {f["hmtx"][cm[c]][0] for c in range(0x30, 0x3A)}
    assert len(widths) == 1, "tnum 을 박지 못했다: 숫자 너비 %s" % sorted(widths)


def main():
    check = "--check" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    stale = []
    jobs = [(n, o, w, convert) for n, o, w in FACES] + [(LATIN[0], LATIN[1], 0, convert_latin)]
    for name, out_name, weight, conv in jobs:
        src = os.path.join(ROOT, "assets", "fonts", name)
        dst = os.path.join(OUT, out_name)
        if not os.path.exists(src):
            sys.exit("원본 글꼴이 없다: %s" % src)
        fresh = os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src)
        if check:
            if not fresh:
                stale.append(out_name)
            continue
        if fresh:
            print("%-22s 그대로 (원본이 더 새것이 아니다)" % out_name)
            continue
        conv(src, dst)
        print("%-22s %6.0f KB  (weight %s)" % (out_name, os.path.getsize(dst) / 1024, weight or "300-500"))

    if check:
        if stale:
            print("다시 만들어야 한다: %s → python tools/build_fonts.py" % ", ".join(stale))
            return 1
        print("web/fonts 는 최신이다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
