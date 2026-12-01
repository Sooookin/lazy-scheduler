# -*- coding: utf-8 -*-
"""디자인 값의 유일한 출처.

색과 굵기는 세 군데서 쓰인다.

    web/style.css   창 화면        (:root 블록을 여기서 만들어 넣는다)
    toast.py        알림 카드      (PIL 로 직접 그린다 - 여기서 바로 읽는다)
    tray.py         트레이 아이콘

예전에는 같은 색을 각자 적어 뒀다. 바탕을 한 단계 밝히려고 style.css 를
고치면 알림 카드만 예전 색으로 남아, 나란히 뜨면 종이 두 장의 색이 달랐다.
손으로 맞추는 한 언젠가 또 어긋난다.

이제 파이썬 쪽은 이 파일을 그대로 읽고, CSS 쪽은

    python tools/gen_tokens.py

가 :root 블록을 다시 써 넣는다. 어긋나면 테스트(test_tokens.py)가 잡는다.

나중에 다른 형태의 앱을 붙일 때도 사본을 하나 더 만들지 말고 여기서 읽는다.
"""

# ---------------- 색 ----------------
# 이 화면의 색은 두 층이다.
#
#   LIGHT   해 높이로 섞을 재료. 화면에서 실제로 보이는 바탕 · 면 · 글자색은
#           이것들을 낮 · 밤 사이로 섞어서 그때그때 만든다 (web/sky.js 의 applyLight).
#   COLOR   섞이지 않는 것들. 벽돌빛(지난 것) 처럼 뜻이 고정된 색과,
#           알림 카드 · 트레이 아이콘처럼 파이썬이 직접 그리는 곳의 값이다.
#
# 예전에는 COLOR 하나뿐이었다. 바탕이 고정이었으니 그걸로 충분했다.
# 이제 아침 · 낮 · 노을 · 밤이 다른 색이므로, 고정값으로 적어 두면 거짓이 된다.

# 낮 · 밤의 재료. 이름은 web/sky.js 의 LIT 목록과 1:1 로 맞춘다.
# 2026-11 '해시계 판' (시제품 28판, 사용자 확정): 화면은 한 덩어리 기계의 단면이다. 구멍 뚫린 판(바탕) 위에
# 같은 재료의 판들이 솟거나 파인다 - 손이 닿거나 손에 드는 것은 솟고(오늘 · 단추 · 시계 칸 · 앞날),
# 담아 두는 것은 파인다(언제든 쟁반 · 해시계 판면). 빛은 왼쪽 위 하나. 색은 2026-11-30 부터 백자 + 파스텔 옥빛 (아래 LIGHT).
# 낮의 이름 · 밤의 이름(-n, 또는 짝: panel/night · ink/pale · teal/teal-lit …)은 sky.js 가 dk(0 낮 ~ 1 밤)로 섞는다.
LIGHT = {
    # 면 (같은 재료, 높이마다 한 단씩 밝다). 2026-11-30 색 다듬기 (사용자 확정 'A3 백자와 파스텔 옥빛'): 재료는 거의 무채인
    # 백자 - 바탕은 노랑 · 파랑 기울기의 가운데. 색(옥빛)은 뜻이 있는 곳에만 (지금 · 끝냄 · 새로 만들기 · 렌즈).
    # 유약 면(오늘 · 렌즈 · 시계 창)은 매끈한 반무광, 무유 면(바탕 · 쟁반 · 앞날 · 단추 · 해시계 테)은 고운 입자 (web/tex)
    "panel":    "#ebece9",   # 솟은 판 (앞날 · 시계 칸 · 달력 · 전체 · 설정)
    "night":    "#6e6f6d",
    "base":     "#e4e5e1",   # 구멍 판 (창 바탕, 단추 면)
    "base-n":   "#696a69",
    "today":    "#f8f9f6",   # 가장 높은 판 (오늘 · 떠 있는 종이 · 차림표)
    "today-n":  "#72736f",
    "tray":     "#dbdcd9",   # 파인 쟁반의 바닥 (위 = 그늘)
    "tray-n":   "#55635a",
    "tray2":    "#e0e1de",   # 쟁반 바닥 (아래)
    "tray2-n":  "#59675d",
    "face":     "#e2eadd",   # 해시계 판면 (파인 접시, 아주 옅은 옥빛 유약)
    "face-n":   "#5c6a5f",
    # 시계 창: 시계 칸(바탕 판의 테) 안에 한 단 내려앉은 미색 법랑 문자판 - 윤 없이 위아래 2% 만 (밤에는 어두운 창)
    "dial":     "#f6f5f0",
    "dial-n":   "#536157",
    "dial2":    "#f2f1ec",
    "dial2-n":  "#4e5c52",
    # 렌즈: 오늘 판에서 한 단 더 솟은 같은 재료, 면에 파스텔 옥빛 (왼쪽 위에서 오른쪽 아래로 빛이 흐른다)
    "plate":    "#d6e6d2",
    "plate-n":  "#6b7d6f",
    "plate2":   "#c9dec4",
    "plate2-n": "#657769",
    "plate3":   "#bfd8ba",
    "plate3-n": "#607264",
    # 글자 (오늘 판 #f8f9f6 에서: ink 14:1 · ink2 5.9:1 / 밤 판 #444546 에서: pale 9.6:1 · pale2 5.1:1)
    "ink":      "#282a29",
    "pale":     "#fafaf2",
    "ink2":     "#606361",
    "pale2":    "#e9eae2",
    # 옥빛: 글자 · 선 (teal) 과 면 · 홈 막대 (accent)
    "teal":     "#5a8466",
    "teal-lit": "#dcf0df",
    "accent":   "#8fb89a",
    "accent-lit": "#c3e2c8",
    # 새긴 글자의 바닥 (낮 = 칠 없는 홈, 따뜻한 회색) · 밤 = 밝은 칠을 채운 홈
    "eng":      "#777972",   # 시계 (미색 창 위의 깊은 새김)
    "eng-n":    "#fafaf2",
    "eng2":     "#777972",   # 날짜
    "eng2-n":   "#eff0e8",
    "engk":     "#5f625d",   # 단추 그림
    "engk-n":   "#eeefe6",
    "engkh":    "#464944",   # 단추 그림 (손이 머물 때)
    "engkh-n":  "#fbfbf3",
    "enga":     "#6c977a",   # + (새로 만드는 것은 옥빛이 말한다)
    "enga-n":   "#e4f1e5",
    "engl":     "#3c6147",   # 렌즈의 다음 일
    "engl-n":   "#fdfdf6",
    "num":      "#7a8376",   # 해시계 눈금 숫자
    "num-n":    "#e2e5db",
    # 끝냄 동그라미 (새긴 고랑 · 칠한 구덩이)
    "ring":     "#a3a59c",
    "ring-n":   "#d5d8ce",
    "ok":       "#bcd9c0",   # 끝냄 = 파스텔 옥빛
    "ok-n":     "#a9cdb0",
    "hovf":     "#d9e9da",   # 손이 머문 줄: 가운데가 옅은 옥빛으로 찬다
    "hovf-n":   "#7a897d",
    "lated":    "#e8bcb2",   # 늦음 = 파스텔 장밋빛 칠
    "lated-n":  "#c6988e",
    # 빨강은 하나다 (늦음 = 공휴일 = 되돌릴 수 없는 일) - 차분한 장밋빛 먹
    "late":       "#a86c60",
    "late-lit":   "#f8d6ce",
    "hol":        "#a86c60",
    "hol-lit":    "#f8d6ce",
    "danger":     "#a86c60",
    "danger-lit": "#f8d6ce",
    # 중요: 형광펜. 이름 아랫부분(56~90%)에만 칠한다
    "imp":        "#f1dc9c",
    "imp-lit":    "#6b6243",
    # 해시계의 돌멩이 (잠옷 고깔의 그림자가 시침)
    "stone":    "#3c3d38",
    "stone-n":  "#d2d2ca",
    "eye":      "#f4f4f0",
    "eye-n":    "#97978f",
    "pupil":    "#1a1a18",
    "pupil-n":  "#1f1f1d",
    "lid":      "#f4f4f0",
    "lid-n":    "#7a7a73",
    "hat":      "#9cc2a6",
    "hat-n":    "#c3e2c8",
    "brim":     "#f8f8f4",
    "brim-n":   "#f1f1eb",
    "shc":      "#2e3328",   # 해시계 그림자 (한 덩어리로 칠한 뒤 한 번 옅게 - DEPTH 의 sha)
    "shc-n":    "#000000",
    "arc":      "#8fb89a",   # 지금 → 다음 일 (남은 시간의 호)
    "arc-n":    "#d3ecd7",
    "donem":    "#b0d2b6",   # 끝낸 일의 표
    "donem-n":  "#a9cdb0",
    "holef":    "#dcddd9",   # 구멍의 바닥
    "holef-n":  "#616261",
    # 낮 · 밤 스위치의 작은 하늘 (2026-11-30 캔버스 B '하늘 창'): 낮은 옅은 옥빛 하늘, 밤은 깊은 옥빛 하늘. 손잡이는 해 · 달, 별 셋
    # 2026-12-01 밤 화면 = 낮밤 스위치 B '하늘 창' 움직임 판의 105ms 장면 (사용자: '그 색, 달빛이 은은하게 쬐는 느낌까지, 그 깔끔함'):
    # 판 #767776 의 회색 사다리, 파인 곳(쟁반 · 시계 창 · 해시계 접시)은 홈의 옥빛 #69776b, 글자 · 새김은 달의 미색 #f3f3e9.
    # 같은 날 대비를 올렸다 (사용자: '어두운 곳은 210ms 색을 살짝'): 사다리 한 단 아래(판 #696a69), 파인 곳은 210ms 홈 쪽 옥빛,
    # 글자는 한 단 밝게 - 본문 글자 대비 4.5 이상
    # 달빛은 DEPTH 의 moon(판 위로 비스듬히 드는 옅은 빛) · glow(미색 글자의 은은한 번짐). 밤에는 입자가 없다 (grain · satin)
    "sky1":     "#e6efe2",
    "sky1-n":   "#6d7b6f",
    "sky2":     "#c7ddc2",
    "sky2-n":   "#657367",
    "sun":      "#fffbf0",
    "sun-n":    "#f3f3e9",
    "star":     "#e6eee2",
    "star-n":   "#e6eee2",
    "mshd":     "#24312a",   # 달 그늘 (스위치 손잡이 위를 덮는 원 - 하늘 창 아트보드의 색, 밤에 .62 로 비친다)
}

