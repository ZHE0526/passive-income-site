#!/usr/bin/env python3
"""AI 自動寫文章（純 Python 標準函式庫，支援分類自動歸檔與自動補題）。

用法：
  python generate.py                # 每個語言各寫 articles_per_run 篇
  python generate.py --count 3      # 每個語言各寫 3 篇
  python generate.py --lang en      # 只寫英文
需要環境變數 GEMINI_API_KEY（免費申請：https://aistudio.google.com/apikey）
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
TOPICS = ROOT / "topics"
CONTENT = ROOT / "content"

LANG_RULES = {
    "zh-TW": "全文使用台灣繁體中文與台灣慣用語（例如：網路、軟體、品質、影片），金額以新台幣表示。字數約 1800–2600 字。",
    "en": "Write in natural, practical American English. Length about 1100-1700 words.",
    "id": "Tulis seluruh artikel dalam Bahasa Indonesia yang alami, ramah, dan praktis (cocok untuk pembaca di Indonesia). Gunakan istilah lokal yang wajar (mis. listrik VA/watt, kos/apartemen, Rupiah bila memberi rentang umum). Panjang sekitar 1100–1600 kata.",
    "th": "เขียนบทความทั้งหมดเป็นภาษาไทยที่เป็นธรรมชาติ อ่านง่าย และใช้งานได้จริง (เหมาะสำหรับผู้อ่านในประเทศไทย เช่น คอนโด ฝุ่น PM2.5 อากาศร้อนชื้น หน่วยตารางเมตรและบาทเมื่อกล่าวถึงช่วงราคาทั่วไป) ความยาวประมาณ 1500–2200 คำ",
    "vi": "Viết toàn bộ bài viết bằng tiếng Việt tự nhiên, thực tế và dễ hiểu (phù hợp với người đọc ở Việt Nam, đặc biệt căn hộ chung cư, bụi mịn PM2.5, đơn vị m² và VNĐ khi nêu khoảng giá tham khảo). Độ dài khoảng 1200–1800 từ.",
}


def load_cfg():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


FALLBACK_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
]


def call_gemini(cfg, prompt, temperature=0.7):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        sys.exit("❌ 找不到 GEMINI_API_KEY。請到 https://aistudio.google.com/apikey 免費申請後設定。")
    primary = cfg.get("gemini_model", "gemini-3.8-flash")
    models = [primary] + [m for m in FALLBACK_MODELS if m != primary]
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature},
    }).encode("utf-8")
    last_err = None
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json", "x-goog-api-key": key})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    data = json.load(r)
                parts = data["candidates"][0]["content"]["parts"]
                if model != primary:
                    print(f"  🔄 已自動改用備援模型 {model} 完成生成")
                return "".join(p.get("text", "") for p in parts)
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "ignore")
                last_err = f"{model} HTTP {e.code}: {msg[:300]}"
                if e.code in (429, 500, 502, 503, 504):
                    if attempt < 2:
                        wait = 15 * (attempt + 1)
                        print(f"  ⏳ {model} 忙碌（{e.code}），{wait} 秒後重試…")
                        time.sleep(wait)
                        continue
                    print(f"  ⚠️ {model} 持續忙碌（{e.code}），切換下一個備援模型…")
                    break
                if e.code == 404:
                    print(f"  ⚠️ {model} 不可用（404），切換下一個備援模型…")
                    break
                raise RuntimeError(f"Gemini API 錯誤 {last_err}")
            except (urllib.error.URLError, TimeoutError, KeyError, IndexError) as e:
                last_err = f"{model}: {e}"
                if attempt < 2:
                    time.sleep(10)
                    continue
                print(f"  ⚠️ {model} 連線異常，切換下一個備援模型…")
                break
    raise RuntimeError(f"所有 Gemini 模型皆失敗：{last_err}")


def read_lines(path):
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.strip().startswith("#")]


def sync_open_draft_topics():
    """把未合併 draft PR 已用的主題併入本機 done 清單，避免隔天重複選題。

    本 repo 為公開 repo，可用未驗證 GitHub API 讀取；失敗時靜默跳過，
    不影響正常生成（最差情況是回到舊行為）。
    """
    repo = os.environ.get("GITHUB_REPOSITORY", "ZHE0526/passive-income-site")
    try:
        # 優先用 git ls-remote 列 draft 分支（公開 repo 免驗證、不吃 API 限額）
        branches = []
        try:
            import subprocess
            out = subprocess.run(
                ["git", "ls-remote", "--heads",
                 f"https://github.com/{repo}.git", "draft/*"],
                capture_output=True, text=True, timeout=30)
            branches = [l.split("refs/heads/")[1].strip()
                        for l in out.stdout.splitlines() if "refs/heads/" in l]
        except Exception:
            branches = []
        if not branches:
            headers = {"Accept": "application/vnd.github+json",
                       "User-Agent": "betterhomelab-generator"}
            token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
            if token:
                headers["Authorization"] = f"Bearer {token}"
            req = urllib.request.Request(
                f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=50",
                headers=headers)
            with urllib.request.urlopen(req, timeout=20) as r:
                prs = json.loads(r.read().decode("utf-8"))
            branches = [p["head"]["ref"] for p in prs
                        if p.get("head", {}).get("ref", "").startswith("draft/")]
        for br in branches:
            for done_path in sorted(TOPICS.glob("*.done.txt")):
                url = (f"https://raw.githubusercontent.com/{repo}/{br}"
                       f"/topics/{done_path.name}")
                try:
                    with urllib.request.urlopen(url, timeout=20) as r:
                        remote = r.read().decode("utf-8", "ignore").splitlines()
                except Exception:
                    continue
                local = read_lines(done_path)
                add = [l.strip() for l in remote
                       if l.strip() and l.strip() not in local]
                if add:
                    with open(done_path, "a", encoding="utf-8") as f:
                        f.write("\n".join(add) + "\n")
                    print(f"  🔁 {br} {done_path.name}: 同步 {len(add)} 個已用主題")
    except Exception as exc:
        print(f"  ⚠️ 同步未合併草稿主題失敗（略過）：{exc}")


def next_topic(lang):
    done = set(read_lines(TOPICS / f"{lang}.done.txt"))
    for t in read_lines(TOPICS / f"{lang}.txt"):
        if t not in done:
            return t
    return None


def refill_topics(cfg, lang):
    """題目用完時，請 AI 自動想 30 個新的長尾關鍵字題目。"""
    L = cfg["languages"][lang]
    existing = read_lines(TOPICS / f"{lang}.txt")
    print(f"  💡 [{lang}] 題目用完了，AI 正在發想新題目…")
    prompt = f"""You are an SEO content strategist.
