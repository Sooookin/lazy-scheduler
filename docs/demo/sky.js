/* web/sky.js - 화면의 빛 (낮 · 밤)

   app.js 에서 떼어 냈다. app.js 가 개요를 그릴 때 relight() 를 부르고, 설정에서 화면 모드를 고르면 themeTo() 를 부른다.
   여기는 STATE · THEME 을 읽기만 한다. 불러오는 차례: when.js → device.js → app.js → sky.js.

   화면 모드는 셋 - 자동(Windows 의 앱 모드를 따른다) · 낮 · 밤. 색은 이 둘 사이를 바뀔 때 한 번만 흘러간다 (dk: 0 낮 ~ 1 밤).
   2026-11 해시계 판: 재료(면 · 새긴 글자의 바닥 · 돌멩이 …)는 낮 이름과 밤 이름(-n) 짝으로 섞고, 글자는 한 번에 뒤집고,
   빛과 그늘(겹친 그림자 · 새김 필터 · 구멍의 짙기)은 tokens.DEPTH 에서 낮 · 밤 하나를 고른다 - 글자가 뒤집히는 같은 순간에. */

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
   'lid','lid-n','hat','hat-n','brim','brim-n','shc','shc-n','arc','arc-n','donem','donem-n','holef','holef-n',
   'sky1','sky1-n','sky2','sky2-n','sun','sun-n','star','star-n']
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

/* 뿌리(:root)의 변수를 하나라도 쓰면 브라우저는 화면 전체의 스타일을 다시 셈한다. 값이 그대로인 것은 쓰지 않는다. */
const _lit = {};
function setLit(k, v){
  if(_lit[k] === v) return;
  _lit[k] = v;
  document.documentElement.style.setProperty(k, v);
}

let THEME = 'auto';
const DARK_OS = matchMedia('(prefers-color-scheme: dark)');
/* 지금 원하는 밤의 정도: 0 낮 · 1 밤. 갈무리 중 '밤' 화면은 밤으로 못 박는다 */
const wantDark = () => (typeof SHOT_MIN !== 'undefined' && SHOT_MIN === 0) ? 1
  : THEME === 'dark' ? 1 : THEME === 'light' ? 0 : (DARK_OS.matches ? 1 : 0);

let FLIP = -1;
function applyLight(dk){
  const surface = mixc(LIT.panel, LIT.night, dk);
  const flip = lum(surface) < .3 ? 1 : 0;
  const txt = flip ? LIT.pale : LIT.ink;
  setLit('--surface', surface);
  setLit('--bg',      mixc(LIT.base, LIT['base-n'], dk));
  /* 재료: 낮 이름 · 밤 이름(-n) 짝을 dk 만큼 섞는다 (판 · 쟁반 · 렌즈 · 새긴 글자의 바닥 · 돌멩이 …) */
  Object.keys(LIT).forEach(k => { if(LIT[k + '-n']) setLit('--' + k, mixc(LIT[k], LIT[k + '-n'], dk)); });
  /* 글자는 섞지 않고 한 번에 뒤집는다 - 섞으면 그 사이에 회색 글자가 생긴다 */
  setLit('--text',    txt);
  setLit('--text2',   flip ? LIT.pale2 : LIT.ink2);
  setLit('--faint',   mixc(flip ? LIT.pale2 : LIT.ink2, surface, .32));
  setLit('--teal',    flip ? LIT['teal-lit'] : LIT.teal);
  setLit('--accent',  flip ? LIT['accent-lit'] : LIT.accent);
  setLit('--late',    flip ? LIT['late-lit'] : LIT.late);
  setLit('--hol',     flip ? LIT['hol-lit'] : LIT.hol);
  setLit('--danger',  flip ? LIT['danger-lit'] : LIT.danger);
  setLit('--imp',     flip ? LIT['imp-lit'] : LIT.imp);
  setLit('--on-teal', flip ? LIT.night : '#fff');
  const ink = hx(txt).join(',');
  setLit('--hair',     'rgba(' + ink + ',' + (flip ? '.12' : '.09') + ')');
  setLit('--hair2',    'rgba(' + ink + ',' + (flip ? '.2' : '.18') + ')');
  setLit('--hover',    'rgba(' + ink + ',' + (flip ? '.04' : '.035') + ')');
  setLit('--hover-hi', 'rgba(' + ink + ',' + (flip ? '.08' : '.07') + ')');
  /* 빛과 그늘: 낮 · 밤 하나를 고른다 (겹친 그림자는 섞으면 층 수가 맞지 않는다) */
  Object.keys(DP).forEach(k => setLit('--' + k, DP[k][flip]));
  document.body.classList.toggle('night-ink', flip === 1);
  document.documentElement.style.colorScheme = flip ? 'dark' : 'light';
  /* 구멍 판 · 해시계는 캔버스라 뒤집힐 때 한 번 다시 그린다 (device.js) */
  if(FLIP !== flip){ FLIP = flip; document.dispatchEvent(new CustomEvent('lightflip', {detail:flip})); }
}

/* 밝기를 바꾸면 화면이 한 번에 뒤집히지 않고 0.6초 동안 흘러간다. 움직임을 꺼 두었으면 한 번에 */
let DK = null, _lightA = 0;
function relight(){
  if(typeof paintDN === 'function') paintDN();
  const want = wantDark();
  if(DK === null || calm()){ DK = want; cancelAnimationFrame(_lightA); _lightA = 0; applyLight(DK); return; }
  if(DK === want || _lightA) return;
  const from = DK, t0 = performance.now(), dur = 600;
  const step = t => {
    const u = Math.min(1, (t - t0) / dur), e = u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    DK = from + (wantDark() - from) * e;
    applyLight(DK);
    _lightA = u < 1 ? requestAnimationFrame(step) : 0;
    if(!_lightA) DK = wantDark();
  };
  _lightA = requestAnimationFrame(step);
}
function themeTo(change){ change(); relight(); }
DARK_OS.addEventListener('change', relight);
relight();