# 빛과 그늘 (반투명 · 겹친 그림자). 섞지 않고 낮 · 밤 둘 중 하나를 고른다 (sky.js 가 글자를 뒤집는 같은 순간에).
# 화면의 깊이는 모두 여기서 나온다 - 판마다 바깥 그림자(짧은 그늘 + 붙은 그늘 + 1px 모서리)와 안쪽 1px 깎은 면.
# 높이의 사다리: 쟁반(파임) < 앞날(낮게) < 판 · 단추 < 오늘 · 떠 있는 것 < 렌즈 (오늘 판 위에서 한 단 더).
DEPTH = {
    # 판 면의 아주 옅은 빛 결 (왼쪽 위가 밝다) - 판 · 오늘
    "gl":     ("linear-gradient(135deg,rgba(255,254,249,.4),rgba(255,254,249,0) 42%,rgba(67,69,60,.035))",
               "linear-gradient(135deg,rgba(255,255,255,0.07),rgba(255,255,255,0) 42%,rgba(0,0,0,0.048))"),
    "gl-today": ("linear-gradient(135deg,rgba(255,254,249,.35),rgba(255,254,249,0) 45%)",
                 "linear-gradient(135deg,rgba(255,255,255,0.08),rgba(255,255,255,0) 45%)"),
    "hi":     ("rgba(255,254,249,.92)", "rgba(255,255,255,0.13)"),
    "lo":     ("rgba(97,99,86,.22)",  "rgba(0,0,0,0.304)"),
    "sh-panel": ("-4px -4px 9px rgba(255,254,249,0.644),4px 5px 10px rgba(97,99,86,0.154),1px 1px 1.5px rgba(97,99,86,0.126),inset 1px 1px 0 rgba(255,254,249,0.665),inset -1px -1px 0 rgba(67,69,60,0.07),inset 3px 3px 7px rgba(255,254,249,0.28),inset -3px -3px 7px rgba(90,92,80,0.032),-4.5px -4.5px 10px rgba(255,254,249,0.368),4.5px 4.5px 10px rgba(90,92,80,0.076),-9px -9px 22px rgba(255,254,249,0.166),9px 9px 22px rgba(90,92,80,0.034)",
              "-4px -4px 9px rgba(255,255,255,0.056),4px 5px 10px rgba(0,0,0,0.252),1px 1px 1.5px rgba(0,0,0,0.213),inset 1px 1px 0 rgba(255,255,255,0.112),inset -1px -1px 0 rgba(0,0,0,0.168),inset 3px 3px 7px rgba(255,252,240,0.025),inset -3px -3px 7px rgba(0,0,0,0.077),-4.5px -4.5px 10px rgba(255,252,240,0.03),4.5px 4.5px 10px rgba(0,0,0,0.14),-9px -9px 22px rgba(255,252,240,0.015),9px 9px 22px rgba(0,0,0,0.067)"),
    # 오늘: 가장자리가 안으로 둥글게 말려 옆면으로 내려가고, 그 옆면이 곧 바닥의 그늘로 잇는다 (한 덩어리를 빚은 판)
    # 오늘: 가장자리가 부드러운 둔덕으로 바닥에 이어진다 - 안쪽의 빛 · 그늘이 넓게 번져 면이 둥글게 말려 내려가고, 바깥의 빛 · 그늘도
    # 넓고 옅게 번져 판면으로 그대로 녹아든다 (또렷한 모서리 선이 없다 - 한 덩어리를 빚어 올린 둔덕)
    "sh-today": ("inset 6px 6px 12px rgba(255,254,249,.8),inset -6px -6px 14px rgba(67,69,60,.10),-10px -10px 22px rgba(255,254,249,.92),11px 13px 26px rgba(97,99,86,.21),3px 4px 9px rgba(97,99,86,.11)",
                 "inset 6px 6px 12px rgba(255,255,255,0.12),inset -6px -6px 14px rgba(0,0,0,0.24),-10px -10px 22px rgba(255,255,255,0.08),11px 13px 26px rgba(0,0,0,0.4),3px 4px 9px rgba(0,0,0,0.24)"),
    "sh-low": ("-3px -3px 7px rgba(255,254,249,0.63),2px 3px 5px rgba(97,99,86,0.14),.5px .5px 1px rgba(97,99,86,0.14),inset 1px 1px 0 rgba(255,254,249,0.665),inset -1px -1px 0 rgba(67,69,60,0.07),inset 2.4px 2.4px 5.6px rgba(255,254,249,0.26),inset -2.4px -2.4px 5.6px rgba(90,92,80,0.028),-3.6px -3.6px 8px rgba(255,254,249,0.36),3.6px 3.6px 8px rgba(90,92,80,0.068),-7.2px -7.2px 17.6px rgba(255,254,249,0.162),7.2px 7.2px 17.6px rgba(90,92,80,0.031)",
            "-3px -3px 7px rgba(255,255,255,0.05),2px 3px 5px rgba(0,0,0,0.224),.5px .5px 1px rgba(0,0,0,0.224),inset 1px 1px 0 rgba(255,255,255,0.112),inset -1px -1px 0 rgba(0,0,0,0.168),inset 2.4px 2.4px 5.6px rgba(255,252,240,0.023),inset -2.4px -2.4px 5.6px rgba(0,0,0,0.067),-3.6px -3.6px 8px rgba(255,252,240,0.029),3.6px 3.6px 8px rgba(0,0,0,0.125),-7.2px -7.2px 17.6px rgba(255,252,240,0.014),7.2px 7.2px 17.6px rgba(0,0,0,0.06)"),
    "sh-tray": ("inset 3px 4px 8px rgba(97,99,86,0.168),inset 1px 1px 1.5px rgba(97,99,86,0.14),inset -3px -3px 7px rgba(255,254,249,0.595),0 1px 0 rgba(255,254,249,0.63),0 -1px 0 rgba(97,99,86,0.07),inset 4.5px 4.5px 10px rgba(90,92,80,0.08),inset 9px 9px 22px rgba(90,92,80,0.032),inset -4.5px -4.5px 10px rgba(255,254,249,0.34)",
             "inset 3px 4px 8px rgba(0,0,0,0.28),inset 1px 1px 1.5px rgba(0,0,0,0.224),inset -3px -3px 7px rgba(255,255,255,0.05),0 1px 0 rgba(255,255,255,0.07),0 -1px 0 rgba(0,0,0,0.168),inset 4.5px 4.5px 10px rgba(0,0,0,0.141),inset 9px 9px 22px rgba(0,0,0,0.064),inset -4.5px -4.5px 10px rgba(255,252,240,0.024)"),
    "sh-lens": ("-4px -4px 8px rgba(255,254,249,.95),4px 5px 11px rgba(90,92,80,.32),1px 1.5px 2px rgba(90,92,80,.26),inset 1px 1px 0 rgba(255,254,249,.9),inset -1px -1px 0 rgba(90,92,80,.16)",
             "-4px -4px 8px rgba(255,252,240,.05),4px 5px 11px rgba(0,0,0,0.44),1px 1.5px 2px rgba(0,0,0,0.36),inset 1px 1px 0 rgba(255,252,240,.16),inset -1px -1px 0 rgba(0,0,0,0.24)"),
    # 누르는 것 (단추 · 작은 단): 솟은 때와 눌린 때가 같은 일곱 겹이다 - 바깥 셋 · 테 둘 · 안쪽 둘. 겹의 수와 안팎이 같아야
    # 그림자가 한 번에 뒤집히지 않고 이어서 흘러간다 (솟은 단이 판면까지 내려가 파이는 사이가 모두 그려진다)
    "sh-key":   ("-2.5px -2.5px 5px rgba(255,254,249,.92),2.5px 2.5px 5px rgba(97,99,86,.22),.5px .5px 1px rgba(97,99,86,.22),inset .5px .5px 0 rgba(255,254,249,.75),inset -.5px -.5px 0 rgba(67,69,60,.1),inset 0 0 0 rgba(97,99,86,0),inset 0 0 0 rgba(255,254,249,0)", "-2.5px -2.5px 5px rgba(255,255,255,0.13),2.5px 2.5px 5px rgba(0,0,0,0.304),.5px .5px 1px rgba(0,0,0,0.304),inset .5px .5px 0 rgba(255,255,255,0.18),inset -.5px -.5px 0 rgba(0,0,0,0.24),inset 0 0 0 rgba(0,0,0,0),inset 0 0 0 rgba(255,255,255,0)"),
    "sh-press": ("0 0 0 rgba(255,254,249,0),0 0 0 rgba(97,99,86,0),0 0 0 rgba(97,99,86,0),inset 0 0 0 rgba(255,254,249,0),inset 0 0 0 rgba(97,99,86,0),inset 2px 2px 5px rgba(97,99,86,.22),inset -2px -2px 5px rgba(255,254,249,.92)", "0 0 0 rgba(255,255,255,0),0 0 0 rgba(0,0,0,0),0 0 0 rgba(0,0,0,0),inset 0 0 0 rgba(255,255,255,0),inset 0 0 0 rgba(0,0,0,0),inset 2px 2px 5px rgba(0,0,0,0.304),inset -2px -2px 5px rgba(255,255,255,0.13)"),
    # 시계 칸 (= 홈 단추): 솟은 판이 눌리면 판면 가까이 내려앉는다 (단추보다 얕게)
    "sh-band":  ("-4px -4px 9px rgba(255,254,249,.92),4px 5px 10px rgba(97,99,86,.22),1px 1px 1.5px rgba(97,99,86,.18),inset 1px 1px 0 rgba(255,254,249,.95),inset -1px -1px 0 rgba(67,69,60,.1),inset 0 0 0 rgba(97,99,86,0),inset 0 0 0 rgba(255,254,249,0)", "-4px -4px 9px rgba(255,255,255,0.08),4px 5px 10px rgba(0,0,0,0.36),1px 1px 1.5px rgba(0,0,0,0.304),inset 1px 1px 0 rgba(255,255,255,0.16),inset -1px -1px 0 rgba(0,0,0,0.24),inset 0 0 0 rgba(0,0,0,0),inset 0 0 0 rgba(255,255,255,0)"),
    "sh-band-dn": ("-1px -1px 3px rgba(255,254,249,.7),1px 1.5px 3px rgba(97,99,86,.14),.5px .5px 1px rgba(97,99,86,.14),inset 1px 1px 0 rgba(255,254,249,.5),inset -1px -1px 0 rgba(67,69,60,.06),inset 2px 2.5px 6px rgba(97,99,86,.2),inset -2px -2px 6px rgba(255,254,249,.8)", "-1px -1px 3px rgba(255,255,255,0.06),1px 1.5px 3px rgba(0,0,0,0.24),.5px .5px 1px rgba(0,0,0,0.24),inset 1px 1px 0 rgba(255,255,255,0.08),inset -1px -1px 0 rgba(0,0,0,0.16),inset 2px 2.5px 6px rgba(0,0,0,0.272),inset -2px -2px 6px rgba(255,255,255,0.08)"),
    # 떠 있는 것 (차림표 · 작은 창 · 시각 판 · 되돌리기): 오늘 판보다 한 단 높게 - 그늘이 더 멀리
    "sh-float": ("inset 1px 1px 0 rgba(255,254,249,.95),inset -1px -1px 0 rgba(67,69,60,.08),0 0 0 .5px rgba(67,69,60,.1),2px 3px 4px rgba(97,99,86,.16),8px 14px 30px -4px rgba(67,69,60,.3)",
                 "inset 1px 1px 0 rgba(255,255,255,0.16),inset -1px -1px 0 rgba(0,0,0,0.24),0 0 0 .5px rgba(0,0,0,0.4),2px 3px 4px rgba(0,0,0,0.32),8px 14px 30px -4px rgba(0,0,0,0.48)"),
    "sh-dial": ("-5px -5px 12px rgba(255,254,249,0.644),5px 5px 12px rgba(97,99,86,0.154),inset 3.3px 3.3px 7.7px rgba(255,254,249,0.28),inset -3.3px -3.3px 7.7px rgba(90,92,80,0.032),-4.95px -4.95px 11px rgba(255,254,249,0.368),4.95px 4.95px 11px rgba(90,92,80,0.076),-9.9px -9.9px 24.2px rgba(255,254,249,0.166),9.9px 9.9px 24.2px rgba(90,92,80,0.034)",
             "-5px -5px 12px rgba(255,255,255,0.09),5px 5px 12px rgba(0,0,0,0.213),inset 3.3px 3.3px 7.7px rgba(255,252,240,0.025),inset -3.3px -3.3px 7.7px rgba(0,0,0,0.077),-4.95px -4.95px 11px rgba(255,252,240,0.03),4.95px 4.95px 11px rgba(0,0,0,0.14),-9.9px -9.9px 24.2px rgba(255,252,240,0.015),9.9px 9.9px 24.2px rgba(0,0,0,0.067)"),
    "sh-face": ("inset 3px 3px 7px rgba(97,99,86,0.154),inset -3px -3px 7px rgba(255,254,249,0.644),inset 4.05px 4.05px 9px rgba(90,92,80,0.08),inset 8.1px 8.1px 19.8px rgba(90,92,80,0.032),inset -4.05px -4.05px 9px rgba(255,254,249,0.36)",
             "inset 3px 3px 7px rgba(0,0,0,0.213),inset -3px -3px 7px rgba(255,255,255,0.09),inset 4.05px 4.05px 9px rgba(0,0,0,0.141),inset 8.1px 8.1px 19.8px rgba(0,0,0,0.064),inset -4.05px -4.05px 9px rgba(255,252,240,0.025)"),
    # 입력칸 · 고르는 칸의 바닥 (얕게 파인 홈)
    "sh-well": ("inset 1.5px 1.5px 3px rgba(97,99,86,0.154),inset -1.5px -1.5px 2px rgba(255,254,249,0.63),inset 1.8px 1.8px 4px rgba(90,92,80,0.08),inset 3.6px 3.6px 8.8px rgba(90,92,80,0.032),inset -1.8px -1.8px 4px rgba(255,254,249,0.34)",
             "inset 1.5px 1.5px 3px rgba(0,0,0,0.252),inset -1.5px -1.5px 2px rgba(255,255,255,0.07),inset 1.8px 1.8px 4px rgba(0,0,0,0.141),inset 3.6px 3.6px 8.8px rgba(0,0,0,0.064),inset -1.8px -1.8px 4px rgba(255,252,240,0.024)"),
    # 판 홈 (그늘 벽 · 바닥 · 빛 받는 벽) · 앞날의 틈 · 굴대의 그늘
    "grv":    ("rgba(97,99,86,.32)", "rgba(0,0,0,0.36)"),
    "grv2":   ("rgba(97,99,86,.15)", "rgba(0,0,0,0.176)"),
    "lip":    ("rgba(255,254,249,.95)", "rgba(255,255,255,0.14)"),
    "slit":   ("rgba(70,72,62,.28)", "rgba(0,0,0,0.48)"),
    "roll":   ("rgba(97,99,86,.10)", "rgba(0,0,0,0.208)"),
    # 렌즈의 홈 막대 (남은 시간)
    "slot":   ("rgba(71,73,63,.13)", "rgba(0,0,0,0.176)"),
    "slotsh": ("rgba(54,56,48,.3)", "rgba(0,0,0,0.36)"),
    "slotlip": ("rgba(255,254,249,.6)", "rgba(255,255,255,0.12)"),
    "tk":     ("rgba(38,39,34,.18)", "rgba(229,238,237,.18)"),
    "late-h": ("rgba(201,120,116,.18)", "rgba(214,150,146,.2)"),
    # 해시계: 눈금선 · 그림자의 짙기 · 구멍
    "tline": ("rgba(70,72,62,.36)",
           "rgba(0,0,0,0.44)"),
    "tline0": ("rgba(70,72,62,.36)",
            "rgba(0,0,0,0.44)"),
    "sha":    (".4", ".5"),
    "hatsh":  ("rgba(41,42,36,.32)", "rgba(0,0,0,0.24)"),
    "stonehl": ("rgba(255,254,249,.17)", "rgba(255,255,255,0.5)"),
    "holed":  ("rgba(70,72,62,.30)", "rgba(0,0,0,0.44)"),
    "holel":  ("rgba(255,254,249,.95)", "rgba(255,255,255,0.16)"),
    "hole-a": ('.5', '.24'),     # 밤: 회색 판에서 구멍이 도드라지지 않게 (2026-12-01)
    # 새긴 글자: 크기마다 다른 홈 (index.html 의 SVG 필터 - 낮은 칠 없는 홈, 밤은 밝은 칠 + 아주 얕은 벽)
    "e-l":    ("url(#eLD)", "url(#eLN)"),
    "e-m":    ("url(#eMD)", "url(#eMN)"),
    "e-s":    ("url(#eSD)", "url(#eSN)"),
    "e-d":    ("url(#eDD)", "url(#eDN)"),
    # 오늘 판 (반 언덕, 사용자 6 · 7차): 판 자체의 그림자는 원래의 .35 만 남겨 윤곽을 조금 살리고, 둥근 비탈은 판 뒤의 흐린 층이 만든다
    # (style.css 의 .mnd · .card::before - box-shadow 는 판의 경계에서 잘려 어떤 값이든 경계선(= 벽)이 남는다)
    "sh-mound": ("inset 1px 1px 0 rgba(255,254,249,.85),inset -1px -1px 0 rgba(90,92,80,.12),1px 1.5px 2px rgba(90,92,80,.16),inset 6px 6px 12px rgba(255,254,249,0.28),inset -6px -6px 14px rgba(67,69,60,0.035),-10px -10px 22px rgba(255,254,249,0.322),11px 13px 26px rgba(97,99,86,0.073),3px 4px 9px rgba(97,99,86,0.038)",
                 "inset 1px 1px 0 rgba(255,255,255,0.14),inset -1px -1px 0 rgba(0,0,0,0.24),1px 1.5px 2px rgba(0,0,0,0.32),inset 6px 6px 12px rgba(255,255,255,0.042),inset -6px -6px 14px rgba(0,0,0,0.084),-10px -10px 22px rgba(255,255,255,0.028),11px 13px 26px rgba(0,0,0,0.14),3px 4px 9px rgba(0,0,0,0.084)"),
    "mshade":  ("rgba(90,92,80,.22)", "rgba(0,0,0,0.368)"),        # 오른쪽 아래 비탈 (판 모양을 밀어 흐린 그늘)
    "mlight":  ("rgba(255,254,249,.85)", "rgba(255,252,240,.12)"),
    # 낮 · 밤 스위치: 하늘 홈 (파임) · 해의 빛무리 / 달의 옅은 빛
    "sh-sky": ('inset 1.5px 1.5px 3px rgba(70,92,74,.28),inset -1px -1px 2px rgba(255,254,249,.8)', 'inset 1.5px 1.5px 3px rgba(0,0,0,.456),inset -1px -1px 2px rgba(255,254,249,.06)'),
    "sh-sun": ('0 0 0 3px rgba(255,251,240,.5),0 0 12px 3px rgba(255,248,225,.85),1px 2px 3px rgba(90,92,80,.22)', '0 0 0 0px rgba(255,251,240,0),0 0 9.5px 1.8px rgba(255,248,225,.45),1px 2px 3px rgba(0,0,0,.3)'),
    # 뒤를 가리는 막 (작은 창 뒤)
    # 면의 입자 (web/tex): 낮은 고운 입자 · 반무광, 밤은 없음 - 하늘 창 장면처럼 평평한 면
    "grain":  ("url(tex/grain.png)", "none"),
    "satin":  ("url(tex/satin.png)", "none"),
    # 달빛 (밤): 왼쪽 위에서 판 위로 비스듬히 드는 옅은 빛, 그리고 미색 글자의 은은한 번짐 (스위치의 달 둘레 빛과 같은 색)
    "moon":   ("radial-gradient(120% 95% at 14% -8%,rgba(255,250,235,0),rgba(255,250,235,0) 70%)",
               "radial-gradient(120% 95% at 14% -8%,rgba(255,250,235,.13),rgba(255,250,235,0) 70%)"),
    "glow":   ("0 0 6px rgba(255,248,225,0)", "0 0 6px rgba(255,248,225,.2)"),
    "veil":   ("rgba(52,53,46,.22)", "rgba(0,0,0,0.336)"),
}


