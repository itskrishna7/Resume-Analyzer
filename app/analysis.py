import re
from collections.abc import Iterable

from .schemas import (
    AnalysisResult,
    JobRecommendation,
    LearningSuggestion,
    MissingSkill,
    ResumeImprovement,
    Skills,
)

SKILL_CATALOG: dict[str, tuple[str, set[str]]] = {
    "Python": ("technical", {"data analyst", "ai/ml engineer", "software developer", "backend engineer", "qa / test engineer", "network engineer"}),
    "C": ("technical", {"systems / embedded engineer", "software developer"}),
    "C++": ("technical", {"systems / embedded engineer", "software developer"}),
    "C#": ("technical", {"software developer", "backend engineer"}),
    ".NET": ("technical", {"software developer", "backend engineer"}),
    "Java": ("technical", {"software developer", "backend engineer"}),
    "JavaScript": ("technical", {"web developer", "software developer"}),
    "TypeScript": ("technical", {"web developer", "software developer"}),
    "Node.js": ("technical", {"web developer", "backend engineer", "software developer"}),
    "React": ("technical", {"web developer", "software developer"}),
    "HTML/CSS": ("technical", {"web developer"}),
    "FastAPI": ("technical", {"web developer", "software developer", "backend engineer"}),
    "Flask": ("technical", {"web developer", "backend engineer", "software developer"}),
    "Django": ("technical", {"web developer", "backend engineer", "software developer"}),
    "Express": ("technical", {"web developer", "backend engineer"}),
    "SQLAlchemy": ("technical", {"backend engineer", "software developer"}),
    "SQL": ("technical", {"data analyst", "software developer", "backend engineer", "qa / test engineer"}),
    "MySQL": ("technical", {"backend engineer", "data analyst", "software developer"}),
    "PostgreSQL": ("technical", {"backend engineer", "data analyst", "software developer"}),
    "MongoDB": ("technical", {"backend engineer", "web developer"}),
    "Redis": ("technical", {"backend engineer", "cloud engineer"}),
    "Supabase": ("technical", {"web developer", "backend engineer"}),
    "GraphQL": ("technical", {"web developer", "backend engineer"}),
    "REST APIs": ("technical", {"backend engineer", "web developer", "qa / test engineer", "software developer"}),
    "Pandas": ("technical", {"data analyst", "ai/ml engineer"}),
    "NumPy": ("technical", {"data analyst", "ai/ml engineer"}),
    "TensorFlow": ("technical", {"ai/ml engineer"}),
    "PyTorch": ("technical", {"ai/ml engineer"}),
    "Machine Learning": ("technical", {"ai/ml engineer", "data analyst"}),
    "Excel": ("technical", {"data analyst"}),
    "Docker": ("technical", {"cloud engineer", "software developer", "backend engineer"}),
    "Kubernetes": ("technical", {"cloud engineer", "backend engineer"}),
    "AWS": ("technical", {"cloud engineer"}),
    "Azure": ("technical", {"cloud engineer"}),
    "CI/CD": ("technical", {"cloud engineer", "backend engineer", "qa / test engineer"}),
    "Git": ("technical", {"software developer", "web developer", "cloud engineer", "backend engineer", "qa / test engineer", "systems / embedded engineer"}),
    "Linux": ("technical", {"cybersecurity analyst", "cloud engineer", "systems / embedded engineer", "network engineer"}),
    "Pytest": ("technical", {"qa / test engineer", "backend engineer", "software developer"}),
    "QA/Testing": ("technical", {"qa / test engineer", "software developer"}),
    "Selenium": ("technical", {"qa / test engineer"}),
    "Playwright": ("technical", {"qa / test engineer"}),
    "Postman": ("technical", {"qa / test engineer", "backend engineer"}),
    "Networking": ("technical", {"network engineer", "cybersecurity analyst", "systems / embedded engineer"}),
    "Security": ("technical", {"cybersecurity analyst", "network engineer"}),
    "Embedded Systems": ("technical", {"systems / embedded engineer"}),
    "Communication": ("soft", set()),
    "Teamwork": ("soft", set()),
    "Leadership": ("soft", set()),
    "Problem Solving": ("soft", set()),
}

