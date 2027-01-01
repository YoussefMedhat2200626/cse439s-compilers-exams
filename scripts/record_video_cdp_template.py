#!/usr/bin/env python3
"""Record 1080p 30fps live animated Compilers Exam Algorithms video via Headless Chromium CDP."""
import asyncio, base64, json, shutil, subprocess, threading, time, urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import websockets

WORK = Path("/home/goldest/algos_video")
SITE_DIR = WORK / "site"
WAV_DIR = WORK / "en_wav"
SEG_DIR = WORK / "segments_en"
TMP_DIR = WORK / "tmp_cdp"
SEG_DIR.mkdir(parents=True, exist_ok=True)

OUT_DIR = Path("/media/goldest/DATA_273G/compfinals/Design of Compilers_CSE439s/Interactive_Exams/videos")
OUT_MP4 = OUT_DIR / "Compilers_Exam_Algorithms_Explainer.mp4"
OUT_SRT = OUT_DIR / "Compilers_Exam_Algorithms_Explainer.srt"
OUT_VTT = OUT_DIR / "Compilers_Exam_Algorithms_Explainer.vtt"

CHROME = "/snap/bin/chromium"
FFMPEG = "/home/goldest/.local/bin/ffmpeg"
PORT = 4196
CDP_PORT = 9236