# 휴대폰은 아직 2026-10 의 청자 안개 한 벌을 해 높이로 섞는다 (Theme.kt 의 LitTokens). 휴대폰을 XX 로 옮길 때
# LIGHT 하나로 합친다 - 그때까지 휴대폰의 사본이 이 값과 한 글자도 다르지 않은지 tests/test_theme_kt.py 가 지킨다.
LIGHT_PHONE = {
    "base": "#e2e8e8",
    "panel": "#edf2f1",
    "ink": "#1f292a",
    "ink2": "#4b5758",
    "teal": "#3c656e",
    "night": "#1a2128",
    "pale": "#ffffff",
    "pale2": "#e2e7e4",
    "hol": "#a24955",
    "hol-lit": "#eeb5bc",
    "late": "#a24955",
    "late-lit": "#eeb5bc",
    "danger": "#a24955",
    "danger-lit": "#eeb5bc",
    "imp": "#6a78af",
    "imp-lit": "#b0bbe8",
    "teal-lit": "#9ec1c8",
    "guy": "#1f292a",
    "guy-n": "#c9cecc",
    "eye": "#e2e8e8",
    "eye-n": "#8e9695",
}


def _mix(a, b, t):
    """두 색을 t 만큼 섞는다 (web/sky.js 의 mixc 와 같은 셈)."""
    A = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    B = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % int(round(x + (y - x) * t)) for x, y in zip(A, B))