SKILL_ALIASES: dict[str, list[str]] = {
    ".NET": [".net", "dotnet", "asp.net"],
    "Node.js": ["node.js", "nodejs", "node js"],
    "React": ["react", "react.js", "reactjs"],
    "Express": ["express", "express.js", "expressjs"],
    "PostgreSQL": ["postgresql", "postgres"],
    "REST APIs": ["rest apis", "rest api", "restful", "restful api", "restful apis"],
    "QA/Testing": [
        "qa/testing",
        "qa",
        "testing",
        "quality assurance",
        "unit testing",
        "automated testing",
        "integration testing",
        "test automation",
    ],
    "CI/CD": [
        "ci/cd",
        "cicd",
        "ci cd",
        "continuous integration",
        "continuous delivery",
        "continuous deployment",
    ],
    "HTML/CSS": ["html/css", "html", "css", "html5", "css3"],
    "Embedded Systems": ["embedded systems", "embedded", "firmware", "microcontroller", "microcontrollers", "rtos"],
    "Networking": ["networking", "computer networks", "tcp/ip", "socket programming"],
    "Security": ["security", "cybersecurity", "infosec", "owasp"],
}

ROLE_REQUIREMENTS: dict[str, list[str]] = {
    "Software Developer": ["Python", "Java", "Git", "SQL"],
    "Data Analyst": ["Python", "SQL", "Excel", "Pandas"],
    "Web Developer": ["JavaScript", "React", "TypeScript", "Git"],
    "AI/ML Engineer": ["Python", "Machine Learning", "Pandas", "TensorFlow"],
    "Cybersecurity Analyst": ["Linux", "Python", "Networking", "Security"],
    "Cloud Engineer": ["Linux", "Docker", "AWS", "Git"],
    "QA / Test Engineer": ["QA/Testing", "Pytest", "Python", "SQL", "Git", "REST APIs"],
    "Backend Engineer": ["Python", "FastAPI", "SQL", "REST APIs", "Docker", "Git"],
    "Systems / Embedded Engineer": ["C", "C++", "Linux", "Git", "Embedded Systems", "Networking"],
    "Network Engineer": ["Networking", "Linux", "Security", "Python"],
}


def _skill_pattern(skill: str) -> re.Pattern[str]:
    if skill == "C":
        return re.compile(r"(?<![A-Za-z0-9_+#.-])c(?![A-Za-z0-9_+#.])", re.IGNORECASE)
    if skill == "C++":
        return re.compile(r"(?<![A-Za-z0-9_])c\+\+(?![A-Za-z_+#])", re.IGNORECASE)
    if skill == "C#":
        return re.compile(r"(?<![A-Za-z0-9_])c#(?![A-Za-z0-9_])", re.IGNORECASE)
    aliases = SKILL_ALIASES.get(skill, [skill.lower()])
    parts = [rf"(?<![A-Za-z0-9_]){re.escape(alias)}(?![A-Za-z0-9_])" for alias in aliases]
    return re.compile("|".join(parts), re.IGNORECASE)


_COMPILED_SKILL_PATTERNS: dict[str, re.Pattern[str]] = {
    skill: _skill_pattern(skill) for skill in SKILL_CATALOG
}


def match_skill(text: str, skill: str) -> bool:
    pattern = _COMPILED_SKILL_PATTERNS.get(skill)
    if pattern is None:
        pattern = _skill_pattern(skill)
    return bool(pattern.search(text))


def extract_skills(text: str) -> tuple[list[str], list[str]]:
    technical: list[str] = []
    soft: list[str] = []
    for skill, (category, _) in SKILL_CATALOG.items():
        if match_skill(text, skill):
            (technical if category == "technical" else soft).append(skill)
    return technical, soft


def extract_technical_skills(text: str) -> list[str]:
    technical, _ = extract_skills(text)
    return technical


def _found_skills(text: str) -> tuple[list[str], list[str]]:
    return extract_skills(text)


