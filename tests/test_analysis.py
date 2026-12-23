from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
RESUME = """Alex Student
Computer Science student with Python, SQL, React, Git, and communication skills.
Built a student portal project and completed an internship working with data."""


def test_text_analysis_returns_structured_result():
    response = client.post("/api/analyze/text", json={"resume_text": RESUME})
    assert response.status_code == 200
    body = response.json()
    assert "Python" in body["skills"]["technical"]
    assert body["job_recommendations"][0]["suitability_score"] >= 0
    assert body["disclaimer"]


def test_short_text_is_rejected():
    response = client.post("/api/analyze/text", json={"resume_text": "too short"})
    assert response.status_code == 422


def test_invalid_file_type_is_rejected():
    response = client.post(
        "/api/analyze/file",
        files={"file": ("resume.txt", b"some resume content " * 10, "text/plain")},
    )
    assert response.status_code == 415


def test_report_download_returns_pdf():
    analysis = client.post("/api/analyze/text", json={"resume_text": RESUME}).json()
    response = client.post("/api/report", json=analysis)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("attachment;")
    assert response.content.startswith(b"%PDF")


def test_skill_regex_detects_special_symbols_without_standalone_c_false_positives():
    resume_without_standalone_c = """Jordan Dev
jordan@example.com
+1 555 234 5678
Summary
Backend and QA engineer experienced with C++, C#, .NET, Node.js, Flask, SQLAlchemy,
MySQL, MongoDB, Supabase, Docker, Linux, Pytest, RESTful APIs, automated testing, and Objective-C.
Skills
C++, C#, .NET, Node.js, Flask, SQLAlchemy, MySQL, MongoDB, Supabase, Docker, Linux, Pytest, REST APIs, QA/Testing
Experience
Built RESTful APIs and automated testing suites using Flask, Pytest, and Docker.
"""
    response = client.post(
        "/api/analyze/text",
        json={"resume_text": resume_without_standalone_c},
    )
    assert response.status_code == 200
    technical = set(response.json()["skills"]["technical"])
    expected = {
        "C++",
        "C#",
        ".NET",
        "Node.js",
        "Flask",
        "SQLAlchemy",
        "MySQL",
        "MongoDB",
        "Supabase",
        "Docker",
        "Linux",
        "Pytest",
        "REST APIs",
        "QA/Testing",
    }
    assert expected <= technical
    assert "C" not in technical

    resume_with_standalone_c = """Sam Systems
sam@example.com
+1 555 987 6543
Skills
C, C++, Linux, Git, Embedded Systems, Networking
Projects
Built a C and C++ firmware driver for an embedded Linux controller.
"""
    c_response = client.post(
        "/api/analyze/text",
        json={"resume_text": resume_with_standalone_c},
    )
    assert c_response.status_code == 200
    c_technical = set(c_response.json()["skills"]["technical"])
    assert {"C", "C++", "Linux", "Git", "Embedded Systems", "Networking"} <= c_technical


def test_expanded_role_profiles_are_supported():
    roles_and_skills = [
        ("QA / Test Engineer", "Python, Pytest, SQL, Git, REST APIs, QA/Testing"),
        ("Backend Engineer", "Python, FastAPI, SQL, REST APIs, Docker, Git"),
        ("Systems / Embedded Engineer", "C, C++, Linux, Git, Embedded Systems, Networking"),
        ("Network Engineer", "Networking, Linux, Security, Python"),
    ]
    for role, skills_line in roles_and_skills:
        resume = f"""Taylor Candidate
taylor@example.com
+1 555 000 1111
Summary
Engineer skilled in {skills_line}.
Skills
{skills_line}
"""
        response = client.post(
            "/api/analyze/text",
            json={"resume_text": resume, "target_role": role},
        )
        assert response.status_code == 200
        recs = response.json()["job_recommendations"]
        assert recs[0]["role"] == role
        assert recs[0]["suitability_score"] == 100


