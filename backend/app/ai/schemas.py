from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field, model_validator

class StudentAnalysisOutput(BaseModel):
    schema_version: str = Field(default="2.0", description="Schema version")
    executive_summary: str = Field(..., description="High level summary of student performance")
    academic_standing: str = Field(..., description="E.g. High Performer, Solid Foundation, Needs Immediate Support")
    strengths: List[str] = Field(default_factory=list, description="List of identified strengths")
    key_strengths: List[str] = Field(default_factory=list, description="List of identified key strengths")
    development_areas: List[str] = Field(default_factory=list, description="Target development areas")
    critical_development_areas: List[str] = Field(default_factory=list, description="Target critical development areas")
    behavioral_interpretation: Optional[str] = Field(default="", description="Behavioral and psychological interpretation")
    technical_assessment: Optional[str] = Field(default="", description="Technical domain evaluation")
    aptitude_assessment: Optional[str] = Field(default="", description="Quantitative and logical reasoning evaluation")
    verbal_assessment: Optional[str] = Field(default="", description="Verbal and communication evaluation")
    learning_agility_assessment: str = Field(..., description="Assessment of student's learning agility")
    career_reasoning: Optional[str] = Field(default="", description="Career pathway rationale")
    recommended_roles: List[str] = Field(default_factory=list, description="Target job roles aligned with student profile")
    skill_recommendations: List[str] = Field(default_factory=list, description="Recommended skills for student growth")
    recommended_focus_areas: List[str] = Field(default_factory=list, description="Specific subjects/skills to prioritize")
    learning_roadmap: List[str] = Field(default_factory=list, description="Step-by-step learning progression roadmap")
    confidence: float = Field(default=0.95, description="Confidence metric for the analysis")

    @model_validator(mode="before")
    @classmethod
    def harmonize_student_analysis(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        # Executive summary
        if not data.get("executive_summary"):
            data["executive_summary"] = (
                data.get("summary")
                or data.get("overall_assessment")
                or data.get("academic_standing")
                or "Student demonstrates structured technical competencies and active engagement across diagnostic modules."
            )

        # Academic standing
        if not data.get("academic_standing"):
            data["academic_standing"] = (
                data.get("standing")
                or data.get("performance_tier")
                or data.get("academic_profile")
                or "Solid Foundation"
            )

        # Learning agility assessment
        if not data.get("learning_agility_assessment"):
            data["learning_agility_assessment"] = (
                data.get("learning_agility")
                or data.get("agility_assessment")
                or data.get("behavioral_interpretation")
                or data.get("adaptability_assessment")
                or "Demonstrates consistent adaptability, systematic problem decomposition, and rapid absorption of new conceptual frameworks."
            )

        # Strengths <-> Key Strengths
        raw_strengths = data.get("strengths") or data.get("key_strengths") or []
        if isinstance(raw_strengths, str):
            raw_strengths = [raw_strengths]
        data["strengths"] = list(raw_strengths)
        data["key_strengths"] = list(raw_strengths)

        # Development Areas <-> Critical Development Areas
        raw_dev = data.get("development_areas") or data.get("critical_development_areas") or []
        if isinstance(raw_dev, str):
            raw_dev = [raw_dev]
        data["development_areas"] = list(raw_dev)
        data["critical_development_areas"] = list(raw_dev)

        # Skill Recommendations <-> Recommended Focus Areas
        raw_skills = data.get("skill_recommendations") or data.get("recommended_focus_areas") or []
        if isinstance(raw_skills, str):
            raw_skills = [raw_skills]
        data["skill_recommendations"] = list(raw_skills)
        data["recommended_focus_areas"] = list(raw_skills)

        # Recommended Roles
        raw_roles = data.get("recommended_roles") or data.get("target_roles") or []
        if isinstance(raw_roles, str):
            raw_roles = [raw_roles]
        data["recommended_roles"] = list(raw_roles)

        # Learning Roadmap
        raw_roadmap = data.get("learning_roadmap") or data.get("roadmap") or []
        if isinstance(raw_roadmap, str):
            raw_roadmap = [raw_roadmap]
        data["learning_roadmap"] = list(raw_roadmap)

        # Confidence
        if "confidence" not in data or data["confidence"] is None:
            data["confidence"] = 0.95
        elif isinstance(data["confidence"], (int, float)):
            data["confidence"] = float(data["confidence"])

        return data


class DominantTraitItem(BaseModel):
    trait: str
    score: float = 75.0
    interpretation: Optional[str] = Field(default=None, description="Interpretation of the dominant trait")

    @model_validator(mode="before")
    @classmethod
    def parse_trait_item(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"trait": data, "score": 80.0, "interpretation": None}
        if isinstance(data, dict):
            return {
                "trait": data.get("trait") or data.get("name") or "Analytical Thinking",
                "score": float(data.get("score") or data.get("value") or 75.0),
                "interpretation": data.get("interpretation") or data.get("summary") or None
            }
        return data


class BehaviouralDevelopmentItem(BaseModel):
    target_trait: str
    actionable_exercise: str

    @model_validator(mode="before")
    @classmethod
    def parse_dev_item(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"target_trait": "Continuous Growth", "actionable_exercise": data}
        if isinstance(data, dict):
            return {
                "target_trait": data.get("target_trait") or data.get("trait") or "Workplace Adaptation",
                "actionable_exercise": data.get("actionable_exercise") or data.get("exercise") or data.get("recommendation") or "Engage in collaborative team initiatives."
            }
        return data


class PsychometricAnalysisOutput(BaseModel):
    schema_version: str = Field(default="2.0", description="Schema version")
    behavioural_summary: str
    dominant_traits: List[DominantTraitItem] = Field(default_factory=list)
    workplace_behavioural_style: str = ""
    teamwork_and_collaboration_profile: str = ""
    leadership_and_initiative_potential: str = ""
    stress_and_adaptability_patterns: str = ""
    behavioural_development_plan: List[BehaviouralDevelopmentItem] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def harmonize_psychometric(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if not data.get("behavioural_summary"):
            data["behavioural_summary"] = (
                data.get("summary")
                or data.get("overall_interpretation")
                or "Candidate presents a balanced behavioral profile with solid collaborative orientation and structured focus."
            )

        if not data.get("workplace_behavioural_style"):
            data["workplace_behavioural_style"] = data.get("work_style") or "Methodical, collaborative, and results-oriented."

        if not data.get("teamwork_and_collaboration_profile"):
            data["teamwork_and_collaboration_profile"] = data.get("teamwork") or "Collaborates effectively within structured cross-functional teams."

        if not data.get("leadership_and_initiative_potential"):
            data["leadership_and_initiative_potential"] = data.get("leadership") or "Demonstrates clear ownership and proactive initiative in technical workflows."

        if not data.get("stress_and_adaptability_patterns"):
            data["stress_and_adaptability_patterns"] = data.get("adaptability") or "Maintains stable composure and systematic problem resolution under operational timelines."

        return data


class TechGapItem(BaseModel):
    skill_or_topic: str
    severity: str = "Moderate"
    current_level: str = "Intermediate"
    target_level: str = "Proficient"
    recommended_action: str = ""

    @model_validator(mode="before")
    @classmethod
    def parse_tech_gap(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {
                "skill_or_topic": data,
                "severity": "Moderate",
                "current_level": "Intermediate",
                "target_level": "Proficient",
                "recommended_action": f"Deepen conceptual practice and project implementation in {data}."
            }
        if isinstance(data, dict):
            return {
                "skill_or_topic": data.get("skill_or_topic") or data.get("skill") or data.get("topic") or "Core Engineering",
                "severity": data.get("severity", "Moderate"),
                "current_level": data.get("current_level", "Intermediate"),
                "target_level": data.get("target_level", "Proficient"),
                "recommended_action": data.get("recommended_action") or data.get("action", "")
            }
        return data


class SkillGapOutput(BaseModel):
    schema_version: str = Field(default="2.0", description="Schema version")
    gap_overview: str
    technical_gaps: List[TechGapItem] = Field(default_factory=list)
    aptitude_gaps: List[Dict[str, Any]] = Field(default_factory=list)
    verbal_and_communication_gaps: List[Dict[str, Any]] = Field(default_factory=list)
    behavioural_gaps: List[Dict[str, Any]] = Field(default_factory=list)
    recommended_skill_curriculum: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def harmonize_skill_gap(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if not data.get("gap_overview"):
            data["gap_overview"] = (
                data.get("overview")
                or "Targeted diagnostic assessment reveals specific opportunities for proficiency advancement in core technical and analytical domains."
            )

        if not data.get("verbal_and_communication_gaps"):
            data["verbal_and_communication_gaps"] = data.get("verbal_gaps") or data.get("communication_gaps") or []

        if not data.get("behavioural_gaps"):
            data["behavioural_gaps"] = data.get("behavioral_gaps") or []

        if not data.get("recommended_skill_curriculum"):
            data["recommended_skill_curriculum"] = data.get("curriculum") or data.get("recommended_curriculum") or []

        return data


class CareerDomainItem(BaseModel):
    domain_name: str
    alignment_score: float = 80.0
    rationale: str = ""

    @model_validator(mode="before")
    @classmethod
    def parse_domain(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"domain_name": data, "alignment_score": 85.0, "rationale": f"Strong alignment with {data} competencies."}
        if isinstance(data, dict):
            return {
                "domain_name": data.get("domain_name") or data.get("domain") or data.get("title") or "Software Engineering",
                "alignment_score": float(data.get("alignment_score") or data.get("score") or data.get("match_score") or 80.0),
                "rationale": data.get("rationale") or data.get("reason") or "Strong assessment and trait alignment."
            }
        return data


class TargetRoleItem(BaseModel):
    title: str
    match_score: float = 80.0
    outlook: str = "High"
    reason: str = ""
    description: str = ""
    hard_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    fit_reason: str = ""
    critical_skills_required: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def parse_target_role(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"title": data, "match_score": 85.0, "outlook": "High", "reason": f"Strong synergy with candidate profile for {data}."}
        if isinstance(data, dict):
            return {
                "title": data.get("title") or data.get("role") or data.get("name") or "Software Engineer",
                "match_score": float(data.get("match_score") or data.get("score") or data.get("alignment_percentage") or 80.0),
                "outlook": data.get("outlook") or data.get("alignment_level") or "High",
                "reason": data.get("reason") or data.get("rationale") or "High analytical and technical alignment.",
                "description": data.get("description") or "",
                "hard_skills": data.get("hard_skills") or data.get("key_skills_hard") or [],
                "soft_skills": data.get("soft_skills") or data.get("key_skills_soft") or [],
                "fit_reason": data.get("fit_reason") or data.get("reason") or "",
                "critical_skills_required": data.get("critical_skills_required") or data.get("required_skills") or data.get("key_skills") or []
            }
        return data


class CareerAnalysisOutput(BaseModel):
    schema_version: str = Field(default="2.0", description="Schema version")
    executive_career_summary: str
    primary_career_domains: List[CareerDomainItem] = Field(default_factory=list)
    recommended_target_roles: List[TargetRoleItem] = Field(default_factory=list)
    emerging_specializations: List[str] = Field(default_factory=list)
    five_year_trajectory: Dict[str, str] = Field(default_factory=dict)
    higher_education: List[Dict[str, Any]] = Field(default_factory=list)
    govt_careers: List[Dict[str, Any]] = Field(default_factory=list)
    score_band: str = Field(default="")
    industry_readiness_score: float = 82.0
    track_type: Optional[str] = Field(
        default=None, description="Core / Adjacent / Elective classification"
    )
    caveats: Optional[str] = Field(
        default=None, description="Notes about limitations or assumptions"
    )
    status: Optional[str] = Field(
        default=None,
        description="Maintenance for high readiness scores; otherwise appropriate status",
    )

    @model_validator(mode="before")
    @classmethod
    def harmonize_career(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if not data.get("executive_career_summary"):
            data["executive_career_summary"] = (
                data.get("summary")
                or "Diagnostic profile demonstrates strong foundation for specialized technical and analytical career tracks."
            )

        if not data.get("five_year_trajectory"):
            data["five_year_trajectory"] = {
                "year_1_2": "Associate / Entry-Level Specialist: Master foundational tech stack and engineering workflows.",
                "year_3_4": "Mid-Level Professional: Lead module development and cross-functional technical features.",
                "year_5_plus": "Senior / Tech Lead: Direct architecture design, system scalability, and technical mentorship."
            }

        # Set status based on industry_readiness_score if not provided
        if data.get("status") is None and data.get("industry_readiness_score") is not None:
            if data["industry_readiness_score"] >= 80:
                data["status"] = "Maintenance"
            elif data["industry_readiness_score"] >= 60:
                data["status"] = "Monitoring"
            else:
                data["status"] = "Development needed"

        return data


class ResumeRoleAnalysisOutput(BaseModel):
    schema_version: str = Field(default="2.0", description="Schema version")
    target_role: str
    match_score: float = 75.0
    executive_summary: str
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    keyword_gaps: List[str] = Field(default_factory=list)
    experience_strengths: List[str] = Field(default_factory=list)
    experience_gaps: List[str] = Field(default_factory=list)
    resume_improvements: List[str] = Field(default_factory=list)
    suggested_bullet_points: List[str] = Field(default_factory=list)
    action_plan_30_days: List[str] = Field(default_factory=list)
    track_type: Optional[str] = Field(
        default=None, description="Core / Adjacent / Elective classification"
    )
    caveats: Optional[str] = Field(
        default=None, description="Notes about limitations or assumptions"
    )
    status: Optional[str] = Field(
        default=None,
        description="Maintenance for high scores; otherwise appropriate status",
    )

    @model_validator(mode="before")
    @classmethod
    def harmonize_resume(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if not data.get("executive_summary"):
            data["executive_summary"] = (
                data.get("summary")
                or f"Resume demonstrates strong relevant foundations for {data.get('target_role', 'the target role')}."
            )

        # Map prompt fields to model fields
        # present_skills → matched_skills
        if not data.get("matched_skills"):
            data["matched_skills"] = data.get("present_skills") or data.get("skills") or []

        # missing_keywords → keyword_gaps
        if not data.get("keyword_gaps"):
            data["keyword_gaps"] = data.get("missing_keywords") or data.get("keywords") or []

        # relevant_experience → experience_strengths
        if not data.get("experience_strengths"):
            data["experience_strengths"] = data.get("relevant_experience") or data.get("experience") or []

        # certification_gaps / skill_gaps → experience_gaps
        if not data.get("experience_gaps"):
            data["experience_gaps"] = data.get("certification_gaps") or data.get("skill_gaps") or data.get("behavioral_gaps") or []

        # recommended_projects → action_plan_30_days (use first project title)
        if not data.get("action_plan_30_days"):
            projects = data.get("recommended_projects") or []
            if projects and isinstance(projects, list) and len(projects) > 0:
                first_project = projects[0]
                if isinstance(first_project, dict):
                    data["action_plan_30_days"] = [first_project.get("title", "Complete recommended project")]
                elif isinstance(first_project, str):
                    data["action_plan_30_days"] = [first_project]
                else:
                    data["action_plan_30_days"] = []
            else:
                data["action_plan_30_days"] = []

        # Set status based on match_score if not provided
        if data.get("status") is None and data.get("match_score") is not None:
            if data["match_score"] >= 80:
                data["status"] = "Maintenance"
            elif data["match_score"] >= 60:
                data["status"] = "Monitoring"
            else:
                data["status"] = "Development needed"

        return data


class ReportSynthesisOutput(BaseModel):
    schema_version: str = Field(default="2.0", description="Schema version")
    page_1_executive_summary: Dict[str, Any] = Field(default_factory=dict)
    page_2_academic_diagnostics: Dict[str, Any] = Field(default_factory=dict)
    page_3_behavioural_dynamics: Dict[str, Any] = Field(default_factory=dict)
    page_4_skill_gap_diagnosis: Dict[str, Any] = Field(default_factory=dict)
    page_5_career_alignment: Dict[str, Any] = Field(default_factory=dict)
    page_6_action_roadmap: "Page6Roadmap" = Field(default_factory=lambda: Page6Roadmap())

class Page6Roadmap(BaseModel):
    short_term_30_days: List[str] = Field(default_factory=list, description="30-day action items")
    mid_term_90_days: List[str] = Field(default_factory=list, description="90-day action items")
    long_term_180_days: List[str] = Field(default_factory=list, description="180-day action items")
    recommended_certifications: List[str] = Field(default_factory=list, description="Industry certifications")
    recommended_capstone_projects: List[str] = Field(default_factory=list, description="Capstone project ideas")
    mastery_initiatives: List[str] = Field(default_factory=list, description="Mastery-based stretch projects for >= 90% topics")


# Aliases for backwards compatibility
DevPlanItem = BehaviouralDevelopmentItem
CareerRoleItem = TargetRoleItem