DIRECTOR_JS = r"""
(() => {
  if (window.__demoDir) return;
  const style = document.createElement("style");
  style.textContent = `
    #demoCursor { position:fixed; left:960px; top:540px; width:28px; height:28px; pointer-events:none; z-index:2147483647; transform:translate(-3px,-2px); filter:drop-shadow(0 2px 6px rgba(56,189,248,0.85)); transition:transform 0.08s ease; }
    #demoCursor.clicking { transform:translate(-3px,-2px) scale(0.82); }
    .demo-ripple { position:fixed; width:42px; height:42px; border-radius:50%; border:3px solid #38bdf8; background:rgba(56,189,248,0.22); pointer-events:none; z-index:2147483646; transform:translate(-50%,-50%) scale(0.25); opacity:1; transition:transform 0.42s cubic-bezier(0.16,1,0.3,1), opacity 0.42s ease-out; }
    .demo-ripple.go { transform:translate(-50%,-50%) scale(2.2); opacity:0; }
    #demoSpotlight { position:fixed; pointer-events:none; z-index:2147483640; border:2.5px solid rgba(56,189,248,0.9); border-radius:12px; box-shadow:0 0 22px rgba(56,189,248,0.48); opacity:0; transition:all 0.25s ease; }
    #demoChapterPill { position:fixed; top:20px; right:24px; z-index:2147483644; pointer-events:none; background:linear-gradient(90deg,rgba(15,41,66,0.95),rgba(20,33,61,0.95)); border:1px solid rgba(56,189,248,0.55); border-radius:999px; padding:7px 18px; color:#e0f2fe; font-family:"Inter","DejaVu Sans",system-ui,sans-serif; font-size:13px; font-weight:800; letter-spacing:0.6px; box-shadow:0 4px 16px rgba(0,0,0,0.45); display:flex; align-items:center; gap:8px; }
    #demoChapterPill .dot-live { width:8px; height:8px; border-radius:50%; background:#10b981; box-shadow:0 0 8px #10b981; }
    #demoCaptionBar { position:fixed; bottom:16px; left:24px; z-index:2147483644; pointer-events:none; max-width:900px; min-width:440px; background:rgba(7,13,25,0.92); border:1px solid rgba(56,189,248,0.55); border-left:5px solid #38bdf8; border-radius:12px; padding:10px 18px; box-shadow:0 10px 30px rgba(0,0,0,0.65); font-family:"Inter","DejaVu Sans",system-ui,sans-serif; }
    #demoCapTitle { font-size:15.5px; font-weight:800; color:#38bdf8; margin-bottom:2px; }
    #demoCapSub { font-size:13.5px; font-weight:500; color:#f1f5f9; line-height:1.35; }
  `;
  document.head.appendChild(style);
  const cur = document.createElement("div"); cur.id = "demoCursor";
  cur.innerHTML = `<svg viewBox="0 0 28 28" width="28" height="28"><path d="M4,2 L4,23 L9.8,17.8 L14.2,26 L17.3,24.4 L12.9,16.4 L21,16.4 Z" fill="#ffffff" stroke="#0b1120" stroke-width="1.8" stroke-linejoin="round"/></svg>`;
  document.body.appendChild(cur);
  const spot = document.createElement("div"); spot.id = "demoSpotlight"; document.body.appendChild(spot);
  const pill = document.createElement("div"); pill.id = "demoChapterPill"; pill.innerHTML = `<span class="dot-live"></span><span id="demoPillText">EXAM ALGORITHMS</span>`; document.body.appendChild(pill);
  const cap = document.createElement("div"); cap.id = "demoCaptionBar"; cap.innerHTML = `<div id="demoCapTitle"></div><div id="demoCapSub"></div>`; document.body.appendChild(cap);
  let cx = 960, cy = 540;
  window.__demoDir = {
    setBadge(t){ document.getElementById("demoPillText").textContent = t; },
    setCaption(t,s){ document.getElementById("demoCapTitle").textContent = t; document.getElementById("demoCapSub").textContent = s; },
    showChrome(v){ pill.style.display=v?"flex":"none"; cap.style.display=v?"":"none"; cur.style.display=v?"":"none"; if(!v) spot.style.opacity="0"; },
    setCursor(x,y){ cx=x; cy=y; cur.style.left=x+"px"; cur.style.top=y+"px"; },
    async moveTo(tx,ty,ms=420){
      const sx=cx, sy=cy, t0=performance.now();
      return new Promise(res=>{ function step(now){ const p=Math.min(1,(now-t0)/Math.max(1,ms)); const e=p<0.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2; window.__demoDir.setCursor(sx+(tx-sx)*e, sy+(ty-sy)*e); if(p<1) requestAnimationFrame(step); else res(); } requestAnimationFrame(step); });
    },
    pulseClick(x,y){
      cur.classList.add("clicking"); setTimeout(()=>cur.classList.remove("clicking"),150);
      const r=document.createElement("div"); r.className="demo-ripple"; r.style.left=x+"px"; r.style.top=y+"px"; document.body.appendChild(r);
      requestAnimationFrame(()=>r.classList.add("go")); setTimeout(()=>r.remove(),480);
    },
    spotlight(rect){ if(!rect){spot.style.opacity="0";return;} spot.style.left=(rect.left-5)+"px"; spot.style.top=(rect.top-5)+"px"; spot.style.width=(rect.width+10)+"px"; spot.style.height=(rect.height+10)+"px"; spot.style.opacity="1"; },
    clearSpotlight(){ spot.style.opacity="0"; }
  };
})();
"""

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, f, *a): pass

