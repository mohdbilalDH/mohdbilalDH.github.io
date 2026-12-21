# The Korean CV mirrors the English one: same sections in the same order, same entries, and
# publication and presentation titles left in the language they were published in.
from _lib import Browser, BASE, check

SECTIONS = ["연구 관심 분야", "학력", "논문", "장학금", "디지털인문학 프로젝트 및 연구 데이터",
            "학술 연수", "연구 방법", "학술대회 발표", "학술 경력: 교육·연구·행정",
            "멘토링 및 대외 활동", "언어", "학회 활동", "기타 경력", "추천인"]

with Browser() as b:
    p = b.page()

    # The English CV links to it, and not as a second primary button.
    p.goto(BASE + "/cv/")
    p.wait_for_load_state("networkidle")
    link = p.locator("a[href='/cv/ko/']")
    check(link.count() == 1, "the English CV links to the Korean one")
    check("btn--primary" not in (link.get_attribute("class") or ""), "the Korean CV link is not a second primary button")
    en_items = p.locator("main .cv-item, main .cv-list li").count()

    p.goto(BASE + "/cv/ko/")
    p.wait_for_load_state("networkidle")
    check(p.title() == "이력서 · Mohd Bilal", "Korean CV title")
    check(p.locator("div.wrap[lang='ko']").count() == 1, "the Korean content region declares lang=ko")

    heads = [h.strip() for h in p.locator("main h2").all_inner_texts()]
    check(heads == SECTIONS, f"sections in the master's order: {heads}")

    txt = p.locator("main").inner_text()
    check("한국학중앙연구원 한국학대학원" in txt, "affiliation is the Graduate School of Korean Studies")
    check("서울대학교 국제대학원" in txt, "exchange semester at SNU GSIS")
    # Every entry in the English record has a Korean counterpart.
    ko_items = p.locator("main .cv-item, main .cv-list li").count()
    check(ko_items == en_items, f"same number of entries as the English CV ({ko_items} vs {en_items})")
    check(p.locator("#conference-presentations .cv-item").count() == 17, "all 17 conference presentations")
    # Titles are not translated, and dates are.
    check("Framing Heritage: A Digital Humanities Analysis" in txt, "titles stay in the published language")
    check("2026년 8월" in txt and "2027년 2월 학위 수여 예정" in txt, "dates rendered in Korean")
    check("TOPIK 4급(2026년 9월)" in txt, "Korean level as in the master")
    check("모드 빌랄" in txt and "Mohd Bilal" in txt, "name in both scripts")
    check("Khan" not in txt, "no Khan")
    for s in ["2808", "mingoo", "santoshranjan", "730-8175", "2673-8912"]:
        check(s not in p.content(), f"no {s} on the page")
    check("연락처는 요청 시 제공합니다." in txt, "referee contact details on request")
    check("Remakes and Adaptations" not in txt and "심사 중" not in txt and "고급" not in txt, "nothing outdated")
    check(b.errors == [], f"no console errors: {b.errors}")
    check(b.bad_requests() == [], f"no failed loads: {b.bad_requests()}")
