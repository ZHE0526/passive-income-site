#!/usr/bin/env python3
"""免寫程式本機設定後台（零外部套件，雙擊「開啟設定後台.bat」即可在瀏覽器操作）。

功能：
- 上架就緒檢查表
- 視覺化編輯 config.json（網站名稱、網址、信箱、AdSense、GA4、Search Console）
- 管理聯盟行銷連結（新增／刪除）
- 新增文章題目、填入 Gemini API Key 一鍵測試 AI 寫文
- 一鍵重新建置網站並匯出上架 ZIP 檔
"""
import html
import http.server
import json
import os
import pathlib
import socketserver
import subprocess
import sys
import urllib.parse
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent
CFG_PATH = ROOT / "config.json"
TOPICS_DIR = ROOT / "topics"
CONTENT_DIR = ROOT / "content"
PORT = 8765


def load_cfg():
    return json.loads(CFG_PATH.read_text(encoding="utf-8"))


def save_cfg(cfg):
    CFG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def count_articles():
    zh = len(list((CONTENT_DIR / "zh-TW").glob("*.md"))) if (CONTENT_DIR / "zh-TW").exists() else 0
    en = len(list((CONTENT_DIR / "en").glob("*.md"))) if (CONTENT_DIR / "en").exists() else 0
    return zh, en


