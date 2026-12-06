/* web/device.js - 해시계 판의 기계 부분 (2026-11, 시제품 28판에서 옮겼다)

   app.js 가 부르는 것들:
     OPT · optRun     광학 자간 - 글자마다 잉크 가장자리를 재어 잉크 사이 거리를 맞춘다 (시계 · 렌즈 시각 · 날짜)
     CLOCK            시계 칸의 새긴 시각 - 바뀐 자리의 숫자 띠만 굴러가고, 간격도 같은 곡선으로 옮긴다
     PEG              구멍 판 (창 바탕의 구멍) - 판 · 단추 · 해시계에서 조금 떨어져 멈춘다
     SUNDIAL          해시계 - 돌멩이가 쓴 잠옷 고깔의 그림자가 시침, 지금 → 다음 일은 청록 호
     Belt             앞날의 띠 - 아래 틈의 굴대를 돌아 나오고 위 틈으로 감겨 든다
     rise             켜질 때 한 번, 판들이 판면에서 차례로 솟는다
   불러오는 차례: when.js → device.js → app.js → sky.js. 여기는 STATE 를 모른다 - 값은 app.js 가 넘긴다.
   쉬는 동안 도는 것은 없다 (굴리는 동안 · 그림자가 옮겨 가는 동안만 rAF). */

const DEV_REDUCE = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const DEV_NS = 'http://www.w3.org/2000/svg';
const devEl = (tag, at, parent) => { const e = document.createElementNS(DEV_NS, tag); for(const k in at) e.setAttribute(k, at[k]); if(parent) parent.appendChild(e); return e; };
const devCss = k => getComputedStyle(document.documentElement).getPropertyValue(k).trim();

/* ══════════ 광학 자간 ══════════
   같은 너비 칸에 숫자를 가운데로 세우면 좁은 '1' 은 양옆이 비고 넓은 '0' 끼리는 붙어 보인다. 칸 대신 잉크 가장자리를 재고,
   면의 꼴(곧음 1 · 둥긂 · 비스듬)에 따라 잉크 사이를 맞춘다 - 둥근 면은 끝이 비어 보여 더 가깝게 놓아야 같은 거리로 보인다.
   쌍점은 양옆 면을 따라 광학 가운데에 선다. 새김으로 굵힌 외곽선(st)만큼 잉크가 양쪽으로 는 것도 셈한다 */
const OPT = (() => {
  const cv = document.createElement('canvas').getContext('2d');
  let cache = {};
  const SH = {'0':[.86,.86],'1':[.96,1],'2':[.9,.92],'3':[.9,.86],'4':[.84,.8],'5':[.96,.86],'6':[.86,.9],'7':[.8,.78],'8':[.88,.88],'9':[.9,.86],':':[1,1],'.':[.6,.6]};
  function m(ch, font){
    const k = font + '|' + ch;
    if(cache[k]) return cache[k];
    cv.font = font; cv.textAlign = 'left';
    const t = cv.measureText(ch);
    return (cache[k] = {adv:t.width, lsb:-t.actualBoundingBoxLeft, rsb:t.width - t.actualBoundingBoxRight});
  }
  const gap = (a, b, G) => G * (SH[a] || [1, 1])[1] * (SH[b] || [1, 1])[0];
  const after = (cs, i, font, G, st) => { const A = m(cs[i], font), B = m(cs[i + 1], font); return gap(cs[i], cs[i + 1], G) + st - (A.rsb + B.lsb); };
  return {m, gap, after, clear:() => { cache = {}; }};
})();
/* 글 하나(또는 이미 글자마다 감싼 묶음)를 받아 글자마다 오른쪽 여백을 준다 */
function optRun(el, font, G, st){
  if(!el) return;
  if(!el.children.length){ const tx = el.textContent; el.innerHTML = [...tx].map(c => '<i>' + c + '</i>').join(''); }
  const ks = [...el.children], cs = ks.map(k => k.textContent);
  ks.forEach((k, i) => { k.style.marginRight = i < ks.length - 1 ? OPT.after(cs, i, font, G, st).toFixed(2) + 'px' : '0px'; });
}

/* ══════════ 시계 칸의 시각 ══════════
   숫자 넷은 저마다 0-9 를 세로로 쌓은 띠 - 분이 바뀌면 바뀐 자리의 띠만 굴러간다. 칸 너비는 숫자의 실제 너비, 오른쪽 여백은 광학으로,
   첫 글자의 잉크 왼끝은 칸의 글자 열에 맞춘다 (1 로 시작하든 2 로 시작하든 왼쪽 선이 흔들리지 않는다) */
const CLOCK = (() => {
  const F = '500 36px "Manrope L", Paperlogy', G = 6.5, ST = 1, LH = 40;
  let el = null, DG = [], col = null, v = '';
  function build(){
    el = document.getElementById('clock');
    if(!el) return false;
    el.textContent = '';
    const strip = '<i>' + '0123456789'.split('').map(d => '<b>' + d + '</b>').join('') + '</i>';
    DG = [];
    for(let i = 0; i < 4; i++){
      const s = document.createElement('span'); s.className = 'dg'; s.innerHTML = strip; DG.push(s.firstChild); el.appendChild(s);
      if(i === 1){ col = document.createElement('span'); col.className = 'col'; col.textContent = ':'; el.appendChild(col); }
    }
    return true;
  }
  function space(s, fast){
    const cs = [s[0], s[1], ':', s[2], s[3]], els = [DG[0].parentNode, DG[1].parentNode, col, DG[2].parentNode, DG[3].parentNode];
    const d0 = OPT.m('0', F), cc = OPT.m(':', F);
    els.forEach((e, i) => {
      e.style.width = (cs[i] === ':' ? cc.adv : d0.adv).toFixed(2) + 'px';
      e.style.transitionDuration = fast ? '0ms' : '';
      e.style.marginRight = i < 4 ? OPT.after(cs, i, F, G, ST).toFixed(2) + 'px' : '0px';
    });
    els[0].style.marginLeft = (-OPT.m(cs[0], F).lsb + .5).toFixed(2) + 'px';
  }
  function set(hhmm, fast){
    if(!el && !build()) return;
    if(!/^\d\d:\d\d$/.test(hhmm)) return;
    const s = hhmm.replace(':', '');
    const quick = fast || !v || DEV_REDUCE() || document.hidden;
    space(s, quick);
    DG.forEach((g, i) => { g.style.transitionDuration = quick ? '0ms' : ''; g.style.transform = 'translate(0,' + (-LH * +s[i]) + 'px)'; });
    el.setAttribute('aria-label', hhmm);
    v = hhmm;
  }
  /* 글꼴이 들어오면 잰 값이 바뀐다 - 다시 잰다 */
  function refit(){ OPT.clear(); if(v) set(v, true); }
  return {set, refit, get value(){ return v; }};
})();