Niche: {L['niche']}
Audience: {L['audience']}
Suggest 30 NEW long-tail article topics, phrased like real search queries people type into Google,
that a genuinely helpful blog could rank for. Mix how-to guides, comparisons, "best X for Y",
checklists and problem-solving topics. Prefer evergreen topics with buying intent where natural.
Do NOT repeat or closely paraphrase any of these existing topics:
{chr(10).join(existing[-300:])}
Language rule: {LANG_RULES.get(lang, '')}
Output ONLY the topics, one per line, no numbering, no quotes, no extra text."""
    text = call_gemini(cfg, prompt, 0.9)
    seen = set(existing)
    new = []
    for l in text.splitlines():
        t = re.sub(r"^[\s\-\*\d\.\)、]+", "", l).strip().strip('"「」')
        if 4 <= len(t) <= 120 and t not in seen:
            seen.add(t)
            new.append(t)
    TOPICS.mkdir(exist_ok=True)
    with open(TOPICS / f"{lang}.txt", "a", encoding="utf-8") as f:
        f.write("\n" + "\n".join(new) + "\n")
    print(f"  ✅ 新增 {len(new)} 個題目")


def slugify(s, fallback):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:70].strip("-")
    return s or "p-" + hashlib.sha1(fallback.encode("utf-8")).hexdigest()[:10]


def write_article(cfg, lang, topic):
    L = cfg["languages"][lang]
    cats = list(cfg.get("categories", {"organization": {}}).keys())
    affs = [a for a in cfg.get("affiliates", [])
            if a.get("url") and lang in a.get("langs", [lang])]
    aff_txt = "\n".join(f"- [[aff:{a['id']}]] = {a['name']} ({a.get('note', '')})" for a in affs) \
        or "(none — do not use any [[aff:...]] markers)"
    year = datetime.date.today().year
    prompt = f"""You are an experienced, honest writer for the website "{L['site_name']}".