class Director:
    def __init__(self, ws): self.ws = ws; self.mid = 0; self.lock = asyncio.Lock()
    async def send(self, m, p=None):
        async with self.lock:
            self.mid += 1; rid = self.mid
            await self.ws.send(json.dumps({"id": rid, "method": m, "params": p or {}}))
            while True:
                msg = json.loads(await self.ws.recv())
                if msg.get("id") == rid: return msg.get("result", {})
    async def js(self, expr):
        res = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        return res.get("result", {}).get("value")
    async def navigate(self, url, w=0.7):
        await self.send("Page.navigate", {"url": url}); await asyncio.sleep(w); await self.js(DIRECTOR_JS)
    async def badge_cap(self, b, t, s):
        await self.js(DIRECTOR_JS)
        await self.js(f"window.__demoDir.showChrome(true); window.__demoDir.setBadge({json.dumps(b)}); window.__demoDir.setCaption({json.dumps(t)}, {json.dumps(s)});")
    async def move_to(self, x, y, ms=380, pulse=False):
        await self.js(f"window.__demoDir.moveTo({x}, {y}, {ms})")
        if pulse: await self.js(f"window.__demoDir.pulseClick({x}, {y})")
    async def spotlight_sel(self, sel, ms=380, pulse=True):
        r = await self.js(f"""(() => {{ const el=document.querySelector({json.dumps(sel)}); if(!el) return null; const r=el.getBoundingClientRect(); if(!r.width&&!r.height) return null; return {{left:r.left,top:r.top,width:r.width,height:r.height,cx:Math.round(r.left+r.width/2),cy:Math.round(r.top+r.height/2)}}; }})()""")
        if r:
            await self.js(f"window.__demoDir.spotlight({json.dumps(r)})")
            await self.move_to(r["cx"], r["cy"], ms, pulse=pulse)
        return r
    async def clear_spotlight(self): await self.js("window.__demoDir.clearSpotlight()")
    async def snap_jpeg(self):
        return base64.b64decode((await self.send("Page.captureScreenshot", {"format": "jpeg", "quality": 88}))["data"])

def fmt_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

async def record_scene(d: Director, sid: str, dur: float, fn, fps: float = 12.0) -> Path:
    print(f"Recording SYNCED {sid} ({dur:.2f}s)...", flush=True)
    fdir = TMP_DIR / f"f_{sid}"; fdir.mkdir(parents=True, exist_ok=True)
    frames = []; stop_evt = asyncio.Event(); t0_all = time.monotonic()
    async def wait_until(s):
        rem = s - (time.monotonic() - t0_all)
        if rem > 0.01: await asyncio.sleep(rem)
    async def cap_loop():
        iv = 1.0 / fps
        while not stop_evt.is_set():
            t0 = time.monotonic()
            try: frames.append((t0 - t0_all, await d.snap_jpeg()))
            except Exception: pass
            slp = iv - (time.monotonic() - t0)
            if slp > 0: await asyncio.sleep(slp)
    ct = asyncio.create_task(cap_loop())
    await fn(wait_until)
    await wait_until(dur)
    stop_evt.set(); await ct
    if not frames: raise RuntimeError(f"No frames for {sid}")
    cfile = fdir / "concat.txt"; lines = []
    for idx, (ts, jb) in enumerate(frames):
        fp = fdir / f"f_{idx:05d}.jpg"; fp.write_bytes(jb)
        fd = max(0.03, (frames[idx + 1][0] - ts) if idx + 1 < len(frames) else max(0.05, dur - ts))
        lines.append(f"file '{fp}'\nduration {fd:.4f}\n")
    lines.append(f"file '{fdir / f'f_{len(frames)-1:05d}.jpg'}'\n")
    cfile.write_text("".join(lines))
    out_mp4 = SEG_DIR / f"{sid}.mp4"
    wav = WAV_DIR / f"{sid}.wav"
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(cfile), "-i", str(wav),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest", str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(fdir, ignore_errors=True)
    print(f"  -> {out_mp4.name} ({len(frames)} frames, {dur:.2f}s)", flush=True)
    return out_mp4