# 밤 한 벌. 창 화면이 밤 모드에서 내는 색과 같다 (web/sky.js 의 applyLight 가 dk = 1 일 때).
NIGHT = {
    "surface": _mix(LIGHT["panel"], LIGHT["night"], 1),       # 면 (--surface)
    "bg":      LIGHT["base-n"],                               # 바탕 (--bg)
    "text":    LIGHT["pale"],                                 # 글자 (--text)
    "text2":   LIGHT["pale2"],                                # 보조 글자 (--text2)
    "teal":    LIGHT["teal-lit"],                             # 강조 (--teal)
    "late":    LIGHT["late-lit"],                             # 늦음 (--late)
}
# 한 단 더 흐린 글자 (끝낸 일)
NIGHT["faint"] = _mix(NIGHT["text2"], NIGHT["surface"], .32)
NIGHT["teal-soft"] = _mix(NIGHT["teal"], NIGHT["text2"], .35)

# 낮 한 벌. 알림 카드(toast.py)가 이 색을 입는다 - 창의 종이 한 장과 같은 색이다.
DAY = {
    "surface": LIGHT["panel"],     # 면 (--surface)
    "bg":      LIGHT["base"],      # 바탕 (--bg). 채운 알약 위의 글자로도 쓴다
    "text":    LIGHT["ink"],       # 글자 (--text)
    "text2":   LIGHT["ink2"],      # 보조 글자 (--text2)
    "teal":    LIGHT["teal"],      # 글자 청록 (--teal)
    "accent":  LIGHT["accent"],    # 면 · 선 청록 (--accent): 카드 위 띠
    "late":    LIGHT["late"],      # 늦음 (--late)
}
DAY["faint"] = _mix(DAY["text2"], DAY["surface"], .32)
DAY["teal-soft"] = _mix(DAY["teal"], DAY["text2"], .35)

