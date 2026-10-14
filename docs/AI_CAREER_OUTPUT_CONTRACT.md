# AI CAREER INTELLIGENCE OUTPUT CONTRACT & MULTI-KEY ROUTING

## 1. Executive Summary

This document specifies the exact JSON schemas, field aliases, diversity rules, and fallback mechanisms governing AI Career Intelligence generation and multi-key LLM routing.

---

## 2. Multi-Key Fallback Hierarchy

The system enforces resilient 3-tier routing:
1. **Tier 1 — `GEMINI_API_KEY_1` (Primary):** Gemini 2.5 Flash with structured JSON output.
2. **Tier 2 — `GEMINI_API_KEY_2` (Secondary):** Automatic failover on 429 quota exhaustion or transient upstream errors.
3. **Tier 3 — `OPENAI_API_KEY` (Tertiary Fallback):** Fallback LLM provider ensuring zero batch pipeline interruption.
4. **Deterministic Fallback Engine:** Rule-based psychometric-technical mapping if all external LLM keys are unavailable.

---

## 3. Career Intelligence Output Schema

The AI synthesizes student assessment marks (Technical, Aptitude, Verbal, Topic breakdown), psychometric traits (13 dimensions), and verified skill gaps into the following contract:

```json
{
  "primary_career_domains": [
    {
      "domain_name": "Cloud & Distributed Systems",
      "alignment_score": 88.5,
      "rationale": "High algorithmic reasoning combined with strong systematic thinking and low risk aversion."
    }
  ],
  "recommended_target_roles": [
    {
      "role_title": "Cloud Solutions Architect",
      "fit_level": "High Fit",
      "career_path_fit": "Strong match for student's system design and data structures acumen.",
      "key_matching_competencies": [
        "Distributed Computing",
        "SQL Query Optimization",
        "Algorithmic Logic"
      ],
      "bridging_requirements": [
        "Infrastructure as Code (Terraform)",
        "Kubernetes Container Orchestration"
      ]
    }
  ],
  "five_year_trajectory": {
    "year_1_2": "Junior Backend / Cloud Engineer: Focus on CI/CD pipelines, containerization, and RESTful microservices.",
    "year_3_4": "Mid-Level Cloud Solutions Architect: Design scalable cloud architectures, event-driven systems, and multi-region failovers.",
    "year_5_plus": "Principal Architect / Engineering Lead: Lead cloud governance, high-scale resilience strategies, and mentor engineering teams."
  }
}
```

---

## 4. Frontend & Backend Compatibility Guarantees

To ensure robust rendering across all screens without blank cards:
- **Role Title:** Reads `role.role_title` with fallback to `role.title`.
- **Fit Level / Outlook:** Reads `role.fit_level` with fallback to `role.outlook`.
- **Matching Competencies:** Reads `role.key_matching_competencies` with fallback to `role.required_skills`.
- **Bridging Requirements:** Reads `role.bridging_requirements` with fallback to `role.bridge_skills`.
- **Trajectory:** Reads `trajectory.year_1_2` / `trajectory.years_1_2`, `trajectory.year_3_4`, and `trajectory.year_5_plus`.