def render_dashboard(msg=""):
    cfg = load_cfg()
    zh_cnt, en_cnt = count_articles()
    e = html.escape
    url_ok = "YOUR-GITHUB-NAME" not in cfg.get("site_url", "") and cfg.get("site_url", "").startswith("http")
    email_ok = "example.com" not in cfg.get("contact_email", "") and "@" in cfg.get("contact_email", "")
    ads_ok = bool(cfg.get("adsense_client", "").strip())
    aff_active = sum(1 for a in cfg.get("affiliates", []) if a.get("url", "").strip())

    def badge(ok, yes, no):
        cls = "ok" if ok else "warn"
        return f'<span class="badge {cls}">{"✅ " + yes if ok else "⚠️ " + no}</span>'

    aff_rows = []
    for idx, a in enumerate(cfg.get("affiliates", [])):
        aff_rows.append(
            f'<tr><td><code>{e(a.get("id",""))}</code></td>'
            f'<td><strong>{e(a.get("name",""))}</strong><br><small>{e(a.get("note",""))}</small></td>'
            f'<td>{e(",".join(a.get("langs",[])))}</td>'
            f'<td>{"✅ 已設連結" if a.get("url") else "未填連結（不會顯示）"}</td>'
            f'<td><form method="post" action="/del-aff" style="margin:0">'
            f'<input type="hidden" name="idx" value="{idx}">'
            f'<button class="btn-del" type="submit">刪除</button></form></td></tr>'
        )

    banner = f'<div class="toast">{e(msg)}</div>' if msg else ""
    zh_site = cfg["languages"]["zh-TW"]
    en_site = cfg["languages"]["en"]
    return f"""<!doctype html>
<html lang="zh-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>網站上架與自動化設定後台</title>
<style>
body{{margin:0;background:#f4f5f7;color:#181c20;font:15px/1.65 system-ui,"Noto Sans TC","Microsoft JhengHei",sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:24px 18px 60px}}
h1{{margin:0 0 6px;font-size:26px}}h2{{margin:0 0 12px;font-size:19px}}
.sub{{color:#5b6470;margin:0 0 20px}}
.toast{{background:#0f766e;color:#fff;padding:12px 16px;border-radius:10px;margin-bottom:18px;font-weight:600;white-space:pre-wrap}}
.card{{background:#fff;border:1px solid #e2e6ea;border-radius:14px;padding:20px 22px;margin-bottom:18px;box-shadow:0 2px 10px rgba(0,0,0,.03)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}}
label{{display:flex;flex-direction:column;gap:5px;font-weight:600;font-size:13.5px}}
input,select,textarea{{padding:9px 11px;border:1px solid #cfd6de;border-radius:8px;font:inherit}}
.btn{{background:#0f766e;color:#fff;border:none;padding:10px 18px;border-radius:9px;font-weight:700;cursor:pointer;font-size:14.5px;text-decoration:none;display:inline-block}}
.btn:hover{{background:#115e59}}.btn-alt{{background:#1d4ed8}}.btn-alt:hover{{background:#1e40af}}
.btn-del{{background:#fee2e2;color:#b91c1c;border:none;padding:5px 10px;border-radius:6px;cursor:pointer;font-weight:600}}
.checklist{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}}
.chk{{background:#f8fafc;border:1px solid #e2e8f0;padding:11px 13px;border-radius:10px}}
.badge{{display:inline-block;font-size:12.5px;font-weight:700;margin-top:4px}}.badge.ok{{color:#0f766e}}.badge.warn{{color:#b45309}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{border-bottom:1px solid #e5e7eb;padding:8px 10px;text-align:left}}
.actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}}
</style></head><body><div class="wrap">
<h1>🛠️ 好生活實驗室 — 免寫程式設定與上架後台</h1>
<p class="sub">所有變更只存在你的電腦上，設定完按「重新建置並打包上架 ZIP」即可直接上傳。</p>
{banner}

<div class="card">
  <h2>1. 上架就緒度檢查</h2>
  <div class="checklist">
    <div class="chk"><strong>起始文章數</strong><br>{badge(zh_cnt+en_cnt>=10, f"共 {zh_cnt+en_cnt} 篇（中 {zh_cnt} / 英 {en_cnt}）", f"僅 {zh_cnt+en_cnt} 篇")}</div>
    <div class="chk"><strong>網站正式網址</strong><br>{badge(url_ok, "已設定", "尚未改掉範例網址")}</div>
    <div class="chk"><strong>聯絡信箱（AdSense 必備）</strong><br>{badge(email_ok, "已設定", "請改成你的真實信箱")}</div>
    <div class="chk"><strong>Google AdSense</strong><br>{badge(ads_ok, "已啟用", "待網站上線後申請")}</div>
    <div class="chk"><strong>聯盟行銷連結</strong><br>{badge(aff_active>0, f"已啟用 {aff_active} 項", "尚未填入分潤連結")}</div>
  </div>
  <div class="actions">
    <form method="post" action="/package" style="margin:0"><button class="btn btn-alt" type="submit">📦 一鍵重建網站 ＋ 產生上架 ZIP 檔</button></form>
    <a class="btn" href="/preview" target="_blank">👀 預覽網站首頁</a>
  </div>
</div>

<form class="card" method="post" action="/save-config">
  <h2>2. 網站基本設定與變現代碼</h2>
  <div class="grid">
    <label>正式網址（GitHub Pages 或自訂網域）<input name="site_url" value="{e(cfg.get('site_url',''))}"></label>
    <label>自訂網域（選填，如 myhomelab.com）<input name="custom_domain" value="{e(cfg.get('custom_domain',''))}" placeholder="留空即可"></label>
    <label>聯絡信箱（隱私權與聯絡頁顯示）<input name="contact_email" value="{e(cfg.get('contact_email',''))}"></label>
    <label>AI 模型名稱<input name="gemini_model" value="{e(cfg.get('gemini_model','gemini-3.8-flash'))}"></label>
    <label>繁中站名<input name="zh_name" value="{e(zh_site.get('site_name',''))}"></label>
    <label>英文站名<input name="en_name" value="{e(en_site.get('site_name',''))}"></label>
    <label>繁中主題（AI 寫作方向）<input name="zh_niche" value="{e(zh_site.get('niche',''))}"></label>
    <label>英文主題（AI 寫作方向）<input name="en_niche" value="{e(en_site.get('niche',''))}"></label>
    <label>Google AdSense 發布商 ID（選填）<input name="adsense_client" value="{e(cfg.get('adsense_client',''))}" placeholder="ca-pub-xxxxxxxxxxxxxxxx"></label>
    <label>Google Search Console 驗證碼（選填）<input name="google_site_verification" value="{e(cfg.get('google_site_verification',''))}"></label>
    <label>Google Analytics GA4 ID（選填）<input name="ga4_id" value="{e(cfg.get('ga4_id',''))}" placeholder="G-XXXXXXXXXX"></label>
    <label>每次排程寫幾篇（每語系）<input type="number" min="1" max="5" name="articles_per_run" value="{cfg.get('articles_per_run',1)}"></label>
  </div>
  <div class="actions"><button class="btn" type="submit">💾 儲存設定並重建網站</button></div>
</form>

<div class="card">
  <h2>3. 聯盟行銷商品管理（蝦皮 / momo / 聯盟網 / Amazon）</h2>
  <table><thead><tr><th>代號</th><th>名稱與說明</th><th>語系</th><th>狀態</th><th></th></tr></thead>
  <tbody>{''.join(aff_rows)}</tbody></table>
  <form method="post" action="/add-aff" style="margin-top:16px">
    <div class="grid">
      <label>代號（英文與減號）<input name="id" required placeholder="例如 dyson-v12"></label>
      <label>顯示名稱<input name="name" required placeholder="例如 Dyson V12 無線吸塵器"></label>
      <label>分潤推廣連結（https://...）<input name="url" required placeholder="https://..."></label>
      <label>簡短推薦理由<input name="note" placeholder="適合小坪數與寵物家庭"></label>
      <label>語系<select name="lang"><option value="zh-TW">繁體中文 (zh-TW)</option><option value="en">英文 (en)</option></select></label>
    </div>
    <div class="actions"><button class="btn" type="submit">➕ 新增聯盟商品</button></div>
  </form>
</div>

<div class="card">
  <h2>4. 新增待寫題目 ／ 立即用 AI 寫一篇測試</h2>
  <form method="post" action="/add-topic" style="margin-bottom:18px">
    <div class="grid">
      <label>語系<select name="lang"><option value="zh-TW">繁體中文</option><option value="en">英文</option></select></label>
      <label>新文章題目（像真人在 Google 搜尋的問句）<input name="topic" required placeholder="例如：租屋族小冰箱推薦與省電技巧"></label>
    </div>
    <div class="actions"><button class="btn" type="submit">📝 加入題目清單</button></div>
  </form>
  <form method="post" action="/run-ai">
    <div class="grid">
      <label>Gemini API Key（免費申請：aistudio.google.com/apikey）<input type="password" name="api_key" required placeholder="貼上 AIza..."></label>
      <label>生成語系<select name="lang"><option value="zh-TW">繁體中文 1 篇</option><option value="en">英文 1 篇</option></select></label>
    </div>
    <div class="actions"><button class="btn btn-alt" type="submit">🤖 立即測試 AI 寫 1 篇文章</button></div>
  </form>
</div>
</div></body></html>"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_html(self, content, status=200):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_form(self):
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n).decode("utf-8", "ignore")
        return {k: v[0].strip() for k, v in urllib.parse.parse_qs(raw, keep_blank_values=True).items()}

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            self.send_html(render_dashboard())
        elif self.path == "/preview":
            import build
            os.environ["SITE_URL"] = f"http://localhost:{PORT}/site"
            build.build()
            os.environ.pop("SITE_URL", None)
            self.send_response(302)
            self.send_header("Location", "/site/zh-TW/")
            self.end_headers()
        elif self.path.startswith("/site/"):
            rel = urllib.parse.unquote(self.path[len("/site/"):]).lstrip("/")
            target = (ROOT / "dist" / rel).resolve()
            if target.is_dir():
                target = target / "index.html"
            if str(target).startswith(str((ROOT / "dist").resolve())) and target.exists():
                ctype = self.guess_type(str(target))
                data = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_html("<h1>404</h1>", 404)
        else:
            self.send_html("<h1>Not found</h1>", 404)

    def do_POST(self):
        form = self.read_form()
        cfg = load_cfg()
        if self.path == "/save-config":
            for k in ("site_url", "custom_domain", "contact_email", "gemini_model",
                      "adsense_client", "google_site_verification", "ga4_id"):
                cfg[k] = form.get(k, "")
            cfg["articles_per_run"] = max(1, min(5, int(form.get("articles_per_run", "1") or "1")))
            cfg["languages"]["zh-TW"]["site_name"] = form.get("zh_name", cfg["languages"]["zh-TW"]["site_name"])
            cfg["languages"]["en"]["site_name"] = form.get("en_name", cfg["languages"]["en"]["site_name"])
            cfg["languages"]["zh-TW"]["niche"] = form.get("zh_niche", cfg["languages"]["zh-TW"]["niche"])
            cfg["languages"]["en"]["niche"] = form.get("en_niche", cfg["languages"]["en"]["niche"])
            save_cfg(cfg)
            import build
            build.build()
            self.send_html(render_dashboard("✅ 設定已儲存並完成網站建置！"))
        elif self.path == "/add-aff":
            cfg.setdefault("affiliates", []).append({
                "id": form.get("id", "item"), "name": form.get("name", ""),
                "url": form.get("url", ""), "note": form.get("note", ""),
                "langs": [form.get("lang", "zh-TW")],
            })
            save_cfg(cfg)
            self.send_html(render_dashboard("✅ 已新增聯盟商品！"))
        elif self.path == "/del-aff":
            idx = int(form.get("idx", "-1"))
            if 0 <= idx < len(cfg.get("affiliates", [])):
                cfg["affiliates"].pop(idx)
                save_cfg(cfg)
            self.send_html(render_dashboard("🗑️ 已刪除該聯盟商品。"))
        elif self.path == "/add-topic":
            lang = form.get("lang", "zh-TW")
            topic = form.get("topic", "")
            if topic:
                with open(TOPICS_DIR / f"{lang}.txt", "a", encoding="utf-8") as f:
                    f.write("\n" + topic + "\n")
            self.send_html(render_dashboard(f"✅ 已新增題目到 topics/{lang}.txt！"))
        elif self.path == "/package":
            import package
            d_zip, f_zip = package.package_all()
            self.send_html(render_dashboard(
                f"🎉 打包完成！檔案在 release/ 資料夾：\n"
                f"1) 30 秒直接上架包：{d_zip.name}\n"
                f"2) 完整自動化專案包：{f_zip.name}"
            ))
        elif self.path == "/run-ai":
            env = os.environ.copy()
            env["GEMINI_API_KEY"] = form.get("api_key", "")
            lang = form.get("lang", "zh-TW")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "generate.py"), "--count", "1", "--lang", lang],
                cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=300
            )
            import build
            build.build()
            out = (proc.stdout + "\n" + proc.stderr).strip()
            self.send_html(render_dashboard(out or "執行完成"))
        else:
            self.send_html("Not found", 404)


if __name__ == "__main__":
    print(f"🚀 設定後台已啟動：http://localhost:{PORT}（關閉此視窗即停止）")
    webbrowser.open(f"http://localhost:{PORT}")
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        httpd.serve_forever()
