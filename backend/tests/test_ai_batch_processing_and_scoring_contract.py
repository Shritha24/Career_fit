import os
import io
import asyncio
from pathlib import Path
from datetime import datetime, timezone
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.config.database import SessionLocal
from backend.app.models.models import (
    User, UserRole, College, Student, AssessmentBatch, BatchStudent,
    Assessment, AssessmentCategory, Question, StudentResponse, AssessmentResult,
    PsychometricAssessment, PsychometricQuestion, PsychometricResponse, PsychometricResult,
    AIJob, AIJobItem, AIJobStatus, AIJobItemStatus, AIExecution, AIExecutionStatus,
    AIAnalysis, SkillGap, CareerAnalysis, Report, ReportStatus, BatchStatus
)
from backend.app.services.assessment_scoring_service import AssessmentScoringService
from backend.app.services.ai_job_service import AIJobService
from backend.app.services.career_recommendation_service import CareerRecommendationService
from backend.app.reports.pdf_generator import validate_pdf_report
from backend.app.ai.schemas import ReportSynthesisOutput

client = TestClient(app)

def get_admin_auth_header():
    res = client.post("/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "Admin@123"
    })
    assert res.status_code == 200
    token = res.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}

# ---------------------------------------------------------------------------
# 1. TEST SCORING CONTRACT
# ---------------------------------------------------------------------------
def test_assessment_scoring_service_contract():
    db = SessionLocal()
    try:
        college = db.query(College).first()
        assert college is not None

        # Create dummy student
        student = Student(
            college_id=college.id,
            student_code="SC_TEST_001",
            name="Scoring Contract Student",
            email="scoring_contract_test@genesis.edu",
            usn="1MS21CS999",
            department="Computer Science",
            semester="6"
        )
        db.add(student)
        db.flush()

        batch = AssessmentBatch(
            college_id=college.id,
            batch_code="BATCH-SC-001",
            name="Scoring Contract Batch",
            assessment_date="2026-10-08",
            assessment_types=["Technical", "Verbal", "Aptitude"],
            status=BatchStatus.DRAFT
        )
        db.add(batch)
        db.flush()

        # Create 3 Assessment definitions for Technical, Verbal, Aptitude
        asm_tech = Assessment(title="Technical Core", category=AssessmentCategory.TECHNICAL, total_marks=20.0, college_id=college.id)
        asm_verb = Assessment(title="Verbal Ability", category=AssessmentCategory.VERBAL, total_marks=20.0, college_id=college.id)
        asm_apt = Assessment(title="Aptitude & Logic", category=AssessmentCategory.APTITUDE, total_marks=20.0, college_id=college.id)
        db.add_all([asm_tech, asm_verb, asm_apt])
        db.flush()

        # Add assessment results
        res_tech = AssessmentResult(
            student_id=student.id,
            batch_id=batch.id,
            assessment_id=asm_tech.id,
            total_questions=20,
            score=15.0,
            max_score=20.0,
            percentage=75.0,
            correct_count=15,
            incorrect_count=5,
            unattempted_count=0,
            topic_breakdown={"Data Structures": {"accuracy": 80.0}, "Algorithms": {"accuracy": 70.0}}
        )
        res_verb = AssessmentResult(
            student_id=student.id,
            batch_id=batch.id,
            assessment_id=asm_verb.id,
            total_questions=20,
            score=14.0,
            max_score=20.0,
            percentage=70.0,
            correct_count=14,
            incorrect_count=6,
            unattempted_count=0,
            topic_breakdown={"Grammar": {"accuracy": 70.0}}
        )
        res_apt = AssessmentResult(
            student_id=student.id,
            batch_id=batch.id,
            assessment_id=asm_apt.id,
            total_questions=20,
            score=12.0,
            max_score=20.0,
            percentage=60.0,
            correct_count=12,
            incorrect_count=8,
            unattempted_count=0,
            topic_breakdown={"Percentages": {"accuracy": 60.0}}
        )
        db.add_all([res_tech, res_verb, res_apt])
        db.commit()

        # Call canonical service
        scores = AssessmentScoringService.get_student_batch_scores(db, student.id, batch.id)

        # Verify Contract Fields
        assert "technical" in scores
        assert "verbal" in scores
        assert "aptitude" in scores
        assert "overall_score" in scores
        assert "overall_max" in scores
        assert "overall_percentage" in scores
        assert "formatted_overall" in scores
        assert "has_topic_metadata" in scores
        assert "topic_metadata_notice" in scores
        assert "topic_breakdown" in scores
        assert "section_breakdown" in scores
        assert "all_topics" in scores  # compatibility alias

        # Verify values: Total = 15+14+12 = 41 / 60 = 68.3%
        assert scores["overall_score"] == 41.0
        assert scores["overall_max"] == 60.0
        assert scores["overall_percentage"] == 68.3
        assert "41" in scores["formatted_overall"]
        assert "60" in scores["formatted_overall"]

        # Verify topic_breakdown contains the merged topics
        assert "Data Structures" in scores["topic_breakdown"]
        assert "Grammar" in scores["topic_breakdown"]
        assert "Percentages" in scores["topic_breakdown"]

        # Verify section breakdown
        assert scores["technical"]["score"] == 15.0
        assert scores["technical"]["max_score"] == 20.0
        assert scores["technical"]["percentage"] == 75.0

    finally:
        db.close()


