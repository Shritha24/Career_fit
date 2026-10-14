from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import (
    AssessmentBatch, BatchStudent, Student, AssessmentResult, AssessmentCategory,
    PsychometricResult, SkillGap, CareerAnalysis
)

class TrainingIntelligenceService:
    """
    CANONICAL INSTITUTIONAL TRAINING INTELLIGENCE & SKILL GAP ENGINE
    
    Powers TPO Dashboards and Institutional Skill Gap Reports with:
    - 4-Tier Training Priority Matrix (Critical, High, Moderate, Low)
    - Section & Topic Training Need Summaries
    - Psychometric Workplace Development Priorities
    - Departmental Competency & Training Benchmarks
    - Actionable Cohort Intervention Schedules
    """

    @classmethod
    def generate_batch_training_intelligence(
        cls,
        db: Session,
        batch_id: int,
        college_id: Optional[int] = None
    ) -> Dict[str, Any]:
        batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
        if not batch:
            return {}

        college_id = college_id or batch.college_id

        # 1. Fetch all batch students
        students = db.query(Student).join(
            BatchStudent, BatchStudent.student_id == Student.id
        ).filter(BatchStudent.batch_id == batch.id).all()
        if not students:
            students = db.query(Student).filter(Student.college_id == college_id).all()

        student_ids = [s.id for s in students]
        total_students = len(students)

        # 2. Fetch assessment results for batch
        results = db.query(AssessmentResult).filter(
            AssessmentResult.student_id.in_(student_ids),
            AssessmentResult.batch_id == batch.id
        ).all()

        tech_scores = []
        verbal_scores = []
        apt_scores = []
        student_overalls = {}

        topic_accuracy_map = {} # topic -> [scores]

        for r in results:
            cat = r.assessment.category if r.assessment else None
            pct = float(r.percentage or 0.0)
            marks = float(r.score or 0.0)
            
            student_overalls.setdefault(r.student_id, {"marks": 0.0, "max": 0.0, "scores": []})
            student_overalls[r.student_id]["marks"] += marks
            student_overalls[r.student_id]["max"] += float(r.max_score or 20.0)
            student_overalls[r.student_id]["scores"].append(pct)

            if cat == AssessmentCategory.TECHNICAL:
                tech_scores.append(pct)
            elif cat == AssessmentCategory.VERBAL:
                verbal_scores.append(pct)
            elif cat == AssessmentCategory.APTITUDE:
                apt_scores.append(pct)

            if r.topic_breakdown:
                for top_name, top_val in r.topic_breakdown.items():
                    acc = top_val.get("accuracy", 0.0) if isinstance(top_val, dict) else float(top_val)
                    topic_accuracy_map.setdefault(top_name, []).append(acc)

        avg_tech = round(sum(tech_scores) / len(tech_scores), 1) if tech_scores else 0.0
        avg_verb = round(sum(verbal_scores) / len(verbal_scores), 1) if verbal_scores else 0.0
        avg_apt = round(sum(apt_scores) / len(apt_scores), 1) if apt_scores else 0.0
        avg_overall = round((avg_tech + avg_verb + avg_apt) / 3.0, 1) if (tech_scores or verbal_scores or apt_scores) else 0.0

        # Count affected students below 65% benchmark
        tech_affected = len([s for s in tech_scores if s < 65.0])
        verbal_affected = len([s for s in verbal_scores if s < 65.0])
        apt_affected = len([s for s in apt_scores if s < 65.0])

        # 3. Build 4-Tier Training Priority Matrix
        matrix = []

        def get_priority_tier(avg: float) -> str:
            if avg < 50.0: return "CRITICAL"
            if avg < 65.0: return "HIGH"
            if avg < 75.0: return "MODERATE"
            return "LOW"

        # Aptitude
        matrix.append({
            "area": "Quantitative & Logical Aptitude",
            "category": "APTITUDE",
            "priority": get_priority_tier(avg_apt),
            "average_score": avg_apt,
            "affected_students": apt_affected,
            "affected_percentage": round((apt_affected / max(total_students, 1)) * 100, 1),
            "recommended_sessions": 8 if avg_apt < 55 else (6 if avg_apt < 65 else 4),
            "suggested_duration": "4 Weeks (16 Hours)",
            "training_outcome": "Elevate cohort speed, numerical accuracy, and logical deduction under placement test time constraints."
        })

        # Technical
        matrix.append({
            "area": "Core Technical & Programming Fundamentals",
            "category": "TECHNICAL",
            "priority": get_priority_tier(avg_tech),
            "average_score": avg_tech,
            "affected_students": tech_affected,
            "affected_percentage": round((tech_affected / max(total_students, 1)) * 100, 1),
            "recommended_sessions": 8 if avg_tech < 55 else (6 if avg_tech < 65 else 4),
            "suggested_duration": "4 Weeks (20 Hours)",
            "training_outcome": "Master data structures, algorithmic logic, database queries, and practical code debugging."
        })

        # Verbal & Communication
        matrix.append({
            "area": "Professional Verbal & Workplace Communication",
            "category": "VERBAL",
            "priority": get_priority_tier(avg_verb),
            "average_score": avg_verb,
            "affected_students": verbal_affected,
            "affected_percentage": round((verbal_affected / max(total_students, 1)) * 100, 1),
            "recommended_sessions": 6 if avg_verb < 60 else 4,
            "suggested_duration": "3 Weeks (12 Hours)",
            "training_outcome": "Improve technical articulation, sentence grammar, professional email writing, and interview communication."
        })

        matrix.sort(key=lambda x: (0 if x["priority"] == "CRITICAL" else (1 if x["priority"] == "HIGH" else (2 if x["priority"] == "MODERATE" else 3))))

        # 4. Psychometric Trait Development Needs
        psy_results = db.query(PsychometricResult).filter(
            PsychometricResult.student_id.in_(student_ids),
            PsychometricResult.batch_id == batch.id
        ).all()

        trait_scores_map = {}
        for p in psy_results:
            if p.trait_scores:
                for t_name, t_val in p.trait_scores.items():
                    trait_scores_map.setdefault(t_name, []).append(float(t_val))

        psychometric_needs = []
        for t_name, t_vals in trait_scores_map.items():
            avg_trait = round(sum(t_vals) / len(t_vals), 1)
            below_count = len([v for v in t_vals if v < 60.0])
            if avg_trait < 70.0 or below_count > 0:
                psychometric_needs.append({
                    "trait": t_name,
                    "cohort_average": avg_trait,
                    "students_below_threshold": below_count,
                    "development_action": f"Conduct focused behavioral workshops on {t_name.lower()} in workplace scenarios."
                })
        psychometric_needs.sort(key=lambda x: x["cohort_average"])

        # 5. Department Breakdown
        dept_map = {}
        for s in students:
            dept = s.department or "General"
            dept_map.setdefault(dept, {"students": 0, "scores": []})
            dept_map[dept]["students"] += 1
            st_info = student_overalls.get(s.id)
            if st_info and st_info["max"] > 0:
                dept_map[dept]["scores"].append((st_info["marks"] / st_info["max"]) * 100.0)

        # Department Code Mapping for clean horizontal bar presentation
        dept_code_map = {
            "Computer Science and Engineering": "CSE",
            "Information Science and Engineering": "ISE",
            "Artificial Intelligence and Machine Learning": "AIML",
            "Artificial Intelligence and Data Science": "AIDS",
            "Electronics and Communication Engineering": "ECE",
            "Electrical and Electronics Engineering": "EEE",
            "Mechanical Engineering": "MECH",
            "Civil Engineering": "CIVIL"
        }

        department_comparison = []
        for dept_name, d_data in dept_map.items():
            avg_d = round(sum(d_data["scores"]) / len(d_data["scores"]), 1) if d_data["scores"] else 0.0
            short_code = dept_code_map.get(dept_name, dept_name[:5].upper())
            department_comparison.append({
                "department": dept_name,
                "short_code": short_code,
                "total_students": d_data["students"],
                "average_score": avg_d,
                "primary_training_need": "Aptitude" if avg_d < 55 else ("Technical" if avg_d < 65 else "Verbal"),
                "readiness_status": "High" if avg_d >= 70 else ("Moderate" if avg_d >= 55 else "Attention Required")
            })

        # 6. Student Distribution Tiers
        ready_count = 0
        developing_count = 0
        critical_count = 0
        for s_id, s_info in student_overalls.items():
            st_pct = (s_info["marks"] / s_info["max"] * 100.0) if s_info["max"] > 0 else 0.0
            if st_pct >= 70.0: ready_count += 1
            elif st_pct >= 55.0: developing_count += 1
            else: critical_count += 1

        student_distribution = {
            "ready_for_placement": {"count": ready_count, "percentage": round((ready_count / max(total_students, 1)) * 100, 1)},
            "developing_cohort": {"count": developing_count, "percentage": round((developing_count / max(total_students, 1)) * 100, 1)},
            "intensive_intervention_needed": {"count": critical_count, "percentage": round((critical_count / max(total_students, 1)) * 100, 1)}
        }

        # 7. Recommended Training Schedule
        training_schedule = [
            {
                "phase": "Phase 1 (Immediate - Weeks 1-2)",
                "module": "Speed Math, Logic Puzzles & Aptitude Drill",
                "target_students": f"{apt_affected} Candidates (<65% Aptitude)",
                "sessions": "4 Sessions (8 Hours)",
                "expected_outcome": "+15% increase in initial screening clearance rate."
            },
            {
                "phase": "Phase 2 (Weeks 3-5)",
                "module": "Data Structures, Algorithms & Database Bootcamp",
                "target_students": f"{tech_affected} Candidates (<65% Technical)",
                "sessions": "6 Sessions (15 Hours)",
                "expected_outcome": "Mastery in core programming interviews and coding rounds."
            },
            {
                "phase": "Phase 3 (Weeks 6-7)",
                "module": "Technical Presentation & Mock Interview Workshops",
                "target_students": f"{verbal_affected} Candidates (<65% Verbal/Communication)",
                "sessions": "4 Sessions (8 Hours)",
                "expected_outcome": "High confidence in technical HR and managerial rounds."
            }
        ]

        return {
            "batch_id": batch_id,
            "college_id": college_id,
            "total_students": total_students,
            "assessed_students": len(student_overalls),
            "averages": {
                "overall": avg_overall,
                "technical": avg_tech,
                "verbal": avg_verb,
                "aptitude": avg_apt
            },
            "training_priority_matrix": matrix,
            "psychometric_development_needs": psychometric_needs[:5],
            "department_comparison": department_comparison,
            "student_distribution": student_distribution,
            "recommended_training_schedule": training_schedule
        }
