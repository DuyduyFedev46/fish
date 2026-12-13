#!/usr/bin/env python3
"""
QA lần 2 lô logo thật + màu Shop (LOGO-AC1..AC6, COLOR-AC1..AC6) — kiểm độc lập bằng trình duyệt thật.

Chạy:  python3 frontend/e2e/logo_qa2.py --out <thư mục bản build mock Shop> [--shots <thư mục ảnh>] [--part logo|color|shots|all]
Bản build mock = `NEXT_PUBLIC_USE_MOCK=1 NEXT_PUBLIC_SITE_URL=<url> npm run build` rồi copy `frontend/out`.
Phục vụ tĩnh trên cổng riêng 3310. Chỉ dùng dữ liệu giả. Không sửa code sản phẩm.
"""
import argparse
import http.server
import json
import os
import re
import threading
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = 3310
PAGES = ["/", "/shop/", "/about/", "/blog/", "/shop/cart/", "/shop/checkout/", "/shop/orders/"]
VIEWPORTS = {"1280": {"width": 1280, "height": 800}, "360": {"width": 360, "height": 800}}
CART_KEY = "cangcaloc_cart_v1"
CART_LINE = {"item_code": "CA-THU-KHUC", "name": "Cá thu cắt khúc", "unit": "kg", "price": 165000, "qty": 1}