/* ══════════ 구멍 판 ══════════
   창 전체에 24 간격 (줄이 여백 16 의 한가운데 8 에서 시작해 판 사이의 틈과 겹치지 않는다). 솟은 판 · 단추 · 해시계 · 시계 칸 ·
   창 단추에서 조금 떨어져 멈추고, 이웃 없는 외톨이 구멍은 두지 않는다. 구멍 하나를 장치 화소에 맞춰 한 번 그려 찍는다
   (그늘진 원 · 빛 받는 원 · 바닥). 판이 움직이는 동안은 다시 그리지 않고, 멈춘 뒤 한 번 */
const PEG = (() => {
  const HP = 24, HX = 8, HY = 8, HR = 1.8;
  let cv = null, raf = 0, tmo = 0;
  const KEEP = [
    ['body:not(.folded) #side .band', 8], ['#side .key', 6], ['#side .dn', 6], ['#side .fold', 6], ['.wins', 2],
    ['#v-today:not([hidden]) .pane.L .card', 10], ['#v-today:not([hidden]) .shelf', 8], ['#v-today:not([hidden]) .pane.R .card', 10],
    ['.v-cal:not([hidden])', 10], ['.v-all:not([hidden]) .pane', 10], ['.v-set:not([hidden]) .pane', 10],
    ['.modal.sheet.on', 10], ['.strip:not([hidden])', 4],
  ];
  function sprite(k, t){
    const R = HR, S = Math.ceil((R * 2 + 3) * k) + (Math.ceil((R * 2 + 3) * k) % 2);
    const c = document.createElement('canvas'); c.width = c.height = S;
    const x = c.getContext('2d'), o = S / 2 / k; x.scale(k, k);
    const f = Math.max(.35, R * .3);
    x.fillStyle = t.d; x.beginPath(); x.arc(o - f, o - f, R, 0, 6.2832); x.fill();
    x.fillStyle = t.l; x.beginPath(); x.arc(o + f, o + f, R, 0, 6.2832); x.fill();
    /* 바닥: 두 초승달이 겹친 가운데를 비우고 반투명으로 칠한다 - 판의 빛이 바뀌어도 판을 그대로 따라간다 */
    x.globalCompositeOperation = 'destination-out'; x.beginPath(); x.arc(o, o, R - f * .5, 0, 6.2832); x.fill();
    x.globalCompositeOperation = 'source-over';
    x.fillStyle = t.f; x.beginPath(); x.arc(o, o, R - f * .5, 0, 6.2832); x.fill();
    return c;
  }
  /* 자리와 칠을 나눈다 (2026-12-02): 구멍 자리(어느 구멍을 둘지)는 판이 옮겨 갔을 때만 다시 잰다 (paint). 밤낮의 색 걸음(now)은
     잰 자리에 새 빛깔로만 다시 찍는다 - 예전에는 걸음(30ms)마다 판 열다섯 개의 자리를 재고(방금 바꾼 색 때문에 그 자리에서 스타일을
     통째로 다시 셈) 창 크기의 캔버스를 새로 만들었다. 빛깔은 sky.js 가 방금 정한 값을 그대로 건넨다 */
  let geo = null;
  function measure(){
    geo = null;
    cv = cv || document.getElementById('peg');
    if(!cv || document.documentElement.classList.contains('capture')) return;
    const R = cv.getBoundingClientRect();
    if(!R.width) return;
    const z = R.width / (cv.offsetWidth || R.width);           /* 창 배율 (ui.py 의 zoom) */
    const k = (devicePixelRatio || 1);
    const W = R.width / z, H = R.height / z, s = k * z;          /* 배치 좌표(배율 전) → 장치 화소 */
    const B = [], C = [];
    KEEP.forEach(([q, mg]) => document.querySelectorAll(q).forEach(e => {
      const r = e.getBoundingClientRect(); if(!r.width || !r.height) return;
      B.push([(r.left - R.left) / z - mg, (r.top - R.top) / z - mg, (r.right - R.left) / z + mg, (r.bottom - R.top) / z + mg]);
    }));
    const d = document.querySelector('body:not(.folded) #dial .disc');
    if(d){ const r = d.getBoundingClientRect(); if(r.width) C.push([(r.left + r.width / 2 - R.left) / z, (r.top + r.height / 2 - R.top) / z, r.width / z / 2 + 8]); }
    const nx = Math.floor((W - HX) / HP) + 1, ny = Math.floor((H - HY) / HP) + 1, ok = new Uint8Array(nx * ny);
    for(let j = 0; j < ny; j++) for(let i = 0; i < nx; i++){
      const gx = HX + i * HP, gy = HY + j * HP;
      let in_ = Math.min(gx, gy, W - gx, H - gy) >= 6;
      /* 1 화소 너그럽게: 여백 끝에 딱 걸린 구멍 줄(시계 칸과 단추 사이 y 128 등)이 장치 화소 맞춤(snapPx)의 몇 분의 일 화소에
         따라 통째로 생겼다 없어졌다 했다 */
      for(let n = 0; n < B.length && in_; n++){ const b = B[n]; if(gx > b[0] + 1 && gx < b[2] - 1 && gy > b[1] + 1 && gy < b[3] - 1) in_ = false; }
      for(let n = 0; n < C.length && in_; n++){ const c = C[n]; if(Math.hypot(gx - c[0], gy - c[1]) < c[2]) in_ = false; }
      ok[j * nx + i] = in_ ? 1 : 0;
    }
    const q = (i, j) => i >= 0 && j >= 0 && i < nx && j < ny && ok[j * nx + i];
    const pts = [];
    for(let j = 0; j < ny; j++) for(let i = 0; i < nx; i++){
      if(!q(i, j) || !(q(i-1,j) || q(i+1,j) || q(i,j-1) || q(i,j+1) || q(i-1,j-1) || q(i+1,j-1) || q(i-1,j+1) || q(i+1,j+1))) continue;
      pts.push((HX + i * HP) * s, (HY + j * HP) * s);
    }
    geo = {w:Math.round(R.width * k), h:Math.round(R.height * k), s, pts};
  }
  function draw(tn){
    if(!geo) return;
    const t = tn || {d:devCss('--holed'), l:devCss('--holel'), f:devCss('--holeff'), a:devCss('--hole-a')};
    if(cv.width !== geo.w || cv.height !== geo.h){ cv.width = geo.w; cv.height = geo.h; }    /* 같은 크기면 캔버스를 새로 만들지 않는다 */
    const x = cv.getContext('2d');
    x.clearRect(0, 0, cv.width, cv.height);
    const sp = sprite(geo.s, t), S = sp.width, p = geo.pts;
    x.globalAlpha = +t.a || .42;
    for(let n = 0; n < p.length; n += 2) x.drawImage(sp, Math.round(p[n] - S / 2), Math.round(p[n + 1] - S / 2));
    x.globalAlpha = 1;
  }
  function paint(tn){ raf = 0; measure(); draw(tn); }
  /* 다시 그리기는 언제나 옛 구멍에서 새 구멍으로 고르게 겹쳐 흘린다 (fade) - 판이 열리고 닫혀 구멍 자리가 바뀌어도 툭 생기거나
     사라지지 않는다 (2026-12-01 사용자: '모든 게 이어지고 부드럽게'). 처음 한 번만 곧바로 그린다.
     지금 그리거나 (rAF 하나), 판이 다 옮겨 간 뒤 (ms) 한 번. 계기판을 접는 동안은 붙들어 둔다 (hold) */
  let hold = false;
  function soon(ms){
    if(ms){ clearTimeout(tmo); tmo = setTimeout(soon, ms); return; }
    if(!raf) raf = requestAnimationFrame(() => { raf = 0; if(!hold) fade(SOFT, 'ease'); });
  }
  addEventListener('resize', () => soon(120));
  if(document.fonts) document.fonts.ready.then(() => soon());
  /* 겹쳐 흘리기: 옛 그림을 위 캔버스(#peg-old)에 옮겨 두고 새 구멍을 그린 뒤, 새 것은 0 → 1, 옛 것은 1 → 0 을 같은 곡선으로.
     밤낮이 바뀔 때(sky.js 의 relight)는 새 빛의 구멍으로, 판이 옮겨 갔을 때는 새 자리의 구멍으로. 걸음마다 다시 그리면 창 크기의
     캔버스를 매번 GPU 로 올려 실제 창에서 프레임을 놓쳤다 (2026-12-01 측정) - 이제 합성기 일. 예전에는 새 구멍을 다 그려 둔 위에
     옛 것을 옅게 해 그 사이 구멍이 두 겹으로 진해졌다. prep: 옛 그림을 옮긴 뒤 · 새로 그리기 전에 할 일 (접기의 폭 풀기) */
  const SOFT = 280;
  let old = null;
  function fade(ms, easing, tn, prep){
    cv = cv || document.getElementById('peg');
    if(!cv) return;
    if(!cv.width || !ms || (typeof calm === 'function' && calm())){ if(prep) prep(); paint(tn); return; }
    if(!old){
      old = document.createElement('canvas');
      old.id = 'peg-old';
      old.setAttribute('aria-hidden', 'true');
      cv.after(old);
    }
    const R = cv.getBoundingClientRect();
    old.getAnimations().forEach(a => a.cancel());
    cv.getAnimations().forEach(a => a.cancel());
    old.width = cv.width; old.height = cv.height;
    old.getContext('2d').drawImage(cv, 0, 0);
    old.style.width = R.width + 'px'; old.style.height = R.height + 'px';
    old.hidden = false;
    if(prep) prep();
    paint(tn);
    const o = {duration:ms, easing:easing};
    cv.animate([{opacity:0}, {opacity:1}], o);
    old.animate([{opacity:1}, {opacity:0}], Object.assign({fill:'forwards'}, o)).onfinish = () => { old.hidden = true; old.width = old.height = 0; };
  }
  /* now(tn): 밤낮의 색 걸음 - 잰 자리 그대로 빛깔만 (자리를 잰 적이 없으면 한 번 잰다) */
  return {paint:soon, now:tn => { if(!geo) measure(); draw(tn); }, fade, fadeTo:(tn, ms, easing) => fade(ms, easing, tn), hold:on => { hold = on; }};
})();