# ---------------------------------------------------------------------------
# 2. TEST 1 STUDENT SINGLE PROCESSING PIPELINE
# ---------------------------------------------------------------------------
def test_ai_job_single_student_pipeline():
    async def run():
        db = SessionLocal()
        try:
            college = db.query(College).first()
            student = Student(
                college_id=college.id,
                student_code="SC_SINGLE_01",
                name="Single Student Test",
                email="single_student_test@genesis.edu",
                usn="1MS21CS101",
                department="Computer Science",
                semester="6"
            )
            db.add(student)
            db.flush()

            batch = AssessmentBatch(
                college_id=college.id,
                batch_code="BATCH-SINGLE-01",
                name="Single Student Batch",
                assessment_date="2026-10-08",
                assessment_types=["Technical", "Verbal", "Aptitude"],
                status=BatchStatus.EVALUATED,
                is_scored=True
            )
            db.add(batch)
            db.flush()

            # Add batch student link
            db.add(BatchStudent(batch_id=batch.id, student_id=student.id))

            asm_tech = Assessment(title="Technical Core", category=AssessmentCategory.TECHNICAL, total_marks=20.0, college_id=college.id)
            asm_verb = Assessment(title="Verbal Ability", category=AssessmentCategory.VERBAL, total_marks=20.0, college_id=college.id)
            asm_apt = Assessment(title="Aptitude & Logic", category=AssessmentCategory.APTITUDE, total_marks=20.0, college_id=college.id)
            db.add_all([asm_tech, asm_verb, asm_apt])
            db.flush()

            # Add 3 assessment results (Tech 11/20, Verbal 14/20, Apt 10/20 -> 35/60 = 58.3%)
            db.add_all([
                AssessmentResult(
                    student_id=student.id, batch_id=batch.id, assessment_id=asm_tech.id, total_questions=20,
                    score=11.0, max_score=20.0, percentage=55.0, correct_count=11, incorrect_count=9, unattempted_count=0
                ),
                AssessmentResult(
                    student_id=student.id, batch_id=batch.id, assessment_id=asm_verb.id, total_questions=20,
                    score=14.0, max_score=20.0, percentage=70.0, correct_count=14, incorrect_count=6, unattempted_count=0
                ),
                AssessmentResult(
                    student_id=student.id, batch_id=batch.id, assessment_id=asm_apt.id, total_questions=20,
                    score=10.0, max_score=20.0, percentage=50.0, correct_count=10, incorrect_count=10, unattempted_count=0
                ),
                PsychometricResult(
                    student_id=student.id, batch_id=batch.id, college_id=college.id,
                    trait_scores={"Analytical Thinking": 82.0, "Attention to Detail": 78.0, "Collaboration": 65.0, "Resilience": 60.0},
                    dominant_traits=["Analytical Thinking", "Attention to Detail"],
                    development_traits=["Resilience"],
                    behavioural_summary="Demonstrates systematic problem formulation."
                )
            ])
            db.commit()

            # Mock AI synthesis return
            mock_ai_output = ReportSynthesisOutput(
                page_1_executive_summary={"summary": "Candidate displays strong analytical logic."},
                page_2_academic_diagnostics={"analysis": "58.3% overall standing."},
                page_3_behavioural_dynamics={"dynamics": "High analytical consistency."},
                page_4_skill_gap_diagnosis={"gaps": "Core programming prioritization."},
                page_5_career_alignment={"alignment": "Software Engineering & Data Analysis tracks."},
                page_6_action_roadmap={"roadmap": "30-day technical sprint."}
            )
            mock_meta = {
                "provider": "gemini",
                "model": "gemini-2.5-flash",
                "provider_request_id": "req-gemini-single-test-001",
                "provider_model_version": "gemini-2.5-flash-v1",
                "input_tokens": 1250,
                "output_tokens": 850,
                "total_tokens": 2100,
                "latency_ms": 420.5,
                "usd_cost": 0.00035,
                "inr_cost": 0.029,
                "fallback_used": False
            }

            with patch("backend.app.ai.ai_service.ai_service.synthesize_report", new=AsyncMock(return_value=(mock_ai_output, mock_meta))):
                await AIJobService._process_single_student(
                    db=db,
                    batch=batch,
                    student=student,
                    catalog_roles=[],
                    job_id=1,
                    force_regenerate=True
                )

            db.commit()

            # Verify:
            # 1. SkillGap record created
            sg = db.query(SkillGap).filter(SkillGap.student_id == student.id, SkillGap.batch_id == batch.id).first()
            assert sg is not None
            assert sg.technical_gaps is not None
            assert sg.aptitude_gaps is not None
            assert sg.verbal_gaps is not None
            assert len(sg.recommended_skills) > 0

            # 2. CareerAnalysis record created
            ca = db.query(CareerAnalysis).filter(CareerAnalysis.student_id == student.id, CareerAnalysis.batch_id == batch.id).first()
            assert ca is not None
            assert len(ca.recommended_target_roles) > 0
            assert len(ca.primary_career_domains) > 0
            assert "year_1_2" in ca.five_year_trajectory

            # 3. AIExecution recorded with live telemetry
            exec_record = db.query(AIExecution).filter(AIExecution.student_id == student.id, AIExecution.batch_id == batch.id).first()
            assert exec_record is not None
            assert exec_record.status == AIExecutionStatus.SUCCESS
            assert exec_record.provider_request_id == "req-gemini-single-test-001"
            assert exec_record.input_tokens == 1250
            assert exec_record.output_tokens == 850
            assert exec_record.total_tokens == 2100
            assert exec_record.estimated_usd_cost > 0

            # 4. AIAnalysis record created
            analysis = db.query(AIAnalysis).filter(AIAnalysis.student_id == student.id, AIAnalysis.batch_id == batch.id).first()
            assert analysis is not None
            assert analysis.structured_output["ai_synthesis"]["page_1_executive_summary"]["summary"] == "Candidate displays strong analytical logic."

            # 5. Report PDF generated and validated
            report = db.query(Report).filter(Report.student_id == student.id, Report.batch_id == batch.id).first()
            assert report is not None
            assert report.pdf_path is not None
            assert os.path.exists(report.pdf_path)

            validation = validate_pdf_report(report.pdf_path)
            assert validation["valid"] is True
            assert validation["page_count"] == 6

        finally:
            db.close()

    asyncio.run(run())


