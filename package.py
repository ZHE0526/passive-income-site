#!/usr/bin/env python3
"""打包成兩個即用上架 ZIP 檔案（輸出到 release/）：

1. release/website-deploy-only.zip
   - 已建置好的靜態網站（含 PWA、工具、12 篇文章、合規五頁），使用通用根路徑。
   - 直接拖曳到 Netlify Drop (https://app.netlify.com/drop) 或 Cloudflare Pages，30 秒公開上架！

2. release/passive-income-site-full.zip
   - 完整原始專案（含每日自動 AI 發文排程 .github/workflows/daily.yml、免寫程式設定後台 admin.py、全部文章與工具）。
   - 上傳到 GitHub 即可啟動每天自動寫文＋自動部署。
"""
import os
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
RELEASE = ROOT / "release"
DIST = ROOT / "dist"


def zip_dir(src_dir, out_zip, skip_parts=()):
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(src_dir.rglob("*")):
            if p.is_dir():
                continue
            rel = p.relative_to(src_dir)
            if any(part in skip_parts for part in rel.parts):
                continue
            zf.write(p, rel.as_posix())
    return out_zip


def package_all():
    import build

    # 1. Build universal root-relative site for instant Netlify / Cloudflare Drop deployment
    old_url = os.environ.get("SITE_URL")
    try:
        os.environ["SITE_URL"] = ""
        build.build()
        deploy_zip = zip_dir(DIST, RELEASE / "website-deploy-only.zip")
    finally:
        if old_url is None:
            os.environ.pop("SITE_URL", None)
        else:
            os.environ["SITE_URL"] = old_url

    # 2. Rebuild with config.json site_url (for local preview / GitHub default)
    build.build()

    # 3. Package full project (excluding dist, release, __pycache__, .env)
    full_zip = zip_dir(
        ROOT,
        RELEASE / "passive-income-site-full.zip",
        skip_parts=("dist", "release", "__pycache__", ".env", ".git"),
    )
    print(f"📦 已產生 30 秒上架包：{deploy_zip} ({deploy_zip.stat().st_size // 1024} KB)")
    print(f"📦 已產生完整自動化專案包：{full_zip} ({full_zip.stat().st_size // 1024} KB)")
    return deploy_zip, full_zip


if __name__ == "__main__":
    package_all()