def test_condition_driven_feedback_omits_static_formatting_tip_on_clean_text():
    clean_complete_resume = """Alex Engineer
alex@example.com
+1 555 123 4567
Summary
Backend engineer with Python, FastAPI, SQL, REST APIs, Docker, and Git.
Education
BSc Computer Science, 2024
Skills
Python, FastAPI, SQL, REST APIs, Docker, Git
Projects
Built a FastAPI service serving 500 daily users with PostgreSQL and Docker.
Experience
Developed REST APIs in Python and improved query latency by 35% across 4 services.
"""
    response = client.post(
        "/api/analyze/text",
        json={"resume_text": clean_complete_resume, "target_role": "Backend Engineer"},
    )
    assert response.status_code == 200
    improvements = response.json()["resume_improvements"]
    assert improvements == []

    # PDF report should still generate cleanly when resume_improvements is empty
    pdf_resp = client.post("/api/report", json=response.json())
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")

    # Clean text missing phone number gets contact feedback, NOT formatting feedback
    no_phone_resume = clean_complete_resume.replace("+1 555 123 4567\n", "")
    no_phone_resp = client.post(
        "/api/analyze/text",
        json={"resume_text": no_phone_resume, "target_role": "Backend Engineer"},
    )
    assert no_phone_resp.status_code == 200
    no_phone_improvements = no_phone_resp.json()["resume_improvements"]
    assert any(
        item["section"] == "Contact information" and "+3 pts" in item["issue"]
        for item in no_phone_improvements
    )
    assert all(item["section"] != "Formatting signals" for item in no_phone_improvements)
    assert all(
        "avoid tables, icons, and text embedded in images" not in item["suggestion"].lower()
        for item in no_phone_improvements
    )

    # Tab-aligned resume triggers Formatting signals feedback
    tabbed_resume = clean_complete_resume.replace("Skills\n", "Skills\t\tCore\n")
    tabbed_resp = client.post(
        "/api/analyze/text",
        json={"resume_text": tabbed_resume, "target_role": "Backend Engineer"},
    )
    assert tabbed_resp.status_code == 200
    assert any(
        item["section"] == "Formatting signals"
        for item in tabbed_resp.json()["resume_improvements"]
    )


def test_ui_assets_and_dom_contract():
    import re
    from pathlib import Path

    for url in ("/", "/static/styles.css", "/static/app.js"):
        resp = client.get(url)
        assert resp.status_code == 200

    static_dir = Path("app/static")
    html = (static_dir / "index.html").read_text(encoding="utf-8")
    js = (static_dir / "app.js").read_text(encoding="utf-8")
    css = (static_dir / "styles.css").read_text(encoding="utf-8")

    html_ids = set(re.findall(r'id="([^"]+)"', html))
    js_ids = set(
        re.findall(r'(?:\$\$?|querySelector(?:All)?)\([\'"`]#([a-zA-Z0-9_-]+)', js)
    )
    js_ids |= set(re.findall(r'getElementById\([\'"`]([a-zA-Z0-9_-]+)', js))
    assert len(js_ids) >= 30
    missing_ids = sorted(js_ids - html_ids)
    assert missing_ids == [], f"DOM IDs referenced in app.js missing from index.html: {missing_ids}"

    for view in ("insights", "match", "toolkit", "compare", "settings"):
        assert f'data-view="{view}"' in html

    for role in (
        "Software Developer",
        "Data Analyst",
        "Web Developer",
        "AI/ML Engineer",
        "Cybersecurity Analyst",
        "Cloud Engineer",
        "QA / Test Engineer",
        "Backend Engineer",
        "Systems / Embedded Engineer",
        "Network Engineer",
    ):
        assert role in html

    for token in (
        "formatListItem",
        "max_score",
        "student_mode",
        "renderRadialGauge",
        "renderRadarChart",
        "copy-btn",
        "custom job description",
        "All automated structure, contact, and formatting checks passed.",
    ):
        assert token in js

    for cls in (
        ".fill-good",
        ".fill-warn",
        ".fill-low",
        ".copy-btn",
        ".pass-state",
        ".radial-gauge",
        ".dna-radar",
        ".category-row",
    ):
        assert cls in css