# 섞이지 않는 색. 아래 이름들은 tray.py · Theme.kt 가 그대로 읽는다.
# (2026-11: 창 화면은 위의 XX 종이로 옮겼다. 휴대폰은 아직 이 청자 안개 한 벌이다 - 휴대폰을 XX 로 옮길 때 함께 바꾼다)
COLOR = {
    # 바탕과 면 - LIGHT 의 한낮 값과 같다 (해가 없는 곳에서 쓰는 기본값)
    "bg":      "#e2e8e8",
    "card":    "#edf2f1",
    "dark":    "#c6d0d0",      # 눌린 그림자
    "light":   "#ffffff",      # 올라온 면의 빛
    "pale":    "#d9e2e1",      # 옅은 면 (배지 · 칩)
    "wash-hi": "#f0f4f3",
    "wash-lo": "#d9e0e0",
    # 서류철은 버렸지만 휴대폰 쪽이 아직 쓴다
    "sheet2":  "#dde4e3",
    "sheet3":  "#d4dcdb",

    # 글자 (한낮 바탕 #e2e8e8 위 대비)
    "ink2":    "#1f292a",      # 제목 · 시계
    "body":    "#2e3a3b",      # 본문
    "muted":   "#455152",      # 라벨
    "faint":   "#5b6869",      # 보조
    "dim":     "#889394",      # 흐림(지난 것) - 글자에는 쓰지 않는다

    # 강조 (청자 남)
    "mint":    "#9ec1c8",      # 밤 · 먹빛 띠 위의 강조
    "mid":     "#3c656e",      # 강조 · 궤도 · 구슬
    "mid-ink": "#335a62",      # 강조를 글자로 쓸 때
    "hol":     "#a24955",      # 공휴일 (= 지난 일 - 빨강은 하나)
    "danger":  "#a24955",      # 되돌릴 수 없는 동작 (= 지난 일)
    "warm":    "#a24955",      # 임박 (알림 카드에서만 쓴다) - 지난 일과 같은 장미 물
    "deep":    "#161f21",
    "deep-hi": "#253133",
    "onmid":   "#f2f6f6",      # 강조·먹 위에 얹는 글자
    # 입력칸 바탕. 면(card)보다 한 겹 밝다 - 여기가 '쓰는 곳' 이라는 표시.
    # 밤에는 자바스크립트가 반대로(면보다 살짝 밝게) 다시 만든다(--field).
    "field":   "#f6f8f8",
    "eye":     "#e2e8e8",      # 게으름뱅이의 눈 - 기본값 (app.js 가 해에 따라 --eye 를 다시 섞는다)
}