def _recommendations(technical: list[str], target_role: str | None) -> list[JobRecommendation]:
    roles: Iterable[str] = ROLE_REQUIREMENTS
    if target_role:
        matching = [role for role in ROLE_REQUIREMENTS if target_role.lower() in role.lower()]
        roles = matching or roles
    recommendations = []
    for role in roles:
        required = ROLE_REQUIREMENTS[role]
        matched = [skill for skill in required if skill in technical]
        score = round(len(matched) / len(required) * 100)
        recommendations.append(
            JobRecommendation(
                role=role,
                suitability_score=score,
                reason=(
                    f"{len(matched)} of {len(required)} common skills were found in the resume."
                    if matched
                    else "This role is a possible path; build the listed foundational skills."
                ),
                required_skills=required,
            )
        )
    return sorted(recommendations, key=lambda item: item.suitability_score, reverse=True)[:3]


def build_condition_improvements(deductions: list[dict]) -> list[ResumeImprovement]:
    improvements: list[ResumeImprovement] = []
    for item in deductions:
        category = item["category"]
        points = item["points"]
        reason = item["reason"]
        tip = item["improvement"]
        improvements.append(
            ResumeImprovement(
                section=category,
                issue=f"{reason} (+{points} pts in {category})",
                suggestion=tip,
            )
        )
    return improvements


def analyze_resume(
    resume_text: str,
    target_role: str | None = None,
    *,
    job_description: str | None = None,
    ats_deductions: list[dict] | None = None,
) -> AnalysisResult:
    technical, soft = extract_skills(resume_text)
    recommendations = _recommendations(technical, target_role)
    missing: list[MissingSkill] = []

    jd_text = (job_description or "").strip()
    jd_skills = extract_technical_skills(jd_text) if jd_text else []
    if jd_skills:
        for skill in jd_skills:
            if skill not in technical and not any(item.skill == skill for item in missing):
                missing.append(
                    MissingSkill(
                        skill=skill,
                        priority="Intermediate",
                        reason="Listed in the pasted job description.",
                    )
                )
    else:
        for recommendation in recommendations:
            for skill in recommendation.required_skills:
                if skill not in technical and not any(item.skill == skill for item in missing):
                    priority = "Beginner" if not technical else "Intermediate"
                    missing.append(
                        MissingSkill(
                            skill=skill,
                            priority=priority,
                            reason=f"Common requirement for {recommendation.role}.",
                        )
                    )
    missing = missing[:8]
    learning = [
        LearningSuggestion(
            topic=item.skill,
            resources=[
                f"{item.skill} beginner documentation",
                f"Hands-on {item.skill} course or tutorial",
            ],
            project_idea=f"Build a small portfolio project using {item.skill} and document your decisions.",
        )
        for item in missing[:5]
    ]

    if ats_deductions is None:
        from .intelligence import _ats_analysis

        ats_deductions = _ats_analysis(
            resume_text,
            target_role,
            job_description=job_description,
        )["deductions"]

    improvements = build_condition_improvements(ats_deductions)
    strengths = technical[:4] or ["Resume content is ready for skills discovery"]
    return AnalysisResult(
        resume_summary=(
            f"The resume contains {len(technical)} technical and {len(soft)} soft skills. "
            "The recommendations below are based only on skills detected in the supplied text."
        ),
        skills=Skills(technical=technical, soft=soft, strengths=strengths),
        job_recommendations=recommendations,
        missing_skills=missing,
        learning_suggestions=learning,
        resume_improvements=improvements,
    )


def analyze_with_ai(
    resume_text: str,
    target_role: str | None = None,
    *,
    job_description: str | None = None,
    student_mode: bool | None = None,
) -> AnalysisResult:
    # A deterministic local analyzer keeps the prototype usable without credentials.
    # An LLM adapter can replace this function when AI_PROVIDER is configured.
    from .intelligence import _ats_analysis

    ats = _ats_analysis(
        resume_text,
        target_role,
        student_mode=student_mode,
        job_description=job_description,
    )
    return analyze_resume(
        resume_text,
        target_role,
        job_description=job_description,
        ats_deductions=ats["deductions"],
    )