/* ══════════ 해시계 ══════════
   해가 위에서 비추는 판면에 돌멩이 하나 - 쓴 잠옷 고깔의 그림자가 지금 시각을 가리킨다 (시침). 몸통의 그림자는 바로 밑에 붙고,
   고깔 그림자만 시각으로 옮겨 간다. 그림자는 조각을 불투명하게 합친 뒤 한 번 흐리고 한 번 옅게 - 겹친 곳이 더 진해지지 않는다.
   판면 둘레: 오늘의 시각 있는 일 (끝냄 = 옅은 청록 점 · 늦음 = 장밋빛 고리 · 남음 = 먹 고리), 다음 일 = 청록 구슬, 지금 → 다음 일 = 청록 호.
   일을 끝내면 웃고 고깔이 흔들린다. 오늘 할 일을 다 마치면 잠든다 (z 셋이 네 번 떠오르고 멈춘다) */
const SUNDIAL = (() => {
  const D = 240, C = 120, RL = 80;
  let svg, arc, shU, shBody, shCore, shPom, marksG, lensMk, capG, eyes, pup, eOpen, eHappy, eSleep, pbWrap, shmg;
  let now = 0, lens = null, wob = 0, asleep = false, Zs = null, smileT = 0, built = false;
  const MK = {};
  const ang = h => ((h % 12) / 12 * 360 - 90) * Math.PI / 180;
  const P = (h, r) => { const a = ang(h); return [C + r * Math.cos(a), C + r * Math.sin(a)]; };
  const sunLen = h => Math.pow(Math.min(1, Math.abs(h - 12.5) / 6.5), 1.3);
  /* 12 의 1 과 2 사이도 광학으로 (글꼴이 들어온 뒤 한 번 더) */
  function fix12(t){
    t = t || (svg && svg.querySelector('text.num tspan + tspan') && svg.querySelector('text.num tspan + tspan').parentNode);
    if(!t || !t.lastChild) return;
    t.lastChild.setAttribute('dx', OPT.after(['1', '2'], 0, '500 11px "Manrope L", Paperlogy', 2, .45).toFixed(2));
  }
  if(document.fonts) document.fonts.ready.then(() => { if(built) fix12(); });
  function build(){
    const dial = document.getElementById('dial');
    if(!dial) return false;
    dial.innerHTML = '<div class="disc"></div><div class="face"></div>';
    svg = devEl('svg', {'class':'sd', width:D, height:D, viewBox:'0 0 ' + D + ' ' + D}, dial);
    devEl('defs', {}, svg).innerHTML =
      '<filter id="dlpen1" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.1"/></filter>' +
      '<filter id="dlshu" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.7"/></filter>' +
      '<linearGradient id="dlshmg" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity=".65"/></linearGradient>' +
      '<mask id="dlshm" maskUnits="userSpaceOnUse" x="-40" y="-40" width="320" height="320"><rect x="-40" y="-40" width="320" height="320" fill="url(#dlshmg)"/></mask>';
    shmg = svg.querySelector('#dlshmg');
    /* 눈금 (2026-11-30): 가운데까지 뻗던 가는 먹선 대신 테두리에만 새긴 짧은 홈 - 그늘 벽 위에 아래쪽 빛 한 줄 (3 · 6 · 9 · 12 만 조금 길게).
       일의 표 · 남은 시간의 호(RL 80)는 홈 바깥에서 돈다 */
    for(let q = 0; q < 12; q++){
      const a0 = P(q, q % 3 ? 64 : 56), a1 = P(q, 73);
      devEl('line', {x1:a0[0] + .6, y1:a0[1] + .8, x2:a1[0] + .6, y2:a1[1] + .8, 'class':'tkl', 'stroke-width':1, 'stroke-linecap':'round'}, svg);
      devEl('line', {x1:a0[0], y1:a0[1], x2:a1[0], y2:a1[1], 'class':q === 0 ? 'tk0' : 'tk', 'stroke-width':1.3, 'stroke-linecap':'round'}, svg);
    }
    [12, 3, 6, 9].forEach(h => {
      const p = P(h, 92), t = devEl('text', {x:p[0], y:p[1] + .5, 'text-anchor':'middle', 'dominant-baseline':'central', 'font-size':11, 'font-weight':500, 'class':'num'}, svg);
      if(h === 12){ t.innerHTML = '<tspan>1</tspan><tspan>2</tspan>'; fix12(t); }
      else t.textContent = h;
    });
    arc = devEl('path', {'class':'arc', fill:'none', 'stroke-width':2.2, 'stroke-linecap':'round'}, svg);
    const shG = devEl('g', {mask:'url(#dlshm)', 'class':'shg'}, svg);
    shU = devEl('g', {filter:'url(#dlshu)', 'class':'shu'}, shG);
    shBody = devEl('ellipse', {rx:22.5, ry:6.5}, shU);
    shCore = devEl('path', {}, shU);
    shPom = devEl('circle', {r:4.6}, shU);
    marksG = devEl('g', {}, svg);
    lensMk = devEl('g', {'class':'lmk'}, svg);
    devEl('circle', {cx:C + 1.2, cy:C - RL + 1.6, r:4.8, 'class':'lmk-s', filter:'url(#dlpen1)'}, lensMk);
    devEl('circle', {cx:C, cy:C - RL, r:4.8, 'class':'lmk-b'}, lensMk);
    pbWrap = document.createElement('div'); pbWrap.className = 'pbl'; dial.appendChild(pbWrap);
    const STONE = 'M8 44 C4 26 16 8 36 7 C56 6 70 22 67 41 C65 52 54 55 37 55 C20 55 10 53 8 44Z';
    pbWrap.innerHTML = '<svg width="61" height="72" viewBox="-4 -40 84 98" overflow="visible"><defs>' +
      '<mask id="dlstHl" maskUnits="userSpaceOnUse" x="0" y="0" width="80" height="60"><path d="' + STONE + '" fill="#fff"/><path d="' + STONE + '" fill="#000" transform="translate(1.5 1.6)"/></mask>' +
      '<filter id="dlpen2" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.1"/></filter></defs>' +
      '<path d="' + STONE + '" class="st"/><path d="' + STONE + '" class="sthl" mask="url(#dlstHl)"/>' +
      '<g class="eyes"><g class="open"><ellipse cx="28" cy="33" rx="5.4" ry="6.4" class="ew"/><ellipse cx="46" cy="33" rx="5.4" ry="6.4" class="ew"/>' +
      '<g class="pup"><circle cx="28" cy="34" r="2.9"/><circle cx="46" cy="34" r="2.9"/></g></g>' +
      '<g class="sleep"><path d="M23.5 37 h9 M41.5 37 h9" stroke-width="2.5" fill="none" stroke-linecap="round"/></g>' +
      '<g class="happy"><path d="M23 35 q5 -6 10 0 M41 35 q5 -6 10 0" stroke-width="2.6" fill="none" stroke-linecap="round"/></g></g>' +
      '<g class="cap" transform="translate(38.6 19) rotate(8)">' +
      '<g class="capsh" filter="url(#dlpen2)" transform="translate(.9 1.5)"><rect x="-24" y="-4.65" width="48" height="6.2" rx="3.1"/><circle cx=".8" cy="-34.9" r="5.4"/></g>' +
      '<path d="M-20.2 0 L0 -31 L20.2 0Z" class="hat"/>' +
      '<rect x="-24" y="-4.65" width="48" height="6.2" rx="3.1" class="brim"/><circle cx=".8" cy="-34.9" r="5.4" class="brim"/></g></svg>';
    capG = pbWrap.querySelector('.cap'); eyes = pbWrap.querySelector('.eyes'); pup = pbWrap.querySelector('.pup');
    eOpen = pbWrap.querySelector('.open'); eHappy = pbWrap.querySelector('.happy'); eSleep = pbWrap.querySelector('.sleep');
    built = true;
    return true;
  }
  function shadow(){
    const a = ang(now / 60) + wob * Math.PI / 180, ux = Math.cos(a), uy = Math.sin(a), nx = -uy, ny = ux;
    const L = 62 + 14 * sunLen(now / 60);
    const pt = (t, side) => [C + ux * t + nx * side, C + 4 + uy * t + ny * side];
    const f = p => p[0].toFixed(2) + ' ' + p[1].toFixed(2);
    shCore.setAttribute('d', 'M' + f(pt(8, 10)) + ' L' + f(pt(L - 6, .9)) + ' Q' + f(pt(L - 4.6, 0)) + ' ' + f(pt(L - 6, -.9)) + ' L' + f(pt(8, -10)) + ' Q' + f(pt(1, 0)) + ' ' + f(pt(8, 10)) + 'Z');
    const pm = pt(L - 1.5, 0); shPom.setAttribute('cx', pm[0].toFixed(2)); shPom.setAttribute('cy', pm[1].toFixed(2));
    /* 몸통의 그림자: 빛이 위에서 - 돌멩이 바로 밑, 시각 쪽으로 조금만 */
    shBody.setAttribute('cx', (C + ux * 2.5).toFixed(2)); shBody.setAttribute('cy', (C + 7.5 + uy * 2).toFixed(2));
    shmg.setAttribute('x1', C); shmg.setAttribute('y1', C); shmg.setAttribute('x2', (C + ux * L).toFixed(1)); shmg.setAttribute('y2', (C + uy * L).toFixed(1));
    if(lens == null || lens <= now){ arc.setAttribute('d', ''); lensMk.style.opacity = 0; }
    else {
      const A = P(now / 60, RL), B = P(lens / 60, RL), lg = ((lens - now) / 60) % 12 > 6 ? 1 : 0;
      arc.setAttribute('d', 'M' + A[0].toFixed(2) + ' ' + A[1].toFixed(2) + ' A' + RL + ' ' + RL + ' 0 ' + lg + ' 1 ' + B[0].toFixed(2) + ' ' + B[1].toFixed(2));
      lensMk.style.opacity = 1;
      lensMk.setAttribute('transform', 'rotate(' + (((lens / 60) % 12) / 12 * 360).toFixed(3) + ' ' + C + ' ' + C + ')');
    }
  }
  /* d = {now: 분, lens: 분 | null, marks: [{k, t: 분, st: 'done' | 'late' | 'open'}]} */
  function draw(d){
    if(!built && !build()) return;
    now = d.now; lens = d.lens;
    shadow();
    const seen = new Set();
    (d.marks || []).forEach(m => {
      seen.add(m.k);
      let c = MK[m.k];
      if(!c){ const p = P(m.t / 60, RL); c = MK[m.k] = devEl('circle', {cx:p[0].toFixed(2), cy:p[1].toFixed(2), 'class':'mk'}, marksG); }
      const p = P(m.t / 60, RL); c.setAttribute('cx', p[0].toFixed(2)); c.setAttribute('cy', p[1].toFixed(2));
      c.setAttribute('class', 'mk ' + m.st);
    });
    Object.keys(MK).forEach(k => { if(!seen.has(k)){ MK[k].remove(); delete MK[k]; } });
  }
  function zzz(on){
    if(on && !Zs){
      Zs = [0, 1, 2].map(i => {
        const z = document.createElement('span'); z.className = 'pz'; z.textContent = 'z';
        z.style.left = '45px'; z.style.top = '30px'; pbWrap.appendChild(z);
        const KF = [{opacity:0, transform:'translate(0,0) scale(.6)'}, {opacity:1, transform:'translate(3.5px,-6.5px) scale(.73)', offset:.25}, {opacity:0, transform:'translate(14px,-26px) scale(1.1)'}];
        if(DEV_REDUCE()) z.style.opacity = i === 1 ? .8 : 0; else z.animate(KF, {duration:2800, delay:i * 933, iterations:4, easing:'linear', fill:'backwards'});
        return z;
      });
    } else if(!on && Zs){ Zs.forEach(z => z.remove()); Zs = null; }
  }
  function sleep(on){
    if(!built || asleep === on) return;
    asleep = on;
    eSleep.style.opacity = on ? 1 : 0;
    if(on) eOpen.style.opacity = 0; else if(eHappy.style.opacity !== '1') eOpen.style.opacity = 1;
    zzz(on);
  }
  function wobble(){
    if(DEV_REDUCE()) return;
    const t0 = performance.now(), T = 1200;
    const step = t => {
      const p = Math.min(1, (t - t0) / T), k = Math.sin(p * Math.PI * 3) * (1 - p);
      capG.setAttribute('transform', 'translate(38.6 19) rotate(' + (8 + 8 * k).toFixed(2) + ')'); wob = 4 * k; shadow();
      if(p < 1) requestAnimationFrame(step); else { capG.setAttribute('transform', 'translate(38.6 19) rotate(8)'); wob = 0; shadow(); }
    };
    requestAnimationFrame(step);
  }
  function smile(){
    if(!built) return;
    wobble(); clearTimeout(smileT);
    eOpen.style.opacity = 0; eSleep.style.opacity = 0; eHappy.style.opacity = 1;
    smileT = setTimeout(() => { eHappy.style.opacity = 0; if(asleep) eSleep.style.opacity = 1; else eOpen.style.opacity = 1; }, 1100);
  }
  /* 눈동자가 손을 따라 아주 조금 */
  addEventListener('pointermove', e => {
    if(!built || asleep || document.hidden) return;
    const r = pbWrap.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2), d = Math.hypot(dx, dy) || 1;
    const k = Math.min(1, d / 400) * 1.4;
    pup.setAttribute('transform', 'translate(' + (dx / d * k).toFixed(2) + ' ' + (dy / d * k).toFixed(2) + ')');
  }, {passive:true});
  return {draw, smile, sleep};
})();