# 기간 업무(시작일이 있는 할 일)의 띠 색. 같은 때 겹치는 기간끼리 서로 다른 색이 되게
# 차례로 돌려 쓴다 (web/app.js 의 spanColors). 노을 빛깔에서 고른 다섯 - 산호 · 하늘 · 풀 · 모브 · 물빛.
# 채도는 예전 원색(사탕처럼 보였다)과 흙빛(띠가 묻혔다)의 가운데(48%)다. 밤 화면에서도 그대로 쓴다.
# 빨강 계열은 두지 않는다 - 빨강은 늦음 하나만 말한다 (2026-10 덜어냄)
SPAN = ("#68a1ca", "#68ca81", "#c9a24e", "#68cabd")

# 반투명 값은 색과 불투명도를 따로 둔다 (CSS 는 rgba, PIL 은 (r,g,b,a) 로 쓴다)
ALPHA = {
    # 실선 셋. 밤에는 자바스크립트가 밝은 쪽으로 뒤집는다(--hair · --hair2).
    "rule":       ("22,25,27", ".075"),    # 줄 사이 실선 (글자 열 안에서만)
    "rule2":      ("22,25,27", ".15"),    # 테두리 (단추 · 묶음)
    # 마우스를 올렸을 때 덮는 색. 먹을 아주 옅게 - 종이가 살짝 눌린 정도
    "hover":      ("22,25,27", ".035"),   # 줄 · 넓은 면
    "hover-hi":   ("22,25,27", ".07"),    # 단추 · 아이콘처럼 작은 것
    "next":       ("54,122,131", ".07"),  # 끌어다 놓을 자리

}


