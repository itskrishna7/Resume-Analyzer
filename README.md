# Elevix – Career Intelligence

Elevix is a privacy-conscious resume analysis and career-planning prototype for students and early-career candidates. It combines resume parsing, transparent rule-based checks, job-description comparisons, and practical preparation tools in an analytics-style dashboard.

## Features

- **Resume analysis:** Paste resume text or upload a PDF/DOCX file (up to 5 MB). Sample student and experienced resumes can be loaded with one click.
- **Skill detection:** Recognizes about 50 catalogued skills, including C, C++, C#, .NET, Node.js, Flask, SQLAlchemy, MySQL, PostgreSQL, MongoDB, Supabase, Docker, Linux, Pytest, REST APIs, and QA/Testing. Matching uses boundary lookarounds so symbol-heavy names such as `C++` are detected and a standalone `C` is not confused with other terms.
- **ATS-style breakdown:** Scores structure, section completeness, keyword and skill relevance, experience (or project) descriptions, formatting signals, contact details, and education. Each category is shown as `score / max` (for example `3 / 6`) with a progress bar and a note explaining any lost points. It is a transparent heuristic, not the score of any particular ATS.
- **Student / fresher mode:** Detected automatically when a resume has no Experience section and shows student signals (such as a future graduation year, semester, or degree in progress), or set manually. In this mode the experience weight is moved to project descriptions, graded on action verbs, technologies used, and concrete scope or outcomes.
- **Condition-driven feedback:** Suggestions appear only when a check fails and state the points available (for example, "No phone number detected → +3 pts in Contact information"). A resume that passes every check gets a confirmation instead of generic tips.
- **Career DNA evidence profile:** A radar chart and bars covering skill breadth, programming, problem-solving, communication, domain, and project evidence. These are text evidence indicators, not verified proficiency.
- **Role profiles:** Software Developer, Data Analyst, Web Developer, AI/ML Engineer, Cybersecurity Analyst, Cloud Engineer, QA / Test Engineer, Backend Engineer, Systems / Embedded Engineer, and Network Engineer.
- **Job match simulator:** Compares the resume to a pasted job description, showing matched and missing skills, related resume lines, and keyword overlap. The result also updates target-role compatibility and skill gaps on the insights view. The score is a text comparison, not a hiring prediction.
- **Placement-readiness snapshot:** Summarizes resume quality, technical skill evidence, role compatibility, and project evidence. Interview preparation is explicitly unassessed and excluded because it cannot be measured from a resume.
- **Career toolkit:** A rule-based 30/60/90-day roadmap from detected skill gaps, resume-grounded interview questions, and bullet rewrites that never invent achievements or metrics. Rewrites and questions can be copied with one click.
- **Resume version comparison:** Compares two PDF/DOCX versions for checklist score, recognized skills, sections, and changed content.
- **PDF report export:** Downloads the summary, skills, recommendations, gaps, and improvement suggestions.
- **Dashboard interface:** Sidebar view switching (keyboard shortcuts `1`–`5`), a KPI strip with score gauges, a bento card layout, dark and light themes, and mobile navigation. No build step or external front-end libraries.
- **Privacy-conscious processing:** Uploaded resumes are not persisted and no API key is required.

All analysis is labeled **Rule-based**. No external AI service is configured, and the application does not claim that a language model performed the analysis. Catalog coverage is intentionally limited; an undetected keyword does not prove a candidate lacks a skill.

## Run locally

1. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   py -m pip install -r requirements.txt
   ```

3. Start the server:

   ```powershell
   py -m uvicorn app.main:app --reload
   ```

4. Open http://127.0.0.1:8000.

## Architecture

- `app/main.py` exposes health, text/file analysis, career intelligence, job match, bullet rewrite, interview practice, resume comparison, and report endpoints.
- `app/parser.py` validates PDF/DOCX extension and size, extracts readable text, and retains line boundaries for section checks.
- `app/analysis.py` contains the skill catalog and matcher, role profiles, recommendations, gap identification, and condition-driven improvement suggestions.
- `app/intelligence.py` contains the ATS-style scoring (including student mode), career evidence, job-match, readiness, roadmap, interview, rewrite, and comparison heuristics.
- `app/schemas.py` validates API input and output shapes.
- `app/report.py` generates the PDF analysis report.
- `app/static/` contains the dashboard interface (plain HTML, CSS, and JavaScript with inline SVG charts).

## API

- `GET /api/health`
- `POST /api/analyze/text` with `{ "resume_text": "...", "target_role": "Data Analyst" }`
- `POST /api/analyze/file` as multipart form data with `file` and optional `target_role`, `student_mode`, `job_description`
- `POST /api/intelligence` with `resume_text` and optional `target_role`, `student_mode` (`true`, `false`, or `null` to auto-detect), and `job_description`
- `POST /api/intelligence/file` as multipart form data with `file` and the same optional fields
- `POST /api/job-match` with `{ "resume_text": "...", "job_description": "..." }`; the response includes `skill_gaps` and `target_role_compatibility`
- `POST /api/job-match/file` as multipart form data with `file` and `job_description`
- `POST /api/rewrite-bullet` with `{ "bullet": "..." }`
- `POST /api/interview` with resume text and optional target role
- `POST /api/compare` with two multipart files (`first_file`, `second_file`) or two text fields (`first_text`, `second_text`)
- `POST /api/report` with an analysis response body to download a generated PDF report

## Tests

```powershell
py -m pytest
```

For production, deploy behind HTTPS, configure allowed origins, add authentication and rate limiting, and review the limits of all heuristic scores before using them in high-stakes decisions.