Niche: {L['niche']}. Audience: {L['audience']}. Current year: {year}.

Write a genuinely helpful, original article for this search topic: "{topic}"

Requirements:
- Language: {LANG_RULES.get(lang, '')}
- First 2-3 sentences must directly answer the reader's search intent.
- Use ## and ### headings, short paragraphs, bullet lists, and at least one Markdown table or checklist.
- Be concrete and practical: specific steps, criteria, common mistakes, who it is / isn't for.
- No filler or clichés. No "In conclusion". Write like a real expert talking to a friend.
- NEVER invent statistics, studies, exact prices, quotes, brand claims or product specs.
  If something varies, say so and tell readers what to check.
- NEVER claim first-hand hands-on testing (never write "實測", "親測", "經過實測", "we tested", "saya coba langsung", etc.). Frame advice as structured buying criteria and practical guides.
- No medical, legal or financial advice beyond general information.
- End with a "## FAQ" section (3-5 questions as ### headings with concise answers).
- Affiliate products you MAY mention ONLY if truly relevant (max 3 markers total).
  To recommend one, put its marker alone on its own line, exactly as shown:
{aff_txt}

Output format (exactly):
SLUG: english-url-slug-of-3-to-7-words
CATEGORY: one of {', '.join(cats)}
TITLE: compelling SEO title, under 60 characters
DESCRIPTION: meta description, under 155 characters
---
(article body in Markdown; do NOT repeat the title as an H1)"""
    text = call_gemini(cfg, prompt).strip()
    text = re.sub(r"^```[a-zA-Z]*\n", "", text)
    text = re.sub(r"\n```\s*$", "", text)
    head, sep, body = text.partition("\n---")
    # 最低長度與結構驗證：攔截生成截斷（例如只剩 FAQ 的半成品）
    if not sep or len(body) < 2500 or body.count("\n## ") < 4:
        print(f"  ⚠️ AI 回應過短或結構不完整（{len(body)} 字），略過：{topic}")
        return None
    meta = {}
    for l in head.splitlines():
        k, _, v = l.partition(":")
        meta[k.strip().upper()] = v.strip()
    body = body.lstrip("-").strip()
    body = re.sub(r"^#\s+.*\n", "", body)

    cat = meta.get("CATEGORY", "").strip().lower()
    if cat not in cats:
        cat = cats[0]

    d = CONTENT / lang
    d.mkdir(parents=True, exist_ok=True)
    slug = base = slugify(meta.get("SLUG", ""), topic)
    n = 2
    while (d / f"{slug}.md").exists():
        slug = f"{base}-{n}"
        n += 1
    fm = {
        "title": meta.get("TITLE") or topic,
        "description": meta.get("DESCRIPTION", ""),
        "date": datetime.date.today().isoformat(),
        "category": cat,
        "topic": topic,
    }
    front = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in fm.items())
    (d / f"{slug}.md").write_text(f"---\n{front}\n---\n\n{body}\n", encoding="utf-8")
    with open(TOPICS / f"{lang}.done.txt", "a", encoding="utf-8") as f:
        f.write(topic + "\n")
    print(f"  📝 [{lang}] [{cat}] {fm['title']}  →  content/{lang}/{slug}.md")
    return slug


def main():
    cfg = load_cfg()
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=cfg.get("articles_per_run", 1))
    ap.add_argument("--lang", choices=list(cfg["languages"]), default=None)
    args = ap.parse_args()
    langs = [args.lang] if args.lang else list(cfg["languages"])
    sync_open_draft_topics()
    created = 0
    for lang in langs:
        for _ in range(args.count):
            try:
                topic = next_topic(lang)
                if topic is None:
                    refill_topics(cfg, lang)
                    topic = next_topic(lang)
                if topic is None:
                    print(f"  ⚠️ [{lang}] 沒有可用題目")
                    break
                print(f"✍️  [{lang}] 撰寫中：{topic}")
                if write_article(cfg, lang, topic):
                    created += 1
            except Exception as exc:
                print(f"  ⚠️ [{lang}] 本篇失敗已略過，繼續其他語系：{exc}")
            time.sleep(5)
    print(f"✅ 本次共成功生成 {created} 篇草稿")
    if created == 0:
        sys.exit("❌ 本次未能生成任何文章")


if __name__ == "__main__":
    main()
