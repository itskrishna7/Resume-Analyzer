import re

from .analysis import (
    ROLE_REQUIREMENTS,
    analyze_resume,
    extract_skills,
    extract_technical_skills,
)
from .schemas import LearningSuggestion

SECTION_PATTERNS = {
    "experience": r"(?:professional\s+)?experience|employment|internship|work\s+history",
    "education": r"education|academic\s+background|coursework",
    "skills": r"(?:technical\s+)?skills|technologies|competencies",
    "projects": r"(?:selected\s+)?projects|portfolio",
    "summary": r"summary|profile|objective|about\s+me",
}
CONTACT_PATTERNS = {
    "email": r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    "phone": r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)",
}
ACTION_VERBS = {
    "built", "created", "designed", "developed", "implemented", "improved",
    "analyzed", "automated", "led", "managed", "launched", "optimized",
    "tested", "deployed", "delivered", "maintained", "wrote", "reduced",
    "increased", "configured", "integrated", "proposed", "researched",
}
PROGRAMMING_LANGUAGES = ("C", "C++", "C#", "Python", "Java", "JavaScript", "TypeScript")
ROLE_ALIASES = {
    "systems / embedded engineer": "Systems / Embedded Engineer",
    "systems engineer": "Systems / Embedded Engineer",
    "embedded engineer": "Systems / Embedded Engineer",
    "qa / test engineer": "QA / Test Engineer",
    "qa engineer": "QA / Test Engineer",
    "test engineer": "QA / Test Engineer",
    "cybersecurity analyst": "Cybersecurity Analyst",
    "ai/ml engineer": "AI/ML Engineer",
    "software developer": "Software Developer",
    "backend engineer": "Backend Engineer",
    "backend developer": "Backend Engineer",
    "network engineer": "Network Engineer",
    "data analyst": "Data Analyst",
    "web developer": "Web Developer",
    "cloud engineer": "Cloud Engineer",
}
STUDENT_INDICATOR_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:expected|pursuing|semester|undergraduate|b\.?\s*tech|b\.e\.?|b\.?\s*sc|student|fresher|cgpa|20(?:2[6-9]|[3-9]\d))(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
PROJECT_SCOPE_RE = re.compile(
    r"\b\d+(?:\.\d+)?%?\b|\b(?:api|apis|rest|database|db|sql|mysql|postgresql|mongodb|supabase|deploy|deployed|deployment|docker|cloud|aws|azure|endpoint|endpoints|users|latency|throughput|pipeline)\b|ci/cd",
    re.IGNORECASE,
)


YEAR_RANGE_RE = re.compile(r"^\s*(?:19|20)\d{2}\s*[-–—]\s*(?:19|20)\d{2}\s*$")
PHONE_CANDIDATE_RE = re.compile(r"(?<!\w)(?:\+?\d|\(\d)[\d\s().-]{7,}\d(?!\w)")


def _has_phone(text: str) -> bool:
    for match in PHONE_CANDIDATE_RE.finditer(text):
        candidate = match.group(0)
        if YEAR_RANGE_RE.match(candidate):
            continue
        digit_count = sum(ch.isdigit() for ch in candidate)
        if 10 <= digit_count <= 15:
            return True
    return False


def _has_section(text: str, pattern: str) -> bool:
    return bool(
        re.search(rf"(?im)^\s*(?:{pattern})\s*:?\s*$", text)
        or re.search(rf"(?im)^\s*(?:{pattern})\s*:\s*\S.*$", text)
    )


def _is_section_heading(line: str) -> bool:
    return any(_has_section(line, pattern) for pattern in SECTION_PATTERNS.values())


def _role_name(target_role: str | None) -> str | None:
    if not target_role:
        return None
    lowered = target_role.lower()
    return next(
        (name for alias, name in ROLE_ALIASES.items() if alias in lowered),
        None,
    )


def _role_coverage(text: str, target_role: str | None) -> tuple[int, list[str], list[str]]:
    role = _role_name(target_role)
    requirements = ROLE_REQUIREMENTS.get(role or "", [])
    found = {skill.lower() for skill in extract_technical_skills(text)}
    matched = [skill for skill in requirements if skill.lower() in found]
    missing = [skill for skill in requirements if skill.lower() not in found]
    score = round(len(matched) / len(requirements) * 100) if requirements else 0
    return score, matched, missing


def _resolve_student_mode(
    text: str,
    sections: dict[str, bool],
    student_mode: bool | None,
) -> tuple[bool, str]:
    if student_mode is True:
        return True, "manual"
    if student_mode is False:
        return False, "off"
    if sections["experience"]:
        return False, "off"
    if STUDENT_INDICATOR_RE.search(text):
        return True, "auto"
    return False, "off"


def _project_description_score(
    text: str,
    sections: dict[str, bool],
    technical: list[str],
) -> tuple[int, str, str]:
    lowered = text.lower()
    project_lines = [
        line.strip(" •-\t")
        for line in text.splitlines()
        if line.strip()
        and not _is_section_heading(line)
        and re.search(r"\b(project|built|developed|implemented|created|designed)\b", line, re.I)
    ]
    has_projects = sections["projects"]
    has_verbs = bool(re.search(r"\b(" + "|".join(ACTION_VERBS) + r")\b", lowered))
    has_tech = bool(technical)
    has_scope = bool(PROJECT_SCOPE_RE.search(text))

    if not has_projects and not project_lines:
        return (
            0,
            "Projects heading and project descriptions not detected.",
            "Add a Projects section with action-led bullets naming technologies and concrete scope or outcomes.",
        )

    score = 6 if has_projects else 4
    missing_parts: list[str] = []
    if not has_projects:
        missing_parts.append("a Projects heading")
    if has_verbs:
        score += 3
    else:
        missing_parts.append("action verbs")
    if has_tech:
        score += 3
    else:
        missing_parts.append("technical skill mentions")
    if has_scope:
        score += 3
    else:
        missing_parts.append("concrete scope/outcomes (numbers, APIs, databases, or deployments)")

    if not missing_parts:
        detail = "Projects section detected with action verbs, technical skills, and concrete scope/outcomes."
    else:
        detail = f"Project evidence detected; missing {', '.join(missing_parts)}."

    tip = (
        f"Strengthen project bullets by adding {', '.join(missing_parts)}."
        if missing_parts
        else "Keep project bullets grounded in action verbs, tools used, and verifiable outcomes."
    )
    return score, detail, tip


def _ats_analysis(
    text: str,
    target_role: str | None = None,
    *,
    student_mode: bool | None = None,
    job_description: str | None = None,
) -> dict:
    lowered = text.lower()
    sections = {name: _has_section(text, pattern) for name, pattern in SECTION_PATTERNS.items()}
    contact = {
        "email": bool(re.search(CONTACT_PATTERNS["email"], text, re.IGNORECASE)),
        "phone": _has_phone(text),
    }
    technical = extract_technical_skills(text)
    found_lower = {skill.lower() for skill in technical}

    is_student, student_source = _resolve_student_mode(text, sections, student_mode)

    jd_text = (job_description or "").strip()
    jd_skills = extract_technical_skills(jd_text) if jd_text else []
    role = _role_name(target_role)

    if jd_skills:
        target_skills = jd_skills
        matched = [skill for skill in target_skills if skill.lower() in found_lower]
        missing_target = [skill for skill in target_skills if skill.lower() not in found_lower]
        coverage_score = round(len(matched) / len(target_skills) * 100)
        target_source = "job description"
    elif role:
        coverage_score, matched, missing_target = _role_coverage(text, role)
        target_skills = ROLE_REQUIREMENTS.get(role, [])
        target_source = f"{role} role"
    else:
        target_skills = []
        matched = []
        missing_target = []
        coverage_score = 0
        target_source = ""

    formatting_flags = []
    if "\t" in text:
        formatting_flags.append("Tab characters may indicate column-based layout.")
    if any(len(line) > 240 for line in text.splitlines()):
        formatting_flags.append("A text line exceeds 240 characters and may be difficult to scan.")
    if re.search(r" {4,}", text):
        formatting_flags.append("Repeated spaces may be used for visual alignment.")

    structure_keys = (
        ("summary", "education", "skills", "projects")
        if is_student
        else ("experience", "education", "skills", "projects", "summary")
    )
    structure_present = sum(sections[name] for name in structure_keys)
    structure_missing = [name for name in structure_keys if not sections[name]]
    structure_detail = (
        f"All {len(structure_keys)} standard sections detected."
        if not structure_missing
        else f"{structure_present} of {len(structure_keys)} standard sections detected; missing: {', '.join(structure_missing)}."
    )

    completeness_keys = (
        ("education", "skills", "projects")
        if is_student
        else ("experience", "education", "skills", "projects")
    )
    completeness_present = sum(sections[name] for name in completeness_keys)
    completeness_missing = [name for name in completeness_keys if not sections[name]]
    completeness_detail = (
        f"All {len(completeness_keys)} required headings detected ({', '.join(completeness_keys)})."
        if not completeness_missing
        else f"{completeness_present} of {len(completeness_keys)} required headings detected; missing: {', '.join(completeness_missing)}."
    )

    if target_skills:
        keyword_score = round(coverage_score * 0.18)
        skills_score = round(coverage_score * 0.15)
        if missing_target:
            keyword_detail = (
                f"{len(matched)} of {len(target_skills)} {target_source} skills detected; "
                f"missing: {', '.join(missing_target[:5])}."
            )
            skills_detail = (
                f"{len(matched)} of {len(target_skills)} {target_source} skills matched; "
                f"add truthful evidence for {', '.join(missing_target[:4])}."
            )
        else:
            keyword_detail = f"All {len(target_skills)} {target_source} skills detected."
            skills_detail = f"All {len(target_skills)} {target_source} skills matched."
    else:
        keyword_score = min(len(technical) * 4, 18)
        skills_score = min(len(technical) * 3, 15)
        keyword_detail = (
            f"{len(technical)} technical skills detected; no target role or job description selected."
        )
        skills_detail = f"{len(technical)} technical skills detected."

    if is_student:
        desc_name = "Project descriptions"
        desc_score, desc_detail, desc_tip = _project_description_score(text, sections, technical)
    else:
        desc_name = "Experience descriptions"
        has_exp = sections["experience"]
        has_verbs = bool(re.search(r"\b(" + "|".join(ACTION_VERBS) + r")\b", lowered))
        metric_count = len(re.findall(r"\b\d+(?:\.\d+)?%?\b", text))
        desc_score = (
            min(10 + metric_count * 2, 15)
            if has_exp and has_verbs
            else 8 if has_exp else 0
        )
        if not has_exp:
            desc_detail = "Experience heading not detected."
            desc_tip = "Add an Experience section with action-led bullets and verifiable outcomes."
        elif not has_verbs:
            desc_detail = "Experience heading detected; action verbs missing."
            desc_tip = "Start experience bullets with strong action verbs (e.g., Built, Developed, Implemented)."
        elif desc_score < 15:
            desc_detail = "Experience heading and action verbs detected; add more verifiable numeric outcomes."
            desc_tip = "Add concrete, verifiable numeric outcomes to experience bullets where accurate."
        else:
            desc_detail = "Experience heading, action verbs, and numeric evidence detected."
            desc_tip = "Use clear action-led bullets and include outcomes only when you can verify them."

    if contact["email"] and contact["phone"]:
        contact_detail = "Email and phone number detected."
        contact_tip = "Include a readable email address and phone number in the resume text."
    elif contact["email"]:
        contact_detail = "Email detected; phone number missing."
        contact_tip = "Add a readable phone number in the resume text."
    elif contact["phone"]:
        contact_detail = "Phone number detected; email missing."
        contact_tip = "Add a readable email address in the resume text."
    else:
        contact_detail = "Email and phone number missing."
        contact_tip = "Include a readable email address and phone number in the resume text."

    categories = [
        {
            "name": "Structure",
            "score": round(structure_present / len(structure_keys) * 12),
            "max_score": 12,
            "detail": structure_detail,
        },
        {
            "name": "Section completeness",
            "score": round(completeness_present / len(completeness_keys) * 18),
            "max_score": 18,
            "detail": completeness_detail,
        },
        {
            "name": "Keyword relevance",
            "score": keyword_score,
            "max_score": 18,
            "detail": keyword_detail,
        },
        {
            "name": "Skills relevance",
            "score": skills_score,
            "max_score": 15,
            "detail": skills_detail,
        },
        {
            "name": desc_name,
            "score": desc_score,
            "max_score": 15,
            "detail": desc_detail,
        },
        {
            "name": "Formatting signals",
            "score": max(10 - len(formatting_flags) * 3, 0),
            "max_score": 10,
            "detail": " ".join(formatting_flags)
            or "No obvious text-extraction formatting flags; visual page layout cannot be assessed from text alone.",
        },
        {
            "name": "Contact information",
            "score": round(sum(contact.values()) / 2 * 6),
            "max_score": 6,
            "detail": contact_detail,
        },
        {
            "name": "Education",
            "score": 6 if sections["education"] else 0,
            "max_score": 6,
            "detail": "Education heading detected." if sections["education"] else "Education heading not detected.",
        },
    ]

    improvement_tips = {
        "Structure": (
            f"Add clear headings for missing sections ({', '.join(structure_missing)})."
            if structure_missing
            else "Use concise, standard section headings and arrange sections in a clear reading order."
        ),
        "Section completeness": (
            f"Add clearly labeled sections for: {', '.join(completeness_missing)}."
            if completeness_missing
            else "Include all applicable core resume sections."
        ),
        "Keyword relevance": (
            f"Add truthful evidence for missing {target_source} keywords: {', '.join(missing_target[:5])}."
            if missing_target
            else "Tailor truthful skills and terminology to the selected role or job description."
        ),
        "Skills relevance": (
            f"Highlight {', '.join(missing_target[:4])} in a dedicated Skills section and back them with examples."
            if missing_target
            else "Show role-relevant skills in a dedicated section and support them with examples."
        ),
        desc_name: desc_tip,
        "Formatting signals": "Use simple single-column text layout, avoid tabs or repeated spaces for alignment, and keep lines concise.",
        "Contact information": contact_tip,
        "Education": "Add a clearly labeled Education section with degree and graduation year.",
    }
    deductions = [
        {
            "category": category["name"],
            "points": category["max_score"] - category["score"],
            "reason": category["detail"],
            "improvement": improvement_tips[category["name"]],
        }
        for category in categories
        if category["score"] < category["max_score"]
    ]
    return {
        "score": sum(category["score"] for category in categories),
        "categories": categories,
        "deductions": deductions,
        "student_mode": is_student,
        "student_mode_source": student_source,
        "disclaimer": "This transparent heuristic is not a score from any specific ATS platform.",
    }


def _career_dna(text: str, target_role: str | None) -> dict:
    technical, soft = extract_skills(text)
    strengths = technical[:4] or ["Resume content is ready for skills discovery"]
    lower = text.lower()
    project_lines = [
        line.strip(" •-\t")
        for line in text.splitlines()
        if line.strip()
        and not _is_section_heading(line)
        and re.search(r"\b(project|built|developed|implemented|created)\b", line, re.I)
    ]
    detected_languages = [skill for skill in PROGRAMMING_LANGUAGES if skill in technical]
    evidence = [
        {
            "name": "Technical skill breadth",
            "score": min(len(technical) * 12, 100),
            "evidence": f"{len(technical)} recognized technical skills explicitly mentioned.",
        },
        {
            "name": "Programming indicators",
            "score": min(len(detected_languages) * 25, 100),
            "evidence": ", ".join(detected_languages)
            or "No catalogued programming language detected.",
        },
        {
            "name": "Problem-solving indicators",
            "score": 75 if "problem solving" in lower or "problem-solving" in lower else 35 if project_lines else 0,
            "evidence": "Problem-solving phrase detected."
            if "problem solving" in lower or "problem-solving" in lower
            else f"{len(project_lines)} project/action evidence lines found."
            if project_lines
            else "No project or problem-solving evidence detected.",
        },
        {
            "name": "Communication indicators",
            "score": 70 if "communication" in lower or "presented" in lower else 35 if "teamwork" in lower else 0,
            "evidence": "Communication-related wording detected in the supplied text."
            if re.search(r"\b(communication|presented|presentation|teamwork)\b", lower)
            else "No communication-related wording detected.",
        },
        {
            "name": "Domain expertise indicators",
            "score": min(len(technical) * 10, 100),
            "evidence": f"{len(technical)} technology/domain terms found in the skill catalog.",
        },
        {
            "name": "Project experience",
            "score": min(len(project_lines) * 25, 100),
            "evidence": f"{len(project_lines)} lines containing project/action terms found.",
        },
    ]
    return {
        "indicators": evidence,
        "strengths": strengths,
        "technical_skills": technical,
        "soft_skills": soft,
        "interpretation": "These are resume evidence coverage indicators, not measured proficiency or verified ability.",
    }


def _readiness(
    text: str,
    target_role: str | None,
    ats: dict,
    *,
    job_description: str | None = None,
) -> dict:
    jd_text = (job_description or "").strip()
    role = _role_name(target_role)
    technical_count = len(extract_technical_skills(text))

    if jd_text:
        jd_result = match_job_description(text, jd_text)
        compatibility_score: int | None = jd_result["score"]
        compatibility_status = "assessed"
        matched = jd_result["matched_skills"]
        missing = jd_result["missing_skills"]
        denom = max(len(matched) + len(missing), 1)
        technical_score = min(round(technical_count / denom * 100), 100) if (matched or missing) else min(technical_count * 12, 100)
        target_label = "the pasted job description"
    elif role:
        role_score, matched, missing = _role_coverage(text, role)
        requirements = ROLE_REQUIREMENTS.get(role, [])
        compatibility_score = role_score
        compatibility_status = "assessed"
        technical_score = min(round(technical_count / max(len(requirements), 1) * 100), 100)
        target_label = f"the {role} role profile"
    else:
        compatibility_score = None
        compatibility_status = "select a target role"
        matched = []
        missing = []
        technical_score = min(technical_count * 12, 100)
        target_label = ""

    lines = [line for line in text.splitlines() if line.strip() and not _is_section_heading(line)]
    project_score = min(
        sum(bool(re.search(r"\b(project|built|developed|implemented|created)\b", line, re.I)) for line in lines) * 25,
        100,
    )
    categories = [
        {"name": "Resume quality", "score": ats["score"], "status": "assessed"},
        {"name": "Technical skills", "score": technical_score, "status": "resume evidence only"},
        {
            "name": "Target-role compatibility",
            "score": compatibility_score,
            "status": compatibility_status,
        },
        {"name": "Project evidence", "score": project_score, "status": "resume evidence only"},
        {"name": "Interview preparation", "score": None, "status": "not measurable from a resume"},
    ]
    assessable = [item["score"] for item in categories if item["score"] is not None]
    score = round(sum(assessable) / len(assessable)) if assessable else 0
    strengths = []
    weaknesses = []
    if ats["score"] >= 65:
        strengths.append("The resume includes a substantial set of standard sections and contact evidence.")
    else:
        weaknesses.append("Improve resume structure and completeness using the ATS breakdown.")
    if compatibility_score is not None and compatibility_score >= 50:
        strengths.append(f"{len(matched)} listed skills align with {target_label}.")
    elif compatibility_score is not None:
        weaknesses.append(f"Only {len(matched)} of {len(matched) + len(missing)} skills for {target_label} were detected.")
    else:
        weaknesses.append("Choose a target role or paste a job description to assess role-specific compatibility.")

    priorities: list[str] = [
        f"Build evidence for {skill} through a project or coursework."
        for skill in missing[:3]
    ]
    if not priorities and ats["score"] < 100:
        priorities = [
            f"{item['category']} (+{item['points']} pts): {item['improvement']}"
            for item in ats["deductions"][:3]
        ]
    return {
        "score": score,
        "categories": categories,
        "strengths": strengths or ["Your resume is ready for more role-specific evidence."],
        "weaknesses": weaknesses or ["No major gap was identified by these limited resume checks."],
        "priorities": priorities,
        "formula": "Mean of assessed resume quality, technical-skill evidence, target-role compatibility (missing role skills reduce this), and project evidence. Unassessed categories are excluded; interview preparation cannot be measured from a resume.",
        "disclaimer": "An indicative resume-evidence checklist, not a prediction of placement or interview performance.",
    }


def _roadmap(
    target_role: str | None,
    missing: list[str],
    learning_suggestions: list[LearningSuggestion],
    *,
    has_job_description: bool = False,
) -> dict:
    skills = missing or [item.topic for item in learning_suggestions] or [
        "Build a role-aligned portfolio project",
        "Practice explaining project decisions",
    ]
    learning_topics = [
        {"topic": item.topic, "resources": item.resources}
        for item in learning_suggestions
    ]
    portfolio_projects = [item.project_idea for item in learning_suggestions]
    if not portfolio_projects:
        portfolio_projects = [
            "Build and document a small portfolio project aligned with your target role."
        ]
    milestones = []
    for index, skill in enumerate(skills[:6]):
        week = index + 1
        milestones.append({
            "week": week,
            "focus": skill,
            "task": f"Study {skill}, complete a hands-on exercise, and record evidence of what you built.",
        })
    roadmap_role = _role_name(target_role) or (
        "Custom Job Description" if has_job_description else "Choose a target role"
    )
    return {
        "target_role": roadmap_role,
        "days_30": {"focus": "Foundations", "skills": skills[:2], "milestones": milestones[:2]},
        "days_60": {"focus": "Applied practice", "skills": skills[:4], "milestones": milestones[:4]},
        "days_90": {"focus": "Portfolio and review", "skills": skills[:6], "milestones": milestones},
        "learning_topics": learning_topics,
        "portfolio_projects": portfolio_projects,
        "disclaimer": "A rule-based learning outline from detected skill gaps; adjust it to your background and available time.",
    }


def _interview_questions(text: str, target_role: str | None) -> list[dict]:
    skills = extract_technical_skills(text)[:4]
    project = next(
        (
            line.strip(" •-\t")
            for line in text.splitlines()
            if not _is_section_heading(line)
            and re.search(r"\b(project|built|developed|implemented|created)\b", line, re.I)
        ),
        "a project or assignment listed on your resume",
    )
    role = _role_name(target_role) or "your target role"
    technical_questions = [
        {
            "type": "Technical",
            "question": f"How have you used {skill} in a practical task, and what trade-offs did you consider?",
            "answer_structure": "Context → approach → technical decision → outcome. Use only a real example.",
            "why": f"Tests whether the resume mention of {skill} is supported by concrete understanding.",
        }
        for skill in skills[:2]
    ]
    if not technical_questions:
        technical_questions.append({
            "type": "Technical",
            "question": "Describe a technical tool or concept you learned and how you applied it.",
            "answer_structure": "Context → what you learned → how you applied it → what you verified.",
            "why": "Use a real example; no technical skills were detected in the supplied resume text.",
        })
    return technical_questions + [
        {
            "type": "Project-based",
            "question": f"Walk me through {project}. What did you personally contribute?",
            "answer_structure": "Situation → your responsibility → actions → verified result → what you learned.",
            "why": "Connects project evidence to individual contribution without assuming unlisted outcomes.",
        },
        {
            "type": "Scenario-based",
            "question": f"How would you approach an unfamiliar {role} problem with incomplete requirements?",
            "answer_structure": "Clarify constraints → break down the problem → evaluate options → communicate risks → validate.",
            "why": "Explores reasoning and communication relevant to the selected role.",
        },
        {
            "type": "HR",
            "question": "Tell me about a challenge you faced while learning or working with a team.",
            "answer_structure": "Situation → specific action you took → outcome you can support → reflection.",
            "why": "Assesses reflection and collaboration using a real experience.",
        },
    ]


def build_intelligence(
    text: str,
    target_role: str | None = None,
    *,
    student_mode: bool | None = None,
    job_description: str | None = None,
) -> dict:
    ats = _ats_analysis(
        text,
        target_role,
        student_mode=student_mode,
        job_description=job_description,
    )
    analysis = analyze_resume(
        text,
        target_role,
        job_description=job_description,
        ats_deductions=ats["deductions"],
    )
    jd_text = (job_description or "").strip()
    if jd_text:
        resume_skills = {skill.lower() for skill in analysis.skills.technical}
        jd_skills = extract_technical_skills(jd_text)
        missing = [skill for skill in jd_skills if skill.lower() not in resume_skills]
    else:
        _, _, missing = _role_coverage(text, target_role)
    return {
        "analysis": analysis.model_dump(),
        "career_dna": _career_dna(text, target_role),
        "ats": ats,
        "readiness": _readiness(text, target_role, ats, job_description=job_description),
        "roadmap": _roadmap(
            target_role,
            missing,
            analysis.learning_suggestions,
            has_job_description=bool(jd_text),
        ),
        "interview_questions": _interview_questions(text, target_role),
        "mode": "Rule-based analysis",
    }


def match_job_description(resume: str, description: str) -> dict:
    resume_technical = extract_technical_skills(resume)
    resume_skills = {skill.lower(): skill for skill in resume_technical}
    resume_body = "\n".join(
        line for line in resume.splitlines() if not _is_section_heading(line)
    )
    job_skills = extract_technical_skills(description)
    matched = [skill for skill in job_skills if skill.lower() in resume_skills]
    missing = [skill for skill in job_skills if skill.lower() not in resume_skills]
    job_words = {
        word for word in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", description.lower())
        if word not in {"with", "and", "the", "for", "from", "you", "our", "will", "have", "this", "that", "are", "role", "work"}
    }
    resume_words = set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", resume_body.lower()))
    keyword_overlap = round(len(job_words & resume_words) / len(job_words) * 100) if job_words else 0
    experience_terms = re.findall(r"\b(software|developer|analyst|engineer|intern|project|experience|developed|built|led|managed)\b", description.lower())
    experience_hits = sum(term in resume_body.lower() for term in set(experience_terms))
    experience_score = min(round(experience_hits / max(len(set(experience_terms)), 1) * 100), 100)
    skill_score = round(len(matched) / len(job_skills) * 100) if job_skills else keyword_overlap
    score = round(skill_score * 0.55 + experience_score * 0.25 + keyword_overlap * 0.20)
    suggestions = [f"Add truthful, specific evidence for {skill} if you have used it." for skill in missing[:5]]
    if not suggestions:
        suggestions = ["Make relevant experience and project outcomes easier to scan."]
    described_roles = [
        role for role in ROLE_REQUIREMENTS
        if re.search(rf"(?<![A-Za-z0-9_]){re.escape(role.lower())}(?![A-Za-z0-9_])", description.lower())
    ]
    if not described_roles:
        described_roles = [item.role for item in analyze_resume(resume, ats_deductions=[]).job_recommendations[:3]]
    role_recommendations = []
    for role in described_roles[:3]:
        required = ROLE_REQUIREMENTS[role]
        role_matched = [skill for skill in required if skill.lower() in resume_skills]
        role_missing = [skill for skill in required if skill.lower() not in resume_skills]
        role_recommendations.append({
            "role": role,
            "recommendation": (
                f"Highlight resume evidence for {', '.join(role_matched[:3])}."
                if role_matched
                else f"Add relevant project or coursework evidence for {role} requirements."
            ),
            "missing_skills": role_missing,
        })
    skill_gaps = [
        {
            "skill": skill,
            "priority": "Intermediate",
            "reason": "Listed in the pasted job description.",
        }
        for skill in missing
    ]
    return {
        "score": score,
        "target_role_compatibility": score,
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_gaps": skill_gaps,
        "relevant_experience": {
            "score": experience_score,
            "evidence": [
                line.strip()
                for line in resume.splitlines()
                if not _is_section_heading(line)
                and re.search(r"\b(project|intern|built|developed|managed)\b", line, re.I)
            ][:5],
        },
        "keyword_compatibility": {"score": keyword_overlap, "matched_terms": sorted(job_words & resume_words)[:25]},
        "role_recommendations": role_recommendations,
        "suggestions": suggestions,
        "calculation": "55% detected technical-skill coverage + 25% role/experience term evidence + 20% job-description word overlap. This is a text comparison heuristic, not a hiring prediction.",
        "mode": "Rule-based comparison",
    }


def rewrite_bullet(bullet: str) -> dict:
    cleaned = re.sub(r"\s+", " ", bullet).strip(" •-\t")
    cleaned = re.sub(r"^(?:i\s+)", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.rstrip(".;")
    action_rewrites = {
        "worked on": "Contributed to ",
        "helped with": "Supported ",
        "assisted with": "Supported ",
    }
    action_forward = re.sub(
        r"^(?:worked on|helped with|assisted with)\s+",
        lambda match: action_rewrites[match.group(0).strip().lower()],
        cleaned,
        flags=re.IGNORECASE,
    )
    concise = re.sub(
        r"\b(successfully|really|very|in order to)\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    concise = re.sub(r"\s+", " ", concise).strip()
    concise = concise or cleaned
    ats_friendly = re.sub(r"\s+[|/]\s+", " and ", cleaned)
    ats_friendly = re.sub(r"\s*&\s*", " and ", ats_friendly)
    versions = [
        {"style": "Professional", "text": cleaned[0].upper() + cleaned[1:] + "."},
        {"style": "Action-forward", "text": action_forward[0].upper() + action_forward[1:] + "."},
        {"style": "Concise", "text": concise[0].upper() + concise[1:] + "."},
        {"style": "ATS-friendly", "text": ats_friendly[0].upper() + ats_friendly[1:] + "."},
    ]
    unique_versions = []
    for version in versions:
        if version["text"] not in [item["text"] for item in unique_versions]:
            unique_versions.append(version)
    return {
        "versions": unique_versions,
        "metric_prompt": "If accurate, add a measurable result (such as time saved, users served, or error reduction). No metric was invented.",
        "note": "Rewrites retain the supplied claim; verify every statement before using it.",
        "mode": "Rule-based rewrite",
    }


def compare_resumes(first: str, second: str) -> dict:
    first_skills = set(extract_technical_skills(first))
    second_skills = set(extract_technical_skills(second))
    first_ats = _ats_analysis(first)
    second_ats = _ats_analysis(second)
    first_sections = {name for name, pattern in SECTION_PATTERNS.items() if _has_section(first, pattern)}
    second_sections = {name for name, pattern in SECTION_PATTERNS.items() if _has_section(second, pattern)}
    first_lines = {line.strip() for line in first.splitlines() if line.strip()}
    second_lines = {line.strip() for line in second.splitlines() if line.strip()}
    return {
        "first": {
            "ats_score": first_ats["score"],
            "skills": sorted(first_skills),
            "sections": sorted(first_sections),
            "characters": len(first),
        },
        "second": {
            "ats_score": second_ats["score"],
            "skills": sorted(second_skills),
            "sections": sorted(second_sections),
            "characters": len(second),
        },
        "ats_change": second_ats["score"] - first_ats["score"],
        "added_skills": sorted(second_skills - first_skills),
        "removed_skills": sorted(first_skills - second_skills),
        "added_sections": sorted(second_sections - first_sections),
        "removed_sections": sorted(first_sections - second_sections),
        "keyword_improvements": sorted(second_skills - first_skills),
        "added_content": [line[:240] for line in second.splitlines() if line.strip() in second_lines - first_lines][:6],
        "removed_content": [line[:240] for line in first.splitlines() if line.strip() in first_lines - second_lines][:6],
        "summary": "Comparison is based on detected text, catalogued skills, and standard section headings; it does not judge writing quality or verify claims.",
        "mode": "Rule-based comparison",
    }