/* ══════════ 띠 (무빙워크) ══════════
   판 위아래 끝에 가는 틈. 띠는 아래 틈의 굴대를 돌아 나오고, 위 틈의 굴대로 감겨 든다. 줄마다 위 · 아래 끝을 굴대에 사영해
   (y = 접선 + R sin θ) 납작해지고, 굴대의 가장 깊은 곳(θm)부터는 그 기울기 그대로 틈의 테 밑으로 미끄러져 들어간다 -
   흐려져 사라지지 않고 정말 틈으로 들어가고 나온다 (상자의 위 · 아래 끝 = 틈, overflow 로 잘린다. 틈의 그늘은 판의 고정된 겹이 그린다).
   2026-11-30: 앞날 · 오늘 · 언제든 셋이 같은 띠 (오늘은 휠마다 줄을 다시 짓던 방식이었다 - 손이 머문 줄이 겹쳐 두 번 보였다).
   굴림은 임계 감쇠 용수철: 휠 한 칸 = 다음 멈출 자리, 트랙패드는 손을 따라가다 가까운 자리에 붙고, 끌어서 던질 수 있고 끝에서는
   살짝 버티다 돌아온다. 내용이 판에 다 들면 굴대도 없다 (가만히 있는 줄이 납작해지지 않는다).
   자리는 개별 translate · scale 속성으로만 놓는다 - 목록이 바뀔 때의 FLIP · 오늘 판의 자리(transform)와 겹쳐도 서로 덮지 않는다.
   opt: content (내용 상자) | end() (내용의 끝) · leaves · stops (선택자) | stopsFn() (멈출 자리들) · pos(el) (줄의 자리, 없으면 배치)
        rt · rb (굴대 반지름) · noDrag · onMove(user) (user = 휠 · 끌기로 움직였다) */
