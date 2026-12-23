// MASTER Tom Markazi kalkulyatori uchun yangi 3D tomlar: bir, ikki, to'rt qiyalik va do'ppi.
// Kalkulyatorning asosiy skriptidan KEYIN ulanadi. Ikki qismdan iborat:
// 1) do'ppi tomda ikki material: yon tomoni (WZ.mat) va usti (WZ.ust), hisobi bilan;
// 2) 3D ko'rinish: wing3D (uy va tom), roofTex (tunuka rasmi), updResPic (o'ng tepadagi oyna, aylantirsa bo'ladi).

// ================= 1) DO'PPI TOM: IKKI MATERIAL =================
const ustMat = () => WZ.roof === 'doppi' ? WZ.ust || 'prof' : WZ.mat;       // ustining materiali, standart - profnastil
(() => {
  if (typeof tezHisob !== 'function' || typeof buildState !== 'function') return;
  const aralash = () => WZ.roof === 'doppi' && ustMat() !== WZ.mat;
  // Do'ppi yuzasi ikkiga bo'linadi. Usti: tik nishabdan ichkaridagi yassi qism, haqiqiy o'lchami bo'yicha (8° qiya).
  // Yon tomoni: tom maydonining qolgani (tik nishab, arka, karniz, ayvon). Ikkalasining yig'indisi = tom maydoni.
  const qism = G => {
    const o = num(WZ.ovh) ?? .5, yarim = G.rafMain * Math.cos(pitchDeg() * Math.PI / 180), ich = Math.min(1, yarim * .4), c8 = Math.cos(8 * Math.PI / 180);
    const ad = num(WZ.ad) || 0, P = G.eaves - (G.ayv > 0 && ad > 0 && WZ.shape !== 'custom' ? G.ayv / ad + 2 * o : 0);
    const ust = Math.max(0, Math.min(G.tomArea * .9, ((G.joy - G.ayv) + (o - ich) * P - 4 * o * o + 4 * ich * ich) / c8));
    return { ust, yon: G.tomArea - ust, ustL: up05(Math.max(.5, (yarim - ich) / c8)), yonL: up05(ich * Math.hypot(1, 1.9)) };
  };
  // o'rtacha narx: ikki material narxi maydoniga qarab aralashtiriladi
  const narxBilan = (G, ish) => {
    if (!aralash() || !(G.tomArea > 0)) return ish();
    const q = qism(G), a = PR.mat[WZ.mat] || PR.mat.prof, b = PR.mat[ustMat()] || PR.mat.prof, eski = PR;
    const m = k => (num(a[k]) * q.yon + num(b[k]) * q.ust) / G.tomArea;
    PR = Object.assign({}, eski, { mat: Object.assign({}, eski.mat, { [WZ.mat]: { orta: m('orta'), min: m('min'), max: m('max') } }) });
    try { return ish(); } finally { PR = eski; }
  };
  const eskiTez = tezHisob, eskiPrint = printSmeta, eskiState = buildState, eskiS1 = renderS1, eskiR1 = refreshS1, eskiS3 = renderS3, eskiAll = refreshAll;
  tezHisob = G => narxBilan(G, () => eskiTez(G));
  printSmeta = () => narxBilan(geo(), eskiPrint);
  buildState = function (v, G) {                               // smeta va faktura: ikki xil gofra guruhi
    const st = eskiState(v, G);
    if (WZ.roof !== 'doppi' || !(G.tomArea > 0) || !st.groups[0].rows.length) return st;
    const yonProf = PROF.includes(v.gk), ustK = ustMat() === 'prof' ? (yonProf ? v.gk : 'prof104') : (yonProf ? 'master2026' : v.gk);
    if (ustK === v.gk) return st;
    const q = qism(G), qator = (k, m2, l) => [{ l: String(l), c: String(Math.ceil(m2 / uwOf(k) / l - 1e-9)) }], g = GM[ustK];
    st.groups[0].rows = qator(v.gk, q.yon, q.yonL);
    st.groups.push(Object.assign({}, st.groups[0], { id: uid(), k: ustK, p: g.p, s: g.s, rows: qator(ustK, q.ust, q.ustL) }));
    return st;
  };

  // yozuvlarda (smeta, mijoz rasmi, kartochka) ikkala material ham aytiladi
  const nom = k => MAT.filter(m => m.k === k)[0].n;
  MAT.find = function (f) {
    const m = Array.prototype.find.call(this, f);
    return m && m.k === WZ.mat && aralash() ? Object.assign({}, m, { n: `Yoni ${m.n.toLowerCase()}, usti ${nom(ustMat()).toLowerCase()}` }) : m;
  };

  // tanlash: do'ppida "yon tomoni" va "usti" alohida
  const quti = $('#matOpts'), yozuv = t => { const p = document.createElement('p'); p.style.cssText = 'margin:0 0 8px;font-weight:600'; p.textContent = t; return p; };
  const yonY = yozuv("Yon tomoni (ko'rinadigan yuzasi)"), ustY = yozuv('Usti (tomning eng yuqori tarafi)'), ustQ = document.createElement('div');
  ustQ.className = 'opts'; ustQ.id = 'ustOpts'; ustY.style.marginTop = '14px'; quti.before(yonY); quti.after(ustY, ustQ);
  renderS1 = function () {
    eskiS1(); const d = WZ.roof === 'doppi';
    [yonY, ustY, ustQ].forEach(e => { e.style.display = d ? '' : 'none'; });
    if (!d) return;
    ustQ.innerHTML = quti.innerHTML;
    ustQ.querySelectorAll('.opt').forEach((b, i) => { const k = MAT[i].k; b.classList.toggle('on', ustMat() === k); b.removeAttribute('onclick'); b.onclick = () => { WZ.ust = k; saveW(); refreshAll(1); }; });
  };
  const qator = document.createElement('div'); qator.className = 'row'; $('#r1mat').parentNode.after(qator);
  refreshS1 = function (G) {
    eskiR1(G); const a = aralash() && G.tomArea > 0; qator.style.display = a ? 'flex' : 'none';
    if (a) { const q = qism(G); qator.innerHTML = `<span>Yoni ≈ ${fM2(q.yon)}</span><strong>Usti ≈ ${fM2(q.ust)}</strong>`; }
  };
  renderS3 = function (G) {
    eskiS3(G);
    document.querySelectorAll('#vars .var').forEach((e, i) => { const g = VARS[i] && VARS[i].st.groups; if (g && g.length > 1) e.querySelector('h3').nextElementSibling.querySelector('b').textContent += ` + usti: ${GM[g[1].k].n}`; });
  };
  // do'ppi tanlanganda standart holat: yoni cherepitsa, usti profnastil. Boshqa tomga qaytilsa oldingi material tiklanadi
  const matQoy = k => { WZ.mat = k; if (k === 'prof' && !PROF.includes(WZ.my.gk)) WZ.my.gk = 'prof104'; if (k === 'cher' && PROF.includes(WZ.my.gk)) WZ.my.gk = 'master2026'; };
  refreshAll = function (full) {
    const d = WZ.roof === 'doppi';
    if (d && !WZ.dopMat) { WZ.dopMat = WZ.mat; WZ.ust = 'prof'; matQoy('cher'); saveW(); full = 1; }
    else if (!d && WZ.dopMat) { matQoy(WZ.dopMat); WZ.dopMat = ''; saveW(); full = 1; }
    return eskiAll(full);
  };
  refreshAll(1);
})();

