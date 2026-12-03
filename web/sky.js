/* web/sky.js - 화면의 빛 (낮 · 밤)

   app.js 에서 떼어 냈다. app.js 가 개요를 그릴 때 relight() 를 부르고, 설정에서 화면 모드를 고르면 themeTo() 를 부른다.
   여기는 STATE · THEME 을 읽기만 한다. 불러오는 차례: when.js → device.js → app.js → sky.js.

   화면 모드는 셋 - 자동(Windows 의 앱 모드를 따른다) · 낮 · 밤. 색은 이 둘 사이를 바뀔 때 한 번만 흘러간다 (dk: 0 낮 ~ 1 밤).
   2026-11 해시계 판: 재료(면 · 새긴 글자의 바닥 · 돌멩이 …)는 낮 이름과 밤 이름(-n) 짝으로 섞는다. 2026-12-01 부터 글자와
   빛과 그늘(tokens.DEPTH 의 겹친 그림자 · 구멍의 짙기)도 숫자까지 섞는다 - 꼴이 다른 새김 필터 이름만 가운데서 고른다. */

const hx = c => { c = c.replace('#',''); return [0,2,4].map(i => parseInt(c.slice(i,i+2),16)); };
const mixc = (a,b,t) => { const A = hx(a), B = hx(b);
  return '#' + [0,1,2].map(i => ('0' + Math.round(A[i] + (B[i]-A[i])*t).toString(16)).slice(-2)).join(''); };
/* 상대 휘도 (WCAG). 글자를 먹빛으로 둘지 흰빛으로 둘지 면의 실제 밝기로 정할 때 쓴다 */
const lum = c => { const [r, g, b] = hx(c).map(v => { v /= 255; return v <= .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); });
  return .2126 * r + .7152 * g + .0722 * b; };

