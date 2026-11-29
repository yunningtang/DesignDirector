#!/usr/bin/env python3
"""Capture one live public screen into the reference library (rule:live-anchor, rule:ref-kind).

  python3 shoot_ref.py <url> <kind>

Screenshots the first screen at 1440x900, refuses blank, error, bot-check and login pages, and CLASSIFIES what it
captured before saving it (V4.16.1, rule:ref-kind):

  working_ui    the product's own working screen: repeated records (a list, feed, table, board), or a large
                editor, canvas or map
  marketing     a homepage, template gallery or pricing page about the product (big head, sign-up actions, little UI)
  article       a changelog, blog post, help or docs page (long prose, dates, an <article>)
  obstructed    a dialog, cookie wall or overlay covers a large part of the screen
  logged_out    a login or sign-up wall, or a header with sign-in and almost nothing else

Only working_ui is saved as anchor-worthy. The others are saved as plain references (anchor_ok false) and the
script says so, so a template page, a changelog or a board under a pop-up is never taken as the structure model.
Then answer the same-kind questions it prints (rule:ref-fit) before you use the screen.

Saves into DD_REFS (default data/refimg in this skill) as live/<host>.jpg with an index entry; creates the folder
and index.json if they do not exist yet. Each run uses its own temp files, so captures can run in parallel.
"""
import fcntl, json, os, re, sys, tempfile
from playwright.sync_api import sync_playwright
from PIL import Image

LIB = os.environ.get('DD_REFS', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'refimg'))
BAD = re.compile(r"sign in|log in|login|sign up to|create an account|captcha|are you a robot|verify you are human|just a moment|access denied|403 forbidden|404|not found|enable javascript|cloudflare", re.I)

PROBE = r"""() => {
  const H = innerHeight, W = innerWidth, area = W * H;
  const inView = r => r.width > 2 && r.height > 2 && r.top < H && r.bottom > 0 && r.left < W && r.right > 0;
  const vis = e => { const s = getComputedStyle(e); return s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05 && inView(e.getBoundingClientRect()); };
  const clip = r => Math.max(0, Math.min(r.right, W) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, H) - Math.max(r.top, 0));
  // walk into open shadow roots too (feeds built from web components keep their posts there)
  const all = []; const walk = root => { for (const e of root.querySelectorAll('*')) { all.push(e); if (e.shadowRoot) walk(e.shadowRoot); } };
  walk(document.body || document.documentElement);
  // a dimming backdrop behind a dialog makes even a mid-size dialog block the page
  const backdrop = all.some(e => { const s = getComputedStyle(e); if (s.position !== 'fixed') return false; const r = e.getBoundingClientRect();
    if (clip(r) / area < 0.9) return false; const m = (s.backgroundColor || '').match(/rgba\((\d+), (\d+), (\d+), ([\d.]+)\)/); return !!m && +m[4] >= 0.15 && +m[4] <= 0.95 && +m[1] < 90; });
  // overlays: dialogs and fixed boxes with a high z-index over the content
  let cover = 0, coverWhat = '';
  for (const e of all) { const s = getComputedStyle(e); if (!vis(e)) continue;
    const isDlg = e.matches('dialog[open],[role=dialog],[role=alertdialog],[aria-modal=true],[id*=cookie i],[class*=cookie i],[class*=consent i],[id*=consent i]');
    if (!(isDlg || (s.position === 'fixed' && (+s.zIndex || 0) >= 10))) continue;
    const share = clip(e.getBoundingClientRect()) / area;
    if (share > 0.9 && !isDlg && e.querySelectorAll('button,a,input').length > 15) continue;   // a full-screen app shell, not an overlay
    if (share > 0.9 && !isDlg && !(e.textContent || '').trim()) continue;
    if (share > cover) { cover = share; coverWhat = (e.getAttribute('aria-label') || e.id || e.className || e.tagName).toString().slice(0, 40); } }
  // text actually on the first screen
  let chars = 0;
  for (const e of all) { for (const n of e.childNodes) { if (n.nodeType !== 3) continue; const t = n.textContent.trim(); if (!t || !vis(e)) continue; chars += t.length; } if (chars > 4000) break; }
  // repeating records: 6+ siblings with the same tag+class signature that each carry a link or a line of text
  const sig = e => e.tagName + '.' + ((typeof e.className === 'string' ? e.className : '').trim().split(/\s+/).filter(c => !/active|selected|current|odd|even|first|last|\d/.test(c)).slice(0, 2).join('.'));
  let records = 0;
  // the list may run below the fold (tall posts): count the whole group if at least two of them are on the first screen
  for (const p of all) { const kids = [...p.children]; if (kids.length < 6) continue;
    const groups = {}, seen = {}; for (const k of kids) { const r = k.getBoundingClientRect(); if (r.height < 12 || r.width < 40) continue;
      const t = (k.innerText || k.textContent || '').trim(); if (t.length < 12 || !(k.querySelector('a,button,input,[role=link]') || k.matches('a,tr'))) continue;
      const g = sig(k); groups[g] = (groups[g] || 0) + 1; if (inView(r)) seen[g] = (seen[g] || 0) + 1; }
    for (const g in groups) if ((seen[g] || 0) >= 2) records = Math.max(records, groups[g]); }
  // big working surfaces: editors, canvases, maps, grids, tables
  let surface = 0;
  for (const e of all) { if (!e.matches('canvas,svg,textarea,iframe,table,[contenteditable=true],[role=grid],[role=table],[role=application],.CodeMirror,.cm-editor,.monaco-editor,[class*=leaflet-container],[class*=maplibregl-map],[class*=mapboxgl-map],.ol-viewport,[class*=editor i],[class*=canvas i],[class*=board i]')) continue;
    if (!vis(e)) continue; if (e.closest('a')) continue; surface = Math.max(surface, clip(e.getBoundingClientRect()) / area); }
  const ctl = all.filter(e => e.matches('button,input,select,textarea,[role=button],[role=checkbox],[role=tab],[role=treeitem],[contenteditable=true],[draggable=true]') && vis(e)).length;
  // the biggest type in the upper part of the first screen
  let head = 0; for (const e of all) { if (!e.matches('h1,h2,[class*=hero i] *,[class*=headline i],[class*=title i]') && !/^H[12]$/.test(e.tagName)) continue;
    const r = e.getBoundingClientRect(); if (!vis(e) || r.top > H * 0.7 || !(e.innerText || '').trim()) continue; head = Math.max(head, parseFloat(getComputedStyle(e).fontSize)); }
  const txt = (document.body ? document.body.innerText : '') + ' ' + all.filter(e => e.shadowRoot).map(e => e.shadowRoot.textContent || '').join(' ').slice(0, 3000);
  const top = txt.slice(0, 2500);
  const cta = (top.match(/\b(get started|start (for )?free|try (it )?(for )?free|sign up( for free)?|book a demo|request a demo|talk to sales|contact sales|see pricing|download (the )?app|join (the )?waitlist|use this template|explore templates|get the app)\b/gi) || []).length;
  const proseChars = all.filter(e => e.tagName === 'P' && vis(e)).reduce((n, p) => n + (p.innerText || '').length, 0);
  const prose = all.filter(e => e.tagName === 'P' && vis(e)).reduce((n, p) => n + p.innerText.split(/\s+/).length, 0);
  const articles = all.filter(e => e.tagName === 'ARTICLE' || /(^|-)post$/i.test(e.tagName)).length;   // several <article>s = a feed of posts, one = an article
  const article = articles === 1;
  records = Math.max(records, articles >= 3 ? articles : 0);
  const dated = (top.match(/\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2},? \d{4}\b|\b\d{1,2} (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{4}\b|\b\d{4}-\d{2}-\d{2}\b/gi) || []).length;
  const signin = /\b(sign in|log in)\b/i.test(top.slice(0, 600));
  const pricing = /\bpricing\b/i.test(top.slice(0, 800));
  return {cover, coverWhat, backdrop, proseChars, pricing, chars, records, surface, ctl, head, cta, prose, article, dated, signin, title: document.title, url: location.href, host: location.hostname};
}"""

