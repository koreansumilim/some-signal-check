#!/usr/bin/env python3
"""썸·어장관리 호감도 1분 진단기 — 로컬 HTTP 서버 + Playwright 전수 검증.

실행:  python3 tests/verify.py
출력:  tests/report.json, previews/*.png
"""
import functools
import http.server
import json
import os
import pathlib
import re
import socketserver
import sys
import threading
import time

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu")

ROOT = pathlib.Path(__file__).resolve().parent.parent
PREV = ROOT / "previews"
TESTS = ROOT / "tests"
PREV.mkdir(exist_ok=True)

RESULTS = []
METRICS = {}
CONSOLE_ERRORS = []
PAGE_ERRORS = []
FAILED_REQUESTS = []
EXTERNAL_REQUESTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": str(detail)[:400] if detail else ""})
    if not ok:
        print("  [FAIL]", name, "—", str(detail)[:300])
    return ok


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))

    class Q(http.server.ThreadingHTTPServer):
        allow_reuse_address = True
        daemon_threads = True

        def handle_error(self, request, client_address):
            pass

    srv = Q(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, port


def attach_loggers(page, base):
    page.on("console", lambda m: CONSOLE_ERRORS.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: PAGE_ERRORS.append(str(e)))

    def on_req(r):
        url = r.url
        if url.startswith(base) or url.startswith("data:") or url.startswith("blob:"):
            return
        (EXTERNAL_REQUESTS.append(url) if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

    def on_fail(r):
        url = r.url
        if url.startswith(base):
            FAILED_REQUESTS.append(url)

    page.on("request", on_req)
    page.on("requestfailed", on_fail)


def find_combo(page, type_id):
    """브라우저 안 계산 함수로 3^10 조합을 돌려 type_id가 나오는 답안(인덱스 배열)을 찾는다."""
    js = """(target) => {
        const Q = window.SomeSignalCheck.QUESTIONS;
        const n = Q.length;
        const answers = new Array(n).fill(0);
        const total = Math.pow(3, n);
        for (let mask = 0; mask < total; mask++) {
            let m = mask;
            for (let i = 0; i < n; i++) { answers[i] = m % 3; m = Math.floor(m / 3); }
            const r = window.SomeSignalCheck.calculate(answers);
            if (r.typeId === target) return answers.slice();
        }
        return null;
    }"""
    return page.evaluate(js, type_id)


def wait_img_loaded(page, selector, timeout_ms=4000):
    """Scroll an image into view (so loading="lazy" starts) and wait until decoded."""
    page.evaluate("(sel) => { const el = document.querySelector(sel); if (el) el.scrollIntoView({block: 'center'}); }", selector)
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        ok = page.evaluate("(sel) => { const i = document.querySelector(sel); return !!(i && i.complete && i.naturalWidth > 0 && i.naturalHeight > 0); }", selector)
        if ok:
            return True
        page.wait_for_timeout(100)
    return False


def run_flow(page, answers, click_next=True):
    """랜딩에서 시작해 10문항을 답하고 결과 화면까지."""
    page.click('.hero-cta-row [data-start-quiz]')
    page.wait_for_selector("#screen-quiz.active")
    for i in range(len(answers)):
        page.click(f'#options .option[data-option-index="{answers[i]}"]')
        if click_next:
            page.click("#quiz-next")
    page.wait_for_selector("#screen-result.active")
    page.wait_for_timeout(120)


def main():
    srv, port = serve()
    base = f"http://127.0.0.1:{port}/"
    report = {"suite": "some-signal-check", "time": time.strftime("%Y-%m-%d %H:%M:%S"), "base": base}
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
            page = ctx.new_page()
            attach_loggers(page, base)

            # ---------- 0. 정적 파일 / 설정 ----------
            resp = page.goto(base, wait_until="networkidle")
            check("http.landing_200", resp and resp.status == 200, resp.status if resp else None)
            cfg_text = (ROOT / "config.js").read_text(encoding="utf-8")
            cfg = page.evaluate("() => window.SOME_SIGNAL_CONFIG")

            check("config.siteUrl", cfg.get("siteUrl") == "https://koreansumilim.github.io/some-signal-check/", cfg.get("siteUrl"))
            guide = cfg.get("guide", {})
            check("config.guide_enabled", guide.get("enabled") is True, guide.get("enabled"))
            check("config.guide_ctee_url", bool(re.match(r"^https://ctee\.kr/item/store/(?!000000)\d{6}$", guide.get("url", ""))), guide.get("url"))
            check("config.guide_price", guide.get("priceLabel") == "5,900원", guide.get("priceLabel"))
            check("config.guide_title", "썸에서 연인으로" in guide.get("title", ""), guide.get("title"))
            check("config.guide_perType_4", len(guide.get("perType", {})) == 4, list(guide.get("perType", {}).keys()))
            check("config.guide_ctaByType_fishing",
                  guide.get("ctaByType", {}).get("fishing_alert") == "어장 탈출 & 주도권 역전 카톡 30선으로 판 뒤집기 (5,900원)",
                  guide.get("ctaByType", {}).get("fishing_alert"))
            for fname in ["robots.txt", "sitemap.xml", ".nojekyll", "index.html", "styles.css", "app.js", "config.js", "previews/og.png"]:
                check(f"file.exists.{fname}", (ROOT / fname).exists(), fname)
            # 로맨틱 일러스트 자산 — 존재 + 250KB 이하 예산
            for rel in [
                "assets/hero-flutter.png", "assets/hero-flutter.webp",
                "assets/guide-preview.png", "assets/guide-preview.webp",
                "assets/result-accent.png", "assets/result-accent.webp",
            ]:
                p = ROOT / rel
                check(f"asset.exists.{rel}", p.exists() and p.stat().st_size > 10000, p.stat().st_size if p.exists() else 0)
                check(f"asset.size_under_250kb.{rel}", p.exists() and p.stat().st_size <= 250000, p.stat().st_size if p.exists() else 0)
            check("landing.has_hero_picture",
                  'assets/hero-flutter.webp' in (ROOT / "index.html").read_text(encoding="utf-8")
                  and 'assets/hero-flutter.png' in (ROOT / "index.html").read_text(encoding="utf-8"))
            check("result.has_guide_and_mood_pictures",
                  all(x in (ROOT / "index.html").read_text(encoding="utf-8") for x in ["assets/guide-preview.webp", "assets/guide-preview.png", "assets/result-accent.webp", "assets/result-accent.png"]))
            robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
            check("robots.sitemap", "Sitemap: https://koreansumilim.github.io/some-signal-check/sitemap.xml" in robots)
            sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
            check("sitemap.loc", "<loc>https://koreansumilim.github.io/some-signal-check/</loc>" in sm)
            check("sitemap.lastmod", "<lastmod>2026-12-20</lastmod>" in sm)

            # ---------- 1. 랜딩 / SEO ----------
            title = page.title()
            check("seo.title", "썸" in title and "진단" in title, title)
            desc = page.get_attribute('meta[name="description"]', "content") or ""
            check("seo.description", len(desc) >= 60 and "호감도" in desc, len(desc))
            check("seo.canonical", page.get_attribute('link[rel="canonical"]', "href") == "https://koreansumilim.github.io/some-signal-check/")
            check("seo.og_url", page.get_attribute('meta[property="og:url"]', "content") == "https://koreansumilim.github.io/some-signal-check/")
            check("seo.og_image", page.get_attribute('meta[property="og:image"]', "content") == "https://koreansumilim.github.io/some-signal-check/previews/og.png")
            check("seo.twitter_card", page.get_attribute('meta[name="twitter:card"]', "content") == "summary_large_image")

            ld = page.evaluate("""() => Array.from(document.querySelectorAll('script[type="application/ld+json"]')).map(s => JSON.parse(s.textContent))""")
            apps = [x for x in ld if x.get("@type") == "WebApplication"]
            faqs = [x for x in ld if x.get("@type") == "FAQPage"]
            check("seo.jsonld_webapp", len(apps) == 1 and apps[0]["offers"]["price"] == "0", len(apps))
            check("seo.jsonld_faq", len(faqs) == 1 and len(faqs[0]["mainEntity"]) >= 6, len(faqs[0]["mainEntity"]) if faqs else 0)
            visible_faq = page.locator(".faq details").count()
            check("seo.faq_visible_count", visible_faq == len(faqs[0]["mainEntity"]), f"{visible_faq} vs {len(faqs[0]['mainEntity'])}")

            h1 = page.locator(".hero h1").inner_text()
            check("landing.h1", "진짜 관심" in h1 and "어장" in h1, h1)
            check("landing.type_cards_4", page.locator(".type-card").count() == 4)
            check("landing.faq_details", visible_faq == 7, visible_faq)
            check("landing.start_btn", page.locator("[data-start-quiz]").first.is_visible())
            # 히어로 일러스트 로딩 / WebP 우선 / 표시 크기
            hero_img = page.locator(".hero-shot img")
            check("landing.hero_img_loaded",
                  hero_img.evaluate("el => el.complete && el.naturalWidth > 0 && el.naturalHeight > 0"),
                  hero_img.evaluate("el => [el.currentSrc, el.naturalWidth, el.naturalHeight]"))
            check("landing.hero_img_webp_preferred",
                  str(hero_img.evaluate("el => el.currentSrc")).endswith("assets/hero-flutter.webp"),
                  hero_img.evaluate("el => el.currentSrc"))
            hbox = hero_img.bounding_box()
            check("landing.hero_img_visible", bool(hbox) and hbox["width"] >= 300 and hbox["height"] >= 160, hbox)
            check("landing.hero_chat_bubbles", page.locator(".hero-chat .bub").count() == 2, page.locator(".hero-chat .bub").count())

            # 호감도/어장 지수 계산 분포(전체 3^10 조합) — 4유형 모두 도달 가능한지
            dist = page.evaluate("""() => {
                const Q = window.SomeSignalCheck.QUESTIONS; const n = Q.length;
                const counts = {}; let total = 0; let minA = 101, maxA = -1, minF = 101, maxF = -1;
                for (let mask = 0; mask < Math.pow(3, n); mask++) {
                    let m = mask; const answers = [];
                    for (let i = 0; i < n; i++) { answers.push(m % 3); m = Math.floor(m / 3); }
                    const r = window.SomeSignalCheck.calculate(answers);
                    counts[r.typeId] = (counts[r.typeId] || 0) + 1; total++;
                    minA = Math.min(minA, r.affinity); maxA = Math.max(maxA, r.affinity);
                    minF = Math.min(minF, r.fishing); maxF = Math.max(maxF, r.fishing);
                }
                return {counts, total, minA, maxA, minF, maxF};
            }""")
            METRICS["distribution"] = dist
            check("scoring.all_4_types_reachable", all(dist["counts"].get(k, 0) > 0 for k in ["straight_green", "ambiguous_fishing", "fishing_alert", "friend_zone"]), dist["counts"])
            check("scoring.range_0_100", dist["minA"] >= 0 and dist["maxA"] <= 100 and dist["minF"] >= 0 and dist["maxF"] <= 100, dist)
            check("scoring.total_59049", dist["total"] == 3 ** 10, dist["total"])

            page.screenshot(path=str(PREV / "landing.png"), full_page=False)
            page.screenshot(path=str(PREV / "landing_full.png"), full_page=True)
            check("ui.landing_no_hscroll_desktop", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
                  page.evaluate("[document.documentElement.scrollWidth, innerWidth]"))

            # ---------- 2. 퀴즈 UI 동작 (초기 상태) ----------
            page.click(".hero-cta-row [data-start-quiz]")
            page.wait_for_selector("#screen-quiz.active")
            check("quiz.q1_shown", "카톡을 보내면 답장" in page.locator("#q-title").inner_text(), page.locator("#q-title").inner_text())
            check("quiz.options_3", page.locator("#options .option").count() == 3)
            check("quiz.next_disabled_initially", page.locator("#quiz-next").is_disabled())
            check("quiz.prev_disabled_q1", page.locator("#quiz-prev").is_disabled())
            check("quiz.step_counter", "Q1" in page.locator("#quiz-step").inner_text())
            page.screenshot(path=str(PREV / "quiz.png"))

            # 키보드 1 → 첫 선택지, 다음 버튼 활성화
            page.keyboard.press("1")
            page.wait_for_timeout(60)
            check("quiz.keyboard_select", page.locator("#options .option.selected").count() == 1 and not page.locator("#quiz-next").is_disabled())
            check("quiz.selected_aria", page.locator("#options .option.selected").get_attribute("aria-checked") == "true")
            # 이전으로 돌아가도 선택 유지되는지: Q2로 이동 후 이전
            page.click("#quiz-next")
            check("quiz.q2_shown", "먼저 시작" in page.locator("#q-title").inner_text())
            page.click("#quiz-prev")
            check("quiz.back_keeps_answer", page.locator("#options .option.selected").count() == 1)
            # 첫 선택지를 다른 걸로 바꾸기
            page.click('#options .option[data-option-index="0"]')
            check("quiz.reselect", page.locator('#options .option.selected[data-option-index="0"]').count() == 1)
            page.screenshot(path=str(PREV / "quiz_selected.png"))

            # ---------- 3. 4가지 유형 전체 플로우 ----------
            combos = {}
            for t in ["straight_green", "ambiguous_fishing", "fishing_alert", "friend_zone"]:
                combos[t] = find_combo(page, t)
                check(f"combo.exists.{t}", combos[t] is not None)
            # 대표 패턴: 0000000000(직진), 1111111111(간보기), 2222222222(어장 경보)
            res0 = page.evaluate("() => window.SomeSignalCheck.calculate(new Array(10).fill(0))")
            check("calc.all0.straight_green", res0["typeId"] == "straight_green" and res0["affinity"] == 100 and res0["fishing"] == 0, res0)
            res1 = page.evaluate("() => window.SomeSignalCheck.calculate(new Array(10).fill(1))")
            check("calc.all1.ambiguous", res1["typeId"] == "ambiguous_fishing", res1)
            res2 = page.evaluate("() => window.SomeSignalCheck.calculate(new Array(10).fill(2))")
            check("calc.all2.fishing_alert", res2["typeId"] == "fishing_alert" and res2["fishing"] >= 60, res2)

            # 새 페이지에서 all-0 플로우
            p2 = ctx.new_page()
            attach_loggers(p2, base)
            p2.goto(base, wait_until="networkidle")
            run_flow(p2, [0] * 10)
            check("flow.straight.type", p2.locator("#result-type").inner_text() == "직진 청신호형", p2.locator("#result-type").inner_text())
            check("flow.straight.affinity_100", "100" in p2.locator("#ring-affinity").inner_text(), p2.locator("#ring-affinity").inner_text())
            check("flow.straight.fishing_0", "0" in p2.locator("#ring-fishing").inner_text(), p2.locator("#ring-fishing").inner_text())
            check("flow.straight.insights_3", p2.locator("#insights .insight").count() == 3)
            check("flow.straight.chips_10", p2.locator("#summary-chips .chip").count() == 10)
            check("flow.straight.url_params", "?t=straight_green&a=0000000000" in p2.url, p2.url)
            guide_cta = p2.locator("#guide-cta")
            check("flow.guide_visible", p2.locator("#guide-card").is_visible())
            check("flow.guide_href", guide_cta.get_attribute("href") == guide.get("url"), guide_cta.get_attribute("href"))
            check("flow.guide_target_blank", guide_cta.get_attribute("target") == "_blank")
            check("flow.guide_rel_noopener", "noopener" in (guide_cta.get_attribute("rel") or ""))
            check("flow.guide_price_text", "5,900원" in p2.locator("#guide-price").inner_text(), p2.locator("#guide-price").inner_text())
            check("flow.guide_cta_text_straight", "직진 청신호형" in p2.locator("#guide-cta").inner_text(), p2.locator("#guide-cta").inner_text())
            check("flow.disclaimer", "참고용 심리 진단이며 개인 선택의 보조 자료입니다" in p2.locator(".disclaimer").inner_text())
            check("flow.guide_bullets_5", p2.locator("#guide-bullets li").count() == 5, p2.locator("#guide-bullets li").count())
            # 결과 헤더 무드 일러스트 + 유료 가이드 카드 일러스트 로딩 (lazy)
            mood_ok = wait_img_loaded(p2, ".result-mood img")
            check("flow.result_mood_loaded", mood_ok and p2.locator(".result-mood img").evaluate("el => el.naturalWidth > 0"),
                  p2.locator(".result-mood img").evaluate("el => [el.currentSrc, el.naturalWidth, el.naturalHeight]"))
            check("flow.result_mood_visible", p2.locator(".result-mood img").is_visible())
            guide_ok = wait_img_loaded(p2, "#guide-card .guide-media img")
            check("flow.guide_media_loaded", guide_ok and p2.locator("#guide-card .guide-media img").evaluate("el => el.naturalWidth > 0"),
                  p2.locator("#guide-card .guide-media img").evaluate("el => [el.currentSrc, el.naturalWidth, el.naturalHeight]"))
            check("flow.guide_media_webp_preferred",
                  str(p2.locator("#guide-card .guide-media img").evaluate("el => el.currentSrc")).endswith("assets/guide-preview.webp"),
                  p2.locator("#guide-card .guide-media img").evaluate("el => el.currentSrc"))
            gbox = p2.locator("#guide-card .guide-media img").bounding_box()
            check("flow.guide_media_visible", bool(gbox) and gbox["width"] >= 160 and gbox["height"] >= 100, gbox)
            p2.evaluate("window.scrollTo(0, 0)")
            p2.wait_for_timeout(80)
            p2.screenshot(path=str(PREV / "result.png"), full_page=False)
            p2.screenshot(path=str(PREV / "result_full.png"), full_page=True)

            # 공유 링크 복원
            share_url = p2.url
            p3 = ctx.new_page()
            attach_loggers(p3, base)
            p3.goto(share_url, wait_until="networkidle")
            check("restore.result_active", p3.locator("#screen-result.active").count() == 1)
            check("restore.same_type", p3.locator("#result-type").inner_text() == "직진 청신호형", p3.locator("#result-type").inner_text())
            check("restore.same_scores", "100" in p3.locator("#ring-affinity").inner_text() and "0" in p3.locator("#ring-fishing").inner_text())
            # 위조 링크(t만 바꿈)는 무시 → 랜딩
            p3.goto(base + "?t=fishing_alert&a=0000000000", wait_until="networkidle")
            check("restore.tampered_t_ignored", p3.locator("#screen-landing.active").count() == 1)
            check("restore.tampered_t_not_result", p3.locator("#screen-result").is_visible() is False)
            p3.close()

            # 공유 버튼: navigator.share 없는 환경 → 클립보드 복사 폴백
            p2.evaluate("() => { try { Object.defineProperty(navigator, 'share', {value: undefined, configurable: true}); } catch(e){} }")
            ctx.grant_permissions(["clipboard-read", "clipboard-write"])
            p2.click("#share-btn")
            p2.wait_for_timeout(200)
            fb1 = p2.locator("#copy-feedback").inner_text()
            check("share.fallback_feedback", ("복사" in fb1) or ("링크" in fb1), fb1)
            p2.click("#copy-btn")
            p2.wait_for_timeout(200)
            fb2 = p2.locator("#copy-feedback").inner_text()
            check("share.copy_link_feedback", "복사" in fb2, fb2)
            clip = p2.evaluate("() => navigator.clipboard.readText()")
            check("share.copy_link_content", clip.startswith("https://koreansumilim.github.io/some-signal-check/?t=straight_green&a=0000000000"), clip[:120])

            # 다시 테스트하기 → Q1부터
            p2.click("#restart-btn")
            p2.wait_for_selector("#screen-quiz.active")
            check("flow.restart_q1", "Q1" in p2.locator("#quiz-step").inner_text() and p2.locator("#options .option.selected").count() == 0)
            p2.close()

            # ---------- 4. 어장관리 경보 유형: 톤 & CTA ----------
            p4 = ctx.new_page()
            attach_loggers(p4, base)
            p4.goto(base, wait_until="networkidle")
            run_flow(p4, [2] * 10)
            check("flow.fishing.type", p4.locator("#result-type").inner_text() == "전형적 어장관리 경보", p4.locator("#result-type").inner_text())
            tag = p4.locator("#result-tagline").inner_text()
            check("flow.fishing.hopeful_tagline", "완전히 마음이 닫힌 건 아니" in tag and "뒤집" in tag, tag)
            check("flow.fishing.summary_hopeful", "확정" in p4.locator("#result-summary").inner_text() and "뒤집" in p4.locator("#result-summary").inner_text(), p4.locator("#result-summary").inner_text())
            insights_text = p4.locator("#insights").inner_text()
            check("flow.fishing.insights_hopeful", "주도권" in insights_text and "판" not in insights_text.replace("판을", "") or "기준" in insights_text, insights_text[:120])
            check("flow.fishing.cta_reversal", p4.locator("#guide-cta").inner_text().strip().startswith("어장 탈출 & 주도권 역전 카톡 30선으로 판 뒤집기 (5,900원)"), p4.locator("#guide-cta").inner_text())
            check("flow.fishing.pertype", "판 뒤집기" in p4.locator("#guide-pertype").inner_text(), p4.locator("#guide-pertype").inner_text())
            fishing_val = int("".join(ch for ch in p4.locator("#ring-fishing").inner_text() if ch.isdigit()) or "0")
            check("flow.fishing.scores", fishing_val >= 60 and fishing_val <= 100, fishing_val)
            p4.screenshot(path=str(PREV / "result_fishing.png"), full_page=True)
            p4.close()

            # ---------- 5. 나머지 두 유형 (간보기 / 친구선) ----------
            for tid, expect_name in [("ambiguous_fishing", "간보기·여지형"), ("friend_zone", "친구선 고정형")]:
                p5 = ctx.new_page()
                attach_loggers(p5, base)
                p5.goto(base, wait_until="networkidle")
                run_flow(p5, combos[tid])
                check(f"flow.{tid}.type", p5.locator("#result-type").inner_text() == expect_name, p5.locator("#result-type").inner_text())
                url_t = re.search(r"t=([a-z_]+)", p5.url)
                check(f"flow.{tid}.url", url_t and url_t.group(1) == tid, p5.url)
                check(f"flow.{tid}.guide_cta_visible", p5.locator("#guide-cta").is_visible())
                check(f"flow.{tid}.cta_type_label", "5,900원" in p5.locator("#guide-cta").inner_text(), p5.locator("#guide-cta").inner_text())
                if tid == "ambiguous_fishing":
                    p5.screenshot(path=str(PREV / "result_ambiguous.png"), full_page=True)
                p5.close()

            # ---------- 6. 모바일 390px ----------
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
            mp = mctx.new_page()
            attach_loggers(mp, base)
            mp.goto(base, wait_until="networkidle")
            check("mobile.landing_no_hscroll", mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
                  mp.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
            check("mobile.hero_img_loaded", wait_img_loaded(mp, ".hero-shot img") and mp.locator(".hero-shot img").evaluate("el => el.naturalWidth > 0"))
            check("mobile.landing_no_hscroll_after_img", mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
            mp.evaluate("window.scrollTo(0, 0)")
            mp.wait_for_timeout(80)
            mp.screenshot(path=str(PREV / "landing_mobile.png"))
            mp.screenshot(path=str(PREV / "landing_mobile_full.png"), full_page=True)
            mp.click(".hero-cta-row [data-start-quiz]")
            mp.wait_for_selector("#screen-quiz.active")
            check("mobile.quiz_no_hscroll", mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
                  mp.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
            mp.screenshot(path=str(PREV / "quiz_mobile.png"))
            for a in [2] * 10:
                mp.click(f'#options .option[data-option-index="{a}"]')
                mp.click("#quiz-next")
            mp.wait_for_selector("#screen-result.active")
            mp.wait_for_timeout(150)
            check("mobile.result_no_hscroll", mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
                  mp.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
            check("mobile.guide_visible", mp.locator("#guide-card").is_visible())
            check("mobile.guide_cta_width", mp.evaluate("document.getElementById('guide-cta').getBoundingClientRect().width <= window.innerWidth"))
            check("mobile.result_mood_loaded", wait_img_loaded(mp, ".result-mood img") and mp.locator(".result-mood img").evaluate("el => el.naturalWidth > 0"))
            check("mobile.guide_media_loaded", wait_img_loaded(mp, "#guide-card .guide-media img") and mp.locator("#guide-card .guide-media img").evaluate("el => el.naturalWidth > 0"))
            check("mobile.result_no_hscroll_after_img", mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
            mp.evaluate("window.scrollTo(0, 0)")
            mp.wait_for_timeout(80)
            mp.screenshot(path=str(PREV / "result_mobile.png"))
            mp.screenshot(path=str(PREV / "result_mobile_full.png"), full_page=True)
            mctx.close()

            # ---------- 7. 콘솔/요청 위생 ----------
            check("runtime.console_errors_0", len(CONSOLE_ERRORS) == 0, CONSOLE_ERRORS[:5])
            check("runtime.page_errors_0", len(PAGE_ERRORS) == 0, PAGE_ERRORS[:5])
            check("runtime.failed_requests_0", len(FAILED_REQUESTS) == 0, FAILED_REQUESTS[:5])
            check("runtime.external_requests_0", len(EXTERNAL_REQUESTS) == 0, EXTERNAL_REQUESTS[:5])

            browser.close()
    finally:
        srv.shutdown()

    passed = sum(1 for r in RESULTS if r["ok"])
    failed = len(RESULTS) - passed
    out = {
        "suite": "some-signal-check", "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(RESULTS), "passed": passed, "failed": failed,
        "metrics": METRICS, "results": RESULTS,
        "console_errors": CONSOLE_ERRORS, "page_errors": PAGE_ERRORS,
        "failed_requests": FAILED_REQUESTS, "external_requests": EXTERNAL_REQUESTS,
    }
    (TESTS / "report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n=== {passed}/{len(RESULTS)} passed, {failed} failed ===")
    if failed:
        for r in RESULTS:
            if not r["ok"]:
                print(" FAIL:", r["name"], "—", r["detail"])
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
