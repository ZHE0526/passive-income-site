#!/usr/bin/env python3
"""靜態雙語內容網站 + PWA + 互動工具建置器（零外部套件，純 Python 標準函式庫）。

輸出到 dist/，包含：
- 首頁（分類篩選、即時搜尋）、文章總覽、互動工具 App 頁、文章頁（目錄/閱讀進度/FAQ Schema/延伸閱讀）
- 完整 AdSense 合規五頁（關於、聯絡、隱私權、使用條款、聯盟揭露）+ Cookie 同意條
- PWA 套件（manifest.json、sw.js、PNG 圖示）、RSS Feed、sitemap.xml、robots.txt、ads.txt、_headers

環境變數：
  SITE_URL  覆蓋 config.json 的 site_url。設為空字串 "" 時會輸出通用根路徑（適合 Netlify / Cloudflare Drop）。
"""
import base64
import email.utils
import html
import json
import math
import os
import pathlib
import re
import shutil
import struct
import urllib.parse
import zlib
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent
CONTENT = ROOT / "content"
DIST = ROOT / "dist"


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


UI = {
    "zh-TW": {
        "latest": "精選指南", "all": "全部文章", "tools": "實用工具", "related": "延伸閱讀",
        "toc": "本文目錄", "home": "首頁", "about": "關於我們", "contact": "聯絡我們",
        "privacy": "隱私權政策", "terms": "使用條款", "disclosure": "聯盟行銷揭露",
        "updated": "發布於", "read": "閱讀全文", "buy": "查看最新價格 →",
        "notfound": "找不到這個頁面", "back": "回到首頁", "empty": "文章準備中，敬請期待！",
        "search_ph": "搜尋文章關鍵字（例如：除濕機、冰箱、水垢…）",
        "all_cats": "全部主題", "no_results": "找不到符合的文章，試試其他關鍵字。",
        "min_read": "分鐘閱讀", "copy_link": "複製連結", "copied": "已複製！",
        "install_app": "安裝成 App", "rss": "RSS 訂閱",
        "hero_cta_tools": "開啟免費居家計算機", "hero_cta_all": "瀏覽全部指南",
        "aff_note": "本文含有聯盟行銷連結。若你透過連結購買，我們可能獲得少量分潤，但不會增加你的任何花費，也不影響我們的評比與建議。",
        "cookie_msg": "本站使用 Cookie 以改善瀏覽體驗、分析流量，並可能於啟用後顯示個人化廣告。",
        "cookie_ok": "我知道了", "cookie_more": "隱私權政策",
        "tools_title": "免費居家實用工具",
        "tools_desc": "不用下載就能直接使用的居家規格計算機與 30 天斷捨離打卡工具，支援手機加到主畫面當 App 使用。",
    },
    "en": {
        "latest": "Featured Guides", "all": "All Articles", "tools": "Free Tools", "related": "Related Reading",
        "toc": "Table of Contents", "home": "Home", "about": "About", "contact": "Contact",
        "privacy": "Privacy Policy", "terms": "Terms of Use", "disclosure": "Affiliate Disclosure",
        "updated": "Published", "read": "Read guide", "buy": "Check latest price →",
        "notfound": "Page not found", "back": "Back to home", "empty": "Articles coming soon!",
        "search_ph": "Search guides (e.g., dehumidifier, closet, hard water...)",
        "all_cats": "All Topics", "no_results": "No matching articles found. Try another keyword.",
        "min_read": "min read", "copy_link": "Copy link", "copied": "Copied!",
        "install_app": "Install App", "rss": "RSS Feed",
        "hero_cta_tools": "Open Free Calculators", "hero_cta_all": "Browse All Guides",
        "aff_note": "This article contains affiliate links. If you buy through them, we may earn a small commission at no extra cost to you. It never influences our recommendations.",
        "cookie_msg": "This site uses cookies to improve your experience, measure traffic, and optionally serve personalized ads.",
        "cookie_ok": "Got it", "cookie_more": "Privacy Policy",
        "tools_title": "Free Interactive Home Tools",
        "tools_desc": "Use our room appliance sizing calculator and interactive 30-day declutter tracker right in your browser—or install as a lightweight app.",
    },
    "id": {
        "latest": "Panduan Pilihan", "all": "Semua Artikel", "tools": "Alat Gratis", "related": "Bacaan Terkait",
        "toc": "Daftar Isi", "home": "Beranda", "about": "Tentang Kami", "contact": "Kontak",
        "privacy": "Kebijakan Privasi", "terms": "Ketentuan", "disclosure": "Pengungkapan Afiliasi",
        "updated": "Dipublikasikan", "read": "Baca panduan", "buy": "Cek harga terbaru →",
        "notfound": "Halaman tidak ditemukan", "back": "Kembali ke beranda", "empty": "Artikel segera hadir!",
        "search_ph": "Cari panduan (mis. air fryer low watt, air purifier, rak dapur...)",
        "all_cats": "Semua Topik", "no_results": "Artikel tidak ditemukan. Coba kata kunci lain.",
        "min_read": "menit baca", "copy_link": "Salin tautan", "copied": "Tersalin!",
        "install_app": "Pasang Aplikasi", "rss": "Feed RSS",
        "hero_cta_tools": "Buka Kalkulator Listrik & Ruangan", "hero_cta_all": "Lihat Semua Panduan",
        "aff_note": "Artikel ini mengandung tautan afiliasi. Jika Anda membeli melalui tautan ini, kami dapat menerima komisi kecil tanpa biaya tambahan bagi Anda.",
        "cookie_msg": "Situs ini menggunakan cookie untuk meningkatkan pengalaman, menganalisis trafik, dan menayangkan iklan relevan.",
        "cookie_ok": "Mengerti", "cookie_more": "Kebijakan Privasi",
        "tools_title": "Kalkulator Listrik & Peralatan Rumah Gratis",
        "tools_desc": "Hitung estimasi biaya listrik air fryer, AC, air purifier, dan kebutuhan CADR ruangan langsung di browser.",
    },
    "th": {
        "latest": "คู่มือแนะนำ", "all": "บทความทั้งหมด", "tools": "เครื่องมือฟรี", "related": "บทความที่เกี่ยวข้อง",
        "toc": "สารบัญ", "home": "หน้าแรก", "about": "เกี่ยวกับเรา", "contact": "ติดต่อเรา",
        "privacy": "นโยบายความเป็นส่วนตัว", "terms": "ข้อกำหนดการใช้งาน", "disclosure": "การเปิดเผยลิงก์พันธมิตร",
        "updated": "เผยแพร่เมื่อ", "read": "อ่านต่อ", "buy": "เช็กราคาล่าสุด →",
        "notfound": "ไม่พบหน้านี้", "back": "กลับหน้าแรก", "empty": "กำลังเตรียมบทความใหม่!",
        "search_ph": "ค้นหาบทความ (เช่น เครื่องฟอกอากาศ PM2.5, หม้อทอดไร้น้ำมัน, พัดลมพกพา...)",
        "all_cats": "ทุกหมวดหมู่", "no_results": "ไม่พบบทความที่ตรงกัน ลองคำค้นอื่นดูนะครับ",
        "min_read": "นาทีในการอ่าน", "copy_link": "คัดลอกลิงก์", "copied": "คัดลอกแล้ว!",
        "install_app": "ติดตั้งแอป", "rss": "ฟีด RSS",
        "hero_cta_tools": "เปิดเครื่องคำนวณค่าไฟและขนาดห้อง", "hero_cta_all": "ดูคู่มือทั้งหมด",
        "aff_note": "บทความนี้มีลิงก์พันธมิตร (Affiliate) หากคุณสั่งซื้อผ่านลิงก์ดังกล่าว เราอาจได้รับค่าคอมมิชชันเล็กน้อยโดยไม่เพิ่มราคาสินค้าของคุณ",
        "cookie_msg": "เว็บไซต์นี้ใช้คุกกี้เพื่อปรับปรุงประสบการณ์การใช้งาน วิเคราะห์สถิติ และแสดงโฆษณาที่เหมาะสม",
        "cookie_ok": "รับทราบ", "cookie_more": "นโยบายความเป็นส่วนตัว",
        "tools_title": "เครื่องคำนวณค่าไฟและขนาดเครื่องฟอกอากาศฟรี",
        "tools_desc": "คำนวณค่าไฟหม้อทอดไร้น้ำมัน แอร์ เครื่องฟอกอากาศ และค่า CADR ที่เหมาะกับห้องคอนโดได้ฟรีทันที",
    },
    "vi": {
        "latest": "Cẩm Nang Nổi Bật", "all": "Tất Cả Bài Viết", "tools": "Công Cụ Miễn Phí", "related": "Bài Viết Liên Quan",
        "toc": "Mục Lục", "home": "Trang Chủ", "about": "Giới Thiệu", "contact": "Liên Hệ",
        "privacy": "Chính Sách Bảo Mật", "terms": "Điều Khoản", "disclosure": "Công Bố Tiếp Thị Liên Kết",
        "updated": "Đăng ngày", "read": "Đọc tiếp", "buy": "Xem giá mới nhất →",
        "notfound": "Không tìm thấy trang", "back": "Về trang chủ", "empty": "Bài viết đang được cập nhật!",
        "search_ph": "Tìm kiếm (vd: nồi chiên không dầu, máy lọc không khí PM2.5, robot hút bụi...)",
        "all_cats": "Tất Cả Chủ Đề", "no_results": "Không tìm thấy bài viết phù hợp. Hãy thử từ khóa khác.",
        "min_read": "phút đọc", "copy_link": "Sao chép liên kết", "copied": "Đã sao chép!",
        "install_app": "Cài Ứng Dụng", "rss": "RSS Feed",
        "hero_cta_tools": "Mở Công Cụ Tính Tiền Điện & CADR", "hero_cta_all": "Xem Tất Cả Cẩm Nang",
        "aff_note": "Bài viết này có chứa liên kết tiếp thị liên kết (Affiliate). Nếu bạn mua hàng qua liên kết, chúng tôi có thể nhận một khoản hoa hồng nhỏ mà không làm tăng giá mua của bạn.",
        "cookie_msg": "Trang web này sử dụng cookie để cải thiện trải nghiệm, phân tích lưu lượng và hiển thị quảng cáo phù hợp.",
        "cookie_ok": "Đã hiểu", "cookie_more": "Chính sách bảo mật",
        "tools_title": "Công Cụ Tính Tiền Điện & Chọn Máy Lọc Không Khí Miễn Phí",
        "tools_desc": "Ước tính nhanh tiền điện nồi chiên không dầu, máy lạnh, máy lọc không khí và chỉ số CADR theo diện tích phòng.",
    },
}

