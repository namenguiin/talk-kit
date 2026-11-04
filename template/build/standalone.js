// Runtime of the single-file deck that engine.py _standalone writes to dist/, for a computer with nothing installed.
// RUNTIME_JS builds the GSAP timeline and, in a file marked <html data-standalone>, leaves
//   window.__hfDeck = { tl, scenes, seek(pos), jump(pos) }
// seek replays forward motion up to the step (engine.py tl.seek wrapper). jump shows a step at once.
// The same file runs in three modes, chosen by its query string:
//   (none)     audience: the deck scaled into the window. P or S opens the speaker window.
//   ?speaker   speaker window: current and next step, notes, elapsed time, clock, slide and step counter.
//   ?preview   one of the two frames inside the speaker window, driven by postMessage.
// The audience and speaker windows share the keys, the overview (O) and the jump to a slide (number, then Enter).
// file:// pages have opaque origins, so the windows talk through postMessage and share nothing else.
(function () {
  "use strict";
  var deck = window.__hfDeck;
  if (!deck) return;
  var de = document.documentElement, root = document.getElementById("root");
  var q = /^\?(speaker|preview)(?:[&=]|$)/.exec(location.search);
  var mode = q ? q[1] : "audience";
  de.setAttribute("data-mode", mode);

  var isl = JSON.parse(document.querySelector('script[type="application/hyperframes-slideshow+json"]').textContent);
  var N = isl.slides.length, steps = [], slideOf = [], first = [], last = [];
  isl.slides.forEach(function (s, i) {
    first.push(steps.length);
    s.fragments.forEach(function (f) { steps.push(f); slideOf.push(i); });
    last.push(steps.length - 1);
  });
  var labels = isl.slides.map(function (s) {
    var sc = document.getElementById("sc-" + s.sceneId);
    return sc ? sc.getAttribute("data-label") || "" : "";
  });
  var base = location.href.split(/[?#]/)[0];
  var NS = "hf-solo";
  var NEXT = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, " ": 1, Enter: 1 };
  var BACK = { ArrowLeft: 1, ArrowUp: 1, PageUp: 1, Backspace: 1 };

  // ---- live media: videos (<video class="live"> in a .cam box with a play button .live-ctl) and live pages
  // (<iframe class="live">, a WebGL viewer for example). Only the audience window runs them. The speaker window, its
  // two previews and the overview tiles drop them and show the still drawn under each one (<img class="live-poster">),
  // so the laptop runs one live page, not three.
  function stripLive(scope) {
    Array.prototype.forEach.call(scope.querySelectorAll("iframe.live, video.live, .live-ctl"), function (el) {
      if (el.tagName === "VIDEO") { try { el.pause(); } catch (e) {} el.removeAttribute("src"); }
      el.remove();
    });
  }
  if (mode !== "audience") stripLive(document);

  function send(w, msg) {
    if (!w) return;
    msg.ns = NS;
    try { w.postMessage(msg, "*"); } catch (e) {}
  }
  function clamp(i) { return Math.min(steps.length - 1, Math.max(0, Math.round(+i) || 0)); }
  function make(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  function fit() {
    var w = window.innerWidth, h = window.innerHeight, s = Math.min(w / 1920, h / 1080);
    root.style.transform = "translate(" + (w - 1920 * s) / 2 + "px, " + (h - 1080 * s) / 2 + "px) scale(" + s + ")";
  }
  // F toggles full screen for the window it is pressed in. A browser may refuse: some reject requestFullscreen() with
  // "TypeError: not granted" even on a trusted key press. The stage scales to any window, so the browser's own full
  // screen shows the same picture. Say so on screen instead of failing silently.
  // Non-breaking spaces keep each shortcut with its system name when the message wraps.
  var FS_BLOCKED = "This browser blocked full screen. Use the browser's own full screen " +
    "(Mac:\u00a0Ctrl+Cmd+F, Windows:\u00a0F11) or open this file in Chrome.";
  function fullscreen(toast) {
    var d = document;
    if (d.fullscreenElement || d.webkitFullscreenElement) {
      var x = (d.exitFullscreen || d.webkitExitFullscreen).call(d);
      if (x && x.catch) x.catch(function () {});  // rejects only when nothing is in full screen any more
      return;
    }
    var req = de.requestFullscreen || de.webkitRequestFullscreen;
    function blocked() { toast(FS_BLOCKED, 8000); }
    if (!req || d.fullscreenEnabled === false) { blocked(); return; }
    var p;
    try { p = req.call(de); } catch (e) { blocked(); return; }
    if (p && p.then) p.then(null, blocked);
    // the prefixed WebKit API returns no promise: check the result instead
    else setTimeout(function () { if (!(d.fullscreenElement || d.webkitFullscreenElement)) blocked(); }, 2500);
  }
  // Key name for the handlers. Letters and digits fall back to the physical key, so an input method left on (a Korean
  // IME on a borrowed conference PC, for example) still gives o, b, f, p, s and the slide numbers.
  function keyOf(e) {
    var k = e.key || "", c = e.code || "";
    if (k.length === 1 && /[A-Za-z0-9.]/.test(k)) return k.toLowerCase();
    if (/^Key[A-Z]$/.test(c)) return c.slice(3).toLowerCase();
    if (/^Digit[0-9]$/.test(c)) return c.slice(5);
    if (c === "Period") return ".";
    return k === "Spacebar" ? " " : k;
  }
  // keydown in a live iframe reaches this window as a message {source: "gs3d", type: "keydown", key, code} that the
  // page sends for every key, so the deck keys keep working after the presenter clicked or dragged inside it
  function onKeys(handle) {
    window.addEventListener("keydown", function (e) {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (handle(keyOf(e))) e.preventDefault();  // also keeps F5 (a clicker's slideshow button) from reloading
    });
    window.addEventListener("message", function (e) {
      var d = e.data;
      if (!d || d.source !== "gs3d" || d.type !== "keydown" || d.metaKey || d.ctrlKey || d.altKey) return;
      handle(keyOf(d));
    });
  }

  // ---- overview: every slide at its last step. The tiles are clones of this document's own scenes, taken after
  // seeking its timeline, all in one task, so nothing flashes on screen. The scene SVGs hold no id references
  // (no markers, clip paths or gradients, MathJax without a glyph cache), so a clone draws like the original.
  function overview(pick, restore) {
    var box = null, grid = null, tiles = [], sel = 0, cols = 1, on = false;
    function build() {
      box = make("div", "hf-ov");
      grid = make("div", "hf-ov-grid");
      box.appendChild(grid);
      isl.slides.forEach(function (s, i) {
        deck.jump(steps[last[i]]);
        var cell = make("div", "hf-ov-cell"), thumb = make("div", "hf-ov-thumb"), stage = make("div", "hf-ov-stage");
        var clone = document.getElementById("sc-" + s.sceneId).cloneNode(true);
        stripLive(clone);
        stage.appendChild(clone);
        thumb.appendChild(stage);
        cell.appendChild(thumb);
        cell.appendChild(make("div", "hf-ov-label", "<b>" + (i + 1) + "</b>" + labels[i]));
        cell.addEventListener("click", function () { close(); pick(i); });
        cell.addEventListener("mousemove", function () { if (sel !== i) select(i); });
        grid.appendChild(cell);
        tiles.push({ cell: cell, thumb: thumb, stage: stage });
      });
      restore();
      document.body.appendChild(box);
      window.addEventListener("resize", function () { if (on) layout(); });
    }
    // the largest tile for which all slides fit the window without scrolling
    function layout() {
      var W = box.clientWidth, H = box.clientHeight, n = tiles.length, pad = 40, gap = 20, label = 34, best = null;
      for (var c = 2; c <= 10; c++) {
        var r = Math.ceil(n / c);
        var w = Math.min((W - 2 * pad - gap * (c - 1)) / c, ((H - 2 * pad - gap * (r - 1)) / r - label) * 16 / 9);
        if (!best || w > best.w) best = { c: c, w: w };
      }
      cols = best.c;
      var tw = Math.max(48, Math.floor(best.w)), th = Math.round(tw * 9 / 16);
      grid.style.gridTemplateColumns = "repeat(" + cols + ", " + tw + "px)";
      tiles.forEach(function (t) {
        t.thumb.style.width = tw + "px";
        t.thumb.style.height = th + "px";
        t.stage.style.transform = "scale(" + tw / 1920 + ")";
      });
    }
    function select(i) {
      sel = Math.min(tiles.length - 1, Math.max(0, i));
      tiles.forEach(function (t, j) { t.cell.classList.toggle("sel", j === sel); });
    }
    function open(now) {
      if (!box) build();
      on = true;
      box.classList.add("on");
      tiles.forEach(function (t, j) { t.cell.classList.toggle("now", j === now); });
      select(now);
      layout();
    }
    function close() {
      on = false;
      if (box) box.classList.remove("on");
    }
    function key(k) {
      if (k === "o" || k === "Escape") close();
      else if (k === "ArrowRight" || k === "PageDown") select(sel + 1);
      else if (k === "ArrowLeft" || k === "PageUp") select(sel - 1);
      else if (k === "ArrowDown") select(sel + cols);
      else if (k === "ArrowUp") select(sel - cols);
      else if (k === "Home") select(0);
      else if (k === "End") select(tiles.length - 1);
      else if (k === "Enter" || k === " ") { close(); pick(sel); }
      else return false;
      return true;
    }
    return { open: open, key: key, isOn: function () { return on; } };
  }

  // ---- jump to a slide: type its number, then Enter. It lands on the slide's last step, as the overview does.
  function slideJump(pick) {
    var box = make("div", "hf-goto"), buf = "", timer = 0, width = String(N).length;
    document.body.appendChild(box);
    function show(text, ms) {
      box.textContent = text;
      box.classList.toggle("on", !!text);
      clearTimeout(timer);
      if (text) timer = setTimeout(clear, ms || 3000);
    }
    function clear() { buf = ""; show(""); }
    function key(k) {
      if (/^[0-9]$/.test(k)) { buf = (buf + k).slice(-width); show("Slide " + buf); return true; }
      if (!buf) return false;
      var n = parseInt(buf, 10);
      if (k === "Enter") { clear(); if (n >= 1 && n <= N) pick(n - 1); return true; }
      if (k === "Backspace") { buf = buf.slice(0, -1); show(buf ? "Slide " + buf : ""); return true; }
      clear();
      return k === "Escape";
    }
    return { key: key, toast: show };
  }

  // ---- audience: the deck itself
  function audience() {
    fit();
    window.addEventListener("resize", fit);
    var cur = 0, black = false, speaker = null;
    // The step stays out of the URL. Some browsers re-tint their toolbar in the page colour on every URL change, a
    // replaceState of the hash included, so writing #N at each step blinked the tab bar black (the page background)
    // at every step, and a white theme-color meta did not stop it. sessionStorage keeps the step instead: a reload or
    // back/forward comes back to it, and a #N in the address bar (a link, an edit) still jumps.
    var STEP_KEY = "hf-step:" + location.pathname;
    function fromHash() {
      var hm = /^#(\d+)$/.exec(location.hash);
      return hm ? clamp(+hm[1] - 1) : null;
    }
    function saved() {
      try {
        var v = sessionStorage.getItem(STEP_KEY);
        return v !== null && /^\d+$/.test(v) ? clamp(+v) : null;
      } catch (e) { return null; }
    }
    var navType = "";
    try { navType = performance.getEntriesByType("navigation")[0].type; } catch (e) {}
    if ((navType === "reload" || navType === "back_forward") && saved() !== null) cur = saved();
    else if (fromHash() !== null) cur = fromHash();
    var veil = make("div", "hf-black");
    document.body.appendChild(veil);
    function tell(how) { send(speaker, { t: "state", cur: cur, black: black, how: how }); }
    // entering or leaving a slide rewinds its videos to the first frame (they play only from their buttons) and wakes
    // the live page of the shown slide. Every other live page gets {source: "hf-deck", type: "visible", on: false}
    // and may stop drawing.
    var liveSlide = -1;
    function viewerState(f, on) {
      try { f.contentWindow.postMessage({ source: "hf-deck", type: "visible", on: on }, "*"); } catch (e) {}
    }
    function live(s) {
      isl.slides.forEach(function (sl, i) {
        var sc = document.getElementById("sc-" + sl.sceneId);
        if (!sc) return;
        Array.prototype.forEach.call(sc.querySelectorAll("video.live"), function (v) {
          try { v.pause(); v.currentTime = 0; } catch (e) {}
        });
        Array.prototype.forEach.call(sc.querySelectorAll("iframe.live"), function (f) { viewerState(f, i === s); });
      });
    }
    // a video box (.cam) plays from its round button and pauses on a click anywhere on it; the box shows .playing
    Array.prototype.forEach.call(document.querySelectorAll(".cam"), function (box) {
      var v = box.querySelector("video.live"), btn = box.querySelector(".live-ctl");
      if (!v || !btn) return;
      var sync = function () { box.classList.toggle("playing", !v.paused && !v.ended); };
      ["play", "playing", "pause", "ended"].forEach(function (ev) { v.addEventListener(ev, sync); });
      // the button never takes the keyboard focus, so Space and Enter keep moving the deck after a click
      btn.addEventListener("mousedown", function (e) { e.preventDefault(); });
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        try { if (v.ended) v.currentTime = 0; var p = v.play(); if (p && p.catch) p.catch(function () {}); } catch (x) {}
      });
      box.addEventListener("click", function () { if (!v.paused) v.pause(); });
    });
    Array.prototype.forEach.call(document.querySelectorAll("iframe.live"), function (f) {
      f.addEventListener("load", function () {
        var sc = f.closest("[data-composition-id]");
        viewerState(f, liveSlide >= 0 && !!sc && sc.id === "sc-" + isl.slides[liveSlide].sceneId);
      });
    });
    function go(i, how) {  // how: "step" replays forward motion, "jump" shows the step at once
      cur = clamp(i);
      try { sessionStorage.setItem(STEP_KEY, String(cur)); } catch (e) {}
      if (how === "jump") deck.jump(steps[cur]); else deck.seek(steps[cur]);
      if (slideOf[cur] !== liveSlide) { liveSlide = slideOf[cur]; live(liveSlide); }
      tell(how);
    }
    function setBlack(on) {
      black = on;
      veil.classList.toggle("on", on);
      tell("jump");
    }
    function nav(k) {
      if (black && (NEXT[k] || BACK[k])) setBlack(false);  // a step key first lifts the black screen
      else if (NEXT[k]) go(cur + 1, "step");
      else if (BACK[k]) go(cur - 1, "step");
      else if (k === "Home") go(0, "jump");
      else if (k === "End") go(steps.length - 1, "jump");
      else if (k === "b" || k === ".") setBlack(!black);
      else return false;
      return true;
    }
    function toSlide(i) { go(last[i], "jump"); }
    var ov = overview(toSlide, function () { deck.jump(steps[cur]); });
    var sj = slideJump(toSlide);
    function openSpeaker() {
      if (speaker && !speaker.closed) {
        try { speaker.focus(); } catch (e) {}
        return;
      }
      speaker = window.open(base + "?speaker", "hf-speaker", "popup,width=1280,height=800");
      if (!speaker) sj.toast("Pop-ups are blocked. Allow them for this file, then press P.", 6000);
    }
    onKeys(function (k) {
      if (k === "f" || k === "F5") { fullscreen(sj.toast); return true; }
      if (ov.isOn()) return ov.key(k);
      if (sj.key(k)) return true;
      if (k === "o") { ov.open(slideOf[cur]); return true; }
      if (k === "p" || k === "s") { openSpeaker(); return true; }
      return nav(k);
    });
    // The speaker window says hello once a second. The answer re-links it after this window reloads.
    window.addEventListener("message", function (e) {
      var d = e.data;
      if (!d || d.ns !== NS) return;
      if (d.t === "hello") { speaker = e.source; tell("jump"); }
      else if (d.t === "key") nav(d.key);
      else if (d.t === "go") go(d.cur, "jump");
    });
    var idle = 0;
    function wake() {
      de.style.cursor = "";
      clearTimeout(idle);
      idle = setTimeout(function () { if (!ov.isOn()) de.style.cursor = "none"; }, 2000);
    }
    window.addEventListener("mousemove", wake);
    wake();
    // start once the fonts are in, so the first replay does not reflow text; start anyway after 2 s
    var started = false;
    function start() {
      if (started) return;
      started = true;
      go(cur, "step");
    }
    // an edit of the step number in the address bar is a same-document navigation, not a reload
    window.addEventListener("hashchange", function () {
      var i = fromHash();
      if (i !== null && i !== cur) go(i, "jump");
    });
    var faces = [];
    if (document.fonts) document.fonts.forEach(function (f) { faces.push(f.load()); });
    Promise.all(faces).then(start, start);
    setTimeout(start, 2000);
  }

  // ---- notes editor in the speaker window. It works only when build/edit_server.py (edit.command) serves the file:
  // E opens the current slide's section of notes.md with its {name} number slots, and Save writes it back; the
  // server rebuilds the deck and returns the rendered note. From file:// there is no server, so the notes stay
  // read-only and the Edit button never appears.
  function notesEditor(ui, onSaved, flash) {
    var box = make("div", "hf-sp-editor",
      '<div class="hf-sp-ed-title"></div>' +
      '<textarea spellcheck="false" aria-label="Speaker notes"></textarea>' +
      '<div class="hf-sp-ed-vals"><div class="hf-sp-ed-used"></div>' +
        '<details><summary>All numbers (click one to insert it)</summary><div class="hf-sp-ed-names"></div></details></div>' +
      '<div class="hf-sp-ed-bar"><span class="hf-sp-ed-msg"></span>' +
        '<button type="button" class="hf-sp-btn" data-act="cancel">Cancel (Esc)</button>' +
        '<button type="button" class="hf-sp-btn primary" data-act="save">Save (⌘ Enter)</button></div>');
    ui.querySelector(".hf-sp-right").appendChild(box);
    function part(c) { return box.querySelector(c); }
    var head = part(".hf-sp-ed-title"), ta = part("textarea"), used = part(".hf-sp-ed-used"), names = part(".hf-sp-ed-names");
    var msg = part(".hf-sp-ed-msg"), buttons = box.querySelectorAll(".hf-sp-ed-bar button");
    var data = null, idx = -1, sid = null, orig = "", busy = false, can = false;
    var SLOT = /\{([A-Za-z_][A-Za-z0-9_]*)\}/g;

    function esc(s) {
      return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
    }
    function api(path, opts) {
      return fetch(path, Object.assign({ cache: "no-store" }, opts)).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) {
          if (!r.ok) throw new Error(d.error || "The edit server answered " + r.status + ".");
          return d;
        });
      }, function () { throw new Error("The edit server does not answer. Is edit.command still running?"); });
    }
    function setMsg(text, err) {
      msg.textContent = text || "";
      msg.classList.toggle("err", !!err);
    }
    function setBusy(on) {
      busy = on;
      ta.readOnly = on;
      for (var i = 0; i < buttons.length; i++) buttons[i].disabled = on;
    }
    // the {name} slots of the text with their values; an unknown name shows in red, and the server refuses it
    function listUsed() {
      var seen = {}, rows = [];
      ta.value.replace(SLOT, function (m, n) {
        if (seen[n]) return m;
        seen[n] = 1;
        var v = data.values[n];
        rows.push(v ? "<div><b>{" + esc(n) + "}</b> = " + esc(v[0]) + " · " + esc(v[1]) + "</div>"
          : '<div class="bad"><b>{' + esc(n) + "}</b> is not a known number name. Save will refuse it.</div>");
        return m;
      });
      used.innerHTML = rows.join("") || "<div>No {name} numbers in this note.</div>";
    }
    function fillNames() {
      names.innerHTML = Object.keys(data.values).map(function (n) {
        var v = data.values[n];
        return '<button type="button" data-name="' + esc(n) + '" title="' + esc(v[1]) + '">{' + esc(n) + "}<i>" + esc(v[0]) + "</i></button>";
      }).join("");
    }
    function isOpen() { return ui.classList.contains("editing"); }
    function close() {
      ui.classList.remove("editing");
      idx = -1;
      sid = null;
      ta.blur();
    }
    function open(i) {
      if (!can || busy) return;
      if (isOpen()) { ta.focus(); return; }
      var want = isl.slides[i].sceneId;
      api("/api/notes").then(function (d) {
        if (!(want in d.notes)) throw new Error("notes.md has no section '" + want + "'.");
        data = d;
        idx = i;
        sid = want;
        orig = d.notes[want];
        head.innerHTML = "Editing the notes of " + (i + 1) + ". " + labels[i];
        ta.value = orig;
        setMsg("");
        listUsed();
        fillNames();
        ui.classList.add("editing");
        ta.focus();
        ta.setSelectionRange(0, 0);
        ta.scrollTop = 0;
      }).catch(function (e) { flash(e.message, true); });
    }
    function save() {
      if (!isOpen() || busy) return;
      var i = idx, id = sid;
      setBusy(true);
      setMsg("Saving and rebuilding the deck…");
      api("/api/notes/" + encodeURIComponent(id), { method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: ta.value }) }).then(function (d) {
        setBusy(false);
        isl.slides[i].notes = d.notes;
        close();
        onSaved(i);
      }, function (e) {
        setBusy(false);
        setMsg(e.message, true);
        ta.focus();
      });
    }
    function cancel() {
      if (busy) return;
      if (ta.value !== orig && !window.confirm("Discard the changes to these notes?")) { ta.focus(); return; }
      close();
    }
    ta.addEventListener("keydown", function (e) {
      e.stopPropagation();  // typing never reaches the deck keys
      if (e.isComposing || e.keyCode === 229) return;  // a Korean IME is still composing
      if (e.key === "Escape") { e.preventDefault(); cancel(); }
      else if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) { e.preventDefault(); save(); }
      else if (e.key === "F5") e.preventDefault();
    });
    ta.addEventListener("input", function () {
      listUsed();
      if (!busy) setMsg("");
    });
    names.addEventListener("click", function (e) {
      var b = e.target.closest("button[data-name]");
      if (!b || busy) return;
      ta.setRangeText("{" + b.getAttribute("data-name") + "}", ta.selectionStart, ta.selectionEnd, "end");
      ta.focus();
      listUsed();
    });
    // buttons and the summary never take the keyboard focus, so Space and Enter keep moving the deck after a click
    box.addEventListener("mousedown", function (e) { if (e.target.closest("button, summary")) e.preventDefault(); });
    part('[data-act="save"]').addEventListener("click", save);
    part('[data-act="cancel"]').addEventListener("click", cancel);
    window.addEventListener("beforeunload", function (e) {
      if (isOpen() && ta.value !== orig) { e.preventDefault(); e.returnValue = ""; }
    });
    // the Edit button appears only when the edit server answers
    if (/^https?:$/.test(location.protocol)) {
      api("/api/notes").then(function (d) {
        data = d;
        can = true;
        ui.classList.add("can-edit");
      }, function () {});
    }
    return { open: open, isOpen: isOpen, cancel: cancel, canEdit: function () { return can; } };
  }

  // ---- speaker window: opened by the audience window, which stays the one source of the current step
  function speakerView() {
    document.title = "Speaker · " + document.title;
    var ui = make("div", "hf-sp",
      '<div class="hf-sp-left">' +
        '<div class="hf-sp-screen hf-sp-cur"><iframe tabindex="-1" title="Current"></iframe></div>' +
        '<div class="hf-sp-screen hf-sp-next"><span class="hf-sp-tag"></span><iframe tabindex="-1" title="Next"></iframe>' +
          '<div class="hf-sp-end">End of deck</div></div>' +
        '<div class="hf-sp-meta"><div class="hf-sp-elapsed" title="Elapsed time. Click or press R to reset."></div>' +
          '<button type="button" class="hf-sp-btn hf-sp-reset" title="Reset the elapsed time to 00:00">Reset (R)</button>' +
          '<div class="hf-sp-clock" title="Clock"></div><div class="hf-sp-count"></div></div>' +
      "</div>" +
      '<div class="hf-sp-right"><div class="hf-sp-head"><div class="hf-sp-title"></div><div class="hf-sp-status"></div>' +
        '<span class="hf-sp-flash"></span><button type="button" class="hf-sp-btn hf-sp-editbtn">Edit notes (E)</button></div>' +
        '<div class="hf-sp-notes"></div></div>');
    document.body.appendChild(ui);
    function part(c) { return ui.querySelector(c); }
    var fCur = part(".hf-sp-cur iframe"), fNext = part(".hf-sp-next iframe"), nextBox = part(".hf-sp-next");
    var tag = part(".hf-sp-tag"), elapsed = part(".hf-sp-elapsed"), clock = part(".hf-sp-clock"), count = part(".hf-sp-count");
    var title = part(".hf-sp-title"), status = part(".hf-sp-status"), notes = part(".hf-sp-notes"), flashEl = part(".hf-sp-flash");
    var flashT = 0;
    var aud = window.opener, cur = -1, black = false, seen = 0, t0 = Date.now(), ready = { cur: false, next: false };

    function show(frame, pos, how) { send(frame.contentWindow, { t: "show", pos: pos, how: how }); }
    function showNext() {
      var end = cur + 1 >= steps.length;
      nextBox.classList.toggle("end", end);
      if (end) { tag.textContent = "Next"; return; }
      var s = slideOf[cur + 1];
      tag.textContent = s === slideOf[cur] ? "Next: step " + (cur + 2 - first[s]) + " / " + (last[s] - first[s] + 1)
        : "Next: slide " + (s + 1);
      if (ready.next) show(fNext, steps[cur + 1], "jump");
    }
    // the largest font from 26 px down to 18 px that fits the notes box, then scroll
    function fitNotes() {
      var size = 26;
      notes.style.fontSize = size + "px";
      while (notes.scrollHeight > notes.clientHeight + 1 && size > 18) notes.style.fontSize = --size + "px";
    }
    // notes as text spans split at every "▶" cue (speaker_notes.py cues()): a cue closes the part spoken at that step,
    // so the part of the current step is bright, earlier parts are dim, and the cue for the next click stands out.
    // A cue is a bare "▶" anywhere, or "▶ click: ..." / "▶ next slide" whose label runs to the end of the line.
    function setNotes(text) {
      notes.textContent = "";
      var part = 0, i = 0;
      function add(s, cls) {
        if (!s) return;
        var el = document.createElement("span");
        el.textContent = s;
        el.setAttribute("data-part", part);
        if (cls) el.className = cls;
        notes.appendChild(el);
      }
      for (var j = text.indexOf("\u25B6"); j >= 0; j = text.indexOf("\u25B6", i)) {
        add(text.slice(i, j));
        var eol = text.indexOf("\n", j);
        if (eol < 0) eol = text.length;
        var rest = text.slice(j + 1, eol).trim();
        i = rest.indexOf("click:") === 0 || rest === "next slide" ? eol : j + 1;
        add(text.slice(j, i), "hf-sp-cue");
        part++;
      }
      add(text.slice(i));
      notes.scrollTop = 0;
      fitNotes();
    }
    function markStep(k) {
      var now = null;
      Array.prototype.forEach.call(notes.children, function (el) {
        var p = +el.getAttribute("data-part");
        el.classList.toggle("past", p < k);
        el.classList.toggle("now", p === k);
        if (p === k && !now) now = el;
      });
      if (now && notes.scrollHeight > notes.clientHeight + 1)
        notes.scrollTop += now.getBoundingClientRect().top - notes.getBoundingClientRect().top - 8;
    }
    function two(n) { return (n < 10 ? "0" : "") + n; }
    function tick() {
      var s = Math.floor((Date.now() - t0) / 1000), now = new Date();
      elapsed.textContent = (s >= 3600 ? Math.floor(s / 3600) + ":" : "") + two(Math.floor(s / 60) % 60) + ":" + two(s % 60);
      clock.textContent = two(now.getHours()) + ":" + two(now.getMinutes());
      var lost = !aud || aud.closed || Date.now() - seen > 3000;
      status.textContent = lost ? "Not connected" : black ? "Black screen" : "";
      status.classList.toggle("on", lost || black);
    }
    function apply(d) {
      seen = Date.now();
      black = !!d.black;
      var c = clamp(d.cur);
      if (c !== cur) {
        var how = cur < 0 ? "jump" : d.how, s = slideOf[c], was = cur < 0 ? -1 : slideOf[cur];
        cur = c;
        if (ready.cur) show(fCur, steps[cur], how);
        showNext();
        count.textContent = "Slide " + (s + 1) + " / " + N + "  ·  step " + (cur - first[s] + 1) + " / " + (last[s] - first[s] + 1);
        if (s !== was) {
          title.innerHTML = (s + 1) + ". " + labels[s];
          setNotes(isl.slides[s].notes || "");
        }
        markStep(cur - first[s]);
      }
      tick();
    }
    window.addEventListener("message", function (e) {
      var d = e.data;
      if (!d || d.ns !== NS) return;
      if (d.t === "state") apply(d);
      else if (d.t === "ready" && e.source === fCur.contentWindow) {
        ready.cur = true;
        if (cur >= 0) show(fCur, steps[cur], "jump");
      } else if (d.t === "ready" && e.source === fNext.contentWindow) {
        ready.next = true;
        if (cur >= 0 && cur + 1 < steps.length) show(fNext, steps[cur + 1], "jump");
      }
    });
    fCur.src = base + "?preview";
    fNext.src = base + "?preview";
    function hello() { if (aud && !aud.closed) send(aud, { t: "hello" }); }
    hello();
    setInterval(hello, 1000);
    function resetTimer() { t0 = Date.now(); tick(); }
    elapsed.addEventListener("click", resetTimer);
    var resetBtn = part(".hf-sp-reset");
    resetBtn.addEventListener("mousedown", function (e) { e.preventDefault(); });
    resetBtn.addEventListener("click", resetTimer);
    tick();
    setInterval(tick, 250);
    window.addEventListener("resize", fitNotes);
    // a short line in the header: "saved", or why the notes editor could not open
    function flash(text, err) {
      flashEl.textContent = text;
      flashEl.title = text;
      flashEl.classList.add("on");
      flashEl.classList.toggle("err", !!err);
      clearTimeout(flashT);
      flashT = setTimeout(function () { flashEl.classList.remove("on"); }, err ? 6000 : 2500);
    }
    var ed = notesEditor(ui, function (i) {
      if (cur >= 0 && slideOf[cur] === i) {
        setNotes(isl.slides[i].notes || "");
        markStep(cur - first[i]);
      }
      flash("Saved to notes.md, deck rebuilt");
    }, flash);
    var editBtn = part(".hf-sp-editbtn");
    editBtn.addEventListener("mousedown", function (e) { e.preventDefault(); });
    editBtn.addEventListener("click", function () { ed.open(cur < 0 ? 0 : slideOf[cur]); });

    function toSlide(i) { send(aud, { t: "go", cur: last[i] }); }
    var ov = overview(toSlide, function () {});
    var sj = slideJump(toSlide);
    onKeys(function (k) {
      if (k === "f" || k === "F5") { fullscreen(sj.toast); return true; }
      if (ov.isOn()) return ov.key(k);
      if (sj.key(k)) return true;
      if (k === "o") { ov.open(cur < 0 ? 0 : slideOf[cur]); return true; }
      if (k === "r") { resetTimer(); return true; }
      if (k === "e" && ed.canEdit()) { ed.open(cur < 0 ? 0 : slideOf[cur]); return true; }
      if (k === "Escape" && ed.isOpen()) { ed.cancel(); return true; }
      if (NEXT[k] || BACK[k] || k === "Home" || k === "End" || k === "b" || k === ".") {
        send(aud, { t: "key", key: k });
        return true;
      }
      return false;
    });
  }

  // ---- preview: a frame inside the speaker window. "step" replays like the audience, "jump" shows at once.
  function preview() {
    fit();
    window.addEventListener("resize", fit);
    window.addEventListener("message", function (e) {
      var d = e.data;
      if (!d || d.ns !== NS || d.t !== "show") return;
      if (d.how === "step") deck.seek(d.pos); else deck.jump(d.pos);
    });
    send(window.parent, { t: "ready" });
  }

  if (mode === "preview") preview();
  else if (mode === "speaker") speakerView();
  else audience();
})();
