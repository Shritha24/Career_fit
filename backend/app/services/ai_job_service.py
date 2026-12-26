import asyncio
import os
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.app.config.database import SessionLocal
from backend.app.config.settings import settings
from backend.app.models.models import (
    AIJob, AIJobItem, AIJobStatus, AIJobItemStatus, AIExecution, AIExecutionStatus,
    AIAnalysis, SkillGap, CareerAnalysis, Student, BatchStudent, AssessmentBatch, AssessmentResult,
    PsychometricResult, AssessmentCategory, BatchStatus, User, Report, ReportStatus, College
)
from backend.app.ai.ai_service import ai_service
from backend.app.services.career_library import CareerLibraryService
from backend.app.services.batch_workflow_service import BatchWorkflowService
from backend.app.services.assessment_scoring_service import AssessmentScoringService
from backend.app.services.career_recommendation_service import CareerRecommendationService
from backend.app.reports.pdf_generator import generate_student_pdf_report, validate_pdf_report

logger = logging.getLogger(__name__)

REPORTS_DIR = Path(settings.UPLOAD_DIR) / "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

class AIJobService:
    """
    Background worker orchestrating AI batch processing and incremental report generation:
    - Non-blocking execution
    - Real-time progress tracking
    - Idempotency & skip completed students
    - Retry failed students only
    - Per-student transaction safety
    - Automatic 6-page PDF generation & validation per student
    - Batch workflow transition
    """

    @staticmethod
    def create_batch_job(
        db: Session,
        batch: AssessmentBatch,
        user_id: Optional[int] = None,
        force_regenerate: bool = False,
        student_ids: Optional[List[int]] = None
    ) -> AIJob:
        provider_name = settings.AI_PROVIDER or "gemini"
        provider = ai_service.get_provider(provider_name)
        
        # Determine eligible students in batch
        target_students = db.query(Student).join(
            BatchStudent, BatchStudent.student_id == Student.id
        ).filter(BatchStudent.batch_id == batch.id).all()
        
        if not target_students:
            target_students = db.query(Student).filter(Student.college_id == batch.college_id).all()

        if student_ids:
            target_students = [s for s in target_students if s.id in student_ids]

        if not target_students:
            raise ValueError("No eligible students found in batch.")

        # Check existing completions for idempotency
        already_completed_count = 0
        student_initial_states = {}

        for stu in target_students:
            existing_analysis = db.query(AIAnalysis).filter(
                AIAnalysis.student_id == stu.id,
                AIAnalysis.batch_id == batch.id
            ).first()

            existing_report = db.query(Report).filter(
                Report.student_id == stu.id,
                Report.batch_id == batch.id
            ).first()

            is_already_done = False
            if not force_regenerate and existing_analysis and existing_report and existing_report.pdf_path:
                if os.path.exists(existing_report.pdf_path):
                    validation = validate_pdf_report(existing_report.pdf_path)
                    if validation.get("valid"):
                        is_already_done = True

            if is_already_done:
                already_completed_count += 1
                student_initial_states[stu.id] = AIJobItemStatus.SUCCESS
            else:
                student_initial_states[stu.id] = AIJobItemStatus.PENDING

        job = AIJob(
            college_id=batch.college_id,
            batch_id=batch.id,
            provider=provider.name,
            model=provider.model,
            status=AIJobStatus.QUEUED if already_completed_count < len(target_students) else AIJobStatus.COMPLETED,
            total_students=len(target_students),
            completed_students=already_completed_count,
            failed_students=0,
            processing_students=0,
            remaining_students=max(0, len(target_students) - already_completed_count),
            progress_percent=round((already_completed_count / max(1, len(target_students))) * 100.0, 1),
            created_by=user_id,
            created_at=datetime.now(timezone.utc)
        )
        db.add(job)
        db.flush()

        for stu in target_students:
            init_status = student_initial_states.get(stu.id, AIJobItemStatus.PENDING)
            item = AIJobItem(
                job_id=job.id,
                student_id=stu.id,
                status=init_status,
                attempt=1 if init_status == AIJobItemStatus.SUCCESS else 0,
                created_at=datetime.now(timezone.utc),
                completed_at=datetime.now(timezone.utc) if init_status == AIJobItemStatus.SUCCESS else None
            )
            db.add(item)

        db.commit()
        db.refresh(job)
        return job

    @classmethod
    async def run_job_background(cls, job_id: int, force_regenerate: bool = False):
        """
        Background worker processing pending AIJob items through AI provider and immediately
        generating validated 6-page PDF reports per student with database commits.
        """
        db: Session = SessionLocal()
        try:
            job = db.query(AIJob).filter(AIJob.id == job_id).first()
            if not job or job.status == AIJobStatus.CANCELLED:
                return

            if job.status != AIJobStatus.PROCESSING:
                job.status = AIJobStatus.PROCESSING
                job.started_at = datetime.now(timezone.utc)
                db.commit()

            batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == job.batch_id).first()
            if not batch:
                job.status = AIJobStatus.FAILED
                job.error_message = "Assessment batch not found"
                db.commit()
                return

            # Ensure career library is seeded
            CareerLibraryService.seed_career_roles_if_needed(db)
            catalog_roles = CareerLibraryService.get_all_roles(db)

            items = db.query(AIJobItem).filter(
                AIJobItem.job_id == job.id,
                AIJobItem.status.in_([AIJobItemStatus.PENDING, AIJobItemStatus.FAILED, AIJobItemStatus.RETRYING])
            ).all()

            for item in items:
                # Check for job cancellation
                db.refresh(job)
                if job.status == AIJobStatus.CANCELLED:
                    logger.info(f"AIJob {job.job_id} cancelled by user.")
                    break

                item.status = AIJobItemStatus.PROCESSING
                item.started_at = datetime.now(timezone.utc)
                item.attempt += 1
                job.processing_students += 1
                job.remaining_students = max(0, job.total_students - (job.completed_students + job.failed_students + job.processing_students))
                db.commit()

                student = db.query(Student).filter(Student.id == item.student_id).first()
                if not student:
                    item.status = AIJobItemStatus.FAILED
                    item.error_message = "Student not found"
                    item.completed_at = datetime.now(timezone.utc)
                    job.failed_students += 1
                    job.processing_students = max(0, job.processing_students - 1)
                    db.commit()
                    continue

                # Process Student AI Analysis & Incremental PDF Report
                try:
                    await cls._process_single_student(
                        db=db,
                        batch=batch,
                        student=student,
                        catalog_roles=catalog_roles,
                        job_id=job.id,
                        force_regenerate=force_regenerate
                    )
                    item.status = AIJobItemStatus.SUCCESS
                    item.error_message = None
                    item.completed_at = datetime.now(timezone.utc)
                    job.completed_students += 1
                except Exception as e:
                    import traceback
                    logger.error(f"Error processing AI and report for student {student.id}: {e}\n{traceback.format_exc()}")
                    item.status = AIJobItemStatus.FAILED
                    item.error_message = str(e)
                    item.completed_at = datetime.now(timezone.utc)
                    job.failed_students += 1

                job.processing_students = max(0, job.processing_students - 1)
                job.remaining_students = max(0, job.total_students - (job.completed_students + job.failed_students))
                job.progress_percent = round(((job.completed_students + job.failed_students) / max(1, job.total_students)) * 100.0, 1)
                db.commit()

            # Finalize Job State
            db.refresh(job)
            if job.status != AIJobStatus.CANCELLED:
                if job.failed_students == 0 and job.completed_students >= job.total_students:
                    job.status = AIJobStatus.COMPLETED
                    batch.is_ai_analyzed = True
                    batch.is_reports_generated = True
                    batch.status = BatchStatus.REPORTS_GENERATED
                elif job.completed_students > 0:
                    job.status = AIJobStatus.PARTIAL
                    batch.is_ai_analyzed = True
                    batch.is_reports_generated = True
                else:
                    job.status = AIJobStatus.FAILED

            job.completed_at = datetime.now(timezone.utc)
            db.commit()

        except Exception as e:
            logger.error(f"Fatal exception in AI job worker: {e}")
            try:
                job = db.query(AIJob).filter(AIJob.id == job_id).first()
                if job:
                    job.status = AIJobStatus.FAILED
                    job.error_message = str(e)
                    job.completed_at = datetime.now(timezone.utc)
                    db.commit()
            except Exception:
                pass
        finally:
            db.close()

    @classmethod
    async def _process_single_student(
        cls,
        db: Session,
        batch: AssessmentBatch,
        student: Student,
        catalog_roles: list,
        job_id: Optional[int] = None,
        force_regenerate: bool = False
    ):
        # 1. Fetch deterministic test results using canonical assessment scoring service
        student_scores = AssessmentScoringService.get_student_batch_scores(db, student.id, batch.id)
        tech_score = student_scores["technical"]["percentage"]
        tech_marks = student_scores["technical"]["score"]
        tech_max = student_scores["technical"]["max_score"]
        tech_topics = student_scores["technical"]["topics"]
        
        verbal_score = student_scores["verbal"]["percentage"]
        verbal_marks = student_scores["verbal"]["score"]
        verbal_max = student_scores["verbal"]["max_score"]
        verbal_topics = student_scores["verbal"]["topics"]
        
        apt_score = student_scores["aptitude"]["percentage"]
        apt_marks = student_scores["aptitude"]["score"]
        apt_max = student_scores["aptitude"]["max_score"]
        apt_topics = student_scores["aptitude"]["topics"]
        
        overall_score = student_scores["overall_percentage"]
        tot_marks = student_scores["overall_score"]
        tot_max = student_scores["overall_max"]
        formatted_overall = student_scores.get("formatted_overall", f"{overall_score}%")
        topic_breakdown = student_scores.get("topic_breakdown", {})
        has_topic_metadata = student_scores["has_topic_metadata"]

        # Fetch BatchStudent snapshot for batch-specific student metadata isolation
        bs = db.query(BatchStudent).filter(
            BatchStudent.batch_id == batch.id,
            BatchStudent.student_id == student.id
        ).first()

        stu_name = bs.name if bs else student.name
        stu_usn = bs.usn if bs else student.usn
        stu_code = bs.student_code if bs else student.student_code
        stu_dept = student.department if student.department else (bs.department if bs else None)
        stu_sem = bs.semester if bs else student.semester

        psy = db.query(PsychometricResult).filter(
            PsychometricResult.student_id == student.id,
            PsychometricResult.batch_id == batch.id
        ).first()
        psy_traits = psy.trait_scores if psy else {}

        # 2. Deterministic Career Role Matching with Role-Family Diversity
        career_rec = CareerRecommendationService.recommend_roles(
            scores=student_scores,
            psychometric_traits=psy_traits,
            department=stu_dept,
            catalog_roles=catalog_roles
        )
        top_roles = career_rec["recommended_target_roles"]
        primary_domains = career_rec["primary_career_domains"]
        trajectory = career_rec["five_year_trajectory"]

        # 3. Skill Gaps Calculation
        tech_gaps = []
        if has_topic_metadata:
            for top_name, top_val in tech_topics.items():
                top_acc = top_val.get("accuracy", 0.0) if isinstance(top_val, dict) else float(top_val)
                if top_acc < 70.0:
                    tech_gaps.append({
                        "skill": top_name,
                        "current_proficiency": f"{top_acc:.1f}%",
                        "target_proficiency": "80%+",
                        "priority": "High" if top_acc < 50.0 else "Medium"
                    })
        elif tech_score < 75.0:
            tech_gaps.append({
                "skill": "Core Programming & Technical Fundamentals",
                "current_proficiency": f"{tech_score:.1f}%",
                "target_proficiency": "80%+",
                "priority": "High" if tech_score < 50.0 else "Medium"
            })

        apt_gaps = []
        if has_topic_metadata:
            for top_name, top_val in apt_topics.items():
                top_acc = top_val.get("accuracy", 0.0) if isinstance(top_val, dict) else float(top_val)
                if top_acc < 70.0:
                    apt_gaps.append({"skill": top_name, "priority": "Medium"})
        elif apt_score < 70.0:
            apt_gaps.append({"skill": "Logical Reasoning & Problem Solving", "priority": "Medium"})

        verbal_gaps = []
        if has_topic_metadata:
            for top_name, top_val in verbal_topics.items():
                top_acc = top_val.get("accuracy", 0.0) if isinstance(top_val, dict) else float(top_val)
                if top_acc < 70.0:
                    verbal_gaps.append({"skill": top_name, "priority": "Medium"})
        elif verbal_score < 70.0:
            verbal_gaps.append({"skill": "Professional & Business Communication", "priority": "Medium"})

        rec_skills = []
        for tr in top_roles[:3]:
            for s in tr.get("required_skills", tr.get("bridge_skills", [])):
                if s not in rec_skills:
                    rec_skills.append(s)

        sg = db.query(SkillGap).filter(
            SkillGap.student_id == student.id,
            SkillGap.batch_id == batch.id
        ).first()
        if not sg:
            sg = SkillGap(student_id=student.id, batch_id=batch.id, college_id=batch.college_id)
            db.add(sg)
        else:
            sg.batch_id = batch.id
            sg.college_id = batch.college_id

        sg.technical_gaps = tech_gaps
        sg.aptitude_gaps = apt_gaps
        sg.verbal_gaps = verbal_gaps
        sg.recommended_skills = rec_skills[:6]

        ca = db.query(CareerAnalysis).filter(
            CareerAnalysis.student_id == student.id,
            CareerAnalysis.batch_id == batch.id
        ).first()
        if not ca:
            ca = CareerAnalysis(student_id=student.id, batch_id=batch.id, college_id=batch.college_id)
            db.add(ca)
        else:
            ca.batch_id = batch.id
            ca.college_id = batch.college_id

        ca.primary_career_domains = primary_domains
        ca.recommended_target_roles = [
            {"title": tr["title"], "match_score": tr.get("match_score", tr.get("alignment_percentage", 0.0)), "outlook": tr.get("outlook", tr.get("alignment_level", "Good Fit")), "reason": tr.get("reason", tr.get("role_summary", tr.get("description", ""))), "role_summary": tr.get("role_summary", tr.get("reason", tr.get("description", ""))), "key_skills": tr.get("key_skills", tr.get("hard_skills", []) + tr.get("soft_skills", [])), "hard_skills": tr.get("hard_skills", []), "soft_skills": tr.get("soft_skills", [])}
            for tr in top_roles
        ]
        ca.emerging_specializations = [tr["domain"] for tr in top_roles[:3] if "domain" in tr]
        ca.five_year_trajectory = trajectory
        ca.higher_education = career_rec.get("higher_education", [])
        ca.govt_careers = career_rec.get("govt_careers", [])
        ca.score_band = career_rec.get("score_band", "")


        # 4. Canonical AI Analysis Synthesis Execution (or reuse existing if not force_regenerate)
        college = db.query(College).filter(College.id == batch.college_id).first()
        existing_ai = db.query(AIAnalysis).filter(
            AIAnalysis.student_id == student.id,
            AIAnalysis.batch_id == batch.id,
            AIAnalysis.analysis_type == "career_and_skill_gap"
        ).first()

        # When forcing regeneration, discard any prior AI synthesis so a fresh
        # one is produced from the current scores/traits (prevents stale reuse).
        if force_regenerate and existing_ai:
            db.delete(existing_ai)
            db.flush()
            existing_ai = None

        ai_synth_dict = {}
        if existing_ai and not force_regenerate and existing_ai.structured_output:
            ai_synth_dict = existing_ai.structured_output.get("ai_synthesis", {})
            if ai_synth_dict:
                existing_ai.is_reused = True

        if not ai_synth_dict:
            # Build topic list if topic metadata actually exists, else empty list with clear notice
            topics_list = []
            if has_topic_metadata and topic_breakdown:
                for t_name, t_val in topic_breakdown.items():
                    acc = t_val.get("accuracy", 0.0) if isinstance(t_val, dict) else float(t_val)
                    topics_list.append({"topic": t_name, "accuracy": acc})

            behavioural_dev = psy.development_traits if (psy and psy.development_traits) else []
            if not behavioural_dev and psy and psy.trait_scores:
                sorted_traits = sorted(psy.trait_scores.items(), key=lambda x: x[1])
                behavioural_dev = [f"{t[0]} ({t[1]:.0f}/100)" for t in sorted_traits[:2]]

            career_role_gaps = []
            for tr in top_roles[:3]:
                for s in tr.get("required_skills", tr.get("bridge_skills", [])):
                    if s not in career_role_gaps:
                        career_role_gaps.append(s)

            # Construct Immutable Verified Student Report Context
            verified_context = {
                "student": {
                    "name": stu_name,
                    "usn": stu_usn,
                    "student_code": stu_code,
                    "college_name": college.name if college else "Genesis Institute of Technology",
                    "department": stu_dept or "Computer Science & Engineering",
                    "semester": str(stu_sem or "6")
                },
                "assessment_scores": {
                    "technical": tech_score,
                    "technical_score": tech_marks,
                    "technical_max": tech_max or 20.0,
                    "verbal": verbal_score,
                    "verbal_score": verbal_marks,
                    "verbal_max": verbal_max or 20.0,
                    "aptitude": apt_score,
                    "aptitude_score": apt_marks,
                    "aptitude_max": apt_max or 20.0,
                    "overall": overall_score,
                    "overall_score": tot_marks,
                    "overall_max": tot_max or 60.0,
                    "formatted_overall": formatted_overall,
                    "topic_metadata_available": has_topic_metadata,
                    "topic_metadata_notice": student_scores.get("topic_metadata_notice"),
                    "topics": topics_list
                },
                "psychometric_traits": psy_traits,
                "dominant_traits": psy.dominant_traits if psy else [],
                "behavioural_development_areas": behavioural_dev,
                "technical_skill_gaps": sg.technical_gaps if sg else [],
                "verbal_skill_gaps": sg.verbal_gaps if sg else [],
                "aptitude_skill_gaps": sg.aptitude_gaps if sg else [],
                "career_role_skill_gaps": career_role_gaps,
                "recommended_training": rec_skills[:6],
                "skill_gaps": sg.technical_gaps if sg else [],
                "primary_career_domains": primary_domains,
                "recommended_target_roles": ca.recommended_target_roles if ca else []
            }

            # Call Canonical Report Synthesis AI Workflow
            ai_output_obj, ai_metadata = await ai_service.synthesize_report(
                full_student_data=verified_context
            )
            ai_synth_dict = ai_output_obj.model_dump()

            # Record AIExecution telemetry
            ai_exec = AIExecution(
                college_id=batch.college_id,
                batch_id=batch.id,
                student_id=student.id,
                job_id=job_id,
                provider=ai_metadata.get("provider", settings.AI_PROVIDER),
                model=ai_metadata.get("model", settings.GEMINI_MODEL),
                operation="report_synthesis",
                status=AIExecutionStatus.SUCCESS,
                key_slot=ai_metadata.get("key_slot", "primary"),
                http_status=200,
                provider_request_id=ai_metadata.get("provider_request_id"),
                provider_model_version=ai_metadata.get("provider_model_version") or ai_metadata.get("model_version"),
                input_tokens=ai_metadata.get("input_tokens", 0),
                output_tokens=ai_metadata.get("output_tokens", 0),
                total_tokens=ai_metadata.get("total_tokens", 0),
                latency_ms=ai_metadata.get("latency_ms", 0.0),
                estimated_usd_cost=ai_metadata.get("usd_cost", 0.0),
                estimated_inr_cost=ai_metadata.get("inr_cost", 0.0),
                fallback_used=ai_metadata.get("fallback_used", False),
                completed_at=datetime.now(timezone.utc)
            )
            db.add(ai_exec)

            # Upsert AIAnalysis
            if not existing_ai:
                existing_ai = AIAnalysis(
                    student_id=student.id,
                    batch_id=batch.id,
                    college_id=batch.college_id,
                    analysis_type="career_and_skill_gap",
                    provider=ai_metadata.get("provider", settings.AI_PROVIDER),
                    provider_request_id=ai_metadata.get("provider_request_id"),
                    provider_model_version=ai_metadata.get("provider_model_version") or ai_metadata.get("model_version"),
                    is_reused=False,
                    structured_output={
                        "skill_gaps": sg.technical_gaps,
                        "target_roles": ca.recommended_target_roles,
                        "five_year_trajectory": ca.five_year_trajectory,
                        "ai_synthesis": ai_synth_dict
                    },
                    model_used=ai_metadata.get("model")
                )
                db.add(existing_ai)
            else:
                existing_ai.structured_output = {
                    "skill_gaps": sg.technical_gaps,
                    "target_roles": ca.recommended_target_roles,
                    "five_year_trajectory": ca.five_year_trajectory,
                    "ai_synthesis": ai_synth_dict
                }
                existing_ai.model_used = ai_metadata.get("model")
                existing_ai.provider = ai_metadata.get("provider", settings.AI_PROVIDER)
                existing_ai.provider_request_id = ai_metadata.get("provider_request_id")
                existing_ai.provider_model_version = ai_metadata.get("provider_model_version") or ai_metadata.get("model_version")
                existing_ai.is_reused = False

        # 5. Immediate 6-Page Certified PDF Report Generation
        college = db.query(College).filter(College.id == batch.college_id).first()
        student_data = {
            "name": stu_name,
            "usn": stu_usn,
            "student_code": stu_code,
            "department": stu_dept,
            "semester": stu_sem,
            "college_name": college.name if college else "Genesis Institute of Technology",
            "academic_year": (bs.academic_year_snapshot if bs and bs.academic_year_snapshot else (college.academic_year if college else "2026-2027"))
        }

        # Normalize trait scores to 0-100 scale (handle records stored before normalization or from alternative code paths).
        # This handles any assessment size: 0-5, 0-10, 0-20, 0-100, etc.
        raw_traits = psy.trait_scores if psy else {}
        normalized_traits = {}
        for trait, score in raw_traits.items():
            if isinstance(score, (int, float)):
                val = float(score)
                normalized_traits[trait] = val
            else:
                normalized_traits[trait] = 0.0

        if normalized_traits:
            all_scores = list(normalized_traits.values())

            # Common assessment max scores to check against.
            # 1.0 is checked first so 0-1 format scores (e.g. 0.03) are not mis-detected as 0-5.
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

        psy_data = {
            "trait_scores": normalized_traits,
            "dominant_traits": psy.dominant_traits if psy else [],
            "development_traits": psy.development_traits if psy else []
        }

        skill_gaps_data = {
            "technical_gaps": sg.technical_gaps if sg else [],
            "recommended_skills": sg.recommended_skills if sg else []
        }

        career_data = {
            "primary_career_domains": ca.primary_career_domains if ca else [],
            "recommended_target_roles": ca.recommended_target_roles if ca else [],
            "five_year_trajectory": ca.five_year_trajectory if ca else {},
            "higher_education": ca.higher_education if ca else [],
            "govt_careers": ca.govt_careers if ca else [],
            "score_band": ca.score_band if ca else ""
        }

        filename = f"report_batch_{batch.id}_{student.usn}.pdf"
        output_path = str(REPORTS_DIR / filename)

        pdf_path = generate_student_pdf_report(
            student_data=student_data,
            scores=student_scores,
            psychometrics=psy_data,
            skill_gaps=skill_gaps_data,
            career_analysis=career_data,
            resume_data={},
            output_path=output_path,
            ai_synthesis=ai_synth_dict
        )

        # 6. Validate PDF
        validation = validate_pdf_report(pdf_path)
        if not validation.get("valid"):
            raise ValueError(f"Report PDF validation failed: {validation.get('error')}")

        # 7. Upsert Report Record
        rep = db.query(Report).filter(
            Report.student_id == student.id,
            Report.batch_id == batch.id
        ).first()

        if not rep:
            rep = Report(
                student_id=student.id,
                college_id=batch.college_id,
                batch_id=batch.id,
                report_version=1
            )
            db.add(rep)
        else:
            if force_regenerate:
                rep.report_version += 1

        rep.pdf_path = pdf_path
        if rep.status != ReportStatus.PUBLISHED and rep.status != ReportStatus.APPROVED:
            rep.status = ReportStatus.UNDER_REVIEW
        rep.generated_at = datetime.now(timezone.utc)
        rep.report_data = {
            "student": student_data,
            "scores": student_scores,
            "psychometrics": psy_data,
            "skill_gaps": skill_gaps_data,
            "career_analysis": career_data,
            "higher_education": career_data.get("higher_education", []),
            "govt_careers": career_data.get("govt_careers", []),
            "score_band": career_data.get("score_band", ""),
            "ai_synthesis": ai_synth_dict
        }

    @staticmethod
    def recover_stale_jobs():
        """Recovers any jobs left in PROCESSING state after server restart."""
        db = SessionLocal()
        try:
            stale_jobs = db.query(AIJob).filter(AIJob.status == AIJobStatus.PROCESSING).all()
            for job in stale_jobs:
                stuck_items = db.query(AIJobItem).filter(
                    AIJobItem.job_id == job.id,
                    AIJobItem.status == AIJobItemStatus.PROCESSING
                ).all()
                for item in stuck_items:
                    item.status = AIJobItemStatus.PENDING
                job.processing_students = 0
                job.remaining_students = max(0, job.total_students - (job.completed_students + job.failed_students))
                job.status = AIJobStatus.PARTIAL if job.completed_students > 0 else AIJobStatus.QUEUED
            db.commit()
            if stale_jobs:
                logger.info(f"Recovered {len(stale_jobs)} stale AI jobs on startup.")
        except Exception as e:
            logger.error(f"Error recovering stale AI jobs: {e}")
        finally:
            db.close()