async def main():
    durs = json.loads((WAV_DIR / "durations.json").read_text())
    scenes_meta = json.loads((WAV_DIR / "scenes.json").read_text())
    if TMP_DIR.exists(): shutil.rmtree(TMP_DIR)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    srv = ThreadingHTTPServer(("127.0.0.1", PORT), partial(QuietHandler, directory=str(SITE_DIR)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    prof = TMP_DIR / "chrome_prof"; prof.mkdir(parents=True, exist_ok=True)
    chrome = subprocess.Popen([
        CHROME, "--headless=new", "--no-sandbox", "--disable-gpu-sandbox", "--disable-dev-shm-usage",
        "--window-size=1920,1080", "--force-device-scale-factor=1", "--hide-scrollbars",
        f"--remote-debugging-port={CDP_PORT}", f"--user-data-dir={prof}", "about:blank"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ws_url = None
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=1) as r:
                for t in json.loads(r.read()):
                    if t.get("type") == "page": ws_url = t["webSocketDebuggerUrl"]; break
            if ws_url: break
        except Exception: time.sleep(0.25)
    if not ws_url: raise RuntimeError("Chrome CDP failed to start")

    segs = []
    async with websockets.connect(ws_url, max_size=50*1024*1024) as ws:
        d = Director(ws)
        await d.send("Emulation.setDeviceMetricsOverride", {"width": 1920, "height": 1080, "deviceScaleFactor": 1, "mobile": False})
        await d.navigate(f"http://127.0.0.1:{PORT}/index.html", 0.6)

        # SCENE 0: INTRO
        async def s0(w):
            dur = durs["00_intro"]
            await d.js("showScene(0);")
            await d.badge_cap("00 · EXAM ALGORITHMS", "All 5 Compilers Exam Algorithms + Bonus AST", "Official Dr. Sahar slides + 5-second memory hooks")
            for idx, cid in enumerate(["fc-1", "fc-2", "fc-3", "fc-4", "fc-5", "fc-6"]):
                await w(dur * (0.14 + idx * 0.13))
                await d.js(f"rev('{cid}'); unhl('.freq-card'); hl('{cid}');")
                await d.spotlight_sel(f"#{cid}", 320, True)
        segs.append(await record_scene(d, "00_intro", durs["00_intro"], s0))

        # SCENE 1: GENERAL LEFT RECURSION REMOVAL
        async def s1(w):
            dur = durs["01_left_rec"]
            await d.js("showScene(1);")
            await d.clear_spotlight()
            await d.badge_cap("01 · LEFT RECURSION (6×)", "General Left Recursion Removal", "Hook: Substitute Earlier (j < i), Clean Current (Ai)")
            await w(dur * 0.08); await d.js("rev('lr-hook');"); await d.spotlight_sel("#lr-hook", 360, True)
            await w(dur * 0.16); await d.js("unhl('.cl'); hl('lr-l1');"); await d.spotlight_sel("#lr-l1", 340, True)
            await w(dur * 0.24); await d.js("unhl('.cl'); hl('lr-l2'); hl('lr-l3'); hl('lr-l4', 'hl-amber');"); await d.spotlight_sel("#lr-l4", 360, True)
            await w(dur * 0.34); await d.js("unhl('.cl'); hl('lr-l6', 'hl-green'); hl('lr-l7', 'hl-amber');"); await d.spotlight_sel("#lr-l6", 360, True)
            await w(dur * 0.45); await d.js("unhl('.cl'); hl('lr-l9', 'hl-green'); hl('lr-l10');"); await d.spotlight_sel("#lr-l9", 360, True)
            await w(dur * 0.56); await d.js("unhl('.cl'); rev('tr-0');"); await d.spotlight_sel("#tr-0", 340, True)
            await w(dur * 0.67); await d.js("rev('tr-1'); hl('tr-1');"); await d.spotlight_sel("#tr-1", 340, True)
            await w(dur * 0.77); await d.js("unhl('.trace-step'); rev('tr-2'); hl('tr-2');"); await d.spotlight_sel("#tr-2", 340, True)
            await w(dur * 0.89); await d.js("unhl('.trace-step'); rev('tr-3'); hl('tr-3', 'hl-green');"); await d.spotlight_sel("#tr-3", 360, True)
        segs.append(await record_scene(d, "01_left_rec", durs["01_left_rec"], s1))

        # SCENE 2: FIRST & FOLLOW
        async def s2(w):
            dur = durs["02_first_follow"]
            await d.js("showScene(2);")
            await d.clear_spotlight()
            await d.badge_cap("02 · FIRST & FOLLOW", "FIRST ('Dominoes') & FOLLOW ('$, Right Neighbor, Parent')", "Repeat both until no set changes")
            await w(dur * 0.08); await d.js("rev('dom-viz'); rev('fi-hook');"); await d.spotlight_sel("#dom-viz", 360, True)
            await w(dur * 0.16); await d.js("rev('fi-1'); hl('fi-1');"); await d.spotlight_sel("#fi-1", 320, True)
            await w(dur * 0.25); await d.js("unhl('.rule-item'); rev('fi-2'); hl('fi-2');"); await d.spotlight_sel("#fi-2", 320, True)
            await w(dur * 0.34); await d.js("unhl('.rule-item'); rev('fi-3'); hl('fi-3', 'hl-amber');"); await d.spotlight_sel("#fi-3", 320, True)
            await w(dur * 0.44); await d.js("unhl('.rule-item'); rev('fi-4'); hl('fi-4', 'hl-green');"); await d.spotlight_sel("#fi-4", 320, True)
            await w(dur * 0.56); await d.js("unhl('.rule-item'); rev('fol-viz'); rev('fo-hook');"); await d.spotlight_sel("#fol-viz", 360, True)
            await w(dur * 0.67); await d.js("rev('fo-1'); hl('fo-1');"); await d.spotlight_sel("#fo-1", 320, True)
            await w(dur * 0.77); await d.js("unhl('.rule-item'); rev('fo-2'); hl('fo-2', 'hl-amber');"); await d.spotlight_sel("#fo-2", 320, True)
            await w(dur * 0.88); await d.js("unhl('.rule-item'); rev('fo-3'); hl('fo-3', 'hl-green');"); await d.spotlight_sel("#fo-3", 340, True)
        segs.append(await record_scene(d, "02_first_follow", durs["02_first_follow"], s2))

        # SCENE 3: LL(1) TABLE CONSTRUCTION (SLIDE 35 VERBATIM)
        async def s3(w):
            dur = durs["03_ll1_table"]
            await d.js("showScene(3);")
            await d.clear_spotlight()
            await d.badge_cap("03 · LL(1) TABLE (SLIDE 35)", "Algorithm for Constructing LL(1) Parsing Tables", "Step 1: First(α) → A→α · Step 2: ε & Follow(A) → A→ε · Step 3: ε & $ → A→ε")
            await w(dur * 0.12); await d.js("rev('ll-0'); rev('ll-hook');"); await d.spotlight_sel("#ll-0", 340, True)
            await w(dur * 0.22); await d.js("rev('ll-1'); hl('ll-1');"); await d.spotlight_sel("#ll-1", 340, True)
            await w(dur * 0.34); await d.js("rev('ll-g'); rev('ll-tbl'); fillCell('cell-v-id', 'V → id V\\'', 'fill-cyan'); fillCell('cell-vp-com', 'V\\' → , V', 'fill-cyan');"); await d.spotlight_sel("#cell-vp-com", 320, True)
            await w(dur * 0.48); await d.js("unhl('.rule-item'); rev('ll-2'); hl('ll-2', 'hl-amber');"); await d.spotlight_sel("#ll-2", 340, True)
            await w(dur * 0.66); await d.js("unhl('.rule-item'); rev('ll-3'); hl('ll-3', 'hl-amber'); fillCell('cell-vp-dol', 'V\\' → ε', 'fill-amber');"); await d.spotlight_sel("#ll-3", 340, True)
            await w(dur * 0.84); await d.js("unhl('.rule-item'); rev('ll-note');"); await d.spotlight_sel("#ll-note", 340, True)
        segs.append(await record_scene(d, "03_ll1_table", durs["03_ll1_table"], s3))

        # SCENE 4: SLR(1) & BONUS AST
        async def s4(w):
            dur = durs["04_slr1_and_ast"]
            await d.js("showScene(4);")
            await d.clear_spotlight()
            await d.badge_cap("04 · SLR(1) & AST MOD", "Two SLR(1) Conditions & Bonus LL(1) Syntax Tree", "Terminal ∉ Follow + Follows Disjoint · Extra Stack + # + Delay")
            await w(dur * 0.08); await d.js("rev('slr-hook');"); await d.spotlight_sel("#slr-hook", 340, True)
            await w(dur * 0.18); await d.js("rev('slr-c1'); hl('slr-c1', 'hl-green');"); await d.spotlight_sel("#slr-c1", 340, True)
            await w(dur * 0.36); await d.js("unhl('.state-card'); rev('slr-c2'); hl('slr-c2', 'hl-green');"); await d.spotlight_sel("#slr-c2", 340, True)
            await w(dur * 0.54); await d.js("unhl('.state-card'); rev('ast-hook'); rev('ast-stacks');"); await d.spotlight_sel("#ast-stacks", 340, True)
            await w(dur * 0.66); await d.js("rev('ast-1'); hl('ast-1');"); await d.spotlight_sel("#ast-1", 320, True)
            await w(dur * 0.77); await d.js("unhl('.rule-item'); rev('ast-2'); hl('ast-2', 'hl-amber');"); await d.spotlight_sel("#ast-2", 320, True)
            await w(dur * 0.88); await d.js("unhl('.rule-item'); rev('ast-3'); hl('ast-3', 'hl-green');"); await d.spotlight_sel("#ast-3", 340, True)
        segs.append(await record_scene(d, "04_slr1_and_ast", durs["04_slr1_and_ast"], s4))

        # SCENE 5: RECAP
        async def s5(w):
            dur = durs["05_recap"]
            await d.js("showScene(5);")
            await d.clear_spotlight()
            await d.badge_cap("05 · EXAM CHEAT SHEET", "All 6 Memory Hooks — 60-Second Pre-Exam Review", "Substitute Earlier · Dominoes · $, Right, Parent · FIRST→FOLLOW · Disjoint · Extra Stack+#")
            for idx, cid in enumerate(["rc-1", "rc-2", "rc-3", "rc-4", "rc-5", "rc-6"]):
                await w(dur * (0.08 + idx * 0.14))
                await d.js(f"rev('{cid}'); unhl('.recap-card'); hl('{cid}');")
                await d.spotlight_sel(f"#{cid}", 300, True)
        segs.append(await record_scene(d, "05_recap", durs["05_recap"], s5))

    chrome.terminate(); srv.shutdown()

    # Build subtitles
    srt_lines, vtt_lines, cur_t = [], ["WEBVTT\n"], 0.0
    for idx, sc in enumerate(scenes_meta, 1):
        dur = durs[sc["id"]]
        s_t, e_t = cur_t, cur_t + dur
        srt_lines.append(f"{idx}\n{fmt_srt(s_t)} --> {fmt_srt(e_t)}\n{sc['text']}\n")
        vtt_lines.append(f"{fmt_srt(s_t).replace(',', '.')} --> {fmt_srt(e_t).replace(',', '.')}\n{sc['text']}\n")
        cur_t = e_t
    OUT_SRT.write_text("\n".join(srt_lines), encoding="utf-8")
    OUT_VTT.write_text("\n".join(vtt_lines), encoding="utf-8")

    # Concat & mux with embedded mov_text
    cl = SEG_DIR / "all.txt"
    cl.write_text("".join(f"file '{p}'\n" for p in segs))
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(cl), "-i", str(OUT_SRT),
        "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
        "-movflags", "+faststart", str(OUT_MP4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"ALGORITHMS VIDEO COMPLETE: {OUT_MP4} ({mb:.2f} MB, {cur_t:.1f}s / {cur_t/60:.2f} min)", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
