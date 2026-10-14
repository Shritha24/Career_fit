# AI Prompt Architecture & Templates

The platform maintains dedicated prompt templates in the `/ai/prompts/` directory to ensure reproducible, structured, and auditable AI execution.

## 1. Quality & Evidence Guidelines

All AI synthesis tasks adhere to the following non-negotiable rules:
1. **Factual Grounding**: AI interprets ONLY actual calculated assessment marks and deterministic trait scores.
2. **No Hallucinated Credentials**: The system never invents academic or professional credentials.
3. **Structured JSON Output**: All prompts enforce schema compliance without conversational markdown preamble.
4. **Distinction of Evidence from Recommendations**: Observations are clearly separated from developmental guidance.

---

## 2. Prompt Inventory

| Template File | Purpose | Output Structure |
|---|---|---|
| `student_analysis.txt` | Holistic academic standing and learning agility synthesis | Executive summary, academic standing, key strengths, critical development areas |
| `psychometric_analysis.txt` | Workplace behavioral profiling from 13 trait scores | Behavioral summary, dominant strengths, team collaboration profile, stress patterns |
| `skill_gap_analysis.txt` | Delineates technical, aptitude, verbal, and behavioral gaps | Severity-ranked gaps with target thresholds and actionable remedies |
| `career_analysis.txt` | Evaluates domain alignment, target roles, and 5-year trajectory | Career domains, recommended job roles, fit percentages, growth roadmap |
| `resume_role_analysis.txt` | ATS resume matching against target job role | Present skills, missing skills, keyword gaps, recommended projects & certs |
| `report_generation.txt` | Multi-page report synthesis across all 6 diagnostic pages | Page-by-page structured content blocks for PDF publishing |
