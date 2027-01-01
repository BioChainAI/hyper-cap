/* Shared page chrome: banner, header, navigation, theme toggle, tag tooltips.
   Every page includes this with <script src="assets/js/chrome.js" defer data-page="..."></script> */
(function () {
  "use strict";
  var PAGES = [
    ["index.html", "Overview"],
    ["approach.html", "Approach"],
    ["seed64.html", "64-bit seed"],
    ["frame1024.html", "1024-bit frame"],
    ["decisions.html", "Decisions"],
    ["hypervectors.html", "Hypervectors"],
    ["math.html", "Math checks"],
    ["benchmarks.html", "Benchmarks"],
    ["research.html", "Research"],
    ["papers.html", "Papers"],
    ["scope.html", "Scope"]
  ];
  var TAGS = {
    HOLDS: "Ran as stated and confirmed by verification/verify_math.py.",
    QUALIFIED: "Holds only under a condition the proposal has to state. See the check for the exact condition.",
    FAILS: "Ran and did not hold as written. The corrected wording is given beside it.",
    MEASURED: "A number produced by a script in this repository, with a fingerprint.",
    UNMEASURED: "Asserted in the source material, with no measurement behind it anywhere.",
    ESTIMATE: "Calculated from published parameters, not measured on hardware.",
    PROPOSED: "Design intent for Phase II. Nothing built or measured yet.",
    BUILT: "Code exists in this repository and runs.",
    CHECKED: "Executed by a script here; see the results file.",
    SCAFFOLD: "A research question written down with its first experiment. No work done.",
    OPEN: "An open question. The experiment that would settle it is named."
  };

  var here = (document.currentScript && document.currentScript.dataset.page) ||
    (location.pathname.split("/").pop() || "index.html");

  var THEME_KEY = "hypercap-theme";
  function applyTheme(t) {
    if (t === "light" || t === "dark") document.documentElement.dataset.theme = t;
    else delete document.documentElement.dataset.theme;
  }
  try { applyTheme(localStorage.getItem(THEME_KEY)); } catch (e) {}

  function el(html) { var d = document.createElement("div"); d.innerHTML = html.trim(); return d.firstElementChild; }

  function build() {
    var nav = PAGES.map(function (p) {
      return '<a href="' + p[0] + '"' + (p[0] === here ? ' aria-current="page"' : "") + ">" + p[1] + "</a>";
    }).join("");

    var header = el(
      '<header class="site-header">' +
      '<div class="banner"><div class="wrap-wide">Pre-proposal draft for DARPA topic DPA27BZ02-DV001 (HYPER-CAP). ' +
      'General methods, public sources and synthetic data only: no network, vulnerability, threat or mission data.</div></div>' +
      '<div class="bar">' +
      '<a class="brand" href="index.html"><span class="mark" aria-hidden="true">' +
      '<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.6">' +
      '<defs><linearGradient id="hcg" x1="4" y1="3" x2="28" y2="29" gradientUnits="userSpaceOnUse">' +
      '<stop stop-color="#22d3ee"/><stop offset=".5" stop-color="#a855f7"/><stop offset="1" stop-color="#10b981"/></linearGradient></defs>' +
      '<polygon points="16,3 28,10 28,22 16,29 4,22 4,10" stroke="url(#hcg)"/>' +
      '<polygon points="16,9 22,12.5 22,19.5 16,23 10,19.5 10,12.5" stroke="#a855f7" fill="rgba(168,85,247,0.18)"/>' +
      '<line x1="16" y1="3" x2="16" y2="9" stroke="#22d3ee"/><line x1="28" y1="10" x2="22" y2="12.5" stroke="#22d3ee"/>' +
      '<line x1="28" y1="22" x2="22" y2="19.5" stroke="#10b981"/><line x1="16" y1="29" x2="16" y2="23" stroke="#10b981"/>' +
      '<line x1="4" y1="22" x2="10" y2="19.5" stroke="#22d3ee"/><line x1="4" y1="10" x2="10" y2="12.5" stroke="#a855f7"/>' +
      "</svg></span><span><b>HYPER-CAP</b><span>Hyperdimensional COA planning \u00b7 BioChain AI</span></span></a>" +
      '<nav class="site-nav" aria-label="Site sections">' + nav + "</nav>" +
      '<button class="icon-btn" id="themeBtn" type="button" aria-label="Switch between dark and light">Theme</button>' +
      "</div></header>"
    );

    var footer = el(
      '<footer class="site-footer"><div class="wrap">' +
      '<p><a href="https://github.com/BioChainAI/hyper-cap">Repository</a> \u00b7 ' +
      '<a href="https://github.com/BioChainAI/hyper-cap/tree/main/benchmarks">Benchmarks</a> \u00b7 ' +
      '<a href="https://github.com/BioChainAI/hyper-cap/blob/main/verification/results.md">Math check results</a> \u00b7 ' +
      '<a href="https://github.com/BioChainAI/hyper-cap/tree/main/research">Research</a> \u00b7 ' +
      '<a href="https://independent.academia.edu/GHoard">Papers</a></p>' +
      "<p>Every figure on this site comes from a script in the repository, or is tagged as unmeasured. " +
      "No license is granted; all rights reserved. The code is new and copies no GPL-3.0 code from other BioChain AI repositories.</p>" +
      "</div></footer>"
    );

    document.body.insertBefore(header, document.body.firstChild);
    document.body.appendChild(footer);

    var btn = document.getElementById("themeBtn");
    btn.addEventListener("click", function () {
      var dark = getComputedStyle(document.documentElement).colorScheme !== "light";
      var next = dark ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (e) {}
    });

    // Tooltips for epistemic tags.
    var tip = el('<div id="tip" role="status"></div>');
    document.body.appendChild(tip);
    function show(target) {
      var key = (String(target.className).match(/t-([A-Z]+)/) || [])[1];
      var text = target.getAttribute("data-tip") || TAGS[key];
      if (!text) return;
      tip.textContent = text;
      tip.style.display = "block";
      var r = target.getBoundingClientRect();
      var top = r.bottom + 8, left = Math.min(r.left, innerWidth - tip.offsetWidth - 12);
      if (top + tip.offsetHeight > innerHeight) top = r.top - tip.offsetHeight - 8;
      tip.style.top = Math.max(8, top) + "px";
      tip.style.left = Math.max(8, left) + "px";
    }
    function hide() { tip.style.display = "none"; }
    document.addEventListener("mouseover", function (e) {
      var t = e.target.closest ? e.target.closest(".tag,[data-tip]") : null;
      if (t) show(t); else hide();
    });
    document.addEventListener("focusin", function (e) {
      var t = e.target.closest ? e.target.closest(".tag,[data-tip]") : null;
      if (t) show(t);
    });
    document.addEventListener("focusout", hide);
    window.addEventListener("scroll", hide, { passive: true });

    // Mobile table labels for .stack tables.
    document.querySelectorAll("table.stack").forEach(function (tb) {
      var heads = Array.prototype.map.call(tb.querySelectorAll("thead th"), function (h) { return h.textContent; });
      tb.querySelectorAll("tbody tr").forEach(function (tr) {
        Array.prototype.forEach.call(tr.cells, function (td, i) { if (!td.dataset.l && heads[i]) td.dataset.l = heads[i]; });
      });
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build);
  else build();
})();
