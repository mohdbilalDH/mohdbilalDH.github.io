# The English CV is the whole of the master CV (13 CV Mohd Bilal.docx, 22 December 2026) in its
# public form: every section in the master's order, every entry, and no phone number or referee
# contact details. The master's order supersedes D51 (awards before publications).
from _lib import Browser, BASE, check

SECTIONS = ["Research interests", "Education", "Publications", "Scholarships",
            "Digital humanities projects and research data", "Research training", "Research methods",
            "Conference presentations", "Academic employment: teaching, research and administration",
            "Mentoring and public engagement", "Languages", "Memberships", "Other professional experience",
            "Referees"]

with Browser() as b:
    p = b.page()
    p.goto(BASE + "/cv/")
    p.wait_for_load_state("networkidle")
    check(p.locator("a.btn--primary[href='/files/mohd-bilal-cv.pdf'][download]").count() == 1, "one primary download button")
    check(p.locator("a.btn--primary").count() == 1, "exactly one primary button on the page")
    r = p.request.get(BASE + "/files/mohd-bilal-cv.pdf")
    check(r.status == 200 and r.headers.get("content-type", "").startswith("application/pdf"), "PDF served")
    heads = [h.strip() for h in p.locator("main h2").all_inner_texts()]
    check(heads == SECTIONS, f"every section of the master, in its order: {heads}")
    check(p.locator("#conference-presentations .cv-item").count() == 17, "all 17 conference presentations")
    check(p.locator("#digital-humanities li").count() == 5, "all five digital humanities projects")
    check(p.locator("#education .cv-item").count() == 4, "all four education entries")
    txt = p.locator("main").inner_text()
    for s in ["Relic, Axis, and Adaptation", "147–188", "10.21587/jsas.2026.32.2.005", "K-Heritage Review",
              "Hybridizing Culture and Linguistics", "Thesis defence passed 8 December 2026; degree to be conferred in February 2027",
              "TOPIK Level 4 (September 2026)", "Built with AI-assisted workflows",
              "Graduate School of International Studies, Seoul National University",
              "Graduate School of Korean Studies, The Academy of Korean Studies",
              "Professor Jun Seong Ho", "Professor Santosh Kumar Ranjan", "Contact details on request.",
              "Nationality: Indian", "0009-0007-8367-4690"]:
        check(s in txt, f"CV contains {s}")
    check("Khan" not in txt, "no Khan")
    # The public CV gives no phone number and no referee contact details.
    for s in ["2808", "mingoo", "santoshranjan", "730-8175", "2673-8912", "+82", "+91"]:
        check(s not in p.content(), f"no {s} on the page")
    check("Under review" not in txt and "Remakes and Adaptations" not in txt, "no under-review paper")
    check("(advanced)" not in txt and "Accepted" not in txt, "no outdated language level or article status")
    check(b.errors == [], f"no console errors: {b.errors}")