def classify(m, url):
    """Return (kind, reason). Generic signals only: no site names (tested on a held-out set, see CHANGELOG V4.16.1)."""
    u, t = url.lower(), (m["title"] or "").lower()
    if m["chars"] < 60 and m["surface"] < 0.18: return "blank", f"only {m['chars']} characters of text on the first screen (still loading, or an animation)"
    if m["cover"] >= 0.3 or (m["cover"] >= 0.15 and m["backdrop"]):
        return "obstructed", f"an overlay covers {round(m['cover'] * 100)}% of the screen ({m['coverWhat']}){' over a dimmed page' if m['backdrop'] else ''}"
    docs = re.match(r"(docs|help|support|learn|developer|developers|kb)\.", m["host"] or "") or re.search(r"\b(documentation|docs|help center|knowledge base)\b", t)
    if re.search(r"/(changelog|blog|news|releases?|whats-new|what-s-new|updates?|docs?|help|guides?|articles?|posts?|stories)(/|$|\?|#)", u) or docs \
       or (m["article"] and m["dated"] >= 1 and m["records"] < 6) or (m["prose"] > 350 and m["records"] < 6 and m["surface"] < 0.18) \
       or (m["prose"] >= 200 and m["proseChars"] >= 0.5 * m["chars"]):   # most of what is on screen is running text
        return "article", "a changelog, blog, help or docs page (prose, dates, docs host or path)"
    if re.search(r"/(templates?|gallery|pricing|plans|features?|product|solutions?|customers|enterprise|compare|use-cases?)(/|$|\?|#)", u):
        return "marketing", "a template gallery, pricing or feature page, not the working screen"
    if (m["head"] >= 44 and m["cta"] >= 1) or (m["cta"] >= 3 and m["records"] < 6 and m["ctl"] < 25) \
       or (m["pricing"] and m["cta"] >= 1 and m["records"] < 6 and m["ctl"] < 25):   # a Pricing link plus sign-up actions: the site, not the app
        return "marketing", f"a homepage hero ({round(m['head'])}px head, {m['cta']} sign-up actions) on the first screen"
    if m["records"] >= 6 or m["surface"] >= 0.18 or m["ctl"] >= 25:
        return "working_ui", f"{m['records']} repeated records, work surface {round(m['surface'] * 100)}% of the screen, {m['ctl']} controls"
    if m["signin"] and m["ctl"] < 8: return "logged_out", "a sign-in header over a page with almost no interface"
    return "marketing", f"too little interface to be a working screen ({m['records']} records, {m['ctl']} controls)"