STATIC_PAGES = {
    "zh-TW": {
        "about": ("關於我們", """
## 我們是誰
**{site}** 專注於{niche}。我們相信好的居家決策不需要花好幾個小時爬文，因此把選購重點、清潔步驟與收納系統整理成清楚、誠實、照著做就能上手的指南。

## 編輯原則與透明度
- **實用優先**：每篇文章都以解決真實生活問題為出發點，提供具體步驟、檢查清單或規格對照表。
- **誠實揭露**：本站文章由編輯團隊搭配 AI 工具協助彙整公開資料並進行結構化編修。商品價格、規格與供應狀態隨時可能變動，購買前請以品牌官網或購物平台最新標示為準。
- **獨立評選**：我們透過廣告與聯盟行銷維持網站免費營運，合作關係不會左右我們的推薦標準。

## 聯絡我們
歡迎讀者回饋使用心得、指正資料或提出想看的主題：{email}
"""),
        "contact": ("聯絡我們", """
感謝你造訪 **{site}**！如果你有以下需求，歡迎隨時寄信給我們：

- **內容指正或補充**：發現文章資訊過期、連結失效或有更好的做法。
- **主題許願**：希望我們整理特定小家電評比、收納方法或實務工具。
- **合作洽談**：合法合規之品牌評測或授權詢問。

## 聯絡信箱
請來信至：**{email}**

> 我們通常會在 2–5 個工作天內回覆。請勿寄送垃圾訊息或未經授權之商業推廣。
"""),
        "privacy": ("隱私權政策", """
最後更新日期：{today}

本隱私權政策說明 **{site}**（以下稱「本站」）在您造訪時如何蒐集、使用與保護相關資訊。

## 1. 我們蒐集的資訊
本站不要求會員註冊，亦不會主動蒐集您的真實姓名、身分證字號、付款資訊或通訊地址。當您使用本站的互動工具（例如斷捨離打卡清單）時，進度僅儲存在您自己的瀏覽器本機（`localStorage`），不會上傳至伺服器。

## 2. Cookie、廣告與 Google AdSense
- 本站可能使用 **Google AdSense** 等第三方廣告聯播網提供廣告服務。
- 包括 Google 在內的第三方供應商會使用 Cookie，根據您先前造訪本站或網際網路上其他網站的紀錄放送廣告。
- Google 使用廣告 Cookie，讓 Google 及其合作夥伴能根據您造訪本站及／或其他網站的情形放送廣告。
- 您隨時可以前往 [Google 廣告設定](https://adssettings.google.com) 停用個人化廣告，或前往 [aboutads.info](https://www.aboutads.info) 管理第三方供應商的 Cookie。

## 3. 數據分析
本站可能使用 Google Analytics（GA4）了解網站整體流量與文章受歡迎程度，相關統計資料皆以去識別化方式彙整分析。

## 4. 聯盟行銷連結
本站部分文章包含合作電商平台之聯盟行銷連結。點擊該連結後，合作商家可能會在您的瀏覽器寫入追蹤 Cookie，以確認訂單來源。詳情請參閱本站《聯盟行銷揭露》。

## 5. 政策更新與聯絡方式
本站保留因應法規或服務調整更新本政策之權利。若對隱私權有任何疑問，請聯絡：**{email}**
"""),
        "terms": ("使用條款與免責聲明", """
最後更新日期：{today}

歡迎使用 **{site}**。造訪或使用本站內容與工具，即表示您同意以下條款：

## 1. 資訊參考性質
本站所有文章、規格計算機與整理指南皆僅供一般生活資訊參考，不構成專業工程、水電、醫療、法律或財務建議。操作清潔劑（特別是酸鹼性清潔產品）或電器設備時，請務必遵守原廠說明書與安全規範，切勿混用化學清潔劑。

## 2. 資料正確性與變動
我們盡力維持內容正確與更新，但不對第三方商品的價格、保固條款、庫存或規格變更作任何擔保。任何消費決定均由您自行評估與負責。

## 3. 智慧財產權
本站之版面設計、原創文字與互動工具受著作權法保護。未經書面同意，請勿整篇轉載或用於商業用途；歡迎以附帶來源連結之方式合理引用。

## 4. 外部連結
本站包含導向外部電商或資訊網站的連結，外部網站之內容與隱私措施非本站所能控制，使用時請參閱各網站之規範。

## 5. 聯絡方式
若對本條款有任何問題，請來信：**{email}**
"""),
        "disclosure": ("聯盟行銷揭露", """
依據公平交易法與國際揭露規範（含美國 FTC 指引），**{site}** 在此透明說明本站的收益來源：

- 本站部分文章中的商品連結屬於**聯盟行銷（Affiliate）連結**。
- 當您點擊這些連結並於合作商家完成符合資格的消費時，本站可能會獲得少量推廣分潤。
- **您支付的商品價格不會因此增加任何一毛錢。**
- 這些分潤與廣告收入用於支付網域與維護成本，讓本站能持續免費提供實用文章與互動工具。
- 我們僅推薦與文章主題高度相關、對讀者有實際幫助的品類或產品，分潤與否不影響我們的客觀分析。

若有任何疑問，歡迎來信：**{email}**
"""),
    },
    "en": {
        "about": ("About", """
## Who We Are
**{site}** focuses on {niche}. We believe making smart everyday home decisions shouldn't require hours of sifting through cluttered forums. Our goal is to turn confusing options into clear, practical, action-ready guides and simple interactive tools.

## Editorial Standards & Transparency
- **Utility first**: Every guide is built around solving a real household problem with concrete steps, checklists, and comparison tables.
- **Transparent creation**: Our articles are researched and structured with the help of AI tools and publicly available product documentation. Because prices and specifications change frequently, always verify details with the manufacturer or retailer before purchasing.
- **Independent recommendations**: We keep this site free through display advertising and affiliate commissions. Commercial relationships never dictate what we recommend.

## Contact
Have feedback, a correction, or a topic request? Reach us at: {email}
"""),
        "contact": ("Contact Us", """
Thanks for visiting **{site}**! We welcome reader messages for:

- **Corrections or updates**: Let us know if a product has been discontinued or a link is broken.
- **Topic suggestions**: Tell us which household problem or appliance category you'd like us to cover next.
- **General inquiries**: Editorial or partnership questions.

## Email
Write to us at: **{email}**

> We typically reply within 2–5 business days. Please note we do not accept paid link placements or undisclosed sponsored reviews.
"""),
        "privacy": ("Privacy Policy", """
Last updated: {today}

This Privacy Policy explains how **{site}** ("we", "this site") handles information when you visit.

## 1. Information We Collect
We do not require account registration and do not directly collect your name, address, or payment details. When you use our interactive tools (such as the 30-Day Declutter Tracker), your progress is stored locally in your own browser (`localStorage`) and is never sent to a server.

## 2. Cookies, Advertising & Google AdSense
- We may use third-party advertising services such as **Google AdSense** to display ads.
- Third-party vendors, including Google, use cookies to serve ads based on your prior visits to this site and/or other websites on the Internet.
- Google's use of advertising cookies enables it and its partners to serve ads to you based on your visit to this site and/or other sites.
- You may opt out of personalized advertising at [Google Ads Settings](https://adssettings.google.com), or opt out of third-party vendor cookies at [aboutads.info](https://www.aboutads.info).

## 3. Analytics
We may use Google Analytics (GA4) to understand overall site traffic and improve our content. Usage statistics are processed in aggregate.

## 4. Affiliate Links
Some links on this site are affiliate links. Clicking them may place a tracking cookie from the merchant to attribute qualifying purchases. See our Affiliate Disclosure for details.

## 5. Contact
Questions about this Privacy Policy? Email us at: **{email}**
"""),
        "terms": ("Terms of Use & Disclaimer", """
Last updated: {today}

By accessing **{site}**, you agree to the following terms:

## 1. Informational Purposes Only
All guides, sizing calculators, and checklists on this site are provided for general informational purposes only and do not constitute professional electrical, structural, medical, legal, or financial advice. Always follow manufacturer instructions and safety labels—especially when using appliances or chemical cleaning products (never mix bleach with acids or ammonia).

## 2. Accuracy & Third-Party Changes
We strive to keep information accurate, but product specs, availability, and prices change without notice. We make no warranties regarding third-party products or services.

## 3. Intellectual Property
Original text, layout, and tools on this site are protected by copyright. You may share short excerpts with a clear link back to the original page, but please do not republish full articles without permission.

## 4. External Links
We link to external merchants and resources for convenience. We are not responsible for the content or privacy practices of external websites.

## 5. Contact
Questions regarding these terms: **{email}**
"""),
        "disclosure": ("Affiliate Disclosure", """
In accordance with FTC guidelines and consumer transparency standards, **{site}** discloses the following:

- Some links in our articles are **affiliate links**.
- If you click an affiliate link and make a qualifying purchase, we may earn a small commission.
- **You never pay more because of an affiliate link.**
- Commissions and advertising help cover hosting and maintenance so our guides and tools remain free for everyone.
- Editorial independence comes first: commissions never influence our recommendations.

As an Amazon Associate we earn from qualifying purchases (where applicable).

Questions? Email **{email}**
"""),
    },
    "id": {
        "about": ("Tentang Kami", """
## Siapa Kami
**{site}** berfokus pada {niche}. Kami menyusun panduan praktis, jujur, dan mudah dipahami agar Anda lebih cepat memilih peralatan rumah tangga yang hemat listrik, awet, dan sesuai anggaran.

## Standar Editorial & Transparansi
- **Praktis & terstruktur**: Setiap panduan dilengkapi tabel perbandingan, langkah konkret, dan daftar periksa sebelum membeli.
- **Transparan**: Artikel disusun dengan bantuan alat AI dan informasi publik yang tersedia. Harga dan spesifikasi produk dapat berubah sewaktu-waktu, selalu cek detail resmi penjual sebelum membeli.
- **Independen**: Situs ini dibiayai oleh iklan dan komisi afiliasi tanpa memengaruhi objektivitas panduan kami.

## Kontak
Saran atau koreksi: **{email}**
"""),
        "contact": ("Kontak", """
Terima kasih telah mengunjungi **{site}**! Anda dapat menghubungi kami untuk koreksi informasi, usulan topik peralatan rumah tangga, atau pertanyaan umum.

## Email
Hubungi kami di: **{email}**
"""),
        "privacy": ("Kebijakan Privasi", """
Pembaruan terakhir: {today}

Kebijakan Privasi ini menjelaskan bagaimana **{site}** mengelola informasi saat Anda mengunjungi situs ini.

## 1. Informasi yang Dikumpulkan
Kami tidak meminta pendaftaran akun maupun mengumpulkan data pribadi seperti nama atau alamat. Data alat interaktif disimpan secara lokal di browser Anda (`localStorage`).

## 2. Cookie & Iklan
Situs ini dapat menayangkan iklan pihak ketiga seperti **Google AdSense** yang menggunakan cookie untuk menampilkan iklan relevan. Anda dapat mengatur preferensi iklan di [Google Ads Settings](https://adssettings.google.com).

## 3. Tautan Afiliasi & Analitik
Sebagian tautan adalah tautan afiliasi (misalnya Shopee/Tokopedia/Lazada) yang menggunakan cookie pelacakan pesanan. Kami juga dapat menggunakan Google Analytics untuk statistik anonim.

## 4. Kontak
Pertanyaan privasi: **{email}**
"""),
        "terms": ("Ketentuan Penggunaan", """
Pembaruan terakhir: {today}

Semua artikel dan kalkulator di **{site}** disediakan hanya sebagai informasi umum rumah tangga, bukan nasihat teknis listrik, medis, hukum, atau keuangan. Selalu ikuti buku manual resmi produk dan standar keselamatan listrik rumah Anda.

Pertanyaan: **{email}**
"""),
        "disclosure": ("Pengungkapan Afiliasi", """
**{site}** berpartisipasi dalam program pemasaran afiliasi. Sebagian tautan produk pada artikel kami adalah tautan afiliasi:
- Jika Anda membeli melalui tautan tersebut, kami dapat memperoleh komisi kecil.
- **Harga yang Anda bayar tidak pernah menjadi lebih mahal.**
- Komisi membantu menjaga situs dan alat kalkulator tetap gratis untuk semua pembaca.

Pertanyaan: **{email}**
"""),
    },
    "th": {
        "about": ("เกี่ยวกับเรา", """
## เราคือใคร
**{site}** รวบรวมคู่มือเกี่ยวกับ{niche} เพื่อให้คุณตัดสินใจเลือกซื้อเครื่องใช้ไฟฟ้าและจัดระเบียบคอนโดหรือบ้านได้ง่ายขึ้น ประหยัดเวลา และคุ้มค่าที่สุด

## แนวทางการจัดทำเนื้อหา
- เน้นข้อมูลที่นำไปใช้ได้จริง มีตารางเปรียบเทียบและเช็กลิสต์ก่อนตัดสินใจซื้อ
- บทความจัดทำโดยใช้เครื่องมือ AI ช่วยเรียบเรียงจากข้อมูลสาธารณะ ราคาและสเปกสินค้าอาจเปลี่ยนแปลงได้ โปรดตรวจสอบข้อมูลล่าสุดจากร้านค้าหรือผู้ผลิตก่อนสั่งซื้อ

## ติดต่อเรา
แนะนำหัวข้อหรือแจ้งแก้ไขข้อมูลได้ที่: **{email}**
"""),
        "contact": ("ติดต่อเรา", """
ขอบคุณที่เข้าชม **{site}** หากต้องการแจ้งแก้ไขข้อมูล แนะนำสินค้าที่อยากให้ทำคู่มือเปรียบเทียบ หรือสอบถามทั่วไป สามารถส่งอีเมลหาเราได้

## อีเมลติดต่อ
**{email}**
"""),
        "privacy": ("นโยบายความเป็นส่วนตัว", """
อัปเดตล่าสุด: {today}

นโยบายนี้อธิบายการจัดการข้อมูลของ **{site}**

## 1. ข้อมูลที่เราจัดเก็บ
เราไม่บังคับสมัครสมาชิกและไม่เก็บชื่อหรือข้อมูลชำระเงินของคุณ ข้อมูลการใช้งานเครื่องมือคำนวณหรือเช็กลิสต์จะเก็บไว้เฉพาะในเบราว์เซอร์ของคุณ (`localStorage`)

## 2. คุกกี้และโฆษณา
เว็บไซต์นี้อาจแสดงโฆษณาผ่านบริการบุคคลที่สาม เช่น **Google AdSense** ซึ่งใช้คุกกี้เพื่อแสดงโฆษณาที่เหมาะสม คุณสามารถจัดการการตั้งค่าได้ที่ [Google Ads Settings](https://adssettings.google.com)

## 3. ลิงก์พันธมิตรและสถิติ
บางลิงก์เป็นลิงก์พันธมิตร (เช่น Shopee / Lazada) ซึ่งอาจใช้คุกกี้เพื่อระบุแหล่งที่มาของคำสั่งซื้อ

## 4. ติดต่อสอบถาม
**{email}**
"""),
        "terms": ("ข้อกำหนดการใช้งาน", """
อัปเดตล่าสุด: {today}

บทความและเครื่องคำนวณบน **{site}** จัดทำขึ้นเพื่อให้ข้อมูลทั่วไปเท่านั้น ไม่ถือเป็นคำแนะนำทางการแพทย์ วิศวกรรมไฟฟ้า กฎหมาย หรือการเงิน โปรดปฏิบัติตามคู่มือความปลอดภัยของผู้ผลิตเสมอ

ติดต่อ: **{email}**
"""),
        "disclosure": ("การเปิดเผยลิงก์พันธมิตร", """
เพื่อความโปร่งใส **{site}** ขอแจ้งว่าบางลิงก์สินค้าในบทความของเราเป็นลิงก์พันธมิตร (Affiliate Links):
- หากคุณสั่งซื้อสินค้าผ่านลิงก์ดังกล่าว เราอาจได้รับค่าคอมมิชชันเล็กน้อย
- **คุณไม่ต้องจ่ายค่าสินค้าเพิ่มขึ้นแม้แต่บาทเดียว**
- รายได้ส่วนนี้ช่วยสนับสนุนให้เว็บไซต์และเครื่องมือคำนวณใช้งานได้ฟรีต่อไป

ติดต่อ: **{email}**
"""),
    },
    "vi": {
        "about": ("Giới Thiệu", """
## Chúng Tôi Là Ai
**{site}** tập trung vào {niche}. Chúng tôi biên soạn các hướng dẫn thực tế, bảng so sánh rõ ràng và công cụ tính toán miễn phí giúp bạn chọn mua đồ gia dụng bền, tiết kiệm điện và phù hợp với không gian sống.

## Nguyên Tắc Biên Tập
- Ưu tiên tính ứng dụng thực tế với bảng đối chiếu và danh sách kiểm tra trước khi mua.
- Nội dung được tổng hợp với sự hỗ trợ của công cụ AI từ tài liệu công khai. Giá bán và thông số có thể thay đổi theo thời điểm, hãy luôn kiểm tra lại thông tin chính thức từ nhà bán hàng trước khi đặt mua.

## Liên Hệ
Góp ý hoặc báo lỗi nội dung: **{email}**
"""),
        "contact": ("Liên Hệ", """
Cảm ơn bạn đã ghé thăm **{site}**! Bạn có thể liên hệ với chúng tôi để góp ý nội dung, đề xuất chủ đề đồ gia dụng hoặc hợp tác minh bạch.

## Email liên hệ
**{email}**
"""),
        "privacy": ("Chính Sách Bảo Mật", """
Cập nhật lần cuối: {today}

Chính sách này giải thích cách **{site}** xử lý thông tin khi bạn truy cập trang web.

## 1. Thông tin thu thập
Trang web không yêu cầu đăng ký tài khoản và không thu thập họ tên hay thông tin thanh toán. Tiến độ công cụ tương tác được lưu cục bộ trên trình duyệt của bạn (`localStorage`).

## 2. Cookie & Quảng cáo
Trang web có thể sử dụng dịch vụ quảng cáo của bên thứ ba như **Google AdSense** dùng cookie để hiển thị quảng cáo phù hợp. Bạn có thể tùy chỉnh tại [Google Ads Settings](https://adssettings.google.com).

## 3. Liên kết tiếp thị & Phân tích
Một số liên kết là liên kết tiếp thị (Shopee, Lazada...) sử dụng cookie ghi nhận đơn hàng. Chúng tôi có thể dùng Google Analytics để thống kê lưu lượng truy cập ẩn danh.

## 4. Liên hệ
Mọi thắc mắc về quyền riêng tư: **{email}**
"""),
        "terms": ("Điều Khoản Sử Dụng", """
Cập nhật lần cuối: {today}

Mọi bài viết và công cụ tính toán trên **{site}** chỉ mang tính tham khảo thông tin đời sống chung, không thay thế tư vấn kỹ thuật điện, y tế, pháp lý hay tài chính. Luôn tuân thủ hướng dẫn an toàn từ nhà sản xuất thiết bị.

Liên hệ: **{email}**
"""),
        "disclosure": ("Công Bố Tiếp Thị Liên Kết", """
Để minh bạch với người đọc, **{site}** xin thông báo một số liên kết sản phẩm trong bài viết là liên kết tiếp thị liên kết (Affiliate):
- Khi bạn mua hàng qua các liên kết này, chúng tôi có thể nhận một khoản hoa hồng nhỏ.
- **Giá sản phẩm bạn thanh toán hoàn toàn không thay đổi.**
- Khoản hoa hồng này giúp duy trì trang web và các công cụ miễn phí mà không ảnh hưởng đến tính khách quan của bài viết.

Liên hệ: **{email}**
"""),
    },
}

# ---------------------------------------------------------------- Asset Generators (Pure Python PNG + SVG)