function Belt(box, opt){
  const RT0 = opt.rt || 8, RB0 = opt.rb || 48, TM = 1.22, CM = Math.cos(TM), SM = Math.sin(TM), FINE = 1.5;
  let H = 0, RT = RT0, RB = RB0, its = [], stops = [0], maxOff = 0, off = 0, vel = 0, tgt = 0, raf = 0, last = 0, snapT = 0, drag = null, raw = 0, pad = null, wk = 14, traj = null;
  /* 굴대 사영: 접선 → 원호(θm 까지) → 그 기울기로 틈 밑으로 곧게 (값과 기울기가 이어진다) */
  const f = y => {
    if(RB && y > H - RB){ const z = (y - (H - RB)) / RB; return z <= TM ? H - RB + RB * Math.sin(z) : H - RB + RB * (SM + (z - TM) * CM); }
    if(RT && y < RT){ const z = (RT - y) / RT; return z <= TM ? RT - RT * Math.sin(z) : RT - RT * (SM + (z - TM) * CM); }
    return y;
  };
  const posIn = el => { if(opt.pos){ const v = opt.pos(el); return v == null ? null : v; }
    let y = 0, n = el; while(n && n !== box){ y += n.offsetTop; n = n.offsetParent; } return n === box ? y : null; };
  function measure(){
    H = box.clientHeight;
    const content = opt.end ? null : box.querySelector(opt.content || ':scope > *');
    its = [...box.querySelectorAll(opt.leaves)].map(e => ({e, y:posIn(e), h:e.offsetHeight})).filter(x => x.y != null && x.h);
    const end = opt.end ? opt.end() : content ? content.offsetHeight + 8 : 0;
    /* 다 들면 굴대 없이 그대로 */
    const over = end > H + .5;
    RT = over ? RT0 : 0; RB = over ? RB0 : 0;
    maxOff = over ? Math.max(0, end - (H - RB)) : 0;
    stops = [0];
    if(opt.stopsFn) opt.stopsFn().forEach(v => stops.push(v));
    else if(opt.stops) box.querySelectorAll(opt.stops).forEach(e => { const y = posIn(e); if(y != null) stops.push(y - RT); });
    stops.push(maxOff);
    stops = stops.map(v => Math.min(maxOff, Math.max(0, v))).filter((v, i, a) => a.indexOf(v) === i).sort((a, b) => a - b);
    off = Math.min(off, maxOff); tgt = Math.min(tgt, maxOff);
    place();
  }
  /* 줄의 윗변은 빨리 구르는 동안 늘 장치 픽셀 위에 선다. 반 픽셀에 걸친 줄은 합성기가 글자를 이웃 픽셀과 섞어 그려
     (쌍선형 표본) 굴리는 내내 글자가 번져 보였다 - 2026-11-30. 정수 픽셀로만 옮기면 글자는 쉴 때와 같은 선명함으로 움직인다.
     2026-12-07 (사용자: 굴림 끝의 미세조정이 버벅인다): 그런데 느려진 끝(한 장에 1 화소 밑)에서는 정수로 자르면 줄이 1 화소씩
     13 · 27 · 40 · 107ms 처럼 고르지 않게 뚝뚝 걸었다 (실제 창 측정 - 0.3 ~ 0.45 초). 그래서 한 장 걸음이 FINE 화소 밑이면
     잘라 내지 않고 그대로(합성기가 반 화소를 고르게 섞는다), 남은 거리가 줄수록 멈출 자리의 정수 화소 쪽으로 조금씩 당겨
     (w → 1) 멈추는 장에 정수 자리에 닿는다 - 끝에 반 화소 튀는 일도 없다. fine: tick 이 그 장의 걸음으로 정한다 */
  function place(fine){
    const q = devicePixelRatio || 1;
    const w = fine ? 1 - Math.min(1, Math.abs(tgt - off) * q / 3) : 1;
    for(const it of its){
      const t = it.y - off, b = t + it.h, pt = f(t), pb = f(b), sc = it.h ? (pb - pt) / it.h : 1;
      /* 줄은 제 자리(배치 · 오늘 판은 transform)에 이미 있다 - translate 는 굴림과 굴대의 사영만 */
      let dy;
      if(fine){ const ft = f(it.y - tgt); dy = pt + (Math.round(ft * q) / q - ft) * w - it.y; }
      else dy = Math.round(pt * q) / q - it.y;
      it.e._by = dy;
      it.e.style.translate = Math.abs(dy) < .005 ? '' : '0 ' + dy.toFixed(3) + 'px';
      it.e.style.scale = sc > .999 ? '' : '1 ' + Math.max(.001, sc).toFixed(4);
      it.e.style.pointerEvents = sc < .6 || pb < 1 || pt > H - 1 ? 'none' : '';
    }
  }
  function tick(ts){
    const dt = last ? Math.min(.034, (ts - last) / 1000) : .016; last = ts;
    let fine = false;
    if(traj && !drag){
      /* 관성의 끝: 붙던 순간의 속도에서 멈출 자리에 속도 0 으로 닿는 감속 (x = D(1 - (1 - s)³), 처음 속도 3D/T) */
      const q = devicePixelRatio || 1, s = Math.max(0, Math.min(1, (ts - traj.t0) / traj.T));
      off = traj.o0 + traj.D * (1 - Math.pow(1 - s, 3)); vel = 3 * traj.D / traj.T * 1000 * (1 - s) * (1 - s);
      if(s >= 1){ traj = null; off = tgt; vel = 0; raf = 0; last = 0; place(); rolling(false); return; }
      place(Math.abs(vel) * dt * q < FINE); raf = requestAnimationFrame(tick); return;
    }
    if(!drag){
      const q = devicePixelRatio || 1;
      const w = wk, a = w * w * (tgt - off) - 2 * w * vel; vel += a * dt; off += vel * dt;
      /* 멈춤: 남은 거리 · 속도가 눈에 안 보일 만큼 (장치 화소 .15 · 초당 6 - 한 장에 .08 화소 밑) - 그 전까지 반 화소 걸음으로 고르게 다가간다 */
      if(Math.abs(tgt - off) * q < .15 && Math.abs(vel) * q < 6){ off = tgt; vel = 0; raf = 0; last = 0; place(); rolling(false); return; }
      fine = Math.abs(vel) * dt * q < FINE;
    }
    place(fine); raf = requestAnimationFrame(tick);
  }
  /* 굴러가는 동안 줄은 손을 받지 않는다 (.rolling - style.css). 가만히 있는 손 밑으로 줄이 지나가면 지나가는 줄마다 떠올라
     (시각 열이 빠지고 끝 칸이 번져 나오고 손의 자가 쫓아가) 글자가 겹쳐 번져 보였다. 띠가 멈추면 다시 받는다 */
  function rolling(on){
    if(box.classList.contains('rolling') === on) return;
    box.classList.toggle('rolling', on);
    if(on && opt.onRoll) opt.onRoll();
  }
  function go(user){
    if(DEV_REDUCE()){ off = tgt; vel = 0; place(); }
    else if(!raf){ last = 0; rolling(true); raf = requestAnimationFrame(tick); }
    if(opt.onMove) opt.onMove(!!user);
  }
  /* 손이 움직인 굴림은 첫 장부터 나간다 (2026-12-07 사용자: 굴림이 뻑뻑하다 - 쉬던 용수철은 처음 네 장에 1 ~ 3 화소만 나가
     손보다 60ms 늦게 따라왔다). 목표 쪽 속도를 w × 남은 거리로 올려 주면 임계 감쇠 용수철의 궤적이 곧 지수 감속(ease-out)이다:
     첫 장이 가장 빠르고 고르게 줄며 넘치지 않는다. 이미 그보다 빠르면 그대로 (속도가 끊기지 않게) */
  function kick(w){
    wk = w;
    const v = w * (tgt - off);
    if(Math.sign(vel) !== Math.sign(v) || Math.abs(vel) < Math.abs(v)) vel = v;
  }
  const clamp = v => Math.max(0, Math.min(maxOff, v));
  const nearest = v => stops.reduce((b, s) => Math.abs(s - v) < Math.abs(b - v) ? s : b, stops[0]);
  function step(dir, user){
    const cur = tgt;
    const n = dir > 0 ? stops.find(s => s > cur + 1) : [...stops].reverse().find(s => s < cur - 1);
    if(n != null){ traj = null; tgt = n; if(user) kick(14); else wk = 14; go(user); }
  }
  box.addEventListener('wheel', e => {
    if(e.ctrlKey || !e.deltaY) return;
    e.preventDefault();
    if(!maxOff) return;
    const d = e.deltaMode ? e.deltaY * 32 : e.deltaY;
    if(e.deltaMode || Math.abs(d) >= 40){ step(d > 0 ? 1 : -1, true); return; }
    /* 트랙패드: 손을 따라가다 (raw) 가까운 멈출 자리에 붙는다. 예전에는 마지막 입력 160ms 뒤에 붙어서, 관성이 다 멎고 잠깐
       선 줄이 다시 한 번 움직였다 (2026-12-07 사용자: 스크롤을 마친 뒤 미세조정이 버벅인다).
       관성(같은 쪽으로 줄어드는 입력)이 보이면 줄어듦의 비 r 로 남은 합(d / (1 - r))을 셈해 닿을 곳을 보고, 그 너머 가는 쪽의
       가장 가까운 멈출 자리를 목표로 잡는다 - 그때의 속도 v 를 그대로 이어받아 그 자리에 속도 0 으로 닿는 감속 곡선 (traj,
       x = D(1 - (1 - s)³), T = 3D / v)을 따라간다. 용수철의 w 를 v / D 로 맞추려 했으나 범위에 잘린 끝에서 속도가 튀었다
       (18 → 6, 8 → 24 화소/장). 속도가 이어지고 거꾸로 돌아가지 않는다. 그 뒤의 관성 입력은 이미 셈에 들었으니 흘려보낸다.
       손을 따라가는 동안은 빠른 임계 감쇠 용수철(40 - 늦음 50ms)로. 입력마다 속도를 올려 주면(kick) 입력과 장이 어긋날 때
       걸음이 톱니가 되었다 - 두 단 용수철은 입력의 계단을 고른 속도로 편다 */
    const now_ = e.timeStamp, pv = pad, fresh = !pv || now_ - pv.t > 220;
    const dec = !fresh && Math.sign(d) === Math.sign(pv.d) && Math.abs(d) < Math.abs(pv.d) * .995;
    pad = {d, t:now_, n:dec ? pv.n + 1 : 0, lock:dec && pv.lock};
    clearTimeout(snapT); snapT = setTimeout(() => { const lk = pad && pad.lock; pad = null; if(!lk){ tgt = nearest(tgt); wk = 14; go(true); } }, 160);
    if(pad.lock) return;
    if(fresh || (pv && pv.lock)) raw = fresh ? tgt : off;
    if(pad.n >= 3){
      const r = Math.min(.92, Math.abs(d / pv.d)), land = clamp(raw + d / (1 - r));
      const ahead = stops.filter(v => d > 0 ? v > off + .5 : v < off - .5);
      const stop = ahead.length ? ahead.reduce((b, v) => Math.abs(v - land) < Math.abs(b - land) ? v : b, ahead[0]) : clamp(land);
      const D = stop - off;
      if(Math.abs(D) > .5 && Math.sign(vel) === Math.sign(D) && Math.abs(vel) > 60){
        pad.lock = true; tgt = stop;
        traj = {t0:performance.now(), o0:off, D, T:Math.min(1200, Math.max(120, 3 * D / vel * 1000))};
        go(true); return;
      }
    }
    traj = null; raw = clamp(raw + d); tgt = raw; wk = 40; go(true);
  }, {passive:false});
  /* 끌기: 줄을 누르고 바로 움직이면 띠를 끈다 (줄 누르기 · 끌어다 옮기기는 app.js 가 따로 - 6px 넘게 세로로 움직일 때만 띠) */
  box.addEventListener('pointerdown', e => {
    if(!maxOff || e.button !== 0 || (opt.noDrag && e.target.closest(opt.noDrag))) return;
    drag = {y:e.clientY, o:off, t:performance.now(), v:0, ly:e.clientY, on:false, id:e.pointerId};
  });
  box.addEventListener('pointermove', e => {
    if(!drag) return;
    const sc = box.getBoundingClientRect().height / (box.clientHeight || 1);
    if(!drag.on){ if(Math.abs(e.clientY - drag.y) < 6) return; drag.on = true; try{ box.setPointerCapture(drag.id); }catch(x){} }
    const now_ = performance.now(), dy = (e.clientY - drag.ly) / sc;
    drag.v = .8 * (-dy / Math.max(.008, (now_ - drag.t) / 1000)) + .2 * drag.v; drag.t = now_; drag.ly = e.clientY;
    const raw = drag.o - (e.clientY - drag.y) / sc;
    traj = null; off = raw < 0 ? raw / 3 : raw > maxOff ? maxOff + (raw - maxOff) / 3 : raw; tgt = off; vel = 0; go(true);
  });
  const end = () => {
    if(!drag) return;
    const was = drag.on, v = drag.v; drag = null;
    if(!was) return;
    vel = v; wk = 14; tgt = nearest(clamp(off + v * .18)); go(true);
    /* 끈 뒤의 놓기가 줄 누르기로 읽히지 않게 */
    box.addEventListener('click', ev => { ev.stopPropagation(); ev.preventDefault(); }, {capture:true, once:true});
  };
  box.addEventListener('pointerup', end); box.addEventListener('pointercancel', end);
  /* 상자의 높이가 바뀌면 (쟁반 높이가 미끄러지는 동안 · 창 크기) 다시 잰다 - 한 번 잰 작은 높이에 머물면 줄이 모두 굴대에 눌린다 */
  if(typeof ResizeObserver !== 'undefined'){
    let rq = 0;
    new ResizeObserver(() => { if(!rq) rq = requestAnimationFrame(() => { rq = 0; if(box.clientHeight !== H) measure(); }); }).observe(box);
  }
  /* 줄 하나가 굴대 밖(온전히 보이는 곳)에 서게 (키보드로 옮긴 초점 · 새로 넣은 일) */
  function reveal(el){
    const y = posIn(el); if(y == null) return;
    traj = null;
    if(y - off < RT){ tgt = clamp(y - RT); wk = 14; go(true); }
    else if(y + el.offsetHeight - off > H - RB){ tgt = clamp(y + el.offsetHeight - (H - RB)); wk = 14; go(true); }
  }
  return {measure, step, reveal,
    to:v => { traj = null; tgt = clamp(v); wk = 14; go(false); },
    /* 곧바로 (처음 그릴 때 · 움직임을 꺼 두었을 때) */
    jump:v => { cancelAnimationFrame(raf); raf = 0; vel = 0; traj = null; off = tgt = clamp(v); place(); rolling(false); },
    get off(){ return off; }, get tgt(){ return tgt; }, get max(){ return maxOff; }, get room(){ return H - RB - RT; }, get rt(){ return RT; }};
}