// ================= 2) 3D KO'RINISH =================
(() => {
  if (typeof THREE === 'undefined' || typeof wing3D !== 'function') return;
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  const LOB = .2;                                              // lob taxta balandligi
  const TIK = 1.9, QOCH = 1.0;                                 // do'ppi: tik nishab balandligi va ichkariga qochishi (62°)
  const KARNIZ = [[0, -.1], [.05, -.1], [.05, .05], [.11, .05], [.11, .12], [.13, .19], [.18, .24], [.23, .25], [.23, .34], [.3, .34], [.3, .45], [.05, .47]];

  // ---------- tunuka: rang va to'lqin relyefi. Bitta rasm = bitta to'lqin (u) x bitta qator (v, pastga qarab)
  const N = 128, xotira = {};
  const balandlik = (cher, u, v) => {
    if (cher) return .5 + .5 * Math.cos(2 * Math.PI * u) + .55 * Math.pow(v, 1.5);
    const a = Math.abs(u - .5) * 2;                            // profnastil: trapetsiya qovurg'a
    return 1.1 * Math.min(1, Math.max(0, (a - .5) / .22));
  };
  function rasm(kalit, piksel, srgb) {
    if (xotira[kalit]) return xotira[kalit];
    const c = document.createElement('canvas'); c.width = c.height = N;
    const g = c.getContext('2d'), im = g.createImageData(N, N);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const q = piksel((x + .5) / N, 1 - (y + .5) / N), i = (y * N + x) * 4;
      im.data[i] = q[0]; im.data[i + 1] = q[1]; im.data[i + 2] = q[2]; im.data[i + 3] = 255;
    }
    g.putImageData(im, 0, 0);
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 16;
    if (srgb) t.encoding = THREE.sRGBEncoding;
    return xotira[kalit] = t;
  }
  function relyef(cher) {
    const e = 1 / N, h = (u, v) => balandlik(cher, (u + 1) % 1, v);
    return rasm('n' + cher, (u, v) => {
      const du = (h(u + e, v) - h(u - e, v)) / (2 * e) * (cher ? .16 : .13);
      const dv = cher ? (v > .93 ? -1.6 : .12) : 0;
      const l = Math.hypot(du, dv, 1);
      return [(-du / l * .5 + .5) * 255, (-dv / l * .5 + .5) * 255, (1 / l * .5 + .5) * 255];
    });
  }
  roofTex = function (mat) {
    const rang = COL[WZ.color][0], cher = (mat || WZ.mat) === 'cher', c = [1, 3, 5].map(i => parseInt(rang.substr(i, 2), 16));
    return rasm(rang + cher, (u, v) => {
      let k = cher ? .80 + .20 * balandlik(true, u, 0) : .80 + .22 * balandlik(false, u, 0);
      if (cher && v < .13) k *= .42 + 4 * v;                   // ustki qatorning soyasi
      if (cher && v > .9) k *= 1.1;
      return c.map(q => Math.min(255, q * k));
    }, true);
  };

  function materiallar(M) {
    if (M.yangi) return M.yangi;
    const cher = WZ.mat === 'cher', rang = new THREE.Color(COL[WZ.color][0]).convertSRGBToLinear();
    Object.assign(M.roof, { normalMap: relyef(cher), metalness: .2, roughness: .5, side: THREE.DoubleSide });
    M.gutter.color.copy(rang).multiplyScalar(.75); M.ridge.color.copy(rang);
    [M.leaf, M.cyp, M.box, M.trunk, M.frame].forEach(q => q && q.color.convertSRGBToLinear());
    const m = (o) => new THREE.MeshStandardMaterial(Object.assign({ side: THREE.DoubleSide }, o));
    const tepa = M.roof.clone(); tepa.map = roofTex(ustMat()); tepa.normalMap = relyef(ustMat() === 'cher');           // do'ppining usti
    return M.yangi = {
      tepa,
      planka: m({ color: rang, metalness: .25, roughness: .45 }), ust: m({ color: rang, metalness: .2, roughness: .6 }),
      sofit: m({ color: 0xd9d2c4, roughness: .8 }), toqSofit: m({ color: rang.clone().multiplyScalar(.6), roughness: .7 }),
      sokol: m({ color: 0x1f2124, roughness: .85 }), eshik: m({ color: 0x160a05, roughness: .55 }),
    };
  }

  // ---------- yordamchi shakllar
  function tortburchaklar(Q, mat) {                            // Q: [[p, p, p, p], ...]
    const pos = [];
    Q.forEach(([a, b, c, d]) => [a, b, c, a, c, d].forEach(p => pos.push(p[0], p[1], p[2])));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.computeVertexNormals();
    return new THREE.Mesh(g, mat);
  }
  // uyning to'rt tomoni: u - devor bo'ylab, d - devordan tashqariga, y - balandlik
  const tomonlar = (a, b) => [
    { nom: 'old', w: a / 2, f: (u, d, y) => [u, y, b / 2 + d] }, { nom: 'orqa', w: a / 2, f: (u, d, y) => [-u, y, -b / 2 - d] },
    { nom: 'ong', w: b / 2, f: (u, d, y) => [a / 2 + d, y, -u] }, { nom: 'chap', w: b / 2, f: (u, d, y) => [-a / 2 - d, y, u] }];
  function tasma(s, mat, profil, bosh) {                       // profilni tomon bo'ylab yuritadi, burchaklari 45°
    const Q = [];
    for (let i = 0; i < profil.length - 1; i++) {
      const [d0, y0] = profil[i], [d1, y1] = profil[i + 1];
      const L = [[-s.w - d0, -s.w - d1]]; (bosh || []).forEach(([p, q]) => L.push([p, p], [q, q])); L.push([s.w + d0, s.w + d1]);
      for (let j = 0; j < L.length; j += 2) Q.push([s.f(L[j][0], d0, y0), s.f(L[j + 1][0], d0, y0), s.f(L[j + 1][1], d1, y1), s.f(L[j][1], d1, y1)]);
    }
    return tortburchaklar(Q, mat);
  }
  // A-B qirra ustidagi bukilgan planka; yuzlar - qirraga tutash nishablar
  function planka(A, B, yuzlar, mat, w) {
    const a = V(...A), b = V(...B), e = b.clone().sub(a).normalize(), Q = [];
    yuzlar.forEach(P => {
      const c = P.reduce((s, p) => s.add(V(...p)), V(0, 0, 0)).multiplyScalar(1 / P.length).sub(a);
      c.addScaledVector(e, -c.dot(e)).normalize().multiplyScalar(w || .17);
      const k = p => [p.x, p.y + .055, p.z];
      Q.push([k(a), k(b), k(b.clone().add(c)), k(a.clone().add(c))]);
    });
    return tortburchaklar(Q, mat);
  }
  const jelobProfil = (o, h) => { const r = .075; return Array.from({ length: 9 }, (_, i) => { const t = Math.PI * (1 + i / 8); return [o + r + r * Math.cos(t), h - .05 + r * Math.sin(t)]; }); };
  function chordoq(e, s, H, t) {                               // to'rt nishab: yuzlar va qirralar
    const F = [], K = [], uz = e >= s, r = Math.abs(e - s), y = H + Math.min(e, s) * t;
    const P = uz ? [[-r, y, 0], [r, y, 0]] : [[0, y, r], [0, y, -r]];
    const c = [[-e, H, s], [e, H, s], [e, H, -s], [-e, H, -s]];
    if (uz) F.push([c[0], c[1], P[1], P[0]], [c[1], c[2], P[1]], [c[2], c[3], P[0], P[1]], [c[3], c[0], P[0]]);
    else F.push([c[0], c[1], P[0]], [c[1], c[2], P[1], P[0]], [c[2], c[3], P[1]], [c[3], c[0], P[0], P[1]]);
    const uch = uz ? [P[0], P[1], P[1], P[0]] : [P[0], P[0], P[1], P[1]];
    c.forEach((q, i) => K.push([q, uch[i], F[(i + 3) % 4], F[i]]));
    if (r > .05) K.push(uz ? [P[0], P[1], F[0], F[2]] : [P[0], P[1], F[1], F[3]]);
    return { F, K };
  }

  // ---------- do'ppi tom arkasi: qobiq, halqa, ichki sofit, yarim doira oyna
  function arka(G, s, uc, R, h, o, d2, M, Y) {
    const n = 32, yoy = (r, y) => Array.from({ length: n + 1 }, (_, i) => [uc + r * Math.cos(Math.PI * i / n), y + r * Math.sin(Math.PI * i / n)]);
    const D = o + .06, Q = [], S = [], H1 = [], H2 = [], F = [];
    const A = yoy(R, h), oyoq = p => [[p[0][0], h - LOB], ...p, [p[n][0], h - LOB]];
    for (let i = 0; i < n; i++) {
      const [p, q] = [A[i], A[i + 1]];
      Q.push([s.f(p[0], D, p[1]), s.f(q[0], D, q[1]), s.f(q[0], d2(q[1]) - .06, q[1]), s.f(p[0], d2(p[1]) - .06, p[1])]);
    }
    const ich = oyoq(yoy(R - .07, h));
    for (let i = 0; i < ich.length - 1; i++) { const p = ich[i], q = ich[i + 1]; S.push([s.f(p[0], D, p[1]), s.f(q[0], D, q[1]), s.f(q[0], -.02, q[1]), s.f(p[0], -.02, p[1])]); }
    const halqa = (r0, r1, d0, d1) => {
      const a = oyoq(yoy(r0, h)), b = oyoq(yoy(r1, h));
      for (let i = 0; i < a.length - 1; i++) {
        const f = (p, d) => s.f(p[0], d, p[1]);
        H1.push([f(a[i], d1), f(a[i + 1], d1), f(b[i + 1], d1), f(b[i], d1)], [f(b[i], d0), f(b[i + 1], d0), f(b[i + 1], d1), f(b[i], d1)], [f(a[i], d0), f(a[i + 1], d0), f(a[i + 1], d1), f(a[i], d1)]);
      }
    };
    halqa(R - .1, R + .06, D - .04, D + .03); halqa(R - .03, R + .1, D + .02, D + .06);
    const f0 = yoy(R - .01, h), f1 = yoy(R + .18, h);          // tutashuv fartugi
    for (let i = 0; i < n; i++) H2.push([f0[i], f0[i + 1], f1[i + 1], f1[i]].map(p => s.f(p[0], d2(p[1]) + .06, p[1] + .03)));
    const yelpigich = (r, y, d, mat) => { const p = yoy(r, y), T = []; for (let i = 0; i < n; i++) T.push([s.f(uc, d, y), s.f(p[i][0], d, p[i][1]), s.f(p[i + 1][0], d, p[i + 1][1]), s.f(uc, d, y)]); G.add(tortburchaklar(T, mat)); };
    G.add(tortburchaklar(Q, Y.ust), tortburchaklar(S, Y.toqSofit), tortburchaklar(H1, Y.planka), tortburchaklar(H2, Y.planka));
    const yb = h - .1, r = R - .17;
    yelpigich(R - .05, h - .05, .015, M.wall); yelpigich(r, yb, .035, M.frame); yelpigich(r - .09, yb + .05, .05, M.glass);
    [-1, 1].forEach(k => { const x = uc + k * r * .36, y1 = yb + Math.sqrt(r * r - (r * .36) ** 2) - .03; F.push([s.f(x - .03, .065, yb), s.f(x + .03, .065, yb), s.f(x + .03, .065, y1), s.f(x - .03, .065, y1)]); });
    G.add(tortburchaklar(F, M.frame));
  }
  // arka joyi o'yilgan tik nishab
  function tikNishab(s, h, o, ich, tik, arkalar, mat) {
    const L = Math.hypot(tik, ich), rib = WZ.mat === 'cher' ? .185 : .2, qad = WZ.mat === 'cher' ? .35 : 1, K = [[-s.w - o, 0]];
    arkalar.slice().sort((p, q) => p[0] - q[0]).forEach(([uc, R]) => { for (let i = 0; i <= 32; i++) { const t = Math.PI * (1 - i / 32); K.push([uc + R * Math.cos(t), R * Math.sin(t)]); } });
    K.push([s.w + o, 0], [s.w + o - ich, tik], [-s.w - o + ich, tik]);
    const c = K.map(p => new THREE.Vector2(p[0], p[1])), T = THREE.ShapeUtils.triangulateShape(c, []), pos = [], uv = [];
    T.forEach(t => t.forEach(i => { const [u, y] = K[i]; pos.push(...s.f(u, o - y * ich / tik, h + y)); uv.push(u / rib, -y / tik * L / qad); }));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.computeVertexNormals();
    return new THREE.Mesh(g, mat);
  }

  // ---------- uy + tom. a - x bo'yicha, b - z bo'yicha, h - karniz balandligi, o - svess, p - qiyalik
  wing3D = function (tur, a, b, h, o, p, M, opt) {
    opt = opt || {};
    const Y = materiallar(M), G = new THREE.Group(), t = Math.tan(p), T = tomonlar(a, b);
    const e = { L: num(WZ.L) || 0, W: WZ.shape === 'kv' ? num(WZ.L) || 0 : num(WZ.W) || 0, wl: num(WZ.wl) || 0, ww: num(WZ.ww) || 0 };
    const qanot = opt.ext && [0, e.ww / 2].some(k => Math.abs(a - e.wl - e.W / 2 - k) < 1e-6);        // asosiy uyga ulangan qanot
    let x0 = -a / 2 - o; const x1 = a / 2 + o, S = b / 2 + o;
    // bir qiyalikda yon qanot tomi asosiy tomni teshib chiqmasin: devoridan boshlanadi
    if (tur === 'bir' && qanot) x0 = -a / 2 + e.W / 2;
    const xw = Math.max(x0, -a / 2);
    G.add(BOX(a, h - .02, b, M.wall, 0, h / 2, 0), BOX(a + .1, .55, b + .1, Y.sokol, 0, .275, 0));
    const F = [], nish = P => { F.push(P); G.add(new THREE.Mesh(polyGeo(P, true), M.roof)); return P; };
    const nov = (A, B) => { const g = bar([A[0], h - .1, A[2]], [B[0], h - .1, B[2]], .075, M.gutter, 10); if (g) G.add(g); };
    let arkalar = {};

    if (tur === 'bir' || tur === 'ikki') {
      const y = z => tur === 'bir' ? h + (S - z) * t : h + (S - Math.abs(z)) * t;
      const bolak = tur === 'bir' ? [[S, -S]] : [[S, 0], [-S, 0]];
      bolak.forEach(([z0, z1]) => {
        nish([[x0, h, z0], [x1, h, z0], [x1, y(z1), z1], [x0, y(z1), z1]]);
        G.add(tortburchaklar([[[x0, h - LOB, z0], [x1, h - LOB, z0], [x1, y(z1) - LOB, z1], [x0, y(z1) - LOB, z1]]], Y.sofit));      // tagi
        const zd = z0 + Math.sign(z0) * .012;
        G.add(tortburchaklar([[[x0, h - LOB, zd], [x1, h - LOB, zd], [x1, h + .01, zd], [x0, h + .01, zd]]], Y.planka));                // lob taxta
        [x0, x1].forEach((x, i) => {                                                                                                     // torets planka
          const xd = x + (i ? .02 : -.02), xi = x + (i ? -.14 : .14), zt = z0 + Math.sign(z0) * .02;
          G.add(tortburchaklar([[[xd, h - LOB - .02, zt], [xd, h + .05, zt], [xd, y(z1) + .05, z1], [xd, y(z1) - LOB - .02, z1]],
            [[xd, h + .05, zt], [xi, h + .05, zt], [xi, y(z1) + .05, z1], [xd, y(z1) + .05, z1]],
            [[xd, h - LOB - .02, zt], [xi, h - LOB - .02, zt], [xi, h + .05, zt], [xd, h + .05, zt]]], Y.planka));
        });
        const zz = z0 + Math.sign(z0) * .09; nov([x0, 0, zz], [x1, 0, zz]);
      });
      const c = .1;                                            // devorning tomgacha qismi (frontonlar)
      [xw, a / 2].forEach(x => {
        const D = tur === 'bir' ? [[x, h - .03, b / 2], [x, h - .03, -b / 2], [x, y(-b / 2) - c, -b / 2], [x, y(b / 2) - c, b / 2]]
          : [[x, h - .03, b / 2], [x, h - .03, -b / 2], [x, y(b / 2) - c, -b / 2], [x, y(0) - c, 0], [x, y(b / 2) - c, b / 2]];
        G.add(new THREE.Mesh(polyGeo(D), M.wall));
      });
      const orqa = y(-b / 2) - c;
      G.add(tortburchaklar([[[xw, h - .03, -b / 2], [a / 2, h - .03, -b / 2], [a / 2, orqa, -b / 2], [xw, orqa, -b / 2]], [[xw, h - .03, b / 2], [a / 2, h - .03, b / 2], [a / 2, y(b / 2) - c, b / 2], [xw, y(b / 2) - c, b / 2]]], M.wall));
      if (tur === 'ikki') {
        G.add(planka([x0 - .03, y(0), 0], [x1 + .03, y(0), 0], F, Y.planka, .2));
        if (y(0) - h > 1.9 && b > 5) {                         // fronton oynasi
          (opt.ext ? [1] : [1, -1]).forEach(k => { const w = windowMesh(.95, 1.0, M, false); w.position.set(k * (a / 2 + .02), h + (y(0) - h) * .36, 0); w.rotation.y = k * Math.PI / 2; G.add(w); });
        }
      } else {
        const z = -S, H = y(z);                                // yuqori planka
        G.add(tortburchaklar([[[x0, H - LOB - .05, z - .02], [x1, H - LOB - .05, z - .02], [x1, H + .055, z - .02], [x0, H + .055, z - .02]], [[x0, H + .055, z - .02], [x1, H + .055, z - .02], [x1, H - .16 * t + .055, z + .16], [x0, H - .16 * t + .055, z + .16]]], Y.planka));
      }
    } else {
      const dop = tur === 'doppi', E = a / 2 + o;
      // nishab: ich - ichkariga qochishi, tik - balandligi (konvertda cho'qqigacha)
      const ich = dop ? Math.min(QOCH, Math.min(E, S) * .4) : Math.min(E, S), tik = dop ? TIK * ich / QOCH : ich * t, past = opt.ext ? .04 : 0;
      if (dop || t > .32) T.forEach(s => {                       // arkali oynalar: do'ppi va konvert (18° dan tik bo'lsa)
        const R = dop ? Math.min(1.3, tik * .68, s.w * .55) : Math.min(1.2, tik * .42, s.w * .4), n = 2 * s.w >= 9.5 && !opt.ext && (s.nom === 'old' || s.nom === 'orqa') ? 2 : 1;
        const bor = R > .6 && (opt.ext ? s.nom === 'ong' && WZ.shape !== 'O' : true);
        arkalar[s.nom] = !bor ? [] : n === 2 ? [[-s.w * .56, R], [s.w * .56, R]] : [[0, R]];
      });
      T.forEach(s => {
        const A = arkalar[s.nom] || [], bosh = A.map(([u, R]) => [u - R, u + R]).sort((p, q) => p[0] - q[0]);
        G.add(tasma(s, dop ? Y.toqSofit : Y.sofit, [[-.02, h - LOB], [o, h - LOB]], bosh));
        G.add(tasma(s, Y.planka, [[o, h - LOB], [o, h + .01], [o - .04, h + .02]], bosh));
        G.add(tasma(s, M.gutter, jelobProfil(o, h), bosh));
        G.add(tikNishab(s, h, o, ich, tik, A, M.roof));
        A.forEach(([u, R]) => arka(G, s, u, R, h, o, y => o - (y - h) * ich / tik, M, Y));
        if (dop) {
          G.add(tasma(s, Y.planka, KARNIZ.map(([d, y]) => [o - ich + d, h + tik + y - past])));
          G.add(tasma(s, M.trim, [[0, h - .85], [.09, h - .82], [.09, h - .7], [.05, h - .66], [0, h - .66]]));                          // devor bezagi
          G.add(tasma(s, M.trim, [[0, h - .5], [.06, h - .48], [.09, h - .36], [.15, h - .3], [.15, h - LOB]]));
        }
      });
      if (dop) {
        const f = (sx, sz, d, y) => [sx * (a / 2 + d), y, sz * (b / 2 + d)];
        [[1, 1], [1, -1], [-1, -1], [-1, 1]].forEach(([sx, sz]) => {                                                                    // burchak planka
          const A = f(sx, sz, o + .02, h), B = f(sx, sz, o - ich + .02, h + tik);
          G.add(planka(A, B, [[A, B, [A[0] - sx * 3, A[1], A[2]]], [A, B, [A[0], A[1], A[2] - sz * 3]]], Y.planka, .17));
        });
        const c = chordoq(a / 2 + o - ich + .05, b / 2 + o - ich + .05, h + tik + .47 - past, Math.tan(8 * Math.PI / 180));
        const yon = WZ.mat; WZ.mat = ustMat();                   // polyGeo to'lqin o'lchamini WZ.mat dan oladi
        c.F.forEach(P => G.add(new THREE.Mesh(polyGeo(P, true), Y.tepa))); WZ.mat = yon;
        c.K.filter((_, i) => !qanot || i > 3 || (WZ.shape !== 'O' && (i === 1 || i === 2))).forEach(([A, B, f1, f2]) => G.add(planka(A, B, [f1, f2], Y.planka)));
      } else {
        const c = chordoq(E, S, h, t);
        c.K.filter((_, i) => !qanot || i > 3 || (WZ.shape !== 'O' && (i === 1 || i === 2))).forEach(([A, B, f1, f2]) => G.add(planka(A, B, [f1, f2], Y.planka)));
      }
    }

    if (WZ.my && WZ.my.qor && tur !== 'doppi' && !opt.ext) {   // qor to'sar: smetada tanlangan bo'lsa ko'rinadi
      (tur === 'bir' ? [1] : [1, -1]).forEach(k => {
        const d = .75, X = (tur === 'tort' ? a / 2 + o - d : a / 2) - .7, y = h + d * t; if (X < .5) return;
        const B = (arkalar.old || []).map(([u, R]) => [u - R - .3, u + R + .3]).sort((p, q) => p[0] - q[0]), bol = [];      // arkalar orasidagi bo'laklar
        let bosh = -X; B.forEach(([p, q]) => { bol.push([bosh, p]); bosh = q; }); bol.push([bosh, X]);
        bol.filter(([p, q]) => q - p > .6).forEach(([p, q]) => [.09, .19].forEach(z => { const r = bar([p, y + z, k * (S - d)], [q, y + z, k * (S - d)], .02, M.gutter, 6); if (r) G.add(r); }));
        for (const [p, q] of bol) if (q - p > .6) for (let x = p, n = Math.max(1, Math.round((q - p) / .9)), i = 0; i <= n; i++, x += (q - p) / n) G.add(BOX(.04, .24, .05, M.gutter, x, y + .1, k * (S - d)));
      });
    }
    if (!opt.ext) (tur === 'bir' ? [[1, 1], [-1, 1]] : [[1, 1], [-1, 1], [1, -1], [-1, -1]]).forEach(([sx, sz]) => {                       // suv quvuri
      const x = sx * (a / 2 - .12), zd = sz * (b / 2 + .1), zo = sz * (S + .08);
      [[[x, h - .13, zo], [x, h - .3, zo]], [[x, h - .3, zo], [x, h - .3 - o * .6, zd]], [[x, h - .3 - o * .6, zd], [x, .2, zd]]].forEach(([A, B]) => { const r = bar(A, B, .05, M.gutter, 10); if (r) G.add(r); });
    });

    // oyna va eshik
    const wh = Math.min(1.7, h * .44), y0 = .95 + wh / 2, sh = WZ.shape || '';
    const eshik = opt.ext || sh === 'custom' ? null : opt.portico || /ayvon/.test(sh) ? 0 : /^(T|X|2G)$/.test(sh) ? -a * .27 : null;
    const joylar = (w, n) => Array.from({ length: n }, (_, i) => -w + (i + 1) * 2 * w / (n + 1));
    T.forEach(s => {
      if (opt.ext && (s.nom === 'chap')) return;
      const A = (arkalar[s.nom] || []).map(q => q[0]); let U = joylar(s.w, Math.max(1, Math.floor((2 * s.w - .6) / 3)));
      if (A.length) U = A.length === 2 && s.nom === 'orqa' ? [...A, 0] : A.slice();
      if (A.length === 1 && s.w > 4.2) U.push(-s.w * .62, s.w * .62);
      const ed = s.nom === 'old' && eshik !== null;
      if (ed) U = U.filter(u => Math.abs(u - eshik) > 1.7);
      U.forEach(u => {
        const w = windowMesh(A.includes(u) ? 1.75 : 1.35, wh, M, false), q = s.f(u, .02, y0); w.position.set(...q);
        w.rotation.y = { old: 0, orqa: Math.PI, ong: Math.PI / 2, chap: -Math.PI / 2 }[s.nom]; G.add(w);
      });
      if (ed) {
        const dh = Math.min(2.25, h - 1.35), z = b / 2, q = (w, H, d, m, x, y, k) => G.add(BOX(w, H, d, m, eshik + x, y, z + k));
        q(1.5, dh + .16, .1, M.trim, 0, .5 + dh / 2 + .08, .03); q(1.2, dh, .14, Y.eshik, 0, .5 + dh / 2, .04);
        q(.32, dh * .55, .16, M.glass, -.27, .5 + dh * .58, .04); q(.32, dh * .55, .16, M.glass, .27, .5 + dh * .58, .04);
        q(2.4, .5, 1.3, Y.sokol, 0, .25, .65); q(2.4, .33, .4, Y.sokol, 0, .165, 1.5); q(2.4, .17, .4, Y.sokol, 0, .085, 1.9);
        [-1, 1].forEach(k => q(.12, .24, .12, M.lamp, k * 1.0, .5 + dh * .8, .1));
      }
    });
    shadowAll(G); return G;
  };

  const eskiOsmon = skyTex;                                    // kunduzgi osmon: ufqda tumanga silliq qo'shiladi
  skyTex = function (tun) {
    if (tun) return eskiOsmon(tun);
    const c = document.createElement('canvas'); c.width = 4; c.height = 256; const g = c.getContext('2d'), q = g.createLinearGradient(0, 0, 0, 256);
    q.addColorStop(0, '#7fb3df'); q.addColorStop(.22, '#e6f0f2'); q.addColorStop(1, '#e6f0f2'); g.fillStyle = q; g.fillRect(0, 0, 4, 256);
    const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; return t;
  };

  // ---------- o'ng tepadagi oyna: jonli, sichqoncha yoki barmoq bilan aylanadi
  const O = { az: -.62, el: .2, k: .98, cv: null, kut: 0 };
  function chiz() {
    O.kut = 0;
    if (!T3.ok || !O.cv || !O.cv.isConnected) return;
    if (T3.dirty) { build3D(); T3.dirty = false; }
    const w = 960, h = 600, R = T3.R, r = R.getPixelRatio(), W = Math.round(w / r), H = Math.round(h / r);
    if (R.domElement.width !== Math.floor(W * r) || R.domElement.height !== Math.floor(H * r)) R.setSize(W, H, false);
    T3.cam.aspect = w / h; T3.cam.updateProjectionMatrix(); placeCam(T3.cam, O.az, O.el, T3.dist0 * O.k); R.render(T3.sc, T3.cam);
    O.cv.getContext('2d').drawImage(R.domElement, 0, 0, w, h);
  }
  const sorov = () => { if (!O.kut) O.kut = requestAnimationFrame(chiz); };

  // ---------- hovli devori va darvoza (tugma bilan yoqiladi, WZ.devor)
  function hovliDevori() {
    const uy = new THREE.Box3(); T3.group.children.forEach(c => { if (c.type === 'Group' && c.children.length > 12) uy.expandByObject(c); });
    if (uy.isEmpty()) return;
    const rang = new THREE.Color(COL[WZ.color][0]).convertSRGBToLinear(), m = o => new THREE.MeshStandardMaterial(o);
    const suvoq = m({ color: 0xcfc2a8, roughness: .9 }), sokol = m({ color: 0x1f2124, roughness: .85 }), ust = m({ color: rang, metalness: .25, roughness: .45 }),
      qora = m({ color: 0x08090a, roughness: .5, metalness: .4 }), chiroq = m({ color: 0xfff1d0, emissive: 0xffc777, emissiveIntensity: T3.night ? 2.2 : .15 });
    const G = new THREE.Group(), H = 2.0, x0 = uy.min.x - 3.6, x1 = uy.max.x + 3.6, z0 = uy.min.z - 3.4, z1 = uy.max.z + 7.4, q = (...a) => G.add(BOX(...a));
    const ustun = (x, z, h) => { q(.42, h, .42, suvoq, x, h / 2, z); q(.48, .4, .48, sokol, x, .2, z); q(.58, .08, .58, ust, x, h + .04, z); q(.36, .07, .36, ust, x, h + .115, z); };
    const devor = (xa, za, xb, zb) => {                        // ustunlar orasi 3 m atrofida
      const L = Math.hypot(xb - xa, zb - za), n = Math.max(1, Math.round(L / 3)), yon = xa === xb;
      const p = (w, h, d, mat, y) => q(yon ? d : w, h, yon ? w : d, mat, (xa + xb) / 2, y, (za + zb) / 2);
      p(L, H, .2, suvoq, H / 2); p(L, .4, .28, sokol, .2); p(L, .07, .36, ust, H + .035);
      for (let i = 0; i <= n; i++) ustun(xa + (xb - xa) * i / n, za + (zb - za) * i / n, H + .2);
    };
    const D = 1.9, E1 = D + 1.3, tor = x1 - x0 < 9;            // darvoza 3,8 m, yonida eshikcha
    devor(x0, z0, x1, z0); devor(x0, z0, x0, z1); devor(x1, z0, x1, z1);
    devor(x0, z1, -D - .2, z1); devor(tor ? D + .2 : E1 + .35, z1, x1, z1);
    const panel = (xa, xb, h) => {                             // tunuka darvoza tabaqasi
      const w = xb - xa, c = (xa + xb) / 2; q(w, h, .06, ust, c, h / 2 + .08, z1); q(w, .08, .1, qora, c, h + .08, z1); q(w, .08, .1, qora, c, .12, z1); q(w, .06, .1, qora, c, h * .62, z1);
      [xa + .04, xb - .04].forEach(x => q(.08, h, .1, qora, x, h / 2 + .08, z1));
      for (let x = xa + .2; x < xb - .1; x += .2) q(.03, h - .1, .09, ust, x, h / 2 + .08, z1);
    };
    panel(-D, -.02, 2.2); panel(.02, D, 2.2); q(.05, .3, .14, qora, -.12, 1.15, z1); q(.05, .3, .14, qora, .12, 1.15, z1);
    const T = tor ? [-D - .2, D + .2] : [-D - .2, D + .2, E1 + .35];
    if (!tor) { panel(D + .42, E1 + .13, 2.05); q(.05, .2, .14, qora, D + .6, 1.1, z1); }
    T.forEach(x => { ustun(x, z1, 2.6); q(.14, .24, .14, chiroq, x, 2.86, z1); });
    shadowAll(G); T3.group.add(G);
  }
  const eskiBuild = build3D;
  build3D = function () {
    const f = T3.fitted, d = T3.dist; T3.fitted = false; eskiBuild();
    if (!T3.night) T3.sc.fog.color.convertSRGBToLinear();
    if (WZ.devor) { hovliDevori(); T3.dist = T3.dist * 1.2 + 9; T3.target.z += 3; T3.target.y *= .8; }
    T3.dist0 = T3.dist;
    const olcham = T3.lastSize + (WZ.devor ? 'd' : '');        // uy o'zgarmasa, foydalanuvchi yaqinlashtirgani saqlanadi
    if (f && T3.oxirgi === olcham) T3.dist = d; T3.oxirgi = olcham;
  };
  const tugmalar = [];
  const yangila = () => tugmalar.forEach(b => { b.textContent = WZ.devor ? '🧱 Devorsiz' : '🧱 Hovli devori'; b.setAttribute('aria-pressed', !!WZ.devor); });
  function tugma() {
    const b = document.createElement('button'); b.type = 'button'; tugmalar.push(b);
    b.onclick = () => { WZ.devor = !WZ.devor; saveW(); T3.dirty = true; yangila(); updResPic(); };
    yangila(); return b;
  }
  const kech = document.querySelector('#nightBtn'); if (kech) kech.after(tugma());
  const oynaTugma = tugma();
  oynaTugma.style.cssText = 'position:absolute;right:10px;bottom:10px;background:rgba(255,255,255,.94);color:#132a30;border:0;font-weight:700;font-size:13px;padding:8px 12px;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer';
  updResPic = function () {
    clearTimeout(O.t);
    O.t = setTimeout(() => {
      const quti = document.querySelector('#r1pic'); if (!quti || !T3.ok) return;
      if (!O.cv || O.cv.parentNode !== quti) {
        const c = O.cv = document.createElement('canvas'); c.width = 960; c.height = 600; c.title = "Aylantirish uchun suring";
        c.style.cssText = 'display:block;width:100%;height:auto;border-radius:inherit;cursor:grab;touch-action:pan-y';
        let s = null;
        c.addEventListener('pointerdown', e => { s = [e.clientX, e.clientY]; c.setPointerCapture(e.pointerId); c.style.cursor = 'grabbing'; });
        c.addEventListener('pointermove', e => { if (!s) return; O.az -= (e.clientX - s[0]) * .01; O.el = Math.max(.06, Math.min(1.45, O.el + (e.clientY - s[1]) * .007)); s = [e.clientX, e.clientY]; sorov(); });
        ['pointerup', 'pointercancel'].forEach(n => c.addEventListener(n, () => { s = null; c.style.cursor = 'grab'; }));
        quti.innerHTML = ''; quti.style.cssText += ';padding:0;overflow:hidden;position:relative'; quti.append(c, oynaTugma);
      }
      yangila(); sorov();
    }, 60);
  };
  clearTimeout(_rpT);                                          // eski kodning kechikkan rasmi yangi oynani bosib ketmasin
  T3.dirty = true; if (T3.ok) refreshAll(1);
})();