/* tokens.py 가 넣어 둔 재료를 읽는다 - 색을 여기 또 적으면 언젠가 어긋난다 */
const LIT = (() => {
  const cs = getComputedStyle(document.documentElement), o = {};
  ['panel','night','base','base-n','today','today-n','tray','tray-n','tray2','tray2-n','face','face-n','dial','dial-n','dial2','dial2-n','plate','plate-n','plate2','plate2-n',
   'plate3','plate3-n','ink','pale','ink2','pale2','teal','teal-lit','accent','accent-lit','eng','eng-n','eng2','eng2-n','engk','engk-n',
   'engkh','engkh-n','enga','enga-n','engl','engl-n','num','num-n','ring','ring-n','ok','ok-n','hovf','hovf-n','lated','lated-n',
   'late','late-lit','hol','hol-lit','danger','danger-lit','imp','imp-lit','stone','stone-n','eye','eye-n','pupil','pupil-n',
   'lid','lid-n','hat','hat-n','brim','brim-n','shc','shc-n','arc','arc-n','donem','donem-n',
   'sky1','sky1-n','sky2','sky2-n','sun','sun-n','star','star-n','mshd']
    .forEach(k => { o[k] = cs.getPropertyValue('--lit-' + k).trim(); });
  return o;
})();
/* 빛과 그늘 (tokens.DEPTH): 이름마다 [낮, 밤] */
const DP = (() => {
  const cs = getComputedStyle(document.documentElement), o = {};
  cs.getPropertyValue('--dp-keys').replace(/["']/g, '').trim().split(/\s+/).filter(Boolean)
    .forEach(k => { o[k] = [cs.getPropertyValue('--dp-' + k + '-0').trim(), cs.getPropertyValue('--dp-' + k + '-1').trim()]; });
  return o;
})();

/* 빛과 그늘도 섞는다 (2026-12-01): 낮 · 밤 두 값이 숫자만 다르고 꼴(겹 수 · inset · 단위)이 같으면 숫자를 dk 만큼 섞는다 -
   겹친 그림자 · 그라디언트 · rgba 가 모두 그렇다. 꼴이 다른 것(새김 필터 이름)만 글자 밝기가 넘어가는 가운데서 고른다 */
const NUMS = /-?\d*\.?\d+/g;
const DPM = {};
Object.keys(DP).forEach(k => {
  const [d, n] = DP[k], sa = d.split(NUMS), sb = n.split(NUMS);
  DPM[k] = sa.length > 1 && sa.length === sb.length && sa.every((x, i) => x === sb[i])
    ? {s:sa, a:d.match(NUMS).map(Number), b:n.match(NUMS).map(Number)} : null;
});
function depthAt(k, dk, flip){
  const m = DPM[k];
  if(!m) return DP[k][flip];
  if(dk <= 0 || dk >= 1) return DP[k][dk >= 1 ? 1 : 0];
  let o = m.s[0];
  for(let i = 0; i < m.a.length; i++) o += (Math.round((m.a[i] + (m.b[i] - m.a[i]) * dk) * 1000) / 1000) + m.s[i + 1];
  return o;
}
/* 뿌리(:root)의 변수를 하나라도 쓰면 브라우저는 화면 전체의 스타일을 다시 셈한다. 값이 그대로인 것은 쓰지 않는다. */
const _lit = {};
function setLit(k, v){
  if(_lit[k] === v) return;
  _lit[k] = v;
  document.documentElement.style.setProperty(k, v);
}

/* 처음 빛: 서비스가 심어 준 설정 (data-theme) - 개요를 기다리지 않고 첫 그림부터 그 빛으로. 개요의 설정이 같으면 섞지 않는다 */
let THEME = (t => t === 'light' || t === 'dark' ? t : 'auto')(document.documentElement.dataset.theme);
const DARK_OS = matchMedia('(prefers-color-scheme: dark)');
/* 지금 원하는 밤의 정도: 0 낮 · 1 밤. 갈무리 중 '밤' 화면은 밤으로 못 박는다 */
const wantDark = () => (typeof SHOT_MIN !== 'undefined' && SHOT_MIN === 0) ? 1
  : THEME === 'dark' ? 1 : THEME === 'light' ? 0 : (DARK_OS.matches ? 1 : 0);

const gray = c => { const v = hx(c); return (v[0] + v[1] + v[2]) / 3; };
const rgbaOf = t => t.slice(t.indexOf('(') + 1, t.indexOf(')')).split(',').map(Number);
function holeTone(k, dk, lb, ha){
  const p0 = rgbaOf(DP[k][0]), p1 = rgbaOf(DP[k][1]), a0 = +DP['hole-a'][0], a1 = +DP['hole-a'][1];
  const g = p => (p[0] + p[1] + p[2]) / 3;
  const c0 = p0[3] * a0 * Math.abs(g(p0) - gray(LIT.base)), c1 = p1[3] * a1 * Math.abs(g(p1) - gray(LIT['base-n']));
  const rgb = [0, 1, 2].map(i => p0[i] + (p1[i] - p0[i]) * dk);
  const al = Math.min(1, (c0 + (c1 - c0) * dk) / Math.max(1, ha * Math.abs(g(rgb) - lb)));
  return 'rgba(' + rgb.map(Math.round).join(',') + ',' + al.toFixed(3) + ')';
}
let FLIP = -1;
function applyLight(dk){
  const surface = mixc(LIT.panel, LIT.night, dk);
  const flip = lum(surface) < .3 ? 1 : 0;
  const T = (d, n) => mixc(d, n, dk), A = (d, n) => (d + (n - d) * dk).toFixed(3);
  const txt = T(LIT.ink, LIT.pale), txt2 = T(LIT.ink2, LIT.pale2);
  setLit('--surface', surface);
  setLit('--bg',      mixc(LIT.base, LIT['base-n'], dk));
  /* 재료: 낮 이름 · 밤 이름(-n) 짝을 dk 만큼 섞는다 (판 · 쟁반 · 렌즈 · 새긴 글자의 바닥 · 돌멩이 …) */
  Object.keys(LIT).forEach(k => { if(LIT[k + '-n']) setLit('--' + k, mixc(LIT[k], LIT[k + '-n'], dk)); });
  /* 글자도 같은 걸음으로 섞는다 (2026-12-01). 예전에는 가운데서 한 번에 뒤집어 그 순간 화면 전체가 튀었다 -
     섞는 동안 잠깐 옅어지는 것이 두 화면을 겹쳐 흘릴 때와 같은 모습이다 */
  setLit('--text',    txt);
  setLit('--text2',   txt2);
  setLit('--faint',   mixc(txt2, surface, .32));
  setLit('--teal',    T(LIT.teal, LIT['teal-lit']));
  setLit('--accent',  T(LIT.accent, LIT['accent-lit']));
  setLit('--late',    T(LIT.late, LIT['late-lit']));
  setLit('--hol',     T(LIT.hol, LIT['hol-lit']));
  setLit('--danger',  T(LIT.danger, LIT['danger-lit']));
  setLit('--imp',     T(LIT.imp, LIT['imp-lit']));
  setLit('--on-teal', T('#ffffff', '#3d403e'));        /* 밤의 옥빛 단추는 옅어서 그 위 글자는 짙게 */
  const ink = hx(txt).join(',');
  setLit('--hair',     'rgba(' + ink + ',' + A(.09, .12) + ')');
  setLit('--hair2',    'rgba(' + ink + ',' + A(.18, .2) + ')');
  setLit('--hover',    'rgba(' + ink + ',' + A(.035, .04) + ')');
  setLit('--hover-hi', 'rgba(' + ink + ',' + A(.07, .08) + ')');
  /* 빛과 그늘: 숫자를 섞는다 (위의 depthAt) */
  Object.keys(DP).forEach(k => setLit('--' + k, depthAt(k, dk, flip)));
  /* 구멍의 그늘 · 빛 · 바닥: 알파를 그대로 섞으면 낮의 진한 흰 빛이 아직 회색인 판 위에 올라와 가운데서 구멍이 한 번 도드라졌다.
     판 위에서 보이는 세기(대비 = 알파 × hole-a × 판과의 밝기 차)를 섞고, 지금 판의 밝기로 알파를 되짚는다 - 양 끝은 tokens 값 그대로 */
  if(dk > 0 && dk < 1){
    const lb = gray(mixc(LIT.base, LIT['base-n'], dk)), ha = +depthAt('hole-a', dk, flip);
    ['holed', 'holel', 'holeff'].forEach(k => setLit('--' + k, holeTone(k, dk, lb, ha)));
  }
  document.body.classList.toggle('night-ink', flip === 1);
  document.documentElement.style.colorScheme = flip ? 'dark' : 'light';
  /* 밝기가 넘어가는 순간을 알린다 (구멍 판 다시 그리기 - device.js. 섞는 동안에는 relight 가 걸음마다 그린다) */
  if(FLIP !== flip){ FLIP = flip; document.dispatchEvent(new CustomEvent('lightflip', {detail:flip})); }
}

/* 밤낮이 바뀔 때 (2026-12-01 사용자: 아트보드처럼 - 스위치가 굴러가는 동안 화면 전체가 함께, 어색하지 않게).
   화면의 빛을 한 걸음(rAF)씩 섞는다: 재료 · 글자 · 그늘(겹친 그림자의 숫자까지) · 구멍 판 · 해시계가 같은 곡선으로 LIGHT_MS.
   스위치 손잡이는 제 transition(합성기, 0.42초 --move)으로 따로 굴러가므로 화면을 섞는 일이 무거워도 흔들리지 않는다.
   View Transitions(화면을 한 장으로 찍어 겹쳐 흘리기, 11-30)는 버렸다 - 그동안 화면 전체가 누를 수 없는 그림이 되어
   방금 누른 스위치 위에서 손가락 커서가 화살표로 바뀌고 다른 것도 눌리지 않았다. 움직임을 꺼 두었으면 한 번에 */
const LIGHT_MS = 560, LIGHT_STEP = 30;
const LIGHT_EASE = (() => {                     /* cubic-bezier(.3,.55,.25,1): 손잡이(--move)보다 조금 느긋하게 시작해 같이 닿는다 */
  const x1 = .3, y1 = .55, x2 = .25, y2 = 1, at = (t, a, b) => 3 * (1 - t) * (1 - t) * t * a + 3 * (1 - t) * t * t * b + t * t * t;
  return u => { let lo = 0, hi = 1; for(let i = 0; i < 22; i++){ const t = (lo + hi) / 2; if(at(t, x1, x2) < u) lo = t; else hi = t; } return at((lo + hi) / 2, y1, y2); };
})();
let DK = null, _lightA = 0, _lightTo = null;
/* 창(ui.py)의 바탕도 지금 빛으로 - 창을 넓히는 순간 새로 드러난 곳이 낮 빛으로 번쩍이지 않게 */
function tellBg(){ const a = window.pywebview && window.pywebview.api; if(a && a.set_bg && DK !== null) a.set_bg(mixc(LIT.base, LIT['base-n'], DK)).catch(() => {}); }
window.addEventListener('pywebviewready', tellBg);
/* 낮의 입자 그림을 미리 풀어 둔다 - 밤에는 쓰지 않아 받지도 않았다가, 처음 낮으로 바꾸는 순간 받고 풀어 한 번 크게 멈췄다 */
['tex/hanji.webp'].forEach(src => { const im = new Image(); im.src = src; if(im.decode) im.decode().catch(() => {}); });
/* 구멍 판에 건넬 빛깔: applyLight 가 방금 쓴 값 (다시 읽으면 바꾼 색 때문에 그 자리에서 스타일 전체를 다시 셈한다) */
const holeNow = () => ({d:_lit['--holed'], l:_lit['--holel'], f:_lit['--holeff'], a:_lit['--hole-a']});
function lightNow(dk){ DK = dk; applyLight(dk); if(typeof PEG !== 'undefined') PEG.now(holeNow()); tellBg(); }
function relight(){
  if(typeof paintDN === 'function') paintDN();
  const want = wantDark();
  if(DK === null || calm() || document.hidden){ cancelAnimationFrame(_lightA); _lightA = 0; _lightTo = null; if(DK !== want) lightNow(want); return; }
  if(_lightA ? _lightTo === want : DK === want) return;
  /* 가는 도중에 다시 누르면 지금 빛에서 돌아선다 (남은 거리만큼의 시간) */
  cancelAnimationFrame(_lightA);
  const from = DK, t0 = performance.now(), dur = LIGHT_MS * Math.max(.35, Math.abs(want - from));
  _lightTo = want;
  /* 구멍 판은 색 걸음마다 그 걸음의 빛(섞인 holed · holel · holeff · hole-a)으로 다시 그린다 - 바닥이 반투명이라 판을 그대로 따라가고,
     그늘과 빛이 판과 같은 걸음으로 바뀌어 구멍이 진해졌다 옅어지지 않는다 (2026-12-01 사용자). 옛 · 새 그림을 겹쳐 흘리면
     가운데서 낮의 흰 빛이 아직 회색인 판 위에 올라와 구멍이 한 번 도드라졌다. 걸음이 30ms 라 다시 그리기도 그만큼만 */
  /* 색은 LIGHT_STEP(30ms) 마다 한 번 바꾼다 - 화면 주사율과 상관없이 고른 걸음 (60Hz 는 두 장, 75 · 120Hz 는 세 · 네 장에 한 번).
     바꾸는 걸음은 화면 전체(판 그늘 · 글자)를 다시 그려 한 장 넘게 걸리므로, 걸음마다 바꾸면 실제 창에서 프레임이 들쭉날쭉 밀렸다
     (2026-12-01 측정). 그 사이 장들은 비어 있어 손잡이는 합성기에서 매 장 굴러가고, 구멍 판은 PEG.fadeTo 가 합성기에서 옅어진다 */
  /* 첫 색 걸음은 한 장 뒤에: 누른 장에는 스위치의 손잡이 · 하늘만 바꿔 곧바로 굴러가게 한다 (그 장에 화면 전체의 색까지 다시 셈하면
     손잡이가 한 장 늦게 출발했다 - 실제 창 측정 2026-12-02). 시작의 걸음은 어차피 거의 0 이다 */
  let last = performance.now();
  const step = t => {
    const u = Math.min(1, (t - t0) / dur);
    if(u >= 1){ _lightA = 0; _lightTo = null; lightNow(want); return; }
    if(t - last >= LIGHT_STEP - 4){
      last = t;
      DK = from + (want - from) * LIGHT_EASE(u);
      applyLight(DK);
      if(typeof PEG !== 'undefined') PEG.now(holeNow());
    }
    _lightA = requestAnimationFrame(step);
  };
  _lightA = requestAnimationFrame(step);
}
function themeTo(change){ change(); relight(); }
DARK_OS.addEventListener('change', relight);
relight();