def rgba_tuple(name):
    """PIL 용 (r, g, b, a). CSS 의 rgba() 와 같은 값이 나온다."""
    rgb, a = ALPHA[name]
    r, g, b = (int(v) for v in rgb.split(","))
    return (r, g, b, int(round(float(a) * 255)))

# ---------------- 글자 굵기 ----------------
# Paperlogy 300 · 400 · 500 세 종.
# Bold(700) 는 한글에서 획이 서로 붙어 뭉툭해 보여 뺐다. 본문을 Medium 으로
# 내리고, 그만큼 보조 글씨는 Light 대신 Regular 로 올려 두 단계를 벌려 둔다.
# Light 는 큰 글자에만 남는다 - 42px 시계에서는 가는 획이 오히려 또렷하다.
WEIGHT = {
    # 2026-11 해시계 판: Paperlogy 300 · 400 · 500. 새긴 글자(시계 · 렌즈)는 500 - 가는 획에는 홈의 벽이 설 자리가 없다.
    "thin": 300,
    "sec":  400,
    "pri":  500,
}

# ---------------- 글자 스케일 ----------------
# 예전에는 서로 다른 크기가 열여덟 가지였다. 10.5 와 11 과 11.5 가 따로 있었는데
# 눈으로는 구별되지 않고, 고칠 때마다 "여긴 몇이었지" 를 다시 정하게 만들었다.
# 일곱 단이면 충분하다. 한 단 올리거나 내리는 것으로 끝난다.
#
# 자간은 크기에 딸려 다닌다. px 로 적으면 크기가 바뀔 때마다 또 어긋나므로 em 이다.
# 한글은 자소가 네모 칸을 꽉 채워서, 큰 글자는 좁혀야 덩어리로 읽히고
# 작은 글자는 벌려야 획이 산다.
TYPE = {
    # 2026-11 해시계 판 (시제품): 36 (시계 칸의 새긴 시각) · 16 (렌즈의 다음 일) · 13 (일의 이름 · 시각 · 날짜 · 작은 머리) · 12 (그 밖).
    # 이름 · 시각은 14 → 13 (사용자, 2026-11-29): 긴 이름이 덜 잘리고, 글자의 몫이 줄어 판 · 빛이 먼저 읽힌다.
    # 시계 · 렌즈 시각 · 날짜의 자간은 글자마다 잉크 가장자리를 재어 맞춘다 (web/device.js 의 OPT) - 여기 자간은 0.
    "clock":   ("36px",   "0em"),       # 시계 칸의 시각 (새긴 500)
    "title":   ("16px",   "0.03em"),    # 렌즈의 다음 일 (새긴 500)
    "body":    ("13px",   "0.01em"),    # 일의 이름 · 본문
    "time":    ("13px",   "0.01em"),    # 줄의 시각 · 날짜
    "lead":    ("13px",   "0.01em"),    # 작은 머리 · 단추 · 시계 칸의 날짜
    "label":   ("12px",   "0.02em"),    # 그 밖의 모든 것 (작을수록 벌린다)
}


# 휴대폰은 아직 2026-10 다섯 단이다 (Theme.kt). 휴대폰을 XX 로 옮길 때 TYPE 하나로 합친다.
TYPE_PHONE = {
    "display": ("44px",   "-0.02em"),
    "title":   ("20px",   "-0.01em"),
    "head":    ("15px",   "0em"),
    "lead":    ("13px",   "0.01em"),
    "label":   ("11px",   "0.03em"),
}

# ---------------- 여백 · 모서리 ----------------
# 4 하나에서 나온 여덟 단 (2026-10 규격). 4 · 8 · 16 · 32 가 두 배씩, 12 · 24 · 48 이 그 사이 반 단, 2 는 선 곁의 틈.
# 짝(점 + 글자 · 아이콘 + 글자)은 4 · 8, 줄 안의 틈은 12, 묶음 사이는 16 · 24, 판의 여백은 32.
# 줄 높이(32) · 머리(120 = 24 + 64 + 32) · 칸 제목(32) · 이름표(24) 도 이 단에서 나온다.
# 예전의 6 · 10 · 14 · 20 · 28 · 34 · 40 은 서로 구별되지 않는 반걸음이었다.
# 글꼴 생김새를 따르는 광학 보정은 눈금이 아니다 - style.css 에 calc() 와 이유로 적는다.
SPACE = ("2", "4", "8", "12", "16", "24", "32", "48")
# 알약(높이의 절반)은 여기 없다 - 그건 999px 로 적는다. 높이를 바꿔도 따라온다.
# 2026-10 덜어냄: 모서리는 셋뿐이다 - 0 (판 · 구획), 6px (누르는 면 · 칸 · 떠 있는 창), 원 (점 · 주된 단추 ·
# 알약). 1~5px 와 8 · 12 · 16 · 24px 의 차이는 서로 다른 뜻을 전하지 못했다.
# 2026-11 XX: 창 화면의 모서리는 0 하나와 원(점) 하나다. 판 · 단추 · 칸 · 떠 있는 것 모두 각지다 -
# 둥근 것은 '일' 을 뜻하는 동그라미뿐이라, 화면에서 둥근 것을 보면 곧 일이다. (휴대폰은 아직 6.dp)
# 2026-11 해시계 판: 모서리는 들어간 거리만큼 줄어 모두 같은 중심을 갖는다 (창 28 > 판 12 (16 안) > 렌즈 4 (판에서 8 안)).
# 단추 10 (44 칸의 23%), 작은 칸 · 차림표의 칸 6. 둥근 것(동그라미)은 50%.
RADIUS = {"r": "0px", "r-win": "28px", "r-panel": "12px", "r-key": "10px", "r-small": "6px", "r-lens": "4px"}