def make_handler(root: str):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=root, **k)

        def log_message(self, *a):
            pass

        def do_GET(self):
            p = urllib.parse.urlparse(self.path).path
            t = os.path.join(root, p.lstrip("/"))
            if os.path.isfile(t) or os.path.isfile(os.path.join(t, "index.html")) or os.path.isfile(t + ".html"):
                return super().do_GET()
            b = Path(root, "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    return H


class Srv(http.server.ThreadingHTTPServer):
    request_queue_size = 512
    daemon_threads = True


def serve(root):
    srv = Srv(("127.0.0.1", PORT), make_handler(root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


BASE = f"http://127.0.0.1:{PORT}"

# Chế độ lỗi cho /brand/*
def fault_abort(route):
    route.abort("failed")


def fault_404(route):
    route.fulfill(status=404, content_type="text/html", body="<h1>nope</h1>")


def fault_500(route):
    route.fulfill(status=500, content_type="image/png", body=b"")


def fault_garbage(route):
    route.fulfill(status=200, content_type="image/png", body=b"not-a-png-at-all")


def fault_late_abort(route):
    time.sleep(0.8)  # trễ rồi mới lỗi: lỗi đến sau hydrate
    route.abort("failed")


def fault_slow_ok(route):
    time.sleep(1.5)
    route.continue_()


MODES = {"abort": fault_abort, "http404": fault_404, "http500": fault_500, "garbage200": fault_garbage,
         "late_abort": fault_late_abort}

JS_BRAND_STATE = """() => {
  const imgs=[...document.querySelectorAll('img[src*="/brand/"]')];
  const broken=imgs.filter(i=>i.complete && i.naturalWidth===0).length;
  const headerText=document.body.innerText.includes('Cá Về');
  return {imgs:imgs.length, broken, headerText, hscroll: document.documentElement.scrollWidth>document.documentElement.clientWidth+1};
}"""


def part_logo(pw, out):
    res = {"fault": [], "normal": {}, "slow": [], "reload": []}
    browser = pw.chromium.launch()
    # 1. Mỗi chế độ lỗi × trang × cỡ × N lượt (ngữ cảnh mới mỗi lượt = cache lạnh)
    N = 6
    for mode, handler in MODES.items():
        for vp_name, vp in VIEWPORTS.items():
            for path in PAGES:
                bad, jserr, total, notext = 0, 0, 0, 0
                worst = 0
                for i in range(N):
                    ctx = browser.new_context(viewport=vp)
                    page = ctx.new_page()
                    errs = []
                    page.on("pageerror", lambda e: errs.append(str(e)))
                    page.route("**/brand/**", handler)
                    if "cart" in path or "checkout" in path:
                        page.add_init_script(f"localStorage.setItem('{CART_KEY}', JSON.stringify([{json.dumps(CART_LINE)}]))")
                    page.goto(BASE + path)
                    page.wait_for_timeout(1800 if mode == "late_abort" else 1200)
                    st = page.evaluate(JS_BRAND_STATE)
                    total += 1
                    # "lỗi" = còn thẻ <img> /brand/ vỡ hoặc còn thẻ img (đáng ra phải gỡ khi ảnh lỗi)
                    if st["imgs"] > 0:
                        bad += 1
                        worst = max(worst, st["imgs"])
                    if not st["headerText"]:
                        notext += 1
                    jserr += len(errs)
                    ctx.close()
                res["fault"].append({"mode": mode, "vp": vp_name, "path": path, "runs": total, "left_img": bad,
                                     "max_imgs": worst, "no_text": notext, "js_errors": jserr})
    # 2. Đường thuận: cỡ ảnh đầu trang, width/height, external
    for vp_name, vp in VIEWPORTS.items():
        for path in ["/", "/shop/", "/about/"]:
            ctx = browser.new_context(viewport=vp)
            page = ctx.new_page()
            reqs, ext = [], []
            errs = []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

            def on_resp(r, reqs=reqs):
                if "/brand/" in r.url:
                    try:
                        body = r.body()
                    except Exception:
                        body = b""
                    reqs.append({"url": r.url.replace(BASE, ""), "status": r.status, "bytes": len(body)})

            page.on("response", on_resp)
            page.on("request", lambda r, ext=ext: ext.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith("data:") else None)
            page.goto(BASE + path)
            page.wait_for_load_state("networkidle")
            info = page.evaluate("""()=>[...document.querySelectorAll('img[src*="/brand/"]')].map(i=>({src:i.getAttribute('src'),w:i.getAttribute('width'),h:i.getAttribute('height'),nat:i.naturalWidth,client:i.clientWidth,visible:i.getBoundingClientRect().width>0, ratio:(i.naturalWidth/i.naturalHeight)}))""")
            res["normal"][f"{vp_name}{path}"] = {"requests": reqs, "imgs": info, "external": ext, "console_errors": errs,
                                               "total_brand_bytes": sum(r["bytes"] for r in reqs)}
            ctx.close()
    # 3. Mạng chậm (ảnh mất 1,5 s) — không giật bố cục (CLS) và không vỡ
    for vp_name, vp in VIEWPORTS.items():
        ctx = browser.new_context(viewport=vp)
        page = ctx.new_page()
        page.route("**/brand/**", fault_slow_ok)
        page.add_init_script("""window.__cls=0;new PerformanceObserver(l=>{for(const e of l.getEntries()){if(!e.hadRecentInput)window.__cls+=e.value}}).observe({type:'layout-shift',buffered:true});""")
        page.goto(BASE + "/")
        page.wait_for_timeout(300)
        mid = page.evaluate(JS_BRAND_STATE)
        page.wait_for_timeout(2500)
        after = page.evaluate(JS_BRAND_STATE)
        cls = page.evaluate("window.__cls")
        res["slow"].append({"vp": vp_name, "mid": mid, "after": after, "cls": cls})
        ctx.close()
    # 4. Tải lại nhiều lần trong cùng một phiên, chặn rồi bỏ chặn
    for vp_name, vp in VIEWPORTS.items():
        ctx = browser.new_context(viewport=vp)
        page = ctx.new_page()
        page.route("**/brand/**", fault_abort)
        left = 0
        for i in range(15):
            page.goto(BASE + "/", wait_until="load")
            page.wait_for_timeout(500)
            if page.evaluate(JS_BRAND_STATE)["imgs"] > 0:
                left += 1
        page.unroute("**/brand/**")
        page.goto(BASE + "/")  # bỏ chặn: ảnh phải quay lại
        page.wait_for_timeout(800)
        back = page.evaluate(JS_BRAND_STATE)
        # điều hướng client (không tải lại): / -> /shop/ -> /about/ trong khi chặn
        page.route("**/brand/**", fault_abort)
        page.goto(BASE + "/shop/")
        page.wait_for_timeout(500)
        page.evaluate("document.querySelector('a[href=\"/about/\"]')?.click()")
        page.wait_for_timeout(800)
        spa = page.evaluate(JS_BRAND_STATE)
        res["reload"].append({"vp": vp_name, "reload_runs": 15, "left_img": left, "after_unblock": back, "spa_nav_blocked": spa})
        ctx.close()
    browser.close()
    return res


JS_CONTRAST = r"""() => {
  function parse(c){const m=c.match(/rgba?\(([^)]+)\)/);if(!m)return null;const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1};}
  function lum(c){const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b)}
  function ratio(a,b){const A=lum(a),B=lum(b);return (Math.max(A,B)+0.05)/(Math.min(A,B)+0.05)}
  function over(top,bot){const a=top.a;return {r:top.r*a+bot.r*(1-a),g:top.g*a+bot.g*(1-a),b:top.b*a+bot.b*(1-a),a:1}}
  function bgOf(el){
    // gộp lớp nền từ phần tử lên tổ tiên; gặp ảnh/gradient thì trả null (không đo bằng computed style thuần)
    const layers=[];let n=el;
    while(n&&n.nodeType===1){const cs=getComputedStyle(n);
      if(cs.backgroundImage&&cs.backgroundImage!=='none')return {gradient:cs.backgroundImage.slice(0,80)};
      const c=parse(cs.backgroundColor);if(c&&c.a>0){layers.push(c);if(c.a>=1)break}
      n=n.parentElement}
    let base={r:255,g:255,b:255,a:1};
    for(let i=layers.length-1;i>=0;i--)base=over(layers[i],base);
    return base}
  const out=[];const seen=new Set();
  const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  let t;
  while(t=w.nextNode()){
    const txt=t.textContent.trim();if(!txt)continue;
    const el=t.parentElement;if(!el)continue;
    const r=el.getBoundingClientRect();if(r.width<2||r.height<2)continue;
    const cs=getComputedStyle(el);if(cs.visibility==='hidden'||cs.display==='none'||parseFloat(cs.opacity)===0)continue;
    const fg=parse(cs.color);const bg=bgOf(el);
    if(!fg)continue;
    if(bg.gradient){const k='G|'+cs.color+'|'+bg.gradient;if(!seen.has(k)){seen.add(k);out.push({kind:'gradient',text:txt.slice(0,30),fg:cs.color,bg:bg.gradient,tag:el.tagName,cls:el.className&&el.className.toString().slice(0,40)})}continue}
    const f2=fg.a<1?over(fg,bg):fg;
    const rt=ratio(f2,bg);
    const px=parseFloat(cs.fontSize);const bold=parseInt(cs.fontWeight)>=700;
    const large=px>=24||(px>=18.66&&bold);
    const key=cs.color+'|'+JSON.stringify(bg)+'|'+px;
    if(seen.has(key))continue;seen.add(key);
    const hex=c=>'#'+[c.r,c.g,c.b].map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');
    out.push({kind:'solid',text:txt.slice(0,30),fg:hex(f2),bg:hex(bg),ratio:Math.round(rt*100)/100,px,large,need:large?3:4.5,pass:rt>=(large?3:4.5),tag:el.tagName,cls:el.className&&el.className.toString().slice(0,40)});
  }
  return out}"""

JS_CONTROLS = r"""() => {
  function parse(c){const m=c.match(/rgba?\(([^)]+)\)/);if(!m)return null;const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1};}
  function lum(c){const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b)}
  function ratio(a,b){const A=lum(a),B=lum(b);return (Math.max(A,B)+0.05)/(Math.min(A,B)+0.05)}
  const r=[];const root=getComputedStyle(document.documentElement);
  for(const n of ['--accent','--accent-hover','--accent-text','--accent-soft','--focus','--brand-deep','--brand-deep-hover','--brand-mid','--on-brand-muted','--surface-tint','--accent-border','--canvas','--surface','--good','--warn','--crit'])r.push([n,root.getPropertyValue(n).trim()]);
  return r}"""


def part_color(pw, out, shots):
    browser = pw.chromium.launch()
    res = {"tokens": None, "pages": {}}
    for vp_name, vp in VIEWPORTS.items():
        for path in PAGES + ["/shop/item/?code=CA-THU-KHUC"]:
            ctx = browser.new_context(viewport=vp)
            page = ctx.new_page()
            page.add_init_script(f"localStorage.setItem('{CART_KEY}', JSON.stringify([{json.dumps(CART_LINE)}]))")
            page.goto(BASE + path)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(600)
            rows = page.evaluate(JS_CONTRAST)
            if res["tokens"] is None:
                res["tokens"] = page.evaluate(JS_CONTROLS)
            res["pages"][f"{vp_name}{path}"] = rows
            ctx.close()
    # Phần tử cụ thể: nút chính, liên kết accent, viền focus — đo ngẫu nhiên từ computed style
    ctx = browser.new_context(viewport=VIEWPORTS["1280"])
    page = ctx.new_page()
    page.goto(BASE + "/shop/")
    page.wait_for_load_state("networkidle")
    page.keyboard.press("Tab")
    focus = page.evaluate("""()=>{const e=document.activeElement;const cs=getComputedStyle(e);return {tag:e.tagName,outline:cs.outlineColor+' '+cs.outlineStyle+' '+cs.outlineWidth,boxShadow:cs.boxShadow}}""")
    res["focus_probe"] = focus
    ctx.close()
    browser.close()
    return res


def part_shots(pw, out, shots):
    shots.mkdir(parents=True, exist_ok=True)
    browser = pw.chromium.launch()
    errs_all = {}
    for vp_name, vp in VIEWPORTS.items():
        for path in PAGES + ["/shop/item/?code=CA-THU-KHUC"]:
            ctx = browser.new_context(viewport=vp)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.add_init_script(f"localStorage.setItem('{CART_KEY}', JSON.stringify([{json.dumps(CART_LINE)}]))")
            page.goto(BASE + path)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(700)
            slug = re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") or "home"
            page.screenshot(path=str(shots / f"{vp_name}-{slug}-top.png"))
            page.screenshot(path=str(shots / f"{vp_name}-{slug}-full.png"), full_page=True)
            # đầu trang dính
            page.evaluate("window.scrollTo(0, 900)")
            page.wait_for_timeout(500)
            page.screenshot(path=str(shots / f"{vp_name}-{slug}-sticky.png"))
            errs_all[f"{vp_name}{path}"] = {"errors": errs, "hscroll": page.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth+1")}
            ctx.close()
    # tra đơn chi tiết (mock)
    for vp_name, vp in VIEWPORTS.items():
        ctx = browser.new_context(viewport=vp)
        page = ctx.new_page()
        page.goto(BASE + "/shop/orders/")
        page.wait_for_load_state("networkidle")
        try:
            inputs = page.locator("input")
            n = inputs.count()
            texts = [inputs.nth(i).get_attribute("name") or inputs.nth(i).get_attribute("id") for i in range(n)]
            errs_all[f"{vp_name}/orders-inputs"] = texts
        except Exception as e:  # noqa: BLE001
            errs_all[f"{vp_name}/orders-inputs"] = str(e)
        ctx.close()
    browser.close()
    return errs_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots", default="frontend/e2e/shots/logo-qa2")
    ap.add_argument("--part", default="all")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    serve(a.out)
    shots = Path(a.shots)
    result = {}
    with sync_playwright() as pw:
        if a.part in ("logo", "all"):
            result["logo"] = part_logo(pw, a.out)
        if a.part in ("color", "all"):
            result["color"] = part_color(pw, a.out, shots)
        if a.part in ("shots", "all"):
            result["shots"] = part_shots(pw, a.out, shots)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    if a.json:
        Path(a.json).write_text(text)
    print(text if not a.json else f"ghi {a.json} ({len(text)} byte)")


if __name__ == "__main__":
    main()
