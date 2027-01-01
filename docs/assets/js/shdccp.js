/* SHD-CCP / HDC engine shared by every explainer on this site.
   Every routine here mirrors the Python in verification/verify_math.py,
   benchmarks/ and research/links/experiments/, so the pages compute the same
   things the repository's scripts compute, live in the browser. */
(function (root) {
  "use strict";

  /* ---------------- SplitMix64, the generator that turns a 64-bit tile name
     into that symbol's hypervector (benchmarks/hdc_benchmark.py). -------- */
  var M64 = (1n << 64n) - 1n;
  function splitmix64(state) {
    var s = BigInt(state) & M64;
    return function () {
      s = (s + 0x9e3779b97f4a7c15n) & M64;
      var z = s;
      z = ((z ^ (z >> 30n)) * 0xbf58476d1ce4e5b9n) & M64;
      z = ((z ^ (z >> 27n)) * 0x94d049bb133111ebn) & M64;
      return z ^ (z >> 31n);
    };
  }

  /* ---------------- The twelve default 64-bit kernel layouts.
     Read from data.js, which tools/build_site.py fills from
     protocol/default_layouts.json, so no page defines a field of its own.
     Bit numbering LSB = 0. All twelve keep a 4-bit Form ID at bits 60-63. --- */
  var GOLDEN = 0x169a542304112233n;      // layout 1, SHD-CCP-core form1_sample
  var KERNELS = root.HCDATA.kernels;
  var STYLES = [""].concat(KERNELS.styles);
  var ROLE = {                            // colour by what a field does
    form: ["f-form", "var(--amber)"], check: ["f-spin", "var(--emerald)"],
    ctrl: ["f-scal", "var(--violet)"], core: ["f-quat", "var(--cyan)"]
  };
  var ROLE_OF = {
    form_id: "form",
    parity: "check", ecc: "check", cycle_step: "check", wheel_unit: "check", structure: "check", halo: "check", spin: "check",
    gate: "ctrl", step_index: "ctrl", stream_slot: "ctrl", scale: "ctrl", payload16: "ctrl", freq: "ctrl", amp: "ctrl",
    level: "ctrl", frame: "ctrl", kind: "ctrl", sequence: "ctrl", scheme: "ctrl", witness: "ctrl", scaler: "ctrl",
    style: "ctrl", on: "ctrl", amount: "ctrl", back: "ctrl", r1: "ctrl", r2: "ctrl", r3: "ctrl", reserved: "ctrl"
  };
  var LAYOUTS = {};
  KERNELS.layouts.forEach(function (L) {
    LAYOUTS[L.id] = {
      number: L.number, id: L.id, name: L.name, holds: L.holds, forms: L.forms, kinds: L.kinds, even: !!L.even_parity,
      fields: L.fields.map(function (f) {
        var r = ROLE[ROLE_OF[f.name] || "core"];
        return { key: f.name, label: f.name === "form_id" ? "Form ID" : f.name.replace(/_/g, " "), lsb: f.lsb, bits: f.width,
          signed: !!f.signed, zero: !!f.zero, cls: r[0], color: r[1] };
      })
    };
  });

  function evenParity(word) { return bits64(word).reduce(function (a, b) { return a ^ b; }, 0) === 0; }
  function unpack(id, word) {
    var w = BigInt(word) & M64, o = {};
    LAYOUTS[id].fields.forEach(function (f) {
      var v = Number((w >> BigInt(f.lsb)) & ((1n << BigInt(f.bits)) - 1n));
      o[f.key] = f.signed && v >= Math.pow(2, f.bits - 1) ? v - Math.pow(2, f.bits) : v;
    });
    return o;
  }
  /* Fields left out are 0, except a Form with one legal value. Even parity is
     filled in where the layout has it. A value that does not fit is refused. */
  function pack(id, values) {
    var L = LAYOUTS[id], w = 0n;
    L.fields.forEach(function (f) {
      var v = f.key in values ? values[f.key] : f.key === "form_id" && L.forms[0] === L.forms[1] ? L.forms[0] : 0;
      var size = Math.pow(2, f.bits), lo = f.signed ? -size / 2 : 0;
      if (!Number.isInteger(v) || v < lo || v >= lo + size) throw new RangeError(id + ": " + f.key + " = " + v + " does not fit");
      w |= BigInt(v < 0 ? v + size : v) << BigInt(f.lsb);
    });
    if (L.even && !evenParity(w)) w ^= 1n << 59n;
    return w;
  }
  /* What the layout refuses about a word, or null when the word is legal. */
  function problem(id, word) {
    var L = LAYOUTS[id], o = unpack(id, word), z = L.fields.filter(function (f) { return f.zero && o[f.key]; })[0];
    if (o.form_id < L.forms[0] || o.form_id > L.forms[1]) return "this layout does not use Form " + o.form_id;
    if (z) return z.label + " must be 0";
    if (L.even && !evenParity(word)) return "odd parity, so at least one bit is wrong";
    return null;
  }
  function fieldOfBit(id, i) {            // i = 0 is the most significant bit as displayed
    var lsb = 63 - i;
    return LAYOUTS[id].fields.filter(function (f) { return lsb >= f.lsb && lsb < f.lsb + f.bits; })[0];
  }

  /* ---------------- SHD-CCP's carrier envelope: header, words, XOR of all
     before it. The header is layout 7 and its Kind says how to read the words.
     Same bits as protocol/kernels.py. --------------------------------------- */
  function xorAll(words) { return words.reduce(function (a, b) { return a ^ b; }, 0n); }
  function seal(kind, words, sequence) {
    var h = pack("carrier", { frame: 1, kind: kind, sequence: sequence || 0, payload: 8 * words.length });
    return [h].concat(words, [xorAll(words) ^ h]);
  }

  /* ---------------- PROPOSED, not registered in SHD-CCP: the sealed frame.
     The top bit of the Carrier's Kind says the last data lane is a keyed tag
     instead of the XOR word. Mirrors research/plan-and-seal/seal_checks.py. --- */
  var SEALED = 512;
  function sipHash(key, bytes) {           // SipHash-2-4; key: 16 bytes
    var le = function (b, o) { var v = 0n; for (var i = 7; i >= 0; i--) v = v << 8n | BigInt(b[o + i] || 0); return v; };
    var k0 = le(key, 0), k1 = le(key, 8), n = bytes.length, b = Array.from(bytes), i;
    var rot = function (a, r) { return ((a << r) | (a >> (64n - r))) & M64; };
    var v0 = 0x736f6d6570736575n ^ k0, v1 = 0x646f72616e646f6dn ^ k1, v2 = 0x6c7967656e657261n ^ k0, v3 = 0x7465646279746573n ^ k1;
    function rounds(c) {
      while (c--) {
        v0 = (v0 + v1) & M64; v1 = rot(v1, 13n) ^ v0; v0 = rot(v0, 32n); v2 = (v2 + v3) & M64; v3 = rot(v3, 16n) ^ v2;
        v0 = (v0 + v3) & M64; v3 = rot(v3, 21n) ^ v0; v2 = (v2 + v1) & M64; v1 = rot(v1, 17n) ^ v2; v2 = rot(v2, 32n);
      }
    }
    while (b.length % 8 !== 7) b.push(0);
    b.push(n & 255);
    for (i = 0; i < b.length; i += 8) { var m = le(b, i); v3 ^= m; rounds(2); v0 ^= m; }
    v2 ^= 255n; rounds(4);
    return v0 ^ v1 ^ v2 ^ v3;
  }
  function laneOf(word) { var o = [], w = BigInt(word) & M64; for (var s = 56n; s >= 0n; s -= 8n) o.push(Number((w >> s) & 255n)); return o; }
  function wordOf(lane) { return lane.reduce(function (a, b) { return a << 8n | BigInt(b); }, 0n); }
  function frameTag(key, lanes, index) {   // lanes: header and words; index: the 48-bit frame number, of which 16 bits are sent
    return sipHash(key, [].concat.apply([], lanes).concat(laneOf(BigInt(Math.floor(index / 65536)))));
  }
  function sealFrame(key, kind, words, index, k) {
    var body = [pack("carrier", { frame: 1, kind: kind + SEALED, sequence: index % 65536, payload: 8 * words.length })].concat(words).map(laneOf);
    return rsEncode(generator(k, 16 - k), body.concat([laneOf(frameTag(key, body, index))]));
  }
  /* Repairs of a frame that blame exactly the lanes in some set of t. Works on
     the syndrome, so each set costs one small elimination. visit(lanes, set)
     returns true to stop. */
  function repairs(G, lanes, t, visit) {
    var k = G[0].length, m = G.length - k, n = G.length, syn = [], i, b;
    for (i = 0; i < m; i++) { var row = lanes[k + i].slice(); for (var j = 0; j < k; j++) for (b = 0; b < 8; b++) row[b] ^= gmul(G[k + i][j], lanes[j][b]); syn.push(row); }
    var H = function (r, c) { return c < k ? G[k + r][c] : c - k === r ? 1 : 0; };
    var set = []; for (i = 0; i < t; i++) set.push(i);
    for (;;) {
      var A = syn.map(function (s, r) { return set.map(function (c) { return H(r, c); }).concat(s); }), good = true;
      for (var c = 0; c < t && good; c++) {
        var p = c; while (p < m && !A[p][c]) p++;
        if (p === m) { good = false; break; }
        var x = A[c]; A[c] = A[p]; A[p] = x;
        var iv = ginv(A[c][c]); for (i = c; i < t + 8; i++) A[c][i] = gmul(iv, A[c][i]);
        for (var r = 0; r < m; r++) if (r !== c && A[r][c]) { var f = A[r][c]; for (i = c; i < t + 8; i++) A[r][i] ^= gmul(f, A[c][i]); }
      }
      for (r = t; r < m && good; r++) for (b = 0; b < 8; b++) if (A[r][t + b]) { good = false; break; }
      if (good) {
        var fixed = lanes.map(function (l) { return l.slice(); });
        set.forEach(function (c2, q) { for (var b2 = 0; b2 < 8; b2++) fixed[c2][b2] ^= A[q][t + b2]; });
        if (visit(fixed, set.slice())) return true;
      }
      for (i = t - 1; i >= 0 && set[i] === n - t + i; i--);
      if (i < 0) return false;
      set[i]++; for (var q2 = i + 1; q2 < t; q2++) set[q2] = set[q2 - 1] + 1;
    }
  }
  function nearestIndex(last, seq) {       // RFC 3711: the frame number ending in seq that is closest to the last good one
    var r = Math.floor(last / 65536);
    return [r - 1, r, r + 1].map(function (v) { return v * 65536 + seq; }).filter(function (v) { return v >= 0; })
      .sort(function (a, b) { return Math.abs(a - last) - Math.abs(b - last); })[0];
  }
  function openFrame(key, lanes, last, k) {
    var G = generator(k, 16 - k), out = null, tested = 0;
    for (var t = 0; t <= 16 - k && !out; t++) repairs(G, lanes, t, function (L, set) {
      var idx = nearestIndex(last, L[0][2] * 256 + L[0][3]); tested++;
      if (frameTag(key, L.slice(0, k - 1), idx) !== wordOf(L[k - 1])) return false;
      out = { lanes: L, blamed: set, index: idx, tested: tested };
      return true;
    });
    return out || { lanes: null, tested: tested };
  }

  /* The benchmark's symbol naming: role in the high half of the core, value in
     the low half, 0xFFFF in the half that is not used, Form 15.
     (benchmarks/hdc_benchmark.py: role_tile, value_tile.) */
  var NONE16 = 0xffff;
  function packTile(o) { return pack("einstein-tile", o); }
  function roleTile(r) { return packTile({ form_id: 15, core: (((r & NONE16) * 65536) + NONE16) >>> 0 }); }
  function valueTile(v) { return packTile({ form_id: 15, core: ((NONE16 * 65536) + (v & NONE16)) >>> 0 }); }
  function symbolIndex(name) {             // FNV-1a, so a name maps to a stable 16-bit symbol id
    var h = 0x811c9dc5;
    for (var i = 0; i < name.length; i++) { h ^= name.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return h & NONE16;
  }

  function hex64(v) { return "0x" + (BigInt(v) & M64).toString(16).toUpperCase().padStart(16, "0"); }
  function bits64(v) {
    return (BigInt(v) & M64).toString(2).padStart(64, "0").split("").map(Number);
  }

  /* 4x4x4 cubic voxel reading of the same 64 bits: bit i -> (x, y, z) in Z_4^3. */
  function voxels(atom) {
    var b = bits64(atom), out = [];
    for (var i = 0; i < 64; i++) out.push({ i: i, on: b[i], x: (i >> 4) & 3, y: (i >> 2) & 3, z: i & 3 });
    return out;
  }

  /* ---------------- GF(256), Cauchy-systematic Reed-Solomon over 16 lanes.
     Same field polynomial (0x11D) and same generator as verify_math.py. --- */
  var EXP = new Uint8Array(512), LOG = new Uint8Array(256);
  (function () {
    for (var i = 0, x = 1; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x & 0x100) x ^= 0x11d; }
    for (var j = 255; j < 512; j++) EXP[j] = EXP[j - 255];
  })();
  function gmul(a, b) { return (a === 0 || b === 0) ? 0 : EXP[LOG[a] + LOG[b]]; }
  function ginv(a) { return EXP[255 - LOG[a]]; }

  function generator(k, m) {          // (k + m) x k, identity on top of a Cauchy block
    var G = [], i, j;
    for (i = 0; i < k; i++) { var row = new Array(k).fill(0); row[i] = 1; G.push(row); }
    for (i = 0; i < m; i++) { var r = []; for (j = 0; j < k; j++) r.push(ginv(i ^ (m + j))); G.push(r); }
    return G;
  }
  function gsolve(A, B) {             // A (k x k), B (k x w) -> A^-1 B over GF(256)
    var k = A.length, w = B[0].length, M = A.map(function (row, i) { return row.concat(B[i]); }), c, r, p, iv, f;
    for (c = 0; c < k; c++) {
      for (p = c; p < k && !M[p][c]; p++) ;
      if (p === k) return null;
      var t = M[c]; M[c] = M[p]; M[p] = t;
      iv = ginv(M[c][c]); M[c] = M[c].map(function (v) { return gmul(iv, v); });
      for (r = 0; r < k; r++) if (r !== c && M[r][c]) {
        f = M[r][c];
        M[r] = M[r].map(function (v, q) { return v ^ gmul(f, M[c][q]); });
      }
    }
    return M.map(function (row) { return row.slice(k, k + w); });
  }
  function rsEncode(G, data) {        // data: k lanes x 8 bytes -> (k + m) lanes x 8 bytes
    return G.map(function (g) {
      var lane = [];
      for (var b = 0; b < 8; b++) {
        var s = 0;
        for (var i = 0; i < g.length; i++) s ^= gmul(g[i], data[i][b]);
        lane.push(s);
      }
      return lane;
    });
  }
  function rsRecover(G, lanes, keep) {  // keep: indices of lanes believed good
    var k = G[0].length;
    if (keep.length < k) return null;
    var rows = keep.slice(0, k);
    return gsolve(rows.map(function (r) { return G[r]; }), rows.map(function (r) { return lanes[r]; }));
  }
  function gfRank(M) {                // rank over GF(256)
    var A = M.map(function (r) { return r.slice(); }), rows = A.length, cols = A[0].length, rank = 0;
    for (var c = 0; c < cols && rank < rows; c++) {
      var p = -1;
      for (var r = rank; r < rows; r++) if (A[r][c]) { p = r; break; }
      if (p < 0) continue;
      var t = A[rank]; A[rank] = A[p]; A[p] = t;
      var iv = ginv(A[rank][c]);
      A[rank] = A[rank].map(function (v) { return gmul(iv, v); });
      for (var r2 = 0; r2 < rows; r2++) if (r2 !== rank && A[r2][c]) {
        var f = A[r2][c];
        A[r2] = A[r2].map(function (v, q) { return v ^ gmul(f, A[rank][q]); });
      }
      rank++;
    }
    return rank;
  }

  /* ---------------- 12 x 12 panmagic square: the exact construction in the
     briefing's simulator (PM_SA, PM_SB), as verify_math.py rebuilds it. --- */
  var PM_SA = [11, 1, 4, 9, 3, 5], PM_SB = [5, 11, 3, 1, 9, 4];
  function panmagic(di, dj) {
    di = di || 0; dj = dj || 0;
    var G = [], r, c;
    for (r = 0; r < 12; r++) {
      var row = [];
      for (c = 0; c < 12; c++) {
        var rr = (r + di + 12) % 12, cc = (c + dj + 12) % 12;
        var a = cc < 6 ? PM_SA[rr % 6] : 11 - PM_SA[rr % 6];
        var b = rr < 6 ? PM_SB[cc % 6] : 11 - PM_SB[cc % 6];
        row.push(1 + 12 * a + b);
      }
      G.push(row);
    }
    return G;
  }
  var MAGIC_SUM = 870;                // 12 * (144 + 1) / 2
  function lineSums(G) {
    var rows = [], cols = [], dR = [], dL = [], i, j;
    for (i = 0; i < 12; i++) {
      var rs = 0, cs = 0, ds = 0, ls = 0;
      for (j = 0; j < 12; j++) {
        rs += G[i][j]; cs += G[j][i];
        ds += G[j][(i + j) % 12];
        ls += G[j][(i - j + 12) % 12];
      }
      rows.push(rs); cols.push(cs); dR.push(ds); dL.push(ls);
    }
    return { rows: rows, cols: cols, diagRight: dR, diagLeft: dL };
  }
  function syndrome(G, i, j) {        // the four broken sums through (i, j)
    var s = lineSums(G);
    return {
      row: s.rows[i], col: s.cols[j],
      diagRight: s.diagRight[(j - i + 12) % 12],
      diagLeft: s.diagLeft[(j + i) % 12]
    };
  }
  /* A compensating edit that changes every cell and still passes: the
     (-1)^r x (1,1,-1,-1,...)_c pattern from verify_math.py. */
  function compensatingEdit(G) {
    return G.map(function (row, r) {
      return row.map(function (v, c) {
        var s = (r % 2 ? -1 : 1) * (((c >> 1) % 2) ? -1 : 1);
        return v + s;
      });
    });
  }

  /* ---------------- Rational trigonometry: quadrance and the Triple Quad
     Formula. The residual is exactly 16 x (area)^2. ------------------- */
  function quadrance(p, q) { var dx = p[0] - q[0], dy = p[1] - q[1]; return dx * dx + dy * dy; }
  function tqfResidual(q1, q2, q3) {
    return Math.pow(q1 + q2 + q3, 2) - 2 * (q1 * q1 + q2 * q2 + q3 * q3);
  }
  function triangleArea2(a, b, c) {   // 2 x signed area
    return (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
  }
  function tqfRoots(q1, q2) {         // Q3 = Q1 + Q2 +/- 2 sqrt(Q1 Q2)
    var t = 2 * Math.sqrt(q1 * q2);
    return [q1 + q2 - t, q1 + q2 + t];
  }

  /* ---------------- Quaternions: the delta chain q(n+1) = dq . q(n). ---- */
  function qmul(a, b) {
    return [
      a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
      a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
      a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
      a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0]
    ];
  }
  function qconj(q) { return [q[0], -q[1], -q[2], -q[3]]; }
  function qnorm(q) { return Math.hypot(q[0], q[1], q[2], q[3]); }
  function qunit(q) { var n = qnorm(q) || 1; return q.map(function (v) { return v / n; }); }
  function qangle(q) { return 2 * Math.acos(Math.min(1, Math.abs(q[0]))) * 180 / Math.PI; }
  function qaxisAngle(ax, deg) {
    var h = deg * Math.PI / 360, s = Math.sin(h), n = Math.hypot(ax[0], ax[1], ax[2]) || 1;
    return [Math.cos(h), s * ax[0] / n, s * ax[1] / n, s * ax[2] / n];
  }
  /* Recovering the delta from two consecutive states: one conjugate and one
     multiplication. This is why the chain is not a trapdoor. */
  function deltaOf(qNext, qPrev) { return qmul(qNext, qconj(qPrev)); }
  /* Normative 32-bit "smallest three" quantisation: make the quantised value
     the state and two nodes agree bit for bit. */
  function quantise32(q) {
    var s = q[0] < 0 ? -1 : 1, v = q.map(function (x) { return x * s; });
    var big = 0, i;
    for (i = 1; i < 4; i++) if (Math.abs(v[i]) > Math.abs(v[big])) big = i;
    if (v[big] < 0) v = v.map(function (x) { return -x; });
    var rest = [0, 1, 2, 3].filter(function (i2) { return i2 !== big; });
    var code = big << 30;
    rest.forEach(function (idx, n) {
      var q10 = Math.round((v[idx] * Math.SQRT2 + 1) / 2 * 1023);
      q10 = Math.max(0, Math.min(1023, q10));
      code |= q10 << (20 - 10 * n);
    });
    return code >>> 0;
  }
  function dequantise32(code) {
    var big = (code >>> 30) & 3, rest = [0, 1, 2, 3].filter(function (i) { return i !== big; });
    var out = [0, 0, 0, 0], sum = 0;
    rest.forEach(function (idx, n) {
      var q10 = (code >>> (20 - 10 * n)) & 1023;
      var val = (q10 / 1023 * 2 - 1) / Math.SQRT2;
      out[idx] = val; sum += val * val;
    });
    out[big] = Math.sqrt(Math.max(0, 1 - sum));
    return out;
  }

  /* ---------------- Markov pump (TTMPT): a 12-state ring whose reverse
     moves are suppressed by e^(-lambda A). Same kernel as verify_math.py. */
  function ringKernel(n, f, lambda, A) {
    var K = [], i;
    for (i = 0; i < n; i++) K.push(new Array(n).fill(0));
    for (i = 0; i < n; i++) {
      K[i][(i + 1) % n] = f;
      K[(i + 1) % n][i] = f * Math.exp(-lambda * A);
    }
    for (i = 0; i < n; i++) {
      var off = K[i].reduce(function (a, b) { return a + b; }, 0) - K[i][i];
      K[i][i] = 1 - off;
    }
    return K;
  }
  function stationary(K, iters) {
    var n = K.length, p = new Array(n).fill(1 / n), i, j, t;
    for (t = 0; t < (iters || 4000); t++) {
      var q = new Array(n).fill(0);
      for (i = 0; i < n; i++) for (j = 0; j < n; j++) q[j] += p[i] * K[i][j];
      p = q;
    }
    var s = p.reduce(function (a, b) { return a + b; }, 0);
    return p.map(function (v) { return v / s; });
  }
  function forwardCurrent(K, pi) {
    var n = K.length, J = 0;
    for (var i = 0; i < n; i++) J += pi[i] * K[i][(i + 1) % n] - pi[(i + 1) % n] * K[(i + 1) % n][i];
    return J;
  }

  /* ---------------- Hypervectors: bind, bundle, search, exact withdrawal.
     Bit-packed into Uint32Array, like the benchmark's packed arrays. ---- */
  function hv(dim, seedFn) {
    var w = dim / 32, a = new Uint32Array(w);
    for (var i = 0; i < w; i++) a[i] = seedFn() >>> 0;
    return a;
  }
  /* Mirrors benchmarks/hdc_benchmark.py atoms(): for word j = 1 .. dim/64,
     splitmix(splitmix(tile) + j * 0x9E3779B97F4A7C15), read little-endian.
     Same tile, same bits, in Python and here. */
  function hvFromTile(tile, dim) {
    var t = BigInt(tile) & M64, out = new Uint32Array(dim / 32);
    var inner = mix64(t);
    for (var j = 1; j <= dim / 64; j++) {
      var w = mix64((inner + (BigInt(j) * 0x9e3779b97f4a7c15n)) & M64);
      var lo = Number(w & 0xffffffffn) >>> 0, hi = Number((w >> 32n) & 0xffffffffn) >>> 0;
      /* bit k of the word (LSB first) is bit (64(j-1) + k) of the vector,
         and the packed form here stores bit i in word i>>>5 at 31 - (i & 31). */
      setWordBits(out, (j - 1) * 64, lo, hi);
    }
    return out;
  }
  function mix64(x) {
    x = ((x ^ (x >> 30n)) * 0xbf58476d1ce4e5b9n) & M64;
    x = ((x ^ (x >> 27n)) * 0x94d049bb133111ebn) & M64;
    return (x ^ (x >> 31n)) & M64;
  }
  function setWordBits(out, base, lo, hi) {
    for (var k = 0; k < 32; k++) if (lo & (1 << k)) { var i = base + k; out[i >>> 5] |= 1 << (31 - (i & 31)); }
    for (var k2 = 0; k2 < 32; k2++) if (hi & (1 << k2)) { var i2 = base + 32 + k2; out[i2 >>> 5] |= 1 << (31 - (i2 & 31)); }
  }

  /* The benchmark binds in +1/-1 space: bound = role * value, which is +1 where
     the bits agree, so its packed form is the XNOR of the two vectors. hvBind
     mirrors that exactly; hvXor is the same relation complemented, which gives
     identical Hamming distances. Use hvBind when a page claims to reproduce
     benchmarks/hdc_benchmark.py bit for bit. */
  function hvBind(a, b) {
    var o = new Uint32Array(a.length);
    for (var i = 0; i < a.length; i++) o[i] = (~(a[i] ^ b[i])) >>> 0;
    return o;
  }
  function hvXor(a, b) {
    var o = new Uint32Array(a.length);
    for (var i = 0; i < a.length; i++) o[i] = (a[i] ^ b[i]) >>> 0;
    return o;
  }
  function hvRotate(a, k) {           // cyclic shift of the whole vector by k bits
    var dim = a.length * 32, o = new Uint32Array(a.length), i;
    k = ((k % dim) + dim) % dim;
    for (i = 0; i < dim; i++) {
      var src = (i - k + dim) % dim;
      if (a[src >>> 5] & (1 << (31 - (src & 31)))) o[i >>> 5] |= 1 << (31 - (i & 31));
    }
    return o;
  }
  var POP = new Uint8Array(256);
  (function () { for (var i = 0; i < 256; i++) POP[i] = (i & 1) + POP[i >> 1]; })();
  function popcount32(v) { return POP[v & 255] + POP[(v >>> 8) & 255] + POP[(v >>> 16) & 255] + POP[(v >>> 24) & 255]; }
  function hamming(a, b) {
    var d = 0;
    for (var i = 0; i < a.length; i++) d += popcount32((a[i] ^ b[i]) >>> 0);
    return d;
  }
  function bit(a, i) { return (a[i >>> 5] >>> (31 - (i & 31))) & 1; }
  /* Integer accumulators: one per bit position, so adding and withdrawing a
     fact is exact. This is the property the benchmark asserts every episode. */
  function Bundle(dim) { this.dim = dim; this.acc = new Int32Array(dim); this.n = 0; }
  Bundle.prototype.add = function (v, w) {
    w = w === undefined ? 1 : w;
    for (var i = 0; i < this.dim; i++) this.acc[i] += w * (bit(v, i) ? 1 : -1);
    this.n += w;
    return this;
  };
  Bundle.prototype.remove = function (v) { return this.add(v, -1); };
  /* Majority vote. The benchmark settles exact ties with a fixed random vector
     (pack_sign); here a tie resolves to 0, which differs only on tied positions
     and only when an even number of facts is bundled. */
  Bundle.prototype.pack = function () {
    var o = new Uint32Array(this.dim / 32);
    for (var i = 0; i < this.dim; i++) if (this.acc[i] > 0) o[i >>> 5] |= 1 << (31 - (i & 31));
    return o;
  };

  /* A small deterministic RNG for the pages' own demos (mulberry32). */
  function rng(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  root.SHD = {
    M64: M64, GOLDEN: GOLDEN, MAGIC_SUM: MAGIC_SUM,
    LAYOUTS: LAYOUTS, STYLES: STYLES, KINDS: KERNELS.kinds,
    splitmix64: splitmix64, unpack: unpack, pack: pack, problem: problem, fieldOfBit: fieldOfBit,
    evenParity: evenParity, xorAll: xorAll, seal: seal,
    SEALED: SEALED, sipHash: sipHash, laneOf: laneOf, wordOf: wordOf, sealFrame: sealFrame, repairs: repairs, openFrame: openFrame, nearestIndex: nearestIndex,
    roleTile: roleTile, valueTile: valueTile, symbolIndex: symbolIndex, mix64: mix64,
    hex64: hex64, bits64: bits64, voxels: voxels,
    gmul: gmul, ginv: ginv, generator: generator, gsolve: gsolve,
    rsEncode: rsEncode, rsRecover: rsRecover, gfRank: gfRank,
    panmagic: panmagic, lineSums: lineSums, syndrome: syndrome, compensatingEdit: compensatingEdit,
    quadrance: quadrance, tqfResidual: tqfResidual, triangleArea2: triangleArea2, tqfRoots: tqfRoots,
    qmul: qmul, qconj: qconj, qnorm: qnorm, qunit: qunit, qangle: qangle, qaxisAngle: qaxisAngle,
    deltaOf: deltaOf, quantise32: quantise32, dequantise32: dequantise32,
    ringKernel: ringKernel, stationary: stationary, forwardCurrent: forwardCurrent,
    hv: hv, hvFromTile: hvFromTile, hvBind: hvBind, hvXor: hvXor, hvRotate: hvRotate,
    hamming: hamming, bit: bit, popcount32: popcount32, Bundle: Bundle, rng: rng
  };
})(window);