# ---------------- 치수 · 움직임 ----------------
METRIC = {
    "rowpad": "12px",    # 목록 한 줄의 위아래 여백
    "tb":     "28px",    # 제목줄 높이 (참고 도안: 하늘 위에 얹힌 한 줄)
    # 자간. 한글은 자소가 네모 칸을 꽉 채워서, 0 보다 아주 조금 벌려야 글자가
    # 서로 붙지 않고 읽힌다. 큰 글자는 여기서 빼서 좁힌다 (calc(var(--track) - N)).
    "track":  ".1px",
}

# 움직임. 곡선은 할 일마다 하나씩이다 - 한 곡선으로 모두 움직이면 작은 것은 굼뜨고
# 큰 것은 툭 끊겨 보인다.
#   ease       나타나고 바뀌는 것 (빠르게 닿고 천천히 멈춘다)
#   ease-move  큰 면이 옮겨 가는 것 (하늘 접기 · 종이 · 화면 넘김). 출발이 부드럽고
#              끝에서 길게 가라앉는다
#   ease-exit  사라지는 것. 머뭇거리지 않고 빠진다 - 나타날 때보다 늘 짧다
#   ease-pop   작은 것이 톡 (완료 체크). 살짝 넘쳤다 돌아온다
MOTION = {
    "ease":      "cubic-bezier(.2,.8,.2,1)",
    "ease-move": "cubic-bezier(.22,1,.36,1)",   # 2026-11 재설계: 곡선 하나 (--move 와 같다)
    "ease-exit": "cubic-bezier(.4,0,1,1)",
    "ease-pop":  "cubic-bezier(.34,1.56,.64,1)",
    "t-fast": "140ms",
    "t-med":  "220ms",
    "t-slow": "320ms",
    "t-move": "400ms",
}

# 앱 아이콘 (tools/gen_icon.py). 참고 도안 'LazyScheduler 앱 아이콘' 확정안 8a -
# 맑은 하늘에 뜬 민트 달(체크), 겹겹의 언덕, 그 앞에 무게중심을 아래로 내린 흰 돌멩이.
ICON = {
    # 하늘은 위가 짙고 지평선 쪽이 옅은 결이다 (앱의 낮 하늘과 맑은 저녁의 가운데).
    # 달은 하늘보다 확 밝은 민트에 먹빛 체크 - 예전(슬레이트 하늘 #6b7f8f 에 청록 달 #6fa199)은
    # 둘의 밝기가 거의 같아 작은 크기에서 달이 하늘에 묻혔다.
    "sky-top": "#7aa2bd",
    "sky":    "#b7cddb",
    "moon":   "#86d0c0",
    "check":  "#1d3634",
    "hill1":  "#7e9cb2",   # 먼 언덕
    "hill2":  "#506e83",
    "ground": "#273641",
    "stone":  "#f2f5f3",
    "white":  "#ffffff",   # 눈 흰자
    "eye":    "#1e2730",
    "shadow": "#1c2a35",
}


def rgba(name):
    """CSS 용 rgba() 문자열."""
    rgb, a = ALPHA[name]
    return "rgba(%s,%s)" % (rgb, a)


def css_root():
    """web/style.css 의 :root 블록 안에 들어갈 줄들.

    화면이 실제로 읽는 이름만 낸다. COLOR 의 색은 알림 카드(toast.py) · 트레이 · 휴대폰(Theme.kt)이 쓴다."""
    L = LIGHT
    mixed = [k for k in L if k + "-n" in L]          # 낮 이름 · 밤 이름(-n) 짝: sky.js 가 섞어 --이름 으로 쓴다
    return "\n".join([
        "  /* 낮 · 밤의 재료. web/sky.js 가 여기서 읽어 --surface · --text · … 를 만든다. */",
        "  " + " ".join("--lit-%s:%s;" % (k, v) for k, v in L.items()),
        "  /* 낮의 기본값. 자바스크립트가 창 요소에 덮어쓴다. */",
        "  --surface:%(panel)s; --bg:%(base)s; --text:%(ink)s; --text2:%(ink2)s; --teal:%(teal)s; --accent:%(accent)s;" % L,
        "  " + " ".join("--%s:%s;" % (k, L[k]) for k in mixed),
        "  --faint:%s; --late:%s; --hol:%s; --danger:%s; --imp:%s; --on-teal:#fff;" % (DAY["faint"], L["late"], L["hol"], L["danger"], L["imp"]),
        "  --hair:%s; --hair2:%s; --next:%s;" % (rgba("rule"), rgba("rule2"), rgba("next")),
        "  --hover:%s; --hover-hi:%s;" % (rgba("hover"), rgba("hover-hi")),
        "  /* 굵기 */",
        "  --w-thin:%(thin)d; --w-sec:%(sec)d; --w-pri:%(pri)d;" % WEIGHT,
        "  /* 글자: 크기와 자간은 늘 짝으로 쓴다 (--fs-x 를 썼으면 --tr-x 도) */",
        "  " + " ".join("--fs-%s:%s; --tr-%s:%s;" % (k, v[0], k, v[1])
                        for k, v in TYPE.items()),
        "  /* 모서리 */",
        "  " + " ".join("--%s:%s;" % (k, v) for k, v in RADIUS.items()),
        "  /* 빛과 그늘: 낮(-0) · 밤(-1). sky.js 가 --dp-keys 의 이름마다 하나를 골라 --이름 으로 쓴다 */",
        "  --dp-keys:\"%s\";" % " ".join(DEPTH),
        "\n".join("  --dp-%s-0:%s; --dp-%s-1:%s;" % (k, v[0], k, v[1]) for k, v in DEPTH.items()),
        ("  --ease:%(ease)s; --ease-move:%(ease-move)s; --ease-exit:%(ease-exit)s; "
         "--ease-pop:%(ease-pop)s;") % MOTION,
        "  --t-fast:%(t-fast)s; --t-med:%(t-med)s; --t-slow:%(t-slow)s; --t-move:%(t-move)s;" % MOTION,
    ])