def load_index():
    os.makedirs(LIB, exist_ok=True)
    p = os.path.join(LIB, "index.json")
    if not os.path.exists(p):   # V4.16.1: a fresh install has no library yet; start an empty one instead of crashing
        with open(p, "w") as f: f.write("[]")
    return p

def main():
    if len(sys.argv) < 3: sys.exit("usage: shoot_ref.py <url> <kind>")
    url, kind = sys.argv[1], sys.argv[2]
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 900}, user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36")
        try:
            r = pg.goto(url, wait_until="domcontentloaded", timeout=30000); pg.wait_for_timeout(3500)
        except Exception as e:
            b.close(); sys.exit(f"REFUSED {url}: could not load ({str(e)[:80]})")
        status = r.status if r else 0
        js_info = """() => ({title: document.title, text: (document.body ? document.body.innerText : '').slice(0, 4000),
            pw: !!document.querySelector('input[type=password]'), h1: (document.querySelector('h1') || {}).innerText || ''})"""
        info = pg.evaluate(js_info)
        if len(info["text"].split()) < 25:   # slow page: give it one more wait before calling it blank
            pg.wait_for_timeout(4000); info = pg.evaluate(js_info)
        words = len(info["text"].split())
        why = None
        if status >= 400: why = f"HTTP {status}"
        elif words < 25: why = f"nearly blank ({words} words)"
        elif info["pw"] and words < 300: why = "login form"
        elif BAD.search(info["title"] + " " + info["h1"]): why = f"looks like a login, error or bot check ({(info['title'] or info['h1'])[:50]})"
        if why:
            b.close(); sys.exit(f"REFUSED {url}: {why}")
        m = pg.evaluate(PROBE)
        pg.wait_for_timeout(2500); m2 = pg.evaluate(PROBE)   # pop-ups and consent walls often arrive a moment late
        if m2["cover"] > m["cover"]: m.update(cover=m2["cover"], coverWhat=m2["coverWhat"], backdrop=m2["backdrop"])
        if m["chars"] < 60 and m["surface"] < 0.18:   # still loading or fading in: wait once more
            pg.wait_for_timeout(4000); m = pg.evaluate(PROBE)
        page_kind, reason = classify(m, pg.url)
        if page_kind == "blank":
            b.close(); sys.exit(f"REFUSED {url}: {reason}")
        fd, tmp = tempfile.mkstemp(suffix=".png"); os.close(fd)
        pg.screenshot(path=tmp); b.close()
    host = re.sub(r"[^a-zA-Z0-9._-]", "_", re.sub(r"^https?://", "", url))[:80]
    rel = f"live/{host}.jpg"; os.makedirs(os.path.join(LIB, "live"), exist_ok=True)
    Image.open(tmp).convert("RGB").resize((720, 450)).save(os.path.join(LIB, rel), quality=82); os.remove(tmp)
    ok = page_kind == "working_ui"
    with open(load_index(), "r+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try: idx = json.load(f)
        except json.JSONDecodeError: idx = []
        idx = [x for x in idx if x.get("img") != rel]
        idx.append({"id": "live_" + host, "lib": "app", "key": kind, "img": rel, "host": url, "ground": "white", "hue": "neutral",
                    "anchor_ok": ok, "page_kind": page_kind, "live": True, "url": url})
        f.seek(0); json.dump(idx, f, indent=0); f.truncate()
    print(f"SAVED {os.path.join(LIB, rel)}  ({url}, {kind})")
    print(f"PAGE KIND {page_kind}: {reason}")
    if not ok:
        print("NOT AN ANCHOR: this is not the product's working screen. Use it for tone at most, never as the structure model.\n"
              "  Try another URL (a public board, demo instance, shared view, docs screenshot of the app is NOT enough).")
    print("Your eye has the last word: if the screenshot is not what PAGE KIND says (a feed of posts IS a working screen; a\n"
          "  product mock-up inside a homepage is NOT), write both in ref_fit and go by what you see.")
    print("Read it with the Read tool, then answer in meta.json ref_fit (rule:ref-fit), yes or no with a few words each:\n"
          "  same_user:  would the brief's user use this product?\n"
          "  same_task:  is this screen doing the brief's primary task (or the same kind of task)?\n"
          "  same_data:  does it show the same kind of records (orders, bookings, notes, photos...) at a similar volume?\n"
          "  Anchor only if page_kind is working_ui and at least same_task and same_data are yes.")

if __name__ == "__main__":
    main()