def make_png_icon(size):
    """用純 Python 生成精美的圓角深青色 App 圖示 PNG（含白色極簡小屋圖形）。"""
    pixels = bytearray()
    r_corner = size * 0.22
    cx, cy = size / 2.0, size / 2.0

    def inside_rounded_rect(x, y):
        dx = max(abs(x - cx) - (size / 2.0 - r_corner), 0.0)
        dy = max(abs(y - cy) - (size / 2.0 - r_corner), 0.0)
        return (dx * dx + dy * dy) <= (r_corner * r_corner)

    def inside_house(x, y):
        nx = (x - cx) / size
        ny = (y - cy) / size
        # Roof triangle (hollow thick chevron)
        roof_y = -0.24 + abs(nx) * 0.85
        if -0.34 <= nx <= 0.34 and roof_y <= ny <= roof_y + 0.095 and ny <= 0.06:
            return True
        # House body walls + door cutout
        if -0.23 <= nx <= 0.23 and -0.02 <= ny <= 0.28:
            # Door cutout
            if -0.075 <= nx <= 0.075 and 0.09 <= ny <= 0.28:
                return False
            # Hollow interior above door
            if -0.155 <= nx <= 0.155 and 0.04 <= ny <= 0.21:
                return False
            return True
        return False

    for y in range(size):
        pixels.append(0)  # PNG filter type 0
        t = y / max(size - 1, 1)
        # Subtle vertical teal gradient (#0d9488 -> #0f766e -> #115e59)
        bg_r = int(13 + (17 - 13) * t)
        bg_g = int(148 + (94 - 148) * t)
        bg_b = int(136 + (89 - 136) * t)
        for x in range(size):
            if not inside_rounded_rect(x + 0.5, y + 0.5):
                pixels.extend((0, 0, 0, 0))
            elif inside_house(x + 0.5, y + 0.5):
                pixels.extend((255, 255, 255, 255))
            else:
                pixels.extend((bg_r, bg_g, bg_b, 255))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(pixels), 9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def make_category_svg(cat_key, label, color):
    """產生乾淨現代的幾何向量封面圖，讓文章與社群分享都像雜誌出版物。"""
    shapes = {
        "organization": '<rect x="520" y="70" width="190" height="190" rx="28" fill="#fff" opacity=".16"/><rect x="560" y="110" width="110" height="45" rx="12" fill="#fff" opacity=".32"/><rect x="560" y="170" width="110" height="45" rx="12" fill="#fff" opacity=".24"/>',
        "cleaning": '<circle cx="620" cy="155" r="95" fill="#fff" opacity=".15"/><circle cx="550" cy="215" r="45" fill="#fff" opacity=".2"/><path d="M620 85 L635 140 L690 155 L635 170 L620 225 L605 170 L550 155 L605 140 Z" fill="#fff" opacity=".35"/>',
        "appliances": '<rect x="530" y="65" width="175" height="205" rx="28" fill="#fff" opacity=".16"/><circle cx="618" cy="155" r="48" fill="none" stroke="#fff" stroke-width="14" opacity=".38"/><circle cx="618" cy="155" r="14" fill="#fff" opacity=".45"/>',
        "small-spaces": '<rect x="515" y="75" width="95" height="185" rx="16" fill="#fff" opacity=".18"/><rect x="625" y="75" width="95" height="85" rx="16" fill="#fff" opacity=".28"/><rect x="625" y="175" width="95" height="85" rx="16" fill="#fff" opacity=".22"/>',
    }
    art = shapes.get(cat_key, shapes["organization"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 320" width="800" height="320">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="{color}"/><stop offset="100%" stop-color="#0f172a" stop-opacity=".88"/></linearGradient></defs>
<rect width="800" height="320" fill="{color}"/>
<rect width="800" height="320" fill="url(#g)" opacity=".75"/>
<circle cx="90" cy="300" r="170" fill="#fff" opacity=".06"/>
{art}
<text x="56" y="155" fill="#fff" opacity=".95" font-family="system-ui,-apple-system,sans-serif" font-size="38" font-weight="800">{html.escape(label)}</text>
<rect x="56" y="180" width="76" height="6" rx="3" fill="#fff" opacity=".7"/>
</svg>"""


# ---------------------------------------------------------------- Markdown + FAQ Extractor

def inline(s, prefix=""):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
               r'<a href="\2" rel="nofollow noopener" target="_blank">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\((/[^)\s]+)\)",
               lambda m: f'<a href="{prefix}{m.group(2)}">{m.group(1)}</a>', s)
    return s


BLOCK_START = re.compile(r"(#{1,6}\s|[-*+]\s|\d+[.)]\s|>|\|)")


def markdown(text, prefix=""):
    lines = text.replace("\r", "").split("\n")
    out, toc, i, hid = [], [], 0, 0
    while i < len(lines):
        st = lines[i].strip()
        if not st:
            i += 1
            continue
        m = re.match(r"(#{1,6})\s+(.*)", st)
        if m:
            lvl = min(max(len(m.group(1)), 2), 4)
            txt = m.group(2).strip().rstrip("#").strip()
            hid += 1
            if lvl == 2:
                toc.append((f"h{hid}", txt))
            out.append(f'<h{lvl} id="h{hid}">{inline(txt, prefix)}</h{lvl}>')
            i += 1
            continue
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", st):
            out.append("<hr>")
            i += 1
            continue
        if st.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r if c) or not any(r)]
            if rows:
                h = "".join(f"<th>{inline(c, prefix)}</th>" for c in rows[0])
                b = "".join("<tr>" + "".join(f"<td>{inline(c, prefix)}</td>" for c in r) + "</tr>" for r in rows[1:])
                out.append(f'<div class="table-wrap"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            continue
        for pat, tag in ((r"[-*+]\s+", "ul"), (r"\d+[.)]\s+", "ol")):
            if re.match(pat, st):
                items = []
                while i < len(lines) and re.match(pat, lines[i].strip()):
                    item = re.sub(pat, "", lines[i].strip(), count=1)
                    chk = re.match(r"^\[( |x|X)\]\s*", item)
                    if chk:
                        item = item[chk.end():]
                        box = "☐" if chk.group(1) == " " else "☑"
                        items.append(f'<li><span class="chk">{box}</span> {inline(item, prefix)}</li>')
                    else:
                        items.append(f"<li>{inline(item, prefix)}</li>")
                    i += 1
                out.append(f"<{tag}>{''.join(items)}</{tag}>")
                break
        else:
            if st.startswith(">"):
                q = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    q.append(lines[i].strip().lstrip(">").strip())
                    i += 1
                out.append(f"<blockquote>{inline(' '.join(q), prefix)}</blockquote>")
                continue
            p = []
            while i < len(lines) and lines[i].strip() and (not p or not BLOCK_START.match(lines[i].strip())):
                p.append(lines[i].strip())
                i += 1
            joined = "".join(p) if re.search(r"[\u4e00-\u9fff]", "".join(p)) else " ".join(p)
            out.append(f"<p>{inline(joined, prefix)}</p>")
        continue
    return "\n".join(out), toc


def extract_faqs(md_text):
    """從 ## FAQ 或 ## 常見問題 區塊自動抽取問答，生成 Google FAQPage 結構化資料。"""
    m = re.search(r"^##\s+(?:FAQ|常見問題).*?\n(.*)", md_text, re.M | re.S | re.I)
    if not m:
        return []
    sec = m.group(1)
    nxt = re.search(r"^##\s+", sec, re.M)
    if nxt:
        sec = sec[:nxt.start()]
    pairs = re.findall(r"^###\s+(.+?)\n(.*?)(?=^###\s+|\Z)", sec, re.M | re.S)
    faqs = []
    for q, a in pairs:
        clean_a = re.sub(r"[`*#>\[\]]+", "", a).strip()
        clean_a = re.sub(r"\s+", " ", clean_a)
        if q.strip() and clean_a:
            faqs.append({"@type": "Question", "name": q.strip(),
                         "acceptedAnswer": {"@type": "Answer", "text": clean_a}})
    return faqs


def reading_minutes(text, lang):
    if lang in ("zh-TW", "th"):
        chars = len(re.findall(r"[\u4e00-\u9fff\u0e00-\u0e7fA-Za-z0-9]", text))
        return max(2, math.ceil(chars / 450))
    words = len(re.findall(r"\b\w+\b", text))
    return max(2, math.ceil(words / 220))


def aff_card_html(a, lang):
    return (f'<div class="aff"><div class="aff-info"><span class="aff-badge">PICK</span>'
            f'<strong>{html.escape(a["name"])}</strong>'
            f'<small>{html.escape(a.get("note", ""))}</small></div>'
            f'<a class="btn" href="{html.escape(a["url"])}" rel="sponsored nofollow noopener" target="_blank">'
            f'{UI[lang]["buy"]}</a></div>')


def apply_affiliates(body_html, lang, affs):
    used = False

    def box(m):
        nonlocal used
        a = affs.get(m.group(1))
        if not a:
            return ""
        used = True
        return aff_card_html(a, lang)

    body_html = re.sub(r"<p>\s*\[\[aff:([\w\-]+)\]\]\s*</p>", box, body_html)
    body_html = re.sub(r"\[\[aff:([\w\-]+)\]\]", box, body_html)
    return body_html, used


def pick_auto_affiliates(cfg, lang, category, limit=2):
    """挑選符合該語系與分類的已啟用分潤通路（未手動放標記的文章與工具頁自動補上）。"""
    cands = [a for a in cfg.get("affiliates", []) if a.get("url") and lang in a.get("langs", [])]
    if not cands:
        return []
    matched = [a for a in cands if category in a.get("cats", [])]
    fallback = [a for a in cands if a not in matched]
    return (matched + fallback)[:limit]


def auto_aff_section_html(cfg, lang, category, limit=2):
    picks = pick_auto_affiliates(cfg, lang, category, limit)
    if not picks:
        return "", False
    titles = {
        "zh-TW": "精選購物與比價通路",
        "en": "Recommended Retailers",
        "id": "Rekomendasi Toko Resmi & Cek Harga",
        "th": "ร้านค้าแนะนำสำหรับเช็กราคา",
        "vi": "Gợi Ý Nơi Mua Chính Hãng",
    }
    cards = "".join(aff_card_html(a, lang) for a in picks)
    return f'<section class="auto-aff"><h3>{titles.get(lang, "Recommended")}</h3>{cards}</section>', True


def protect_email_html(addr, lang):
    """混淆聯絡信箱避免爬蟲抓去寄垃圾信，同時讓真實訪客與 AdSense 審核正常看到並可一鍵複製。"""
    if "@" not in addr:
        return html.escape(addr)
    user, dom = addr.split("@", 1)
    u64 = base64.b64encode(user.encode("utf-8")).decode("ascii")
    d64 = base64.b64encode(dom.encode("utf-8")).decode("ascii")
    copy_map = {"zh-TW": ("複製信箱", "已複製"), "en": ("Copy", "Copied"),
                "id": ("Salin Email", "Tersalin"), "th": ("คัดลอกอีเมล", "คัดลอกแล้ว"),
                "vi": ("Sao chép", "Đã sao chép")}
    copy_lbl, copied_lbl = copy_map.get(lang, ("Copy", "Copied"))
    return (f'<span class="email-safe" data-u="{u64}" data-d="{d64}" data-c="{copy_lbl}" data-ok="{copied_lbl}">'
            f'<noscript>{html.escape(user)} [at] {html.escape(dom)}</noscript></span>')


# ---------------------------------------------------------------- Interactive Tools HTML

def sea_tools_html(lang, prefix):
    """東南亞在地化 4 合 1 免費工具（冷氣 PK/BTU + 氣炸鍋換算 + 電費試算 + PM2.5 CADR）。"""
    spec = {
        "id": {
            "h1": "4 Alat Rumah Tangga Gratis (AC, Air Fryer, Listrik & CADR)",
            "sub": "Hitung kebutuhan PK AC, konversi waktu air fryer, biaya listrik PLN (Rupiah), dan ukuran CADR air purifier.",
            "ac_title": "Kalkulator Ukuran PK AC Ruangan",
            "ac_sub": "Hitung kebutuhan PK AC yang pas agar kamar cepat dingin dan listrik tidak boros.",
            "ac_unit": "PK",
            "af_title": "Konverter Oven ke Air Fryer & Panduan Cepat",
            "af_sub": "Ubah resep oven biasa ke suhu & waktu air fryer secara otomatis.",
            "af_foods": [("Ayam fillet / dada", "180°C · 14–16 mnt"), ("Kentang goreng beku", "190°C · 12–15 mnt"), ("Tahu / Tempe", "185°C · 12–14 mnt"), ("Ikan salmon / kembung", "180°C · 10–12 mnt"), ("Roti panggang", "170°C · 4–5 mnt")],
            "p_title": "Kalkulator Biaya Listrik Peralatan Rumah (Rupiah)",
            "p_sub": "Cek apakah aman untuk listrik rumah 900VA / 1300VA dan berapa estimasi tagihan listrik PLN per bulan.",
            "presets": [("650", "Air Fryer Low Watt (~650W)"), ("1200", "Air Fryer Standar (~1200W)"), ("400", "AC 1/2 PK Inverter (~400W)"), ("35", "Air Purifier HEPA (~35W)"), ("45", "Kipas Angin / Air Cooler (~45W)")],
            "w_lbl": "Daya Listrik (Watt)", "h_lbl": "Pemakaian per Hari (Jam)", "r_lbl": "Tarif Listrik (Rp / kWh)",
            "rate": "1445", "curr": "Rp ", "mo_lbl": "Estimasi Biaya per Bulan", "yr_lbl": "Estimasi Biaya per Tahun",
            "c_title": "Kalkulator Ukuran Air Purifier (CADR)",
            "c_sub": "Masukkan luas kamar (m²) untuk tahu angka CADR minimal agar debu halus & polusi cepat bersih.",
            "area_lbl": "Luas Ruangan (m²)", "air_lbl": "Kondisi Udara",
            "air_opts": [("1.0", "Normal (kamar tidur / apartemen)"), ("1.3", "Polusi tinggi / dekat jalan raya / peliharaan")],
            "sun_lbl": "Paparan Panas Matahari",
            "sun_opts": [("1.0", "Teduh / normal"), ("1.15", "Kena matahari sore / lantai paling atas")],
            "cadr_lbl": "Rekomendasi CADR Minimal", "guide_href": f"{prefix}/id/air-fryer-low-watt-buying-guide/",
            "guide_txt": "📖 Baca: Panduan Memilih Air Fryer Low Watt →",
            "af_temp": "Suhu Oven (°C)", "af_min": "Waktu Oven (menit)", "af_out": "Saran Air Fryer",
        },
        "th": {
            "h1": "4 เครื่องมือคำนวณสำหรับบ้านและคอนโดฟรี",
            "sub": "คำนวณขนาด BTU แอร์, แปลงเวลาหม้อทอดไร้น้ำมัน, คำนวณค่าไฟเป็นบาท และค่า CADR กรองฝุ่น PM2.5",
            "ac_title": "เครื่องคำนวณขนาด BTU แอร์ตามขนาดห้อง",
            "ac_sub": "เลือกขนาด BTU แอร์ให้พอดีห้อง โดนแดดบ่ายหรืออยู่ชั้นบนสุดก็คำนวณเผื่อให้ครบ",
            "ac_unit": "BTU",
            "af_title": "แปลงเวลาเตาอบเป็นหม้อทอดไร้น้ำมัน + ตารางอาหารยอดฮิต",
            "af_sub": "แปลงอุณหภูมิและเวลาจากสูตรเตาอบเป็นหม้อทอดไร้น้ำมันได้ทันที",
            "af_foods": [("อกไก่ / สันในไก่", "180°C · 14–16 นาที"), ("เฟรนช์ฟรายส์แช่แข็ง", "190°C · 12–15 นาที"), ("หมูกรอบ (อบรอบสุดท้าย)", "200°C · 12–15 นาที"), ("แซลมอน", "180°C · 10–12 นาที"), ("ขนมปังปิ้ง", "170°C · 4–5 นาที")],
            "p_title": "คำนวณค่าไฟเครื่องใช้ไฟฟ้า (บาท / หน่วย)",
            "p_sub": "เลือกเครื่องใช้ไฟฟ้าหรือกรอกวัตต์ เพื่อดูค่าไฟต่อเดือนและต่อปีแบบชัดเจน",
            "presets": [("1400", "หม้อทอดไร้น้ำมัน (~1400W)"), ("600", "แอร์ Inverter (~600W เฉลี่ย)"), ("35", "เครื่องฟอกอากาศ PM2.5 (~35W)"), ("60", "พัดลมไอเย็น / พัดลมตั้งพื้น (~60W)"), ("180", "เครื่องดูดความชื้น (~180W)")],
            "w_lbl": "กำลังไฟ (วัตต์ W)", "h_lbl": "ใช้งานต่อวัน (ชั่วโมง)", "r_lbl": "ค่าไฟต่อหน่วย (บาท / หน่วย)",
            "rate": "4.2", "curr": "฿", "mo_lbl": "ค่าไฟโดยประมาณต่อเดือน", "yr_lbl": "ค่าไฟโดยประมาณต่อปี",
            "c_title": "คำนวณค่า CADR เครื่องฟอกอากาศ PM2.5",
            "c_sub": "กรอกขนาดห้อง (ตารางเมตร) เพื่อหาค่า CADR ที่กรองฝุ่น PM2.5 ได้ทันใจ",
            "area_lbl": "ขนาดห้อง (ตารางเมตร)", "air_lbl": "สภาพฝุ่นในพื้นที่",
            "air_opts": [("1.0", "ทั่วไป (คอนโด / ห้องนอน)"), ("1.35", "ฝุ่น PM2.5 สูงมาก / เลี้ยงสัตว์ / ใกล้ถนนใหญ่")],
            "sun_lbl": "ความร้อน / แสงแดด",
            "sun_opts": [("1.0", "ห้องนอน / ไม่โดนแดดจัด"), ("1.18", "ห้องโดนแดดบ่าย / ห้องนั่งเล่น / ชั้นบนสุด")],
            "cadr_lbl": "ค่า CADR ที่แนะนำขั้นต่ำ", "guide_href": f"{prefix}/th/air-purifier-pm25-buying-guide-thailand/",
            "guide_txt": "📖 อ่าน: วิธีเลือกเครื่องฟอกอากาศกรองฝุ่น PM2.5 →",
            "af_temp": "อุณหภูมิเตาอบ (°C)", "af_min": "เวลาเตาอบ (นาที)", "af_out": "ค่าที่แนะนำสำหรับหม้อทอดฯ",
        },
        "vi": {
            "h1": "4 Công Cụ Gia Đình Miễn Phí (Máy Lạnh, Nồi Chiên, Tiền Điện & CADR)",
            "sub": "Tính nhanh công suất BTU/HP máy lạnh, quy đổi nhiệt độ nồi chiên không dầu, tiền điện VNĐ và chỉ số CADR bụi mịn.",
            "ac_title": "Tính Công Suất Máy Lạnh (BTU / HP) Theo Diện Tích",
            "ac_sub": "Chọn đúng công suất máy lạnh cho phòng ngủ hay phòng khách chung cư để làm mát nhanh và tiết kiệm điện.",
            "ac_unit": "BTU",
            "af_title": "Quy Đổi Lò Nướng Sang Nồi Chiên Không Dầu & Bảng Nhiệt Độ",
            "af_sub": "Tự động quy đổi nhiệt độ và thời gian cho nồi chiên không dầu.",
            "af_foods": [("Ức gà / đùi gà", "180°C · 15–18 phút"), ("Khoai tây chiên đông lạnh", "190°C · 12–15 phút"), ("Thịt ba chỉ quay giòn bì", "180°C 20p → 200°C 10p"), ("Cá hồi áp chảo", "180°C · 10–12 phút"), ("Khoai lang nướng", "190°C · 25–30 phút")],
            "p_title": "Máy Tính Tiền Điện Đồ Gia Dụng (VNĐ)",
            "p_sub": "Ước tính số điện (kWh) và chi phí tiền điện hàng tháng/năm theo giá điện sinh hoạt.",
            "presets": [("1500", "Nồi chiên không dầu (~1500W)"), ("700", "Máy lạnh Inverter (~700W trung bình)"), ("40", "Máy lọc không khí PM2.5 (~40W)"), ("1000", "Máy làm sữa hạt khi nấu (~1000W)"), ("55", "Quạt điện / Quạt điều hòa (~55W)")],
            "w_lbl": "Công suất (Watt)", "h_lbl": "Số giờ dùng mỗi ngày", "r_lbl": "Giá điện (VNĐ / kWh)",
            "rate": "2500", "curr": "", "mo_lbl": "Tiền điện dự kiến mỗi tháng", "yr_lbl": "Tiền điện dự kiến mỗi năm",
            "c_title": "Tính Chỉ Số CADR Máy Lọc Không Khí PM2.5",
            "c_sub": "Nhập diện tích phòng (m²) để biết mức CADR tối thiểu giúp lọc sạch bụi mịn nhanh chóng.",
            "area_lbl": "Diện tích phòng (m²)", "air_lbl": "Mức độ bụi mịn / nhu cầu",
            "air_opts": [("1.0", "Tiêu chuẩn (phòng ngủ / chung cư)"), ("1.35", "Bụi mịn PM2.5 cao / nuôi thú cưng / mặt đường")],
            "sun_lbl": "Hướng nắng / nhiệt độ phòng",
            "sun_opts": [("1.0", "Phòng ngủ / ít nắng gắt"), ("1.18", "Hướng Tây nắng chiều / tầng áp mái / thông bếp")],
            "cadr_lbl": "Chỉ số CADR khuyến nghị tối thiểu", "guide_href": f"{prefix}/vi/may-loc-khong-khi-pm25-guide-vietnam/",
            "guide_txt": "📖 Đọc: Kinh nghiệm chọn máy lọc không khí PM2.5 →",
            "af_temp": "Nhiệt độ lò nướng (°C)", "af_min": "Thời gian lò (phút)", "af_out": "Gợi ý nồi chiên không dầu",
        },
    }[lang]
    p_opts = "".join(f'<option value="{w}">{lbl}</option>' for w, lbl in spec["presets"])
    a_opts = "".join(f'<option value="{v}">{lbl}</option>' for v, lbl in spec["air_opts"])
    s_opts = "".join(f'<option value="{v}">{lbl}</option>' for v, lbl in spec["sun_opts"])
    af_rows = "".join(f"<tr><td>{f}</td><td><strong>{v}</strong></td></tr>" for f, v in spec["af_foods"])
    suffix = " đ" if lang == "vi" else ""
    return f"""
<section class="hero">
  <span class="eyebrow">FREE INTERACTIVE TOOLS</span>
  <h1>{spec['h1']}</h1>
  <p>{spec['sub']}</p>
  <div class="pills" style="margin-top:12px">
    <a class="pill" style="text-decoration:none" href="#ac-tool">❄️ AC ({spec['ac_unit']})</a>
    <a class="pill" style="text-decoration:none" href="#airfryer-tool">🍟 Air Fryer</a>
    <a class="pill" style="text-decoration:none" href="#power-tool">💡 Electricity</a>
    <a class="pill" style="text-decoration:none" href="#calc-tool">⚡ PM2.5 CADR</a>
  </div>
</section>
<div class="tool-grid">
  <section class="tool-card" id="ac-tool">
    <div class="tool-head"><span class="tool-icon">❄️</span><div><h2>{spec['ac_title']}</h2><p class="meta">{spec['ac_sub']}</p></div></div>
    <div class="form-grid">
      <label>{spec['area_lbl']}<input type="number" id="ac-area" min="6" max="120" step="1" value="18"></label>
      <label>{spec['sun_lbl']}<select id="ac-sun">{s_opts}</select></label>
    </div>
    <div class="result-box" id="ac-result"></div>
  </section>

  <section class="tool-card" id="airfryer-tool">
    <div class="tool-head"><span class="tool-icon">🍟</span><div><h2>{spec['af_title']}</h2><p class="meta">{spec['af_sub']}</p></div></div>
    <div class="form-grid">
      <label>{spec['af_temp']}<input type="number" id="af-t" min="100" max="250" step="5" value="200"></label>
      <label>{spec['af_min']}<input type="number" id="af-m" min="2" max="120" step="1" value="20"></label>
    </div>
    <div class="result-box" id="af-result"></div>
    <div class="table-wrap" style="margin-top:14px"><table><tbody>{af_rows}</tbody></table></div>
  </section>

  <section class="tool-card" id="power-tool">
    <div class="tool-head"><span class="tool-icon">💡</span><div><h2>{spec['p_title']}</h2><p class="meta">{spec['p_sub']}</p></div></div>
    <div class="form-grid">
      <label>Preset<select id="p-preset">{p_opts}</select></label>
      <label>{spec['w_lbl']}<input type="number" id="p-watt" min="1" max="5000" step="5" value="{spec['presets'][0][0]}"></label>
      <label>{spec['h_lbl']}<input type="number" id="p-hours" min="0.2" max="24" step="0.2" value="1"></label>
      <label>{spec['r_lbl']}<input type="number" id="p-rate" min="0.1" max="10000" step="0.1" value="{spec['rate']}"></label>
    </div>
    <div class="result-box" id="p-result"></div>
    <div class="tool-links"><a href="{spec['guide_href']}">{spec['guide_txt']}</a></div>
  </section>

  <section class="tool-card" id="calc-tool">
    <div class="tool-head"><span class="tool-icon">⚡</span><div><h2>{spec['c_title']}</h2><p class="meta">{spec['c_sub']}</p></div></div>
    <div class="form-grid">
      <label>{spec['area_lbl']}<input type="number" id="c-area" min="5" max="150" step="1" value="25"></label>
      <label>{spec['air_lbl']}<select id="c-air">{a_opts}</select></label>
    </div>
    <div class="result-box" id="c-result"></div>
  </section>
</div>
<script>
(function(){{
  var acA=document.getElementById('ac-area'), acS=document.getElementById('ac-sun'), acR=document.getElementById('ac-result');
  function calcAC(){{
    var m2=Math.max(6,parseFloat(acA.value)||18), s=parseFloat(acS.value)||1;
    var btu=Math.ceil(m2*750*s/1000)*1000;
    var pk=btu<=5500?'1/2 PK':btu<=7500?'3/4 PK':btu<=10000?'1 PK':btu<=13500?'1.5 PK':btu<=19000?'2 PK':'2.5+ PK';
    var hp=btu<=9500?'1 HP':btu<=13000?'1.5 HP':btu<=19000?'2 HP':'2.5+ HP';
    var main='{lang}'==='id'?pk+' (~'+btu.toLocaleString()+' BTU)':btu.toLocaleString()+' BTU ('+hp+')';
    acR.innerHTML='<div class="res-grid"><div class="res-item"><span>Recommended AC Capacity</span><strong>'+main+'</strong><small>'+m2+' m² · Inverter recommended for lower electricity bills</small></div></div>';
  }}
  [acA,acS].forEach(function(el){{el.addEventListener('input',calcAC);el.addEventListener('change',calcAC);}});
  calcAC();

  var afT=document.getElementById('af-t'), afM=document.getElementById('af-m'), afR=document.getElementById('af-result');
  function calcAF(){{
    var t=Math.max(100,parseFloat(afT.value)||200), m=Math.max(2,parseFloat(afM.value)||20);
    var nt=Math.max(80,Math.round((t-15)/5)*5), nm=Math.max(2,Math.round(m*0.8));
    afR.innerHTML='<div class="res-grid"><div class="res-item"><span>{spec["af_out"]}</span><strong>'+nt+'°C · '+nm+' min</strong><small>Rule of thumb: −15°C to −20°C and ~20% less time than a conventional oven</small></div></div>';
  }}
  [afT,afM].forEach(function(el){{el.addEventListener('input',calcAF);el.addEventListener('change',calcAF);}});
  calcAF();

  var pre=document.getElementById('p-preset'), wEl=document.getElementById('p-watt'), hEl=document.getElementById('p-hours'), rEl=document.getElementById('p-rate'), pRes=document.getElementById('p-result');
  pre.addEventListener('change',function(){{wEl.value=pre.value;calcP();}});
  function calcP(){{
    var w=Math.max(1,parseFloat(wEl.value)||500), h=Math.min(24,Math.max(0.1,parseFloat(hEl.value)||1)), r=Math.max(0.1,parseFloat(rEl.value)||1);
    var dK=w*h/1000, mK=dK*30, mC=Math.round(mK*r), yC=Math.round(dK*365*r);
    pRes.innerHTML='<div class="res-grid">'+
      '<div class="res-item"><span>{spec["mo_lbl"]}</span><strong>{spec["curr"]}'+mC.toLocaleString()+'{suffix}</strong><small>'+dK.toFixed(2)+' kWh/day · '+mK.toFixed(1)+' kWh/month</small></div>'+
      '<div class="res-item"><span>{spec["yr_lbl"]}</span><strong>{spec["curr"]}'+yC.toLocaleString()+'{suffix}</strong><small>~'+(dK*365).toFixed(0)+' kWh/year</small></div></div>';
  }}
  [wEl,hEl,rEl].forEach(function(el){{el.addEventListener('input',calcP);el.addEventListener('change',calcP);}});
  calcP();
  var aEl=document.getElementById('c-area'), airEl=document.getElementById('c-air'), cRes=document.getElementById('c-result');
  function calcC(){{
    var m2=Math.max(5,parseFloat(aEl.value)||25), f=parseFloat(airEl.value)||1;
    var cadr=Math.ceil(m2*2.8*4.8*f/10)*10;
    cRes.innerHTML='<div class="res-grid"><div class="res-item"><span>{spec["cadr_lbl"]}</span><strong>'+cadr+'+ m³/h</strong><small>'+m2+' m² · ~4.8 ACH (HEPA H13 recommended)</small></div></div>';
  }}
  [aEl,airEl].forEach(function(el){{el.addEventListener('input',calcC);el.addEventListener('change',calcC);}});
  calcC();
}})();
</script>
"""


def tools_page_html(lang, prefix):
    if lang in ("id", "th", "vi"):
        return sea_tools_html(lang, prefix)
    if lang == "zh-TW":
        return f"""
<section class="hero">
  <span class="eyebrow">FREE INTERACTIVE TOOLS</span>
  <h1>免費居家實用工具箱（8 合 1）</h1>
  <p>無需註冊、資料只留在你的裝置。涵蓋冷氣／除濕機規格、氣炸鍋換算、租屋抄表電費與家電保養提醒。</p>
  <div class="pills" style="margin-top:12px">
    <a class="pill" style="text-decoration:none" href="#ac-tool">❄️ 冷氣坪數噸數</a>
    <a class="pill" style="text-decoration:none" href="#calc-tool">⚡ 除濕機／清淨機</a>
    <a class="pill" style="text-decoration:none" href="#airfryer-tool">🍟 氣炸鍋換算</a>
    <a class="pill" style="text-decoration:none" href="#power-tool">💡 家電電費試算</a>
    <a class="pill" style="text-decoration:none" href="#meter-tool">🧾 租屋抄表電費</a>
    <a class="pill" style="text-decoration:none" href="#maint-tool">🗓️ 濾網保養提醒</a>
    <a class="pill" style="text-decoration:none" href="#declutter-tool">✅ 30 天斷捨離</a>
    <a class="pill" style="text-decoration:none" href="#moving-tool">📦 搬家點交清單</a>
  </div>
</section>

<div class="tool-grid">
  <section class="tool-card" id="ac-tool">
    <div class="tool-head">
      <span class="tool-icon">❄️</span>
      <div>
        <h2>冷氣坪數 &amp; 冷凍噸數計算機（含西曬／頂樓）</h2>
        <p class="meta">輸入房間坪數與日照條件，精算建議冷房能力（kW / BTU / 噸數），買冷氣不怕不冷又省電。</p>
      </div>
    </div>
    <div class="form-grid">
      <label>房間大小（坪）<input type="number" id="ac-ping" min="2" max="40" step="0.5" value="6"></label>
      <label>日照與樓層條件
        <select id="ac-env">
          <option value="1.0" selected>一般室內（無西曬、非頂樓）</option>
          <option value="1.15">西曬／大面積落地窗</option>
          <option value="1.25">頂樓／鐵皮屋／開放式挑高</option>
          <option value="1.35">頂樓＋西曬（極熱環境）</option>
        </select>
      </label>
      <label>常駐人數
        <select id="ac-ppl">
          <option value="0" selected>1–2 人（一般臥室）</option>
          <option value="0.4">3–4 人（客廳／家庭）</option>
          <option value="0.8">5 人以上／常有熱源電腦</option>
        </select>
      </label>
    </div>
    <div class="result-box" id="ac-result"></div>
  </section>

  <section class="tool-card" id="calc-tool">
    <div class="tool-head">
      <span class="tool-icon">⚡</span>
      <div>
        <h2>除濕機 &amp; 空氣清淨機規格計算機</h2>
        <p class="meta">輸入房間坪數與環境條件，算出建議日除濕公升數與清淨機 CADR 值。</p>
      </div>
    </div>
    <div class="form-grid">
      <label>空間大小（坪）
        <input type="number" id="c-ping" min="1" max="80" step="0.5" value="8">
      </label>
      <label>環境潮濕程度
        <select id="c-humid">
          <option value="0.8">一般乾燥／中南部晴天居多</option>
          <option value="1.0" selected>台灣標準（北部／梅雨季）</option>
          <option value="1.25">極潮濕（山區／林口／淡水／靠海／地下室）</option>
        </select>
      </label>
      <label>是否有養寵物或過敏成員？
        <select id="c-pet">
          <option value="1.0" selected>一般家庭</option>
          <option value="1.3">有寵物／過敏／常開窗臨大馬路</option>
        </select>
      </label>
    </div>
    <div class="result-box" id="c-result"></div>
    <div class="tool-links">
      <a href="{prefix}/zh-TW/dehumidifier-taiwan-buying-guide/">📖 閱讀：台灣除濕機選購完整指南 →</a>
    </div>
  </section>

  <section class="tool-card" id="power-tool">
    <div class="tool-head">
      <span class="tool-icon">💡</span>
      <div>
        <h2>家電電費 &amp; 省電換機試算器</h2>
        <p class="meta">快速試算除濕機、冷氣、清淨機或電暖器每天／每月／每年的電費（依輸入電價估算）。</p>
      </div>
    </div>
    <div class="form-grid">
      <label>快速帶入常見家電
        <select id="p-preset">
          <option value="180" selected>除濕機（一級能效約 180W）</option>
          <option value="550">變頻冷氣（運轉平均約 550W）</option>
          <option value="35">空氣清淨機（中速約 35W）</option>
          <option value="1200">陶瓷電暖器（高檔約 1200W）</option>
          <option value="80">定頻電熱水瓶保溫（約 80W）</option>
          <option value="250">桌上型電腦＋螢幕（約 250W）</option>
        </select>
      </label>
      <label>消耗功率（瓦 W）
        <input type="number" id="p-watt" min="1" max="5000" step="5" value="180">
      </label>
      <label>每日使用時數（小時）
        <input type="number" id="p-hours" min="0.5" max="24" step="0.5" value="8">
      </label>
      <label>每度電價（新台幣）
        <input type="number" id="p-rate" min="1" max="15" step="0.1" value="3.5">
      </label>
    </div>
    <div class="result-box" id="p-result"></div>
    <div class="tool-links">
      <a href="{prefix}/zh-TW/dehumidifier-taiwan-buying-guide/">📖 除濕機省電挑選重點 →</a> ·
      <a href="{prefix}/zh-TW/cordless-vacuum-buying-guide/">📖 無線吸塵器選購指南 →</a>
    </div>
  </section>

  <section class="tool-card" id="airfryer-tool">
    <div class="tool-head">
      <span class="tool-icon">🍟</span>
      <div>
        <h2>氣炸鍋溫度時間換算器 &amp; 常見食材速查表</h2>
        <p class="meta">把食譜上的傳統烤箱溫度／時間自動換算成氣炸鍋建議值，並附常用料理參考。</p>
      </div>
    </div>
    <div class="form-grid">
      <label>原食譜烤箱溫度（°C）<input type="number" id="af-t" min="100" max="250" step="5" value="200"></label>
      <label>原食譜烤箱時間（分鐘）<input type="number" id="af-m" min="2" max="120" step="1" value="20"></label>
    </div>
    <div class="result-box" id="af-result"></div>
    <div class="table-wrap" style="margin-top:14px"><table>
      <thead><tr><th>常見食材</th><th>建議溫度／時間（依厚度微調）</th></tr></thead>
      <tbody>
        <tr><td>冷凍薯條 / 雞塊</td><td><strong>190°C · 12–15 分鐘</strong>（中途翻面一次）</td></tr>
        <tr><td>去骨雞腿排 / 雞翅</td><td><strong>180°C 12 分 → 200°C 4 分</strong>（皮朝下先烤再翻面搶酥）</td></tr>
        <tr><td>鮭魚菲力</td><td><strong>180°C · 10–12 分鐘</strong></td></tr>
        <tr><td>地瓜（中型）</td><td><strong>190°C · 25–30 分鐘</strong>（先戳洞）</td></tr>
        <tr><td>厚片吐司 / 可頌回烤</td><td><strong>165°C · 3–5 分鐘</strong></td></tr>
      </tbody>
    </table></div>
  </section>

  <section class="tool-card" id="meter-tool">
    <div class="tool-head">
      <span class="tool-icon">🧾</span>
      <div>
        <h2>租屋抄表電費速算器</h2>
        <p class="meta">輸入上期與本期獨立電表度數，馬上算出本月電費，並比較跟台電均價（約 3.5 元）的差距。</p>
      </div>
    </div>
    <div class="form-grid">
      <label>上期電表度數<input type="number" id="mt-prev" min="0" step="1" value="1240"></label>
      <label>本期電表度數<input type="number" id="mt-curr" min="0" step="1" value="1420"></label>
      <label>房東每度電價（新台幣）<input type="number" id="mt-rate" min="1" max="15" step="0.1" value="5.0"></label>
    </div>
    <div class="result-box" id="mt-result"></div>
  </section>

  <section class="tool-card" id="maint-tool">
    <div class="tool-head">
      <span class="tool-icon">🗓️</span>
      <div>
        <h2>居家家電保養 &amp; 濾網更換提醒器</h2>
        <p class="meta">每次清完點一下「今天已完成」，自動幫你算好下次該清洗或換濾網的日期（存在你的瀏覽器）。</p>
      </div>
    </div>
    <div class="checklist" id="maint-list"></div>
  </section>

  <section class="tool-card" id="declutter-tool">
    <div class="tool-head">
      <span class="tool-icon">✅</span>
      <div>
        <h2>30 天斷捨離互動打卡挑戰</h2>
        <p class="meta">每天只需 10 分鐘，點擊完成項目會自動保存在你的手機／電腦。</p>
      </div>
    </div>
    <div class="progress-wrap">
      <div class="progress-meta"><strong id="d-count">0 / 30 完成</strong><span id="d-pct">0%</span></div>
      <div class="progress-track"><div class="progress-bar" id="d-bar" style="width:0%"></div></div>
    </div>
    <div class="checklist" id="d-list"></div>
    <div class="tool-actions">
      <button type="button" class="btn-ghost" id="d-reset">重設全部進度</button>
    </div>
  </section>

  <section class="tool-card" id="moving-tool">
    <div class="tool-head">
      <span class="tool-icon">📦</span>
      <div>
        <h2>租屋搬家 &amp; 退租點交檢查清單</h2>
        <p class="meta">搬家前兩週到退租點交的 20 個必做步驟，避免漏東西或押金糾紛。</p>
      </div>
    </div>
    <div class="progress-wrap">
      <div class="progress-meta"><strong id="m-count">0 / 20 完成</strong><span id="m-pct">0%</span></div>
      <div class="progress-track"><div class="progress-bar" id="m-bar" style="width:0%"></div></div>
    </div>
    <div class="checklist" id="m-list"></div>
    <div class="tool-actions">
      <button type="button" class="btn-ghost" id="m-reset">重設搬家清單</button>
    </div>
  </section>
</div>

<script>
(function(){{
  var pingEl=document.getElementById('c-ping'), humEl=document.getElementById('c-humid'), petEl=document.getElementById('c-pet'), resEl=document.getElementById('c-result');
  function calc(){{
    var ping=Math.max(1, parseFloat(pingEl.value)||8);
    var hum=parseFloat(humEl.value)||1;
    var pet=parseFloat(petEl.value)||1;
    var sqm=ping*3.3058;
    var lday=Math.ceil(ping*1.0*hum);
    var ldayMax=Math.ceil(ping*1.25*hum);
    var cadr=Math.ceil(sqm*2.8*4.5*pet/10)*10;
    resEl.innerHTML='<div class="res-grid">'+
      '<div class="res-item"><span>建議除濕能力</span><strong>'+Math.max(6,lday)+' – '+Math.max(8,ldayMax)+' 公升／日</strong><small>依台灣經濟部 B 式標準估算，買略大不買剛好更安靜省電</small></div>'+
      '<div class="res-item"><span>建議清淨機 CADR</span><strong>'+cadr+' m³/h 以上</strong><small>約 '+Math.round(sqm)+' m²（'+ping+' 坪）每小時換氣 4–5 次</small></div>'+
      '</div>';
  }}
  [pingEl,humEl,petEl].forEach(function(el){{el.addEventListener('input',calc);el.addEventListener('change',calc);}});
  calc();

  var preEl=document.getElementById('p-preset'), wEl=document.getElementById('p-watt'), hEl=document.getElementById('p-hours'), rEl=document.getElementById('p-rate'), pRes=document.getElementById('p-result');
  preEl.addEventListener('change',function(){{wEl.value=preEl.value;calcPower();}});
  function calcPower(){{
    var w=Math.max(1,parseFloat(wEl.value)||180), h=Math.min(24,Math.max(0.5,parseFloat(hEl.value)||8)), r=Math.max(0.5,parseFloat(rEl.value)||3.5);
    var dayKwh=w*h/1000, monKwh=dayKwh*30, yrCost=Math.round(dayKwh*365*r);
    var monCost=Math.round(monKwh*r), save30=Math.round(yrCost*0.3);
    pRes.innerHTML='<div class="res-grid">'+
      '<div class="res-item"><span>每月預估電費</span><strong>約 NT$ '+monCost.toLocaleString()+'</strong><small>每日約 '+dayKwh.toFixed(2)+' 度（每月 '+monKwh.toFixed(1)+' 度）</small></div>'+
      '<div class="res-item"><span>每年預估電費</span><strong>約 NT$ '+yrCost.toLocaleString()+'</strong><small>若改用省電 30% 一級能效機種，年省約 NT$ '+save30.toLocaleString()+'</small></div>'+
      '</div>';
  }}
  [wEl,hEl,rEl].forEach(function(el){{el.addEventListener('input',calcPower);el.addEventListener('change',calcPower);}});
  calcPower();

  var acP=document.getElementById('ac-ping'), acE=document.getElementById('ac-env'), acU=document.getElementById('ac-ppl'), acR=document.getElementById('ac-result');
  function calcAC(){{
    var p=Math.max(2,parseFloat(acP.value)||6), env=parseFloat(acE.value)||1, ppl=parseFloat(acU.value)||0;
    var kw=(p*0.58*env+ppl);
    var btu=Math.ceil(kw*3412/500)*500;
    var tons=(kw/2.8).toFixed(1);
    acR.innerHTML='<div class="res-grid">'+
      '<div class="res-item"><span>建議冷房能力（kW）</span><strong>'+kw.toFixed(1)+' kW 以上</strong><small>約 '+btu.toLocaleString()+' BTU（約 '+tons+' 冷凍噸）</small></div>'+
      '<div class="res-item"><span>挑選小提醒</span><strong>建議買大不買小</strong><small>變頻冷氣略大一級可更快降溫並轉低頻運轉，更安靜省電</small></div></div>';
  }}
  [acP,acE,acU].forEach(function(el){{el.addEventListener('input',calcAC);el.addEventListener('change',calcAC);}});
  calcAC();

  var afT=document.getElementById('af-t'), afM=document.getElementById('af-m'), afR=document.getElementById('af-result');
  function calcAF(){{
    var t=Math.max(100,parseFloat(afT.value)||200), m=Math.max(2,parseFloat(afM.value)||20);
    var nt=Math.max(80,Math.round((t-15)/5)*5), nm=Math.max(2,Math.round(m*0.8));
    afR.innerHTML='<div class="res-grid"><div class="res-item"><span>建議氣炸鍋設定</span><strong>'+nt+'°C · 約 '+nm+' 分鐘</strong><small>經驗法則：比烤箱降 15–20°C、時間縮短約 20%，最後 3 分鐘可拉出確認熟度</small></div></div>';
  }}
  [afT,afM].forEach(function(el){{el.addEventListener('input',calcAF);el.addEventListener('change',calcAF);}});
  calcAF();

  var mp=document.getElementById('mt-prev'), mc=document.getElementById('mt-curr'), mr=document.getElementById('mt-rate'), mRes=document.getElementById('mt-result');
  function calcMt(){{
    var diff=Math.max(0,(parseFloat(mc.value)||0)-(parseFloat(mp.value)||0));
    var rate=Math.max(0.5,parseFloat(mr.value)||5), total=Math.round(diff*rate), std=Math.round(diff*3.5), gap=total-std;
    mRes.innerHTML='<div class="res-grid">'+
      '<div class="res-item"><span>本期用電與應繳金額</span><strong>NT$ '+total.toLocaleString()+'</strong><small>本期使用 '+diff+' 度 × NT$ '+rate+'/度</small></div>'+
      '<div class="res-item"><span>與台電參考均價（3.5元）差距</span><strong>'+(gap>=0?'多 NT$ '+gap.toLocaleString():'省 NT$ '+Math.abs(gap).toLocaleString())+'</strong><small>實際台電累進電價依夏月／非夏月帳單為準</small></div></div>';
  }}
  [mp,mc,mr].forEach(function(el){{el.addEventListener('input',calcMt);el.addEventListener('change',calcMt);}});
  calcMt();

  var MKEY='bhl_maint_zh';
  var mData=JSON.parse(localStorage.getItem(MKEY)||'{{}}');
  var mItems=[
    ['ac_filter','冷氣防塵濾網清洗',14],['dehum_filter','除濕機進風濾網清洗',30],
    ['hepa','空氣清淨機 HEPA 濾網檢查／更換',180],['washer','洗衣機槽清潔（過碳酸鈉）',30],
    ['bed','床單被套換洗與除蟎',14],['fridge','冰箱過期清查與層板擦拭',60],
    ['drain','浴室排水孔毛髮與水垢清理',14],['vacuum','無線吸塵器濾網水洗陰乾',30]
  ];
  function renderMaint(){{
    var el=document.getElementById('maint-list'); el.innerHTML='';
    var now=Date.now();
    mItems.forEach(function(it){{
      var id=it[0], name=it[1], days=it[2], last=mData[id];
      var status='尚未記錄（建議每 '+days+' 天一次）';
      if(last){{
        var due=last+days*86400000, left=Math.ceil((due-now)/86400000);
        var dStr=new Date(due).toISOString().slice(0,10);
        status=left<=0?'⚠️ 已到期（應於 '+dStr+' 處理）':'✅ 下次：'+dStr+'（還剩 '+left+' 天）';
      }}
      var box=document.createElement('div');
      box.className='chk-item'; box.style.flexDirection='column'; box.style.justifyContent='space-between';
      box.innerHTML='<div><strong>'+name+'</strong><br><small style="color:var(--muted)">'+status+'</small></div>'+
        '<button type="button" class="icon-btn" style="margin-top:8px;width:fit-content">✓ 記錄今天已完成</button>';
      box.querySelector('button').addEventListener('click',function(){{
        mData[id]=Date.now(); localStorage.setItem(MKEY,JSON.stringify(mData)); renderMaint();
      }});
      el.appendChild(box);
    }});
  }}
  renderMaint();

  function mountChecklist(key, tasks, listId, countId, pctId, barId, resetId, confirmTxt){{
    var done=JSON.parse(localStorage.getItem(key)||'[]');
    var listEl=document.getElementById(listId);
    function render(){{
      listEl.innerHTML='';
      tasks.forEach(function(t,i){{
        var checked=done.indexOf(i)!==-1;
        var lbl=document.createElement('label');
        lbl.className='chk-item'+(checked?' is-done':'');
        lbl.innerHTML='<input type="checkbox"'+(checked?' checked':'')+'><span>'+t+'</span>';
        lbl.querySelector('input').addEventListener('change',function(e){{
          if(e.target.checked){{if(done.indexOf(i)===-1)done.push(i);}}
          else{{done=done.filter(function(x){{return x!==i;}});}}
          localStorage.setItem(key,JSON.stringify(done));
          render();
        }});
        listEl.appendChild(lbl);
      }});
      var pct=Math.round(done.length/tasks.length*100);
      document.getElementById(countId).textContent=done.length+' / '+tasks.length+' 完成';
      document.getElementById(pctId).textContent=pct+'%';
      document.getElementById(barId).style.width=pct+'%';
    }}
    document.getElementById(resetId).addEventListener('click',function(){{
      if(confirm(confirmTxt)){{done=[];localStorage.setItem(key,'[]');render();}}
    }});
    render();
  }}

  mountChecklist('bhl_declutter_zh',[
    'Day 1：清空皮夾發票、過期集點卡','Day 2：丟掉冰箱過期醬料與食材','Day 3：整理玄關穿不到的鞋子',
    'Day 4：清出浴室空瓶與過期試用包','Day 5：處理茶几／餐桌雜物','Day 6：淘汰變形或泛黃的襪子內衣',
    'Day 7：整理書桌電線與壞掉的充電線','Day 8：清點醫藥箱過期藥品（依規定回收）','Day 9：整理廚房抽屜免洗餐具與塑膠袋',
    'Day 10：清出超過一年沒穿的上衣','Day 11：整理化妝品／保養品過期品','Day 12：丟掉破損毛巾與抹布',
    'Day 13：處理積灰塵的舊雜誌與廣告傳單','Day 14：整理冷凍庫不明冰塊與過期肉品','Day 15：清出少用的保溫瓶與馬克杯',
    'Day 16：整理衣櫃外套與換季衣物','Day 17：淘汰乾掉的原子筆與文具','Day 18：清理床頭櫃雜物',
    'Day 19：整理包包內層與備用購物袋','Day 20：檢視零食櫃與茶包期限','Day 21：整理陽台不用的花盆與清潔工具',
    'Day 22：刪除手機裡模糊截圖 50 張','Day 23：取消 5 個不看的廣告電子報','Day 24：整理電視櫃與說明書',
    'Day 25：清出不合身的褲子與裙子','Day 26：整理儲藏室／床底收納箱','Day 27：檢視家中多餘的延長線與轉接頭',
    'Day 28：整理保養工具、針線與五金盒','Day 29：打包捐贈或二手賣出的物品','Day 30：拍一張整齊房間照並建立「一進一出」規則'
  ],'d-list','d-count','d-pct','d-bar','d-reset','確定要重設 30 天進度嗎？');

  mountChecklist('bhl_moving_zh',[
    '1. 提前 30 天通知原房東不續約並確認點交日','2. 預約搬家公司或貨車（確認樓層費與電梯）',
    '3. 準備紙箱、氣泡紙、封箱膠帶與粗麥克筆','4. 打包前先斷捨離大型家具與不穿衣物',
    '5. 重要證件、合約、存摺、珠寶獨立裝隨身包','6. 申請寬頻網路／第四台移機或退租',
    '7. 更改銀行、網購（蝦皮／momo）、帳單收件地址','8. 搬家前 1 週開始清空消耗冰箱食材',
    '9. 搬家前 24 小時拔除冰箱插頭並退冰擦乾','10. 每個紙箱側面與上方寫明「房間＋內容物」',
    '11. 準備「第一晚救急箱」（盥洗、換洗衣、充電器、剪刀）','12. 拆下自己加裝的無痕掛鉤與濾水器',
    '13. 清空陽台、鞋櫃與信箱殘留信件','14. 拍照記錄舊屋清潔後牆面、地板與家電狀況',
    '15. 抄下並拍照存證舊屋水表、電表、瓦斯表度數','16. 確認結清水電瓦斯費並拿回租屋押金',
    '17. 歸還全部鑰匙、磁扣與遙控器','18. 入住新家先拍「原始屋況與原有瑕疵」留底',
    '19. 確認新家熱水器、冷氣、插座與門鎖正常','20. 新家換鎖或重設電子鎖密碼確保安全'
  ],'m-list','m-count','m-pct','m-bar','m-reset','確定要重設搬家清單嗎？');
}})();
</script>
"""
    return f"""
<section class="hero">
  <span class="eyebrow">FREE INTERACTIVE TOOLS</span>
  <h1>Free Home Tools Suite (7-in-1)</h1>
  <p>No sign-up needed. Everything runs privately in your browser—AC BTU sizing, air fryer converter, electricity cost, maintenance reminders, and checklists.</p>
  <div class="pills" style="margin-top:12px">
    <a class="pill" style="text-decoration:none" href="#ac-tool">❄️ AC BTU Sizing</a>
    <a class="pill" style="text-decoration:none" href="#calc-tool">⚡ Dehumidifier/CADR</a>
    <a class="pill" style="text-decoration:none" href="#airfryer-tool">🍟 Air Fryer Converter</a>
    <a class="pill" style="text-decoration:none" href="#power-tool">💡 Electricity Cost</a>
    <a class="pill" style="text-decoration:none" href="#maint-tool">🗓️ Maintenance Tracker</a>
    <a class="pill" style="text-decoration:none" href="#declutter-tool">✅ 30-Day Declutter</a>
    <a class="pill" style="text-decoration:none" href="#moving-tool">📦 Moving Checklist</a>
  </div>
</section>

<div class="tool-grid">
  <section class="tool-card" id="ac-tool">
    <div class="tool-head"><span class="tool-icon">❄️</span><div><h2>Air Conditioner BTU Sizing Calculator</h2><p class="meta">Estimate the right window or mini-split AC BTU capacity for your room.</p></div></div>
    <div class="form-grid">
      <label>Room Size (sq ft)<input type="number" id="ac-sqft" min="80" max="2000" step="25" value="300"></label>
      <label>Sun Exposure
        <select id="ac-sun">
          <option value="1.0" selected>Average shade</option>
          <option value="1.1">Heavily sunny / south-west facing (+10%)</option>
          <option value="0.9">Heavily shaded (-10%)</option>
        </select>
      </label>
      <label>Extra Occupants (over 2 people)<input type="number" id="ac-occ" min="0" max="10" step="1" value="0"></label>
    </div>
    <div class="result-box" id="ac-result"></div>
  </section>

  <section class="tool-card" id="calc-tool">
    <div class="tool-head">
      <span class="tool-icon">⚡</span>
      <div>
        <h2>Dehumidifier &amp; Air Purifier Sizing Calculator</h2>
        <p class="meta">Enter your room size and conditions to get recommended DOE pints/day and CADR ratings.</p>
      </div>
    </div>
    <div class="form-grid">
      <label>Room Size (sq ft)
        <input type="number" id="c-sqft" min="50" max="3500" step="25" value="350">
      </label>
      <label>Dampness Level
        <select id="c-humid">
          <option value="0.85">Moderately Damp (musty only in humid weather)</option>
          <option value="1.0" selected>Very Damp (consistently humid / basement)</option>
          <option value="1.3">Wet / Coastal (condensation on windows or walls)</option>
        </select>
      </label>
      <label>Air Quality Needs
        <select id="c-pet">
          <option value="1.0" selected>Standard household</option>
          <option value="1.3">Pets, allergies, or smoke sensitivity</option>
        </select>
      </label>
    </div>
    <div class="result-box" id="c-result"></div>
    <div class="tool-links">
      <a href="{prefix}/en/dehumidifier-size-buying-guide/">📖 Read: Complete Dehumidifier Sizing Guide →</a>
    </div>
  </section>

  <section class="tool-card" id="power-tool">
    <div class="tool-head">
      <span class="tool-icon">💡</span>
      <div>
        <h2>Appliance Electricity Cost &amp; Energy Savings Calculator</h2>
        <p class="meta">Estimate monthly and annual power costs for dehumidifiers, AC units, space heaters, and purifiers.</p>
      </div>
    </div>
    <div class="form-grid">
      <label>Common Appliance Preset
        <select id="p-preset">
          <option value="450" selected>35-Pint Dehumidifier (~450W)</option>
          <option value="1500">Portable Space Heater (1500W)</option>
          <option value="900">Window AC Unit (~900W avg)</option>
          <option value="40">HEPA Air Purifier (40W)</option>
          <option value="200">Desktop PC + Monitor (200W)</option>
        </select>
      </label>
      <label>Wattage (W)
        <input type="number" id="p-watt" min="1" max="5000" step="5" value="450">
      </label>
      <label>Hours Per Day
        <input type="number" id="p-hours" min="0.5" max="24" step="0.5" value="8">
      </label>
      <label>Electricity Rate ($ / kWh)
        <input type="number" id="p-rate" min="0.05" max="1.0" step="0.01" value="0.16">
      </label>
    </div>
    <div class="result-box" id="p-result"></div>
    <div class="tool-links">
      <a href="{prefix}/en/dehumidifier-size-buying-guide/">📖 Energy-efficient dehumidifier guide →</a> ·
      <a href="{prefix}/en/cordless-vs-corded-vacuum-guide/">📖 Cordless vs. corded vacuum guide →</a>
    </div>
  </section>

  <section class="tool-card" id="airfryer-tool">
    <div class="tool-head"><span class="tool-icon">🍟</span><div><h2>Oven-to-Air-Fryer Converter &amp; Cheat Sheet</h2><p class="meta">Instantly convert conventional oven recipes (°F) to air fryer temperature and time.</p></div></div>
    <div class="form-grid">
      <label>Oven Temperature (°F)<input type="number" id="af-t" min="200" max="475" step="5" value="400"></label>
      <label>Oven Time (minutes)<input type="number" id="af-m" min="2" max="120" step="1" value="20"></label>
    </div>
    <div class="result-box" id="af-result"></div>
    <div class="table-wrap" style="margin-top:14px"><table>
      <thead><tr><th>Everyday Food</th><th>Typical Air Fryer Setting</th></tr></thead>
      <tbody>
        <tr><td>Frozen French Fries</td><td><strong>380°F · 12–15 min</strong> (shake halfway)</td></tr>
        <tr><td>Boneless Chicken Breast</td><td><strong>360°F · 14–16 min</strong></td></tr>
        <tr><td>Salmon Fillets</td><td><strong>370°F · 9–11 min</strong></td></tr>
        <tr><td>Roasted Broccoli / Brussels Sprouts</td><td><strong>380°F · 10–12 min</strong></td></tr>
      </tbody>
    </table></div>
  </section>

  <section class="tool-card" id="maint-tool">
    <div class="tool-head"><span class="tool-icon">🗓️</span><div><h2>Home Filter &amp; Appliance Maintenance Tracker</h2><p class="meta">Log when you last cleaned or swapped filters—auto-calculates next due dates privately in your browser.</p></div></div>
    <div class="checklist" id="maint-list"></div>
  </section>

  <section class="tool-card" id="declutter-tool">
    <div class="tool-head">
      <span class="tool-icon">✅</span>
      <div>
        <h2>30-Day Interactive Declutter Tracker</h2>
        <p class="meta">10 minutes a day. Your checkboxes save automatically in your browser.</p>
      </div>
    </div>
    <div class="progress-wrap">
      <div class="progress-meta"><strong id="d-count">0 / 30 completed</strong><span id="d-pct">0%</span></div>
      <div class="progress-track"><div class="progress-bar" id="d-bar" style="width:0%"></div></div>
    </div>
    <div class="checklist" id="d-list"></div>
    <div class="tool-actions">
      <button type="button" class="btn-ghost" id="d-reset">Reset progress</button>
    </div>
  </section>

  <section class="tool-card" id="moving-tool">
    <div class="tool-head">
      <span class="tool-icon">📦</span>
      <div>
        <h2>Apartment Moving &amp; Security Deposit Checklist</h2>
        <p class="meta">20 essential steps from 30 days out to move-in day—saved right in your browser.</p>
      </div>
    </div>
    <div class="progress-wrap">
      <div class="progress-meta"><strong id="m-count">0 / 20 completed</strong><span id="m-pct">0%</span></div>
      <div class="progress-track"><div class="progress-bar" id="m-bar" style="width:0%"></div></div>
    </div>
    <div class="checklist" id="m-list"></div>
    <div class="tool-actions">
      <button type="button" class="btn-ghost" id="m-reset">Reset moving list</button>
    </div>
  </section>
</div>

<script>
(function(){{
  var sqftEl=document.getElementById('c-sqft'), humEl=document.getElementById('c-humid'), petEl=document.getElementById('c-pet'), resEl=document.getElementById('c-result');
  function calc(){{
    var sqft=Math.max(50, parseFloat(sqftEl.value)||350);
    var hum=parseFloat(humEl.value)||1;
    var pet=parseFloat(petEl.value)||1;
    var pints=Math.max(20, Math.min(70, Math.round((sqft/500*22*hum)/5)*5));
    var cfm=Math.ceil(sqft*0.65*pet/10)*10;
    resEl.innerHTML='<div class="res-grid">'+
      '<div class="res-item"><span>Recommended Dehumidifier</span><strong>'+pints+' – '+(pints+10)+' Pints / Day</strong><small>DOE 2019 standard rating (slightly oversizing runs quieter)</small></div>'+
      '<div class="res-item"><span>Recommended Purifier CADR</span><strong>'+cfm+'+ CFM</strong><small>Targets ~4.8 air changes per hour for '+sqft+' sq ft</small></div>'+
      '</div>';
  }}
  [sqftEl,humEl,petEl].forEach(function(el){{el.addEventListener('input',calc);el.addEventListener('change',calc);}});
  calc();

  var preEl=document.getElementById('p-preset'), wEl=document.getElementById('p-watt'), hEl=document.getElementById('p-hours'), rEl=document.getElementById('p-rate'), pRes=document.getElementById('p-result');
  preEl.addEventListener('change',function(){{wEl.value=preEl.value;calcPower();}});
  function calcPower(){{
    var w=Math.max(1,parseFloat(wEl.value)||450), h=Math.min(24,Math.max(0.5,parseFloat(hEl.value)||8)), r=Math.max(0.01,parseFloat(rEl.value)||0.16);
    var dayKwh=w*h/1000, monKwh=dayKwh*30, monCost=(monKwh*r).toFixed(2), yrCost=(dayKwh*365*r).toFixed(0), save30=(dayKwh*365*r*0.3).toFixed(0);
    pRes.innerHTML='<div class="res-grid">'+
      '<div class="res-item"><span>Estimated Monthly Cost</span><strong>$'+monCost+' / mo</strong><small>'+dayKwh.toFixed(2)+' kWh/day ('+monKwh.toFixed(1)+' kWh/month)</small></div>'+
      '<div class="res-item"><span>Estimated Yearly Cost</span><strong>$'+yrCost+' / yr</strong><small>Upgrading to a 30% more efficient Energy Star unit saves ~$'+save30+'/yr</small></div>'+
      '</div>';
  }}
  [wEl,hEl,rEl].forEach(function(el){{el.addEventListener('input',calcPower);el.addEventListener('change',calcPower);}});
  calcPower();

  var acS=document.getElementById('ac-sqft'), acSun=document.getElementById('ac-sun'), acOcc=document.getElementById('ac-occ'), acR=document.getElementById('ac-result');
  function calcAC(){{
    var sq=Math.max(80,parseFloat(acS.value)||300), sun=parseFloat(acSun.value)||1, occ=Math.max(0,parseInt(acOcc.value)||0);
    var btu=Math.ceil((sq*22*sun+occ*600)/500)*500;
    acR.innerHTML='<div class="res-grid"><div class="res-item"><span>Recommended AC Capacity</span><strong>'+btu.toLocaleString()+' BTU</strong><small>Based on '+sq+' sq ft (Energy Star inverter unit recommended)</small></div></div>';
  }}
  [acS,acSun,acOcc].forEach(function(el){{el.addEventListener('input',calcAC);el.addEventListener('change',calcAC);}});
  calcAC();

  var afT=document.getElementById('af-t'), afM=document.getElementById('af-m'), afR=document.getElementById('af-result');
  function calcAF(){{
    var t=Math.max(200,parseFloat(afT.value)||400), m=Math.max(2,parseFloat(afM.value)||20);
    var nt=Math.max(175,Math.round((t-25)/5)*5), nm=Math.max(2,Math.round(m*0.8));
    afR.innerHTML='<div class="res-grid"><div class="res-item"><span>Recommended Air Fryer Setting</span><strong>'+nt+'°F · ~'+nm+' min</strong><small>Standard rule: lower temp by 25°F and reduce cooking time by ~20%</small></div></div>';
  }}
  [afT,afM].forEach(function(el){{el.addEventListener('input',calcAF);el.addEventListener('change',calcAF);}});
  calcAF();

  var MKEY='bhl_maint_en';
  var mData=JSON.parse(localStorage.getItem(MKEY)||'{{}}');
  var mItems=[
    ['hvac','HVAC / AC Air Filter Check',30],['dehum','Dehumidifier Intake Filter Rinse',30],
    ['hepa','Air Purifier HEPA Replacement',180],['washer','Washer Drum Tub-Clean Cycle',30],
    ['fridge','Fridge Coils & Deep Clean',90],['vacuum','Cordless Vacuum Filter Wash',30]
  ];
  function renderMaint(){{
    var el=document.getElementById('maint-list'); el.innerHTML='';
    var now=Date.now();
    mItems.forEach(function(it){{
      var id=it[0], name=it[1], days=it[2], last=mData[id];
      var status='Not logged yet (every '+days+' days)';
      if(last){{
        var due=last+days*86400000, left=Math.ceil((due-now)/86400000);
        var dStr=new Date(due).toISOString().slice(0,10);
        status=left<=0?'⚠️ Overdue (was due '+dStr+')':'✅ Next due: '+dStr+' ('+left+' days left)';
      }}
      var box=document.createElement('div');
      box.className='chk-item'; box.style.flexDirection='column'; box.style.justifyContent='space-between';
      box.innerHTML='<div><strong>'+name+'</strong><br><small style="color:var(--muted)">'+status+'</small></div>'+
        '<button type="button" class="icon-btn" style="margin-top:8px;width:fit-content">✓ Done Today</button>';
      box.querySelector('button').addEventListener('click',function(){{
        mData[id]=Date.now(); localStorage.setItem(MKEY,JSON.stringify(mData)); renderMaint();
      }});
      el.appendChild(box);
    }});
  }}
  renderMaint();

  function mountChecklist(key, tasks, listId, countId, pctId, barId, resetId, confirmTxt){{
    var done=JSON.parse(localStorage.getItem(key)||'[]');
    var listEl=document.getElementById(listId);
    function render(){{
      listEl.innerHTML='';
      tasks.forEach(function(t,i){{
        var checked=done.indexOf(i)!==-1;
        var lbl=document.createElement('label');
        lbl.className='chk-item'+(checked?' is-done':'');
        lbl.innerHTML='<input type="checkbox"'+(checked?' checked':'')+'><span>'+t+'</span>';
        lbl.querySelector('input').addEventListener('change',function(e){{
          if(e.target.checked){{if(done.indexOf(i)===-1)done.push(i);}}
          else{{done=done.filter(function(x){{return x!==i;}});}}
          localStorage.setItem(key,JSON.stringify(done));
          render();
        }});
        listEl.appendChild(lbl);
      }});
      var pct=Math.round(done.length/tasks.length*100);
      document.getElementById(countId).textContent=done.length+' / '+tasks.length+' completed';
      document.getElementById(pctId).textContent=pct+'%';
      document.getElementById(barId).style.width=pct+'%';
    }}
    document.getElementById(resetId).addEventListener('click',function(){{
      if(confirm(confirmTxt)){{done=[];localStorage.setItem(key,'[]');render();}}
    }});
    render();
  }}

  mountChecklist('bhl_declutter_en',[
    'Day 1: Clear wallet receipts & expired cards','Day 2: Toss expired fridge condiments','Day 3: Edit entryway shoes',
    'Day 4: Clear empty shower bottles & old samples','Day 5: Reset coffee table / dining surface','Day 6: Toss worn-out socks & underwear',
    'Day 7: Detangle desk cords & broken chargers','Day 8: Check medicine cabinet expiry dates','Day 9: Clear kitchen junk drawer',
    'Day 10: Donate 5 tops you skipped all year','Day 11: Edit bathroom skincare & makeup','Day 12: Retire frayed towels & rags',
    'Day 13: Recycle old magazines & mail piles','Day 14: Clear mystery items from freezer','Day 15: Thin out excess mugs & tumblers',
    'Day 16: Sort coat closet & outerwear','Day 17: Test pens & toss dry markers','Day 18: Clear nightstand drawers',
    'Day 19: Empty everyday bags & reusable totes','Day 20: Check pantry snacks & spices','Day 21: Tidy laundry area supplies',
    'Day 22: Delete 50 blurry photos/screenshots','Day 23: Unsubscribe from 5 promo emails','Day 24: Recycle old appliance manuals',
    'Day 25: Edit jeans & pants that no longer fit','Day 26: Tackle one under-bed bin','Day 27: Check spare cables & adapters',
    'Day 28: Tidy toolbox & household hardware','Day 29: Drop off your donation box','Day 30: Adopt the one-in, one-out rule'
  ],'d-list','d-count','d-pct','d-bar','d-reset','Reset your 30-day progress?');

  mountChecklist('bhl_moving_en',[
    '1. Give written move-out notice to landlord (30–60 days)','2. Book movers or rental truck & confirm elevator access',
    '3. Gather boxes, packing tape, bubble wrap, and markers','4. Declutter and donate bulky items before packing',
    '5. Pack passports, lease, IDs, and valuables in a carry bag','6. Schedule internet & utility transfer/cancellation dates',
    '7. Submit mail forwarding & update bank/delivery addresses','8. Eat down pantry and freezer staples 1 week prior',
    '9. Defrost and wipe dry the refrigerator 24 hours before','10. Label every box on the side with Room + Contents',
    '11. Pack a "First-Night Essentials" box (toiletries, chargers, sheets)','12. Patch small nail holes & remove adhesive hooks',
    '13. Deep clean oven, fridge, and bathroom for deposit return','14. Take timestamped photos & video of the empty old unit',
    '15. Photograph final electric, water, and gas meter readings','16. Return all keys, fobs, and garage openers in person',
    '17. Confirm forwarding address for security deposit refund','18. Walk through new place & photo-document existing wear',
    '19. Test HVAC, hot water, smoke detectors, and all locks','20. Unpack bedroom and bathroom first on night one'
  ],'m-list','m-count','m-pct','m-bar','m-reset','Reset your moving checklist?');
}})();
</script>
"""


# ---------------------------------------------------------------- Styles & Shell

CSS = """
:root{
  --bg:#f8f7f3;--card:#ffffff;--ink:#181c20;--muted:#5b6470;--brand:#0f766e;--brand2:#115e59;
  --line:#e5e2d8;--soft:#edf7f5;--warn-bg:#fffbeb;--warn-line:#fde68a;--shadow:0 4px 20px rgba(15,23,42,.05);
}
[data-theme="dark"]{
  --bg:#0f1316;--card:#171d21;--ink:#edf1f5;--muted:#9aa6b2;--brand:#2dd4bf;--brand2:#5eead4;
  --line:#263038;--soft:#142829;--warn-bg:#292211;--warn-line:#5c4813;--shadow:0 4px 24px rgba(0,0,0,.35);
}
*{box-sizing:border-box}html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.8 system-ui,-apple-system,"Segoe UI","Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif;transition:background .2s,color .2s}
a{color:var(--brand);text-underline-offset:3px}a:hover{color:var(--brand2)}
.wrap{max-width:920px;margin:0 auto;padding:0 20px}
.narrow{max-width:780px;margin:0 auto}
.progress-top{position:fixed;top:0;left:0;height:3px;width:0;background:var(--brand);z-index:100;transition:width .08s}
header{position:sticky;top:0;z-index:50;background:color-mix(in srgb,var(--card) 92%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
header .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:66px;flex-wrap:wrap;padding-top:6px;padding-bottom:6px}
.logo{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:19px;text-decoration:none;color:var(--ink);letter-spacing:-.01em}
.logo-mark{width:30px;height:30px;border-radius:8px;display:inline-block}
nav{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
nav a{text-decoration:none;color:var(--muted);font-size:15px;font-weight:500}
nav a:hover,nav a.active{color:var(--brand)}
.icon-btn{background:var(--soft);border:1px solid var(--line);color:var(--ink);border-radius:9px;padding:6px 10px;cursor:pointer;font-size:14px;font-weight:600}
.icon-btn:hover{border-color:var(--brand)}
.hero{padding:44px 0 26px}
.eyebrow{display:inline-block;font-size:12px;font-weight:800;letter-spacing:.08em;color:var(--brand);background:var(--soft);padding:4px 10px;border-radius:99px;margin-bottom:12px}
.hero h1{font-size:36px;line-height:1.25;margin:0 0 12px;letter-spacing:-.02em}
.hero p{color:var(--muted);font-size:18px;margin:0 0 20px;max-width:650px}
.hero-actions{display:flex;gap:12px;flex-wrap:wrap}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;background:var(--brand);color:#fff!important;text-decoration:none;padding:11px 20px;border-radius:11px;font-weight:700;font-size:15px;border:none;cursor:pointer;transition:.15s}
.btn:hover{filter:brightness(1.06);transform:translateY(-1px)}
.btn-ghost{display:inline-flex;align-items:center;justify-content:center;gap:6px;background:var(--card);color:var(--ink)!important;text-decoration:none;padding:10px 18px;border-radius:11px;font-weight:600;font-size:15px;border:1px solid var(--line);cursor:pointer}
.btn-ghost:hover{border-color:var(--brand);color:var(--brand)!important}
.controls{display:flex;flex-direction:column;gap:14px;margin:10px 0 24px}
.search-input{width:100%;padding:13px 16px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);font-size:15.5px;box-shadow:var(--shadow)}
.search-input:focus{outline:2px solid var(--brand);border-color:transparent}
.pills{display:flex;gap:8px;flex-wrap:wrap}
.pill{border:1px solid var(--line);background:var(--card);color:var(--muted);padding:7px 14px;border-radius:99px;font-size:14px;font-weight:600;cursor:pointer;transition:.15s}
.pill:hover,.pill.is-active{background:var(--brand);color:#fff;border-color:var(--brand)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(275px,1fr));gap:20px;padding:4px 0 44px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column;box-shadow:var(--shadow);transition:.18s}
.card:hover{border-color:var(--brand);transform:translateY(-3px)}
.card-cover{display:block;aspect-ratio:16/7;overflow:hidden;background:var(--soft)}
.card-cover img{width:100%;height:100%;object-fit:cover;display:block}
.card-body{padding:18px 20px 20px;display:flex;flex-direction:column;flex:1}
.cat-tag{display:inline-block;font-size:12px;font-weight:700;color:var(--brand);background:var(--soft);padding:3px 9px;border-radius:99px;width:fit-content;margin-bottom:8px}
.card h2{font-size:19px;line-height:1.4;margin:0 0 8px}
.card h2 a{text-decoration:none;color:var(--ink)}
.card p{margin:0 0 14px;color:var(--muted);font-size:14.5px;line-height:1.65;flex:1}
.meta{color:var(--muted);font-size:13.5px}
.card-foot{display:flex;justify-content:space-between;align-items:center;padding-top:12px;border-top:1px solid var(--line);font-size:13.5px;color:var(--muted)}
.card-foot a{text-decoration:none;font-weight:700}
article{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:34px 38px;margin:28px 0;box-shadow:var(--shadow)}
.art-cover{width:100%;border-radius:14px;margin:0 0 22px;display:block;aspect-ratio:16/6.4;object-fit:cover}
.breadcrumb{font-size:13.5px;color:var(--muted);margin-bottom:12px}
.breadcrumb a{color:var(--muted);text-decoration:none}
article h1{font-size:32px;line-height:1.3;margin:0 0 10px;letter-spacing:-.02em}
.art-meta{display:flex;gap:14px;flex-wrap:wrap;align-items:center;color:var(--muted);font-size:14px;margin-bottom:18px}
article h2{font-size:23px;margin:36px 0 12px;padding-top:14px;border-top:1px solid var(--line)}
article h3{font-size:18.5px;margin:24px 0 8px}
article ul,article ol{padding-left:22px}article li{margin:6px 0}
.chk{color:var(--brand);font-weight:700;margin-right:4px}
.toc{background:var(--soft);border:1px solid var(--line);border-radius:13px;padding:16px 22px;margin:20px 0}
.toc strong{display:block;margin-bottom:6px;font-size:15px}.toc ol{margin:0;padding-left:20px;font-size:15px}
.table-wrap{overflow-x:auto;margin:18px 0;border:1px solid var(--line);border-radius:12px}
table{border-collapse:collapse;width:100%;font-size:15px}
th,td{border-bottom:1px solid var(--line);padding:10px 14px;text-align:left;vertical-align:top}
th{background:var(--soft);font-weight:700}tr:last-child td{border-bottom:none}
blockquote{margin:18px 0;padding:12px 18px;border-left:4px solid var(--brand);background:var(--soft);border-radius:0 12px 12px 0}
code{background:var(--soft);padding:2px 6px;border-radius:5px;font-size:.9em}
.note{font-size:13.5px;color:var(--muted);background:var(--warn-bg);border:1px solid var(--warn-line);border-radius:12px;padding:11px 15px;margin:16px 0}
.aff{display:flex;align-items:center;justify-content:space-between;gap:16px;border:2px solid var(--brand);border-radius:14px;padding:18px 20px;margin:22px 0;background:var(--soft)}
.aff-badge{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.08em;background:var(--brand);color:#fff;padding:2px 7px;border-radius:6px;margin-right:8px}
.aff small{display:block;color:var(--muted);margin-top:4px}
.share-bar{display:flex;gap:10px;align-items:center;margin-top:30px;padding-top:18px;border-top:1px solid var(--line)}
.related{margin:0 0 48px}.related h2{font-size:22px;margin-bottom:16px}
.tool-grid{display:grid;gap:24px;padding-bottom:52px}
.tool-card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:26px 28px;box-shadow:var(--shadow)}
.tool-head{display:flex;gap:14px;align-items:flex-start;margin-bottom:18px}
.tool-icon{font-size:28px;background:var(--soft);width:50px;height:50px;border-radius:14px;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0}
.tool-head h2{margin:0 0 4px;font-size:22px}
.form-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin-bottom:18px}
.form-grid label{display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:600}
.form-grid input,.form-grid select{padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font-size:15px}
.res-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.res-item{background:var(--soft);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.res-item span{display:block;font-size:13px;color:var(--muted);font-weight:600}
.res-item strong{display:block;font-size:24px;color:var(--brand);margin:4px 0}
.res-item small{color:var(--muted);font-size:13px}
.tool-links{margin-top:14px;font-size:14.5px;font-weight:600}
.progress-wrap{margin:12px 0 16px}.progress-meta{display:flex;justify-content:space-between;font-size:14px;margin-bottom:6px}
.progress-track{height:10px;background:var(--line);border-radius:99px;overflow:hidden}
.progress-bar{height:100%;background:var(--brand);transition:width .25s}
.checklist{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px;max-height:380px;overflow-y:auto;padding-right:4px}
.chk-item{display:flex;align-items:flex-start;gap:9px;padding:9px 11px;border:1px solid var(--line);border-radius:10px;font-size:14px;cursor:pointer;background:var(--bg)}
.chk-item.is-done{opacity:.65;text-decoration:line-through;background:var(--soft)}
.tool-actions{margin-top:14px}
.ad-slot{margin:22px 0;min-height:90px;text-align:center}
.cookie-bar{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);width:min(720px,calc(100% - 24px));background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px;display:none;align-items:center;justify-content:space-between;gap:14px;box-shadow:0 12px 32px rgba(0,0,0,.18);z-index:90;font-size:14px}
.cookie-bar.show{display:flex}
.top-btn{position:fixed;right:18px;bottom:20px;width:42px;height:42px;border-radius:99px;background:var(--card);border:1px solid var(--line);color:var(--ink);cursor:pointer;box-shadow:var(--shadow);display:none;font-size:18px;z-index:80}
.top-btn.show{display:block}
footer{border-top:1px solid var(--line);padding:32px 0 46px;color:var(--muted);font-size:14px;margin-top:24px}
.foot-links{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:10px}
footer a{color:var(--muted);text-decoration:none}footer a:hover{color:var(--brand)}
@media(max-width:640px){
  body{font-size:15.5px}
  article{padding:22px 18px;border-radius:14px}
  .hero h1{font-size:28px}.hero p{font-size:16px}
  article h1{font-size:25px}
  .aff{flex-direction:column;align-items:flex-start}
  .cookie-bar{flex-direction:column;align-items:flex-start}
}
"""


def build():
    cfg = load_config()
    raw_base = os.environ.get("SITE_URL")
    if raw_base is None:
        raw_base = cfg.get("site_url", "")
    base = raw_base.strip().rstrip("/")
    parsed = urllib.parse.urlparse(base) if base.startswith("http") else urllib.parse.urlparse("")
    prefix = parsed.path.rstrip("/")  # "" on root domain / Netlify / localhost, "/repo" on GitHub Pages
    abs_base = base if base.startswith("http") else ""

    affs = {a["id"]: a for a in cfg.get("affiliates", []) if a.get("url")}
    cats = cfg.get("categories", {})
    today = datetime.now(timezone.utc).date().isoformat()

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    def write(rel, content):
        path = DIST / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")

    # 1. Generate PWA PNG icons & category SVG covers
    write("assets/icon-192.png", make_png_icon(192))
    write("assets/icon-512.png", make_png_icon(512))
    for ck, cv in cats.items():
        for lang in cfg["languages"]:
            write(f"assets/cat-{ck}-{lang}.svg", make_category_svg(ck, cv.get(lang, ck), cv.get("color", "#0f766e")))

    # 2. PWA manifest & service worker
    default_lang = cfg.get("default_lang", "zh-TW")
    def_site = cfg["languages"][default_lang]["site_name"]
    manifest = {
        "name": def_site,
        "short_name": def_site[:12],
        "description": cfg["languages"][default_lang]["tagline"],
        "start_url": f"{prefix}/{default_lang}/",
        "scope": f"{prefix}/",
        "display": "standalone",
        "background_color": "#f8f7f3",
        "theme_color": "#0f766e",
        "icons": [
            {"src": f"{prefix}/assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
            {"src": f"{prefix}/assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
        ],
    }
    write("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    write("sw.js", f"""const CACHE='bhl-v1';
const CORE=['{prefix}/{default_lang}/','{prefix}/{default_lang}/tools/','{prefix}/manifest.json'];
self.addEventListener('install',e=>{{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()));}});
self.addEventListener('activate',e=>{{e.waitUntil(self.clients.claim());}});
self.addEventListener('fetch',e=>{{
  if(e.request.method!=='GET')return;
  e.respondWith(fetch(e.request).then(r=>{{
    if(r.ok && new URL(e.request.url).origin===location.origin){{
      const copy=r.clone();caches.open(CACHE).then(c=>c.put(e.request,copy));
    }}
    return r;
  }}).catch(()=>caches.match(e.request)));
}});
""")

    def head_extras():
        out = []
        if cfg.get("google_site_verification"):
            out.append(f'<meta name="google-site-verification" content="{html.escape(cfg["google_site_verification"])}">')
        if cfg.get("adsense_client"):
            c = html.escape(cfg["adsense_client"])
            out.append(f'<meta name="google-adsense-account" content="{c}">')
            out.append(f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={c}" crossorigin="anonymous"></script>')
        if cfg.get("ga4_id"):
            g = html.escape(cfg["ga4_id"])
            out.append(f'<script async src="https://www.googletagmanager.com/gtag/js?id={g}"></script>'
                       f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{g}');</script>")
        return "\n".join(out)

    def body_extras():
        src = cfg.get("affiliates_one_adlink_src", "").strip()
        if not src:
            return ""
        return (f'<script>var ConverlyCustomData = {{channelId: null}};</script>\n'
                f'<script async defer src="{html.escape(src)}"></script>')

    def ad_unit(slot_key):
        client = cfg.get("adsense_client", "").strip()
        slot = cfg.get(slot_key, "").strip()
        if not (client and slot):
            return ""
        return (f'<div class="ad-slot"><ins class="adsbygoogle" style="display:block" '
                f'data-ad-client="{html.escape(client)}" data-ad-slot="{html.escape(slot)}" '
                f'data-ad-format="auto" data-full-width-responsive="true"></ins>'
                f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')

    def lang_switch(lang):
        labels = {"zh-TW": "繁體中文", "en": "English", "id": "Indonesia", "th": "ภาษาไทย", "vi": "Tiếng Việt"}
        opts = "".join(
            f'<option value="{prefix}/{l}/"{" selected" if l == lang else ""}>{labels.get(l, l)}</option>'
            for l in cfg["languages"]
        )
        return (f'<select class="icon-btn" aria-label="Language" '
                f'onchange="if(this.value)location.href=this.value">{opts}</select>')

    def render_page(lang, title, desc, body, rel_path, extra_head="", og_type="website", og_img="", is_article=False, active_nav=""):
        L, U = cfg["languages"][lang], UI[lang]
        full_title = title if title == L["site_name"] else f"{title} | {L['site_name']}"
        e = html.escape
        canon = f"{abs_base}/{rel_path}" if abs_base else ""
        canon_tag = f'<link rel="canonical" href="{canon}">\n<meta property="og:url" content="{canon}">' if canon else ""
        og_img_url = f"{abs_base}/{og_img}" if (abs_base and og_img) else (f"{prefix}/{og_img}" if og_img else f"{prefix}/assets/icon-512.png")
        prog_bar = '<div class="progress-top" id="read-progress"></div>' if is_article else ""
        return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
{canon_tag}
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:site_name" content="{e(L['site_name'])}">
<meta property="og:image" content="{e(og_img_url)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0f766e">
<link rel="manifest" href="{prefix}/manifest.json">
<link rel="icon" type="image/png" href="{prefix}/assets/icon-192.png">
<link rel="apple-touch-icon" href="{prefix}/assets/icon-192.png">
<link rel="alternate" type="application/rss+xml" title="{e(L['site_name'])} RSS" href="{prefix}/{lang}/feed.xml">
<style>{CSS}</style>
<script>try{{var t=localStorage.getItem('bhl_theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
{head_extras()}
{extra_head}
</head>
<body>
{prog_bar}
<header><div class="wrap">
<a class="logo" href="{prefix}/{lang}/"><img class="logo-mark" src="{prefix}/assets/icon-192.png" alt=""><span>{e(L['site_name'])}</span></a>
<nav>
<a href="{prefix}/{lang}/" class="{'active' if active_nav=='home' else ''}">{U['home']}</a>
<a href="{prefix}/{lang}/archive/" class="{'active' if active_nav=='archive' else ''}">{U['all']}</a>
<a href="{prefix}/{lang}/tools/" class="{'active' if active_nav=='tools' else ''}">{U['tools']}</a>
<a href="{prefix}/{lang}/about/" class="{'active' if active_nav=='about' else ''}">{U['about']}</a>
{lang_switch(lang)}
<button type="button" class="icon-btn" id="theme-toggle" aria-label="Toggle theme">🌓</button>
</nav>
</div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">
<div class="foot-links">
<a href="{prefix}/{lang}/about/">{U['about']}</a>
<a href="{prefix}/{lang}/contact/">{U['contact']}</a>
<a href="{prefix}/{lang}/privacy/">{U['privacy']}</a>
<a href="{prefix}/{lang}/terms/">{U['terms']}</a>
<a href="{prefix}/{lang}/disclosure/">{U['disclosure']}</a>
<a href="{prefix}/{lang}/feed.xml">{U['rss']}</a>
</div>
<p>© {datetime.now().year} {e(L['site_name'])} · {e(L['tagline'])}</p>
</div></footer>
<div class="cookie-bar" id="cookie-bar">
<span>{U['cookie_msg']} <a href="{prefix}/{lang}/privacy/">{U['cookie_more']}</a></span>
<button type="button" class="btn" id="cookie-ok" style="padding:8px 16px;font-size:13.5px">{U['cookie_ok']}</button>
</div>
<button type="button" class="top-btn" id="top-btn" aria-label="Back to top">↑</button>
<script>
(function(){{
  var tb=document.getElementById('theme-toggle');
  if(tb)tb.addEventListener('click',function(){{
    var next=document.documentElement.dataset.theme==='dark'?'light':'dark';
    document.documentElement.dataset.theme=next;
    try{{localStorage.setItem('bhl_theme',next);}}catch(e){{}}
  }});
  var cb=document.getElementById('cookie-bar');
  try{{if(cb&&!localStorage.getItem('bhl_cookie_ok'))cb.classList.add('show');}}catch(e){{}}
  var cok=document.getElementById('cookie-ok');
  if(cok)cok.addEventListener('click',function(){{
    try{{localStorage.setItem('bhl_cookie_ok','1');}}catch(e){{}}
    cb.classList.remove('show');
  }});
  var topBtn=document.getElementById('top-btn'), rp=document.getElementById('read-progress');
  window.addEventListener('scroll',function(){{
    var y=window.scrollY||document.documentElement.scrollTop;
    if(topBtn)topBtn.classList.toggle('show',y>400);
    if(rp){{var h=document.documentElement.scrollHeight-window.innerHeight;rp.style.width=(h>0?Math.min(100,y/h*100):0)+'%';}}
  }},{{passive:true}});
  if(topBtn)topBtn.addEventListener('click',function(){{window.scrollTo({{top:0,behavior:'smooth'}});}});
  if('serviceWorker' in navigator){{navigator.serviceWorker.register('{prefix}/sw.js').catch(function(){{}});}}
  document.querySelectorAll('.email-safe').forEach(function(el){{
    try{{
      var addr=atob(el.dataset.u)+'@'+atob(el.dataset.d);
      el.innerHTML='<a href="mailto:'+addr+'">'+addr+'</a> <button type="button" class="icon-btn" style="padding:2px 8px;font-size:12.5px;margin-left:4px">'+el.dataset.c+'</button>';
      el.querySelector('button').addEventListener('click',function(){{
        var b=this;if(navigator.clipboard)navigator.clipboard.writeText(addr);
        b.textContent='✅ '+el.dataset.ok;setTimeout(function(){{b.textContent=el.dataset.c;}},1800);
      }});
    }}catch(e){{}}
  }});
}})();
</script>
{body_extras()}
</body>
</html>"""

    def load_posts(lang):
        posts = []
        lang_dir = CONTENT / lang
        if not lang_dir.exists():
            return posts
        for f in sorted(lang_dir.glob("*.md")):
            raw = f.read_text(encoding="utf-8")
            m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
            if not m:
                continue
            meta = {}
            for l in m.group(1).splitlines():
                k, _, v = l.partition(":")
                v = v.strip()
                try:
                    meta[k.strip()] = json.loads(v)
                except ValueError:
                    meta[k.strip()] = v
            meta["slug"] = f.stem
            meta["body"] = m.group(2)
            meta.setdefault("title", f.stem)
            cat = meta.get("category", "organization")
            if cat not in cats:
                cat = next(iter(cats), "organization")
            meta["category"] = cat
            meta["mins"] = reading_minutes(meta["body"], lang)
            posts.append(meta)
        posts.sort(key=lambda p: (str(p.get("date", "")), p["slug"]), reverse=True)
        return posts

    def card_html(lang, p):
        e = html.escape
        url = f"{prefix}/{lang}/{p['slug']}/"
        c = cats.get(p["category"], {})
        cname = f'{c.get("icon","")} {c.get(lang, p["category"])}'.strip()
        cover = f"{prefix}/assets/cat-{p['category']}-{lang}.svg"
        return (f'<div class="card" data-cat="{e(p["category"])}" data-search="{e((p["title"]+" "+p.get("description","")+" "+cname).lower())}">'
                f'<a class="card-cover" href="{url}"><img src="{cover}" alt="{e(p["title"])}" loading="lazy"></a>'
                f'<div class="card-body"><span class="cat-tag">{e(cname)}</span>'
                f'<h2><a href="{url}">{e(p["title"])}</a></h2>'
                f'<p>{e(p.get("description", ""))}</p>'
                f'<div class="card-foot"><span>{e(p.get("date", ""))} · {p["mins"]} {UI[lang]["min_read"]}</span>'
                f'<a href="{url}">{UI[lang]["read"]} →</a></div></div></div>')

    def filter_script(lang):
        return f"""<script>
(function(){{
  var input=document.getElementById('search-box'), pills=document.querySelectorAll('.pill'),
      cards=document.querySelectorAll('#card-grid .card'), empty=document.getElementById('no-res'), cat='all';
  function apply(){{
    var q=(input?input.value:'').trim().toLowerCase(), shown=0;
    cards.forEach(function(c){{
      var ok=(cat==='all'||c.dataset.cat===cat)&&(!q||c.dataset.search.indexOf(q)!==-1);
      c.style.display=ok?'':'none'; if(ok)shown++;
    }});
    if(empty)empty.style.display=shown?'none':'block';
  }}
  if(input)input.addEventListener('input',apply);
  pills.forEach(function(p){{p.addEventListener('click',function(){{
    pills.forEach(function(x){{x.classList.remove('is-active');}});
    p.classList.add('is-active'); cat=p.dataset.cat; apply();
  }});}});
}})();
</script>"""

    sitemap = []
    total = 0

    for lang, L in cfg["languages"].items():
        U, e = UI[lang], html.escape
        posts = load_posts(lang)
        total += len(posts)

        pill_btns = f'<button type="button" class="pill is-active" data-cat="all">{U["all_cats"]} ({len(posts)})</button>'
        for ck, cv in cats.items():
            cnt = sum(1 for p in posts if p["category"] == ck)
            if cnt:
                pill_btns += f'<button type="button" class="pill" data-cat="{ck}">{cv.get("icon","")} {e(cv.get(lang, ck))} ({cnt})</button>'

        cards_markup = "".join(card_html(lang, p) for p in posts) or f'<p class="card" style="padding:24px">{U["empty"]}</p>'
        alt = ""
        if abs_base:
            alt = "".join(f'<link rel="alternate" hreflang="{l}" href="{abs_base}/{l}/">' for l in cfg["languages"])
            alt += f'<link rel="alternate" hreflang="x-default" href="{abs_base}/{default_lang}/">'

        # Home page
        home_body = (
            f'<section class="hero">'
            f'<span class="eyebrow">{e(L["site_name"])}</span>'
            f'<h1>{e(L["site_name"])}</h1>'
            f'<p>{e(L["tagline"])}</p>'
            f'<div class="hero-actions">'
            f'<a class="btn" href="{prefix}/{lang}/tools/">⚡ {U["hero_cta_tools"]}</a>'
            f'<a class="btn-ghost" href="{prefix}/{lang}/archive/">{U["hero_cta_all"]}</a>'
            f'</div></section>'
            f'{ad_unit("adsense_slot_top")}'
            f'<div class="controls">'
            f'<input type="search" id="search-box" class="search-input" placeholder="{e(U["search_ph"])}" aria-label="Search">'
            f'<div class="pills">{pill_btns}</div></div>'
            f'<div class="cards" id="card-grid">{cards_markup}</div>'
            f'<p id="no-res" style="display:none;text-align:center;color:var(--muted);padding:24px">{U["no_results"]}</p>'
            f'{filter_script(lang)}'
        )
        write(f"{lang}/index.html",
              render_page(lang, L["site_name"], L["tagline"], home_body, f"{lang}/", alt, active_nav="home"))
        sitemap.append((f"{lang}/", posts[0]["date"] if posts else today))

        # Archive page
        arch_body = (
            f'<section class="hero"><h1>{U["all"]}</h1><p>{e(L["tagline"])}</p></section>'
            f'<div class="controls">'
            f'<input type="search" id="search-box" class="search-input" placeholder="{e(U["search_ph"])}" aria-label="Search">'
            f'<div class="pills">{pill_btns}</div></div>'
            f'<div class="cards" id="card-grid">{cards_markup}</div>'
            f'<p id="no-res" style="display:none;text-align:center;color:var(--muted);padding:24px">{U["no_results"]}</p>'
            f'{filter_script(lang)}'
        )
        write(f"{lang}/archive/index.html",
              render_page(lang, U["all"], L["tagline"], arch_body, f"{lang}/archive/", active_nav="archive"))
        sitemap.append((f"{lang}/archive/", today))

        # Interactive Tools page (+ contextual appliance partner recommendations)
        t_aff, t_used = auto_aff_section_html(cfg, lang, "appliances", limit=2)
        t_note = f'<p class="note">{U["aff_note"]}</p>' if t_used else ""
        write(f"{lang}/tools/index.html",
              render_page(lang, U["tools_title"], U["tools_desc"],
                          tools_page_html(lang, prefix) + t_note + t_aff,
                          f"{lang}/tools/", active_nav="tools"))
        sitemap.append((f"{lang}/tools/", today))

        # Compliance Static Pages (5 pages)
        for key, (stitle, md_src) in STATIC_PAGES[lang].items():
            body_html, _ = markdown(md_src.format(site=L["site_name"], niche=L["niche"], email="__EMAIL_SLOT__", today=today), prefix)
            body_html = body_html.replace("__EMAIL_SLOT__", protect_email_html(cfg["contact_email"], lang))
            write(f"{lang}/{key}/index.html",
                  render_page(lang, stitle, f"{stitle} - {L['site_name']}",
                              f'<div class="narrow"><article><h1>{stitle}</h1>{body_html}</article></div>',
                              f"{lang}/{key}/", active_nav=key))
            sitemap.append((f"{lang}/{key}/", today))

        # Article pages
        rss_items = []
        for p in posts:
            rel_url = f"{lang}/{p['slug']}/"
            full_url = f"{abs_base}/{rel_url}" if abs_base else f"{prefix}/{rel_url}"
            body_html, toc = markdown(p["body"], prefix)
            body_html, used_aff = apply_affiliates(body_html, lang, affs)
            if not used_aff:
                auto_box, used_aff = auto_aff_section_html(cfg, lang, p["category"], limit=2)
                if auto_box:
                    faq_m = re.search(r'<h2[^>]*>(?:FAQ|常見問題)', body_html, re.I)
                    if faq_m:
                        body_html = body_html[:faq_m.start()] + auto_box + body_html[faq_m.start():]
                    else:
                        body_html += auto_box
            c = cats.get(p["category"], {})
            cname = f'{c.get("icon","")} {c.get(lang, p["category"])}'.strip()
            cover_rel = f"assets/cat-{p['category']}-{lang}.svg"

            toc_html = ""
            if len(toc) >= 3:
                toc_html = f'<nav class="toc"><strong>{U["toc"]}</strong><ol>' + \
                    "".join(f'<li><a href="#{i}">{e(t)}</a></li>' for i, t in toc) + "</ol></nav>"
            note = f'<p class="note">{U["aff_note"]}</p>' if used_aff else ""

            # Prefer same-category related posts first
            same_cat = [q for q in posts if q is not p and q["category"] == p["category"]]
            other_cat = [q for q in posts if q is not p and q["category"] != p["category"]]
            related = (same_cat + other_cat)[:3]
            rel_html = ""
            if related:
                rel_html = f'<section class="related"><h2>{U["related"]}</h2><div class="cards">' + \
                    "".join(card_html(lang, q) for q in related) + "</div></section>"

            # JSON-LD: Article + BreadcrumbList + FAQPage
            schemas = [{
                "@context": "https://schema.org", "@type": "Article",
                "headline": p["title"], "description": p.get("description", ""),
                "datePublished": p.get("date", today), "dateModified": p.get("date", today),
                "inLanguage": lang, "mainEntityOfPage": full_url,
                "author": {"@type": "Organization", "name": L["site_name"]},
                "publisher": {"@type": "Organization", "name": L["site_name"]},
            }]
            if abs_base:
                schemas.append({
                    "@context": "https://schema.org", "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": U["home"], "item": f"{abs_base}/{lang}/"},
                        {"@type": "ListItem", "position": 2, "name": c.get(lang, p["category"]), "item": f"{abs_base}/{lang}/archive/"},
                        {"@type": "ListItem", "position": 3, "name": p["title"], "item": full_url},
                    ],
                })
            faqs = extract_faqs(p["body"])
            if faqs:
                schemas.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faqs})
            ld_tags = "\n".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schemas)

            art_body = (
                f'<div class="narrow"><article>'
                f'<div class="breadcrumb"><a href="{prefix}/{lang}/">{U["home"]}</a> › '
                f'<a href="{prefix}/{lang}/archive/">{e(c.get(lang, p["category"]))}</a></div>'
                f'<img class="art-cover" src="{prefix}/{cover_rel}" alt="{e(p["title"])}">'
                f'<h1>{e(p["title"])}</h1>'
                f'<div class="art-meta"><span class="cat-tag" style="margin:0">{e(cname)}</span>'
                f'<span>{U["updated"]} {e(p.get("date", ""))}</span>'
                f'<span>⏱ {p["mins"]} {U["min_read"]}</span></div>'
                f'{note}{ad_unit("adsense_slot_top")}{toc_html}{body_html}{ad_unit("adsense_slot_mid")}'
                f'<div class="share-bar"><button type="button" class="btn-ghost" id="copy-btn">🔗 {U["copy_link"]}</button>'
                f'<a class="btn-ghost" href="{prefix}/{lang}/tools/">⚡ {U["tools"]}</a></div>'
                f'</article></div>{rel_html}'
                f'<script>document.getElementById("copy-btn").addEventListener("click",function(){{'
                f'var b=this;if(navigator.clipboard)navigator.clipboard.writeText(location.href);'
                f'b.textContent="✅ {U["copied"]}";setTimeout(function(){{b.textContent="🔗 {U["copy_link"]}";}},1800);}});</script>'
            )
            write(f"{lang}/{p['slug']}/index.html",
                  render_page(lang, p["title"], p.get("description", ""), art_body, rel_url,
                              ld_tags, "article", og_img=cover_rel, is_article=True))
            sitemap.append((rel_url, p.get("date", today)))

            # RSS item
            pub_dt = datetime.strptime(p.get("date", today), "%Y-%m-%d").replace(tzinfo=timezone.utc)
            rss_link = f"{abs_base}/{rel_url}" if abs_base else f"/{rel_url}"
            rss_items.append(
                f"<item><title>{e(p['title'])}</title><link>{e(rss_link)}</link>"
                f"<guid>{e(rss_link)}</guid><pubDate>{email.utils.format_datetime(pub_dt)}</pubDate>"
                f"<description>{e(p.get('description', ''))}</description></item>"
            )

        # RSS Feed
        feed_link = f"{abs_base}/{lang}/" if abs_base else f"/{lang}/"
        write(f"{lang}/feed.xml",
              f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
              f'<title>{e(L["site_name"])}</title><link>{e(feed_link)}</link>'
              f'<description>{e(L["tagline"])}</description><language>{lang}</language>'
              + "".join(rss_items) + "</channel></rss>")

    # Root redirector (auto language detection)
    links = " · ".join(f'<a href="{prefix}/{l}/">{html.escape(cfg["languages"][l]["site_name"])}</a>' for l in cfg["languages"])
    alt = "".join(f'<link rel="alternate" hreflang="{l}" href="{abs_base}/{l}/">' for l in cfg["languages"]) if abs_base else ""
    canon_root = f'<link rel="canonical" href="{abs_base}/{default_lang}/">' if abs_base else ""
    write("index.html", f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(def_site)}</title>{canon_root}{alt}
{head_extras()}
<link rel="manifest" href="{prefix}/manifest.json">
<script>
(function(){{
  var l=(navigator.language||'').toLowerCase(), langs={json.dumps(list(cfg['languages'].keys()))}, t='{default_lang}';
  if(l.indexOf('zh')===0&&langs.indexOf('zh-TW')!==-1)t='zh-TW';
  else if(l.indexOf('id')===0&&langs.indexOf('id')!==-1)t='id';
  else if(l.indexOf('th')===0&&langs.indexOf('th')!==-1)t='th';
  else if(l.indexOf('vi')===0&&langs.indexOf('vi')!==-1)t='vi';
  else if(langs.indexOf('en')!==-1)t='en';
  location.replace('{prefix}/'+t+'/');
}})();
</script>
</head><body style="font-family:system-ui;text-align:center;padding:60px">{links}{body_extras()}</body></html>""")

    # 404 page
    write("404.html", render_page(default_lang, UI[default_lang]["notfound"], UI[default_lang]["notfound"],
                                  f'<section class="hero" style="text-align:center"><h1>404</h1><p style="margin:0 auto 20px">{UI[default_lang]["notfound"]}</p>'
                                  f'<a class="btn" href="{prefix}/{default_lang}/">{UI[default_lang]["back"]}</a></section>',
                                  "404.html"))

    # Sitemap & robots.txt
    sm_base = abs_base if abs_base else "https://example.com"
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for rel_u, d in sitemap:
        sm.append(f"<url><loc>{html.escape(sm_base + '/' + rel_u)}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>")
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm))
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {sm_base}/sitemap.xml\n")

    # AdSense ads.txt & Custom domain CNAME
    if cfg.get("adsense_client"):
        pub = cfg["adsense_client"].replace("ca-", "")
        write("ads.txt", f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n")
    if cfg.get("custom_domain", "").strip():
        write("CNAME", cfg["custom_domain"].strip() + "\n")

    # Netlify / Cloudflare Pages security & caching headers
    write("_headers", """/*
  X-Frame-Options: SAMEORIGIN
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin

/assets/*
  Cache-Control: public, max-age=31536000, immutable
""")
    write(".nojekyll", "")
    print(f"✅ 網站建置完成：{total} 篇文章 + 雙語互動工具 + PWA → {DIST}")
    return total


if __name__ == "__main__":
    build()
