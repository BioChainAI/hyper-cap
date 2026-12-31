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

  /* ---------------- 64-bit SHD-CCP atom.
     Layout as published: 32-bit quaternion pointer, 16-bit payload scaler,
     8-bit dynamics/spin class, 8-bit Structural Form ID (Initial_Proposal.txt).
     Golden vector from SHD-CCP-core: 0x169A542304112233. -------------- */
  var GOLDEN = 0x169a542304112233n;
  var FIELDS = [
    { key: "quat", label: "Quaternion pointer", bits: 32, shift: 32n, cls: "f-quat", color: "var(--cyan)",
      what: "A 32-bit compressed unit quaternion: the symbol's geometric coordinate, not a memory offset." },
    { key: "scaler", label: "Payload scaler", bits: 16, shift: 16n, cls: "f-scal", color: "var(--violet)",
      what: "A 16-bit amplitude (FP16-shaped) for the value this atom carries." },
    { key: "spin", label: "Spin class", bits: 8, shift: 8n, cls: "f-spin", color: "var(--emerald)",
      what: "An 8-bit dynamics/spin-class header. The chiral parity check compares it with the quaternion phase." },
    { key: "form", label: "Structural Form ID", bits: 8, shift: 0n, cls: "f-form", color: "var(--amber)",
      what: "An 8-bit codex form. 0xFF is the quarantine/bypass state; Form 15 is the external-codex escape." }
  ];
  function unpack(atom) {
    var a = BigInt(atom) & M64, o = {};
    FIELDS.forEach(function (f) { o[f.key] = Number((a >> f.shift) & ((1n << BigInt(f.bits)) - 1n)); });
    return o;
  }
  function pack(o) {
    var a = 0n;
    FIELDS.forEach(function (f) { a |= (BigInt(o[f.key] >>> 0) & ((1n << BigInt(f.bits)) - 1n)) << f.shift; });
    return a & M64;
  }
  function fieldOfBit(i) {            // i = 0 is the most significant bit
    return i < 32 ? FIELDS[0] : i < 48 ? FIELDS[1] : i < 56 ? FIELDS[2] : FIELDS[3];
  }
  function hex64(v) { return "0x" + (BigInt(v) & M64).toString(16).toUpperCase().padStart(16, "0"); }
  function bits64(v) {
    var s = (BigInt(v) & M64).toString(2).padStart(64, "0");
    return s.split("").map(Number);
  }

  /* 4x4x4 cubic voxel reading of the same 64 bits: bit i -> (x, y, z) in Z_4^3. */
  function voxels(atom) {
    var b = bits64(atom), out = [];
    for (var i = 0; i < 64; i++) out.push({ i: i, on: b[i], x: (i >> 4) & 3, y: (i >> 2) & 3, z: i & 3 });
    return out;
  }

  /* Chiral parity: the 8-bit spin class against the folded parity of the
     32-bit quaternion pointer. Unkeyed, so it catches accidents only. */
  function chiralParity(atom) {
    var f = unpack(atom), q = f.quat >>> 0;
    var p = ((q >>> 24) ^ (q >>> 16) ^ (q >>> 8) ^ q) & 0xff;
    return { expected: p, actual: f.spin, ok: p === f.spin };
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
  function hvFromTile(tile, dim) {
    var next = splitmix64(BigInt(tile) & M64);
    return hv(dim, function () { return Number(next() & 0xffffffffn); });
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
    M64: M64, GOLDEN: GOLDEN, FIELDS: FIELDS, MAGIC_SUM: MAGIC_SUM,
    splitmix64: splitmix64, unpack: unpack, pack: pack, fieldOfBit: fieldOfBit,
    hex64: hex64, bits64: bits64, voxels: voxels, chiralParity: chiralParity,
    gmul: gmul, ginv: ginv, generator: generator, gsolve: gsolve,
    rsEncode: rsEncode, rsRecover: rsRecover, gfRank: gfRank,
    panmagic: panmagic, lineSums: lineSums, syndrome: syndrome, compensatingEdit: compensatingEdit,
    quadrance: quadrance, tqfResidual: tqfResidual, triangleArea2: triangleArea2, tqfRoots: tqfRoots,
    qmul: qmul, qconj: qconj, qnorm: qnorm, qunit: qunit, qangle: qangle, qaxisAngle: qaxisAngle,
    deltaOf: deltaOf, quantise32: quantise32, dequantise32: dequantise32,
    ringKernel: ringKernel, stationary: stationary, forwardCurrent: forwardCurrent,
    hv: hv, hvFromTile: hvFromTile, hvXor: hvXor, hvRotate: hvRotate,
    hamming: hamming, bit: bit, popcount32: popcount32, Bundle: Bundle, rng: rng
  };
})(window);