/* ══════════ 용수철로 미끄러지는 것 (2026-12-03, 손의 우물) ══════════
   감쇠 용수철(k · 감쇠비 z)의 궤적을 해석적으로 미리 셈해 WAAPI 키프레임(8ms 간격)으로 넘긴다 - 합성기가 매 장 그리므로
   주 스레드가 바빠도(줄을 새로 짓는 장) 미끄러짐이 멈추지 않는다. 목표가 바뀌면 지금 재생 중인 궤적의 자리 · 속도에서 새 궤적을
   시작한다 (속도가 이어져 꺾이지 않는다). 자리는 transform: translate 하나 */
function Glide(el, k = 300, z = .62){
  const w0 = Math.sqrt(k), a = z * w0, wd = w0 * Math.sqrt(1 - z * z);
  let T = null, anim = null;
  const tr = (x, y) => 'translate(' + x.toFixed(2) + 'px,' + y.toFixed(2) + 'px)';
  /* t 초 뒤의 [x, y, vx, vy] */
  const at = (t) => {
    const e = Math.exp(-a * t), c = Math.cos(wd * t), s = Math.sin(wd * t);
    const f = (A, v) => { const B = (v + a * A) / wd; return [e * (A * c + B * s), e * ((B * wd - a * A) * c - (A * wd + a * B) * s)]; };
    const [dx, vx] = f(T.x0 - T.tx, T.vx), [dy, vy] = f(T.y0 - T.ty, T.vy);
    return [T.tx + dx, T.ty + dy, vx, vy];
  };
  function to(x, y, jump){
    if(!jump && T && T.tx === x && T.ty === y) return;
    let x0 = x, y0 = y, vx = 0, vy = 0;
    if(!jump && T){
      const t = anim && anim.playState !== 'finished' ? (anim.currentTime || 0) / 1000 : Infinity;
      if(t === Infinity){ x0 = T.tx; y0 = T.ty; } else [x0, y0, vx, vy] = at(t);
    }
    if(anim){ anim.cancel(); anim = null; }
    T = {x0, y0, vx, vy, tx:x, ty:y};
    el.style.transform = tr(x, y);                /* 바탕은 늘 목표 - 움직임이 끝나면 그 자리에 선다 */
    const amp = Math.hypot(x0 - x, y0 - y) + Math.hypot(vx, vy) / w0;
    if(jump || amp < .06 || (typeof calm === 'function' && calm())) return;
    const dur = Math.min(1.6, Math.log(amp / .04) / a), n = Math.max(2, Math.ceil(dur / .008));
    const kf = [];
    for(let i = 0; i <= n; i++){ const p = at(dur * i / n); kf.push({transform:tr(p[0], p[1]), offset:i / n}); }
    kf[n].transform = tr(x, y);
    anim = el.animate(kf, {duration:dur * 1000, easing:'linear'});
    const mine = anim;
    anim.onfinish = () => { if(anim === mine) anim = null; };
  }
  return {to};
}

/* ══════════ 켜질 때 ══════════
   한 번, 1.5초: 모든 판이 판면에 납작하게 붙어 있다가 시계 칸 · 단추 · 쟁반 · 앞날 · 오늘 차례로 그늘이 자라며 솟고, 마지막에 렌즈가 한 단 더 */
function rise(){
  if(DEV_REDUCE()) return;
  const b = document.body;
  b.classList.add('boot'); b.classList.remove('rise');
  void b.offsetWidth;
  requestAnimationFrame(() => requestAnimationFrame(() => {
    b.classList.add('rise'); b.classList.remove('boot');
    setTimeout(() => b.classList.remove('rise'), 2400);
  }));
}