# ---------------------------------------------------------------------------
# 3. TEST 5 STUDENTS AND 50 STUDENTS BATCH WITH IDEMPOTENCY
# ---------------------------------------------------------------------------
def test_ai_job_batch_processing_5_and_50_students():
    async def run():
        db = SessionLocal()
        try:
            college = db.query(College).first()
            batch = AssessmentBatch(
                college_id=college.id,
                batch_code="BATCH-50-TEST",
                name="50 Students Verification Batch",
                assessment_date="2026-10-08",
                assessment_types=["Technical", "Verbal", "Aptitude"],
                status=BatchStatus.EVALUATED,
                is_scored=True
            )
            db.add(batch)
            db.flush()

            asm_tech = Assessment(title="Technical Core", category=AssessmentCategory.TECHNICAL, total_marks=20.0, college_id=college.id)
            asm_verb = Assessment(title="Verbal Ability", category=AssessmentCategory.VERBAL, total_marks=20.0, college_id=college.id)
            asm_apt = Assessment(title="Aptitude & Logic", category=AssessmentCategory.APTITUDE, total_marks=20.0, college_id=college.id)
            db.add_all([asm_tech, asm_verb, asm_apt])
            db.flush()

            students = []
            for i in range(1, 51):
                s = Student(
                    college_id=college.id,
                    student_code=f"COL002{i:03d}",
                    name=f"Batch Student {i:02d}",
                    email=f"batch_student_{i:02d}@genesis.edu",
                    usn=f"1MS21CS{i:03d}",
                    department="Computer Science",
                    semester="6"
                )
                db.add(s)
                db.flush()
                students.append(s)
                db.add(BatchStudent(batch_id=batch.id, student_id=s.id))

                # Assessment & Psychometric results
                db.add_all([
                    AssessmentResult(
                        student_id=s.id, batch_id=batch.id, assessment_id=asm_tech.id, total_questions=20,
                        score=12.0 + (i % 6), max_score=20.0, percentage=((12.0 + (i % 6))/20.0)*100,
                        correct_count=12 + (i % 6), incorrect_count=8 - (i % 6), unattempted_count=0
                    ),
                    AssessmentResult(
                        student_id=s.id, batch_id=batch.id, assessment_id=asm_verb.id, total_questions=20,
                        score=13.0 + (i % 5), max_score=20.0, percentage=((13.0 + (i % 5))/20.0)*100,
                        correct_count=13 + (i % 5), incorrect_count=7 - (i % 5), unattempted_count=0
                    ),
                    AssessmentResult(
                        student_id=s.id, batch_id=batch.id, assessment_id=asm_apt.id, total_questions=20,
                        score=11.0 + (i % 7), max_score=20.0, percentage=((11.0 + (i % 7))/20.0)*100,
                        correct_count=11 + (i % 7), incorrect_count=9 - (i % 7), unattempted_count=0
                    ),
                    PsychometricResult(
                        student_id=s.id, batch_id=batch.id, college_id=college.id,
                        trait_scores={"Analytical Thinking": 75.0, "Attention to Detail": 70.0, "Collaboration": 68.0, "Resilience": 72.0},
                        dominant_traits=["Analytical Thinking", "Resilience"],
                        development_traits=["Attention to Detail"],
                        behavioural_summary="Consistent diagnostic engagement."
                    )
                ])
            db.commit()

            # Mock AI synthesis
            mock_ai_output = ReportSynthesisOutput(
                page_1_executive_summary={"summary": "Candidate displays consistent technical agility."},
                page_2_academic_diagnostics={"analysis": "Consistent section performance."},
                page_3_behavioural_dynamics={"dynamics": "High analytical focus."},
                page_4_skill_gap_diagnosis={"gaps": "Specialized architecture skills."},
                page_5_career_alignment={"alignment": "Full Stack & Data Engineering paths."},
                page_6_action_roadmap={"roadmap": "30-day technical plan."}
            )
            mock_meta = {
                "provider": "gemini",
                "model": "gemini-2.5-flash",
                "provider_request_id": "req-gemini-batch-test",
                "provider_model_version": "gemini-2.5-flash-v1",
                "input_tokens": 1200,
                "output_tokens": 800,
                "total_tokens": 2000,
                "latency_ms": 350.0,
                "usd_cost": 0.0003,
                "inr_cost": 0.025,
                "fallback_used": False
            }

            # 1. Test 5-student sub-batch
            job_5 = AIJobService.create_batch_job(
                db=db,
                batch=batch,
                student_ids=[s.id for s in students[:5]],
                force_regenerate=True
            )
            assert job_5.total_students == 5

            with patch("backend.app.ai.ai_service.ai_service.synthesize_report", new=AsyncMock(return_value=(mock_ai_output, mock_meta))):
                await AIJobService.run_job_background(job_5.id, force_regenerate=True)

            db.refresh(job_5)
            assert job_5.status == AIJobStatus.COMPLETED
            assert job_5.completed_students == 5
            assert job_5.failed_students == 0

            # Verify 5 PDF reports exist
            rep_count = db.query(Report).filter(Report.batch_id == batch.id).count()
            assert rep_count == 5

            # 2. Test full 50-student batch (idempotency: 5 already done, 45 remaining)
            job_50 = AIJobService.create_batch_job(
                db=db,
                batch=batch,
                force_regenerate=False
            )
            assert job_50.total_students == 50
            assert job_50.completed_students == 5  # 5 already completed detected
            assert job_50.remaining_students == 45

            with patch("backend.app.ai.ai_service.ai_service.synthesize_report", new=AsyncMock(return_value=(mock_ai_output, mock_meta))):
                await AIJobService.run_job_background(job_50.id, force_regenerate=False)

            db.refresh(job_50)
            assert job_50.status == AIJobStatus.COMPLETED
            assert job_50.completed_students == 50
            assert job_50.failed_students == 0
            assert job_50.remaining_students == 0
            assert job_50.progress_percent == 100.0

            # Verify all 50 reports generated
            all_reports = db.query(Report).filter(Report.batch_id == batch.id).all()
            assert len(all_reports) == 50
            for r in all_reports:
                assert r.pdf_path is not None
                assert os.path.exists(r.pdf_path)

            # 3. Test Re-run Idempotency (calling without force_regenerate should immediately complete with 0 new API calls)
            job_rerun = AIJobService.create_batch_job(
                db=db,
                batch=batch,
                force_regenerate=False
            )
            assert job_rerun.total_students == 50
            assert job_rerun.completed_students == 50
            assert job_rerun.status == AIJobStatus.COMPLETED

        finally:
            db.close()

    asyncio.run(run())
