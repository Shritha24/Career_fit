from typing import Dict, List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.config.database import get_db
from backend.app.models.models import (
    College, Student, User, UserRole, AssessmentResult, AssessmentCategory,
    PsychometricResult, CareerAnalysis, SkillGap, Report, ReportStatus, BatchStudent, AssessmentBatch
)
from backend.app.schemas.schemas import APIResponse, CollegeOverviewAnalytics
from backend.app.services.training_intelligence_service import TrainingIntelligenceService
from backend.app.auth.security import (
    get_current_user, require_tpo, verify_college_access
)

router = APIRouter(prefix="/analytics", tags=["Analytics & College Intelligence"])

@router.get("/batches/{batch_id}/training-intelligence", response_model=APIResponse)
def get_batch_training_intelligence(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    batch_obj = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
    if not batch_obj:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    verify_college_access(batch_obj.college_id, current_user)
    
    intel = TrainingIntelligenceService.generate_batch_training_intelligence(
        db=db,
        batch_id=batch_id,
        college_id=batch_obj.college_id
    )
    return APIResponse(success=True, data=intel)

@router.get("/college/{college_id}/overview", response_model=APIResponse)
@router.get("/batches/{batch_id}/overview", response_model=APIResponse)
def get_college_analytics_overview(
    college_id: Optional[int] = None,
    batch_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if batch_id and not college_id:
        batch_obj = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
        if batch_obj:
            college_id = batch_obj.college_id

    if not college_id:
        if current_user.college_id:
            college_id = current_user.college_id
        else:
            raise HTTPException(status_code=400, detail="college_id or batch_id is required")

    verify_college_access(college_id, current_user)
    
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")

    # 1. Total enrolments and unique student counts
    if batch_id:
        batch_students = (
            db.query(BatchStudent, Student)
            .join(Student, Student.id == BatchStudent.student_id)
            .filter(BatchStudent.batch_id == batch_id)
            .all()
        )
        total_enrolments = len(batch_students)
        unique_students = len(set(bs.student_id for bs, _ in batch_students))
        total_students = total_enrolments
        student_ids = [bs.student_id for bs, _ in batch_students]
        is_all_batches = False
    else:
        batch_students = (
            db.query(BatchStudent, Student)
            .join(Student, Student.id == BatchStudent.student_id)
            .join(AssessmentBatch, AssessmentBatch.id == BatchStudent.batch_id)
            .filter(AssessmentBatch.college_id == college_id)
            .all()
        )
        total_enrolments = len(batch_students)
        unique_students = db.query(Student).filter(Student.college_id == college_id).count()
        total_students = total_enrolments
        student_ids = [s.id for s in db.query(Student.id).filter(Student.college_id == college_id).all()]
        is_all_batches = True

    if not student_ids and total_enrolments == 0:
        return APIResponse(
            success=True,
            data={
                "college_id": college.id,
                "college_name": college.name,
                "batch_id": batch_id,
                "is_all_batches": is_all_batches,
                "total_enrolments": 0,
                "unique_students": 0,
                "total_students": 0,
                "students_enrolled": 0,
                "students_assessed": 0,
                "missing_responses": 0,
                "reports_generated": 0,
                "reports_published": 0,
                "average_technical_score": 0.0,
                "average_verbal_score": 0.0,
                "average_aptitude_score": 0.0,
                "average_overall_score": 0.0,
                "top_career_domains": [],
                "common_skill_gaps": [],
                "psychometric_distribution": {},
                "department_performance": []
            }
        )

    # 2. Assessment score averages
    results_query = db.query(AssessmentResult)
    if batch_id:
        results_query = results_query.filter(AssessmentResult.batch_id == batch_id)
    else:
        results_query = results_query.filter(AssessmentResult.student_id.in_(student_ids))
    results = results_query.all()
    
    tech_scores = []
    verbal_scores = []
    apt_scores = []
    assessed_student_ids = set()
    
    topic_accuracy_tally = {} # topic -> [acc1, acc2...]

    for r in results:
        assessed_student_ids.add(r.student_id)
        cat = r.assessment.category if r.assessment else None
        if cat == AssessmentCategory.TECHNICAL:
            tech_scores.append(r.percentage)
        elif cat == AssessmentCategory.VERBAL:
            verbal_scores.append(r.percentage)
        elif cat == AssessmentCategory.APTITUDE:
            apt_scores.append(r.percentage)

        if r.topic_breakdown:
            for top, tinfo in r.topic_breakdown.items():
                acc = tinfo.get("accuracy", 0.0) if isinstance(tinfo, dict) else float(tinfo)
                if top not in topic_accuracy_tally:
                    topic_accuracy_tally[top] = []
                topic_accuracy_tally[top].append(acc)

    avg_tech = round(sum(tech_scores) / len(tech_scores), 1) if tech_scores else 0.0
    avg_verb = round(sum(verbal_scores) / len(verbal_scores), 1) if verbal_scores else 0.0
    avg_apt = round(sum(apt_scores) / len(apt_scores), 1) if apt_scores else 0.0
    avg_overall = round((avg_tech + avg_verb + avg_apt) / 3.0, 1) if (tech_scores or verbal_scores or apt_scores) else 0.0

    # 3. Psychometric trait distribution averages
    psy_query = db.query(PsychometricResult)
    if batch_id:
        psy_query = psy_query.filter(PsychometricResult.batch_id == batch_id)
    else:
        psy_query = psy_query.filter(PsychometricResult.student_id.in_(student_ids))
    psy_results = psy_query.all()

    # Normalize trait scores for analytics (improved generic detection for any scale)
    def normalize_trait_scores(raw_traits):
        normalized_traits = {}
        for trait, score in raw_traits.items():
            if isinstance(score, (int, float)):
                val = float(score)
                normalized_traits[trait] = val
            else:
                normalized_traits[trait] = 0.0

        # Detect if scores are on raw scale (need percentage conversion)
        # This handles any assessment size: 0-5, 0-10, 0-20, 0-100, etc.
        if normalized_traits:
            all_scores = list(normalized_traits.values())

            # Common assessment max scores to check against
            possible_maxes = [1.0, 5, 10, 20, 100]

            for possible_max in possible_maxes:
                # Check if all scores are <= possible_max and not all exactly 0 or max
                all_le_max = all(0.0 <= s <= possible_max for s in all_scores)
                not_all_exact = not all(s in (0.0, possible_max) for s in all_scores)

                if all_le_max and not_all_exact:
                    # Convert raw score to percentage: (score / possible_max) * 100
                    normalized_traits = {
                        t: round((s / possible_max) * 100.0, 1)
                        for t, s in normalized_traits.items()
                    }
                    break  # Found the right conversion, exit loop

            # Final clamp to 0-100 (as a safety measure)
            for trait in normalized_traits:
                normalized_traits[trait] = round(max(0.0, min(100.0, normalized_traits[trait])), 1)

        return normalized_traits

    trait_tally = {}
    for p in psy_results:
        if p.trait_scores:
            normalized = normalize_trait_scores(p.trait_scores)
            for t_name, t_val in normalized.items():
                if t_name not in trait_tally:
                    trait_tally[t_name] = []
                trait_tally[t_name].append(float(t_val))

    trait_distribution = {}
    for t_name, scores in trait_tally.items():
        trait_distribution[t_name] = round(sum(scores) / len(scores), 1)

    # 4. Common Skill Gaps (< 65% avg accuracy)
    common_skill_gaps = []
    for top, acc_list in topic_accuracy_tally.items():
        avg_acc = sum(acc_list) / len(acc_list)
        if avg_acc < 65.0:
            common_skill_gaps.append({
                "topic": top,
                "average_accuracy": round(avg_acc, 1),
                "students_affected_count": len([x for x in acc_list if x < 65.0]),
                "severity": "Critical" if avg_acc < 50 else "Moderate"
            })

    # 5. Career Domain Distribution
    career_query = db.query(CareerAnalysis)
    if batch_id:
        career_query = career_query.filter(CareerAnalysis.batch_id == batch_id)
    else:
        career_query = career_query.filter(CareerAnalysis.student_id.in_(student_ids))
    career_analyses = career_query.all()
    domain_counts = {}
    for ca in career_analyses:
        for dom in (ca.primary_career_domains or []):
            dname = dom.get("domain_name") if isinstance(dom, dict) else str(dom).strip()
            if dname:
                domain_counts[dname] = domain_counts.get(dname, 0) + 1

    top_career_domains = [
        {"domain": k, "student_count": v, "percentage": round((v / max(len(career_analyses), 1)) * 100, 1)}
        for k, v in sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    # 6. Department Performance (scoped to batch snapshots where available)
    dept_map = {}
    if batch_students:
        for bs, s in batch_students:
            dept = bs.department or s.department or "General"
            if dept not in dept_map:
                dept_map[dept] = {"students": 0, "scores": []}
            dept_map[dept]["students"] += 1
            st_res = [r.percentage for r in results if r.student_id == s.id]
            if st_res:
                dept_map[dept]["scores"].append(sum(st_res) / len(st_res))
    else:
        all_college_students = db.query(Student).filter(Student.college_id == college_id).all()
        for s in all_college_students:
            dept = s.department or "General"
            if dept not in dept_map:
                dept_map[dept] = {"students": 0, "scores": []}
            dept_map[dept]["students"] += 1
            st_res = [r.percentage for r in results if r.student_id == s.id]
            if st_res:
                dept_map[dept]["scores"].append(sum(st_res) / len(st_res))

    dept_performance = [
        {
            "department": k,
            "total_students": v["students"],
            "average_score": round(sum(v["scores"]) / len(v["scores"]), 1) if v["scores"] else 0.0
        }
        for k, v in dept_map.items()
    ]

    # 7. Reports metrics
    rep_query = db.query(Report)
    if batch_id:
        rep_query = rep_query.filter(Report.batch_id == batch_id)
    else:
        rep_query = rep_query.filter(Report.college_id == college_id)
    all_reps = rep_query.all()
    reports_generated = len([r for r in all_reps if r.status in [ReportStatus.REPORT_GENERATED, ReportStatus.UNDER_REVIEW, ReportStatus.APPROVED, ReportStatus.PUBLISHED] or r.pdf_path])
    reports_published = len([r for r in all_reps if r.status == ReportStatus.PUBLISHED])

    payload = {
        "college_id": college.id,
        "college_name": college.name,
        "batch_id": batch_id,
        "is_all_batches": is_all_batches,
        "total_enrolments": total_enrolments,
        "unique_students": unique_students,
        "total_students": total_students,
        "students_enrolled": total_enrolments,
        "students_assessed": len(assessed_student_ids),
        "missing_responses": max(0, total_enrolments - len(assessed_student_ids)),
        "reports_generated": reports_generated,
        "reports_published": reports_published,
        "average_technical_score": avg_tech,
        "average_verbal_score": avg_verb,
        "average_aptitude_score": avg_apt,
        "average_overall_score": avg_overall,
        "top_career_domains": top_career_domains,
        "common_skill_gaps": common_skill_gaps,
        "psychometric_distribution": trait_distribution,
        "department_performance": dept_performance
    }

    return APIResponse(success=True, data=payload)
