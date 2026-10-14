import io
import os
from pathlib import Path
from datetime import datetime, timezone
import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.app.main import app
from backend.app.config.database import SessionLocal, Base, engine
from backend.app.models.models import (
    User, UserRole, College, Student, Report, ReportStatus,
    Assessment, Question, AssessmentCategory, AssessmentBatch, BatchStatus, AssessmentResult, BatchStudent
)
from backend.app.services.assessment_engine import AssessmentScoringEngine
from backend.app.reports.pdf_generator import generate_student_pdf_report, validate_pdf_report
from backend.app.ai.schemas import ReportSynthesisOutput

client = TestClient(app)

def get_admin_token():
    res = client.post("/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "Admin@123"
    })
    assert res.status_code == 200
    return res.json()["data"]["access_token"]

# ---------------------------------------------------------------------------
# TEST 1: Question Paper Section Mapping and Topic Preservation
# ---------------------------------------------------------------------------
def test_question_paper_section_mapping_and_topics(db_session):
    admin_token = get_admin_token()
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Create a test batch
    college = db_session.query(College).first()
    batch = AssessmentBatch(
        college_id=college.id,
        batch_code="BATCH-QP-REG-001",
        name="QP Mapping Regression Batch",
        assessment_date="2026-09-29",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.DRAFT,
        stats={}
    )
    db_session.add(batch)
    db_session.commit()
    batch_id = batch.id

    # Build DataFrame with 60 questions: 20 Aptitude, 20 Verbal, 20 Technical
    rows = []
    # 20 Aptitude
    for i in range(1, 21):
        topic = "Percentages" if i <= 5 else ("Time Speed Distance" if i <= 10 else ("Ratio and Proportion" if i <= 15 else "Profit and Loss"))
        rows.append({
            "Question No": i,
            "Question Text": f"Aptitude Question {i} on {topic}",
            "Section": "Aptitude",
            "Topic": topic,
            "Option A": "Option 1",
            "Option B": "Option 2",
            "Option C": "Option 3",
            "Option D": "Option 4",
            "Correct Option": "A",
            "Marks": 1.0
        })
    # 20 Verbal
    for i in range(21, 41):
        topic = "Grammar" if i <= 25 else ("Sentence Correction" if i <= 30 else ("Vocabulary" if i <= 35 else "Reading Comprehension"))
        rows.append({
            "Question No": i,
            "Question Text": f"Verbal Question {i} on {topic}",
            "Section": "Verbal",
            "Topic": topic,
            "Option A": "Option 1",
            "Option B": "Option 2",
            "Option C": "Option 3",
            "Option D": "Option 4",
            "Correct Option": "B",
            "Marks": 1.0
        })
    # 20 Technical
    for i in range(41, 61):
        topic = "Data Structures" if i <= 45 else ("Algorithms" if i <= 50 else ("Database Management" if i <= 55 else "Operating Systems"))
        rows.append({
            "Question No": i,
            "Question Text": f"Technical Question {i} on {topic}",
            "Section": "Technical",
            "Topic": topic,
            "Option A": "Option 1",
            "Option B": "Option 2",
            "Option C": "Option 3",
            "Option D": "Option 4",
            "Correct Option": "C",
            "Marks": 1.0
        })

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    # Upload Question Paper
    res = client.post(
        f"/api/v1/batches/{batch_id}/question-paper/upload",
        headers=headers,
        files={"file": ("qp_test.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["total_questions"] == 60

    # Verify Questions in DB for this batch
    questions = db_session.query(Question).filter(Question.batch_id == batch_id).all()
    assert len(questions) == 60

    sections = {q.section for q in questions}
    assert sections == {"Aptitude", "Verbal", "Technical"}

    apt_qs = [q for q in questions if q.section == "Aptitude"]
    verbal_qs = [q for q in questions if q.section == "Verbal"]
    tech_qs = [q for q in questions if q.section == "Technical"]

    assert len(apt_qs) == 20
    assert len(verbal_qs) == 20
    assert len(tech_qs) == 20

    # Verify topics are preserved and not defaulted to "General"
    apt_topics = {q.topic for q in apt_qs}
    assert "Percentages" in apt_topics
    assert "Time Speed Distance" in apt_topics
    assert "General" not in apt_topics

    verbal_topics = {q.topic for q in verbal_qs}
    assert "Grammar" in verbal_topics
    assert "Sentence Correction" in verbal_topics
    assert "General" not in verbal_topics

    tech_topics = {q.topic for q in tech_qs}
    assert "Data Structures" in tech_topics
    assert "Algorithms" in tech_topics
    assert "General" not in tech_topics

# ---------------------------------------------------------------------------
# TEST 2: Verified Score Regression for Rahul Kumar and Priya Sharma
# ---------------------------------------------------------------------------
def test_verified_student_scoring_rahul_and_priya(db_session):
    college = db_session.query(College).first()

    # 1. Create a dedicated batch
    batch = AssessmentBatch(
        college_id=college.id,
        batch_code="BATCH-SCORING-001",
        name="Scoring Verification Batch",
        assessment_date="2026-09-29",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.DRAFT,
        stats={}
    )
    db_session.add(batch)
    db_session.flush()

    # Aptitude assessment (20 questions, 1 mark each)
    ass_apt = Assessment(title="Aptitude Module", category=AssessmentCategory.APTITUDE, total_marks=20.0, duration_minutes=30)
    db_session.add(ass_apt)
    db_session.flush()
    apt_questions = []
    for i in range(1, 21):
        q = Question(
            assessment_id=ass_apt.id, batch_id=batch.id, question_number=i,
            question_text=f"Apt Q{i}", section="Aptitude", topic="Percentages",
            options={"A": "1", "B": "2", "C": "3", "D": "4"}, correct_answer="A", marks=1.0
        )
        db_session.add(q)
        apt_questions.append(q)

    # Verbal assessment (20 questions, 1 mark each)
    ass_verbal = Assessment(title="Verbal Module", category=AssessmentCategory.VERBAL, total_marks=20.0, duration_minutes=30)
    db_session.add(ass_verbal)
    db_session.flush()
    verbal_questions = []
    for i in range(21, 41):
        q = Question(
            assessment_id=ass_verbal.id, batch_id=batch.id, question_number=i,
            question_text=f"Verbal Q{i}", section="Verbal", topic="Grammar",
            options={"A": "1", "B": "2", "C": "3", "D": "4"}, correct_answer="B", marks=1.0
        )
        db_session.add(q)
        verbal_questions.append(q)

    # Technical assessment (20 questions, 1 mark each)
    ass_tech = Assessment(title="Technical Module", category=AssessmentCategory.TECHNICAL, total_marks=20.0, duration_minutes=30)
    db_session.add(ass_tech)
    db_session.flush()
    tech_questions = []
    for i in range(41, 61):
        q = Question(
            assessment_id=ass_tech.id, batch_id=batch.id, question_number=i,
            question_text=f"Tech Q{i}", section="Technical", topic="Data Structures",
            options={"A": "1", "B": "2", "C": "3", "D": "4"}, correct_answer="C", marks=1.0
        )
        db_session.add(q)
        tech_questions.append(q)

    db_session.commit()

    # Create Rahul Kumar student
    st_rahul = Student(
        college_id=college.id,
        student_code="COL002001",
        usn="1MS21CS001",
        name="Rahul Kumar",
        email="rahul.kumar.test@example.com",
        department="Computer Science and Engineering",
        branch="Computer Science and Engineering",
        semester=6
    )
    db_session.add(st_rahul)
    db_session.flush()

    # Rahul responses:
    # Aptitude: 10 correct (Q1-10='A', Q11-20='B')
    rahul_apt_subs = [{"question_id": q.id, "selected_answer": "A" if idx < 10 else "B"} for idx, q in enumerate(apt_questions)]
    res_rahul_apt = AssessmentScoringEngine.calculate_assessment_score(db_session, st_rahul.id, ass_apt.id, rahul_apt_subs)
    
    # Verbal: 14 correct (Q21-34='B', Q35-40='A')
    rahul_verbal_subs = [{"question_id": q.id, "selected_answer": "B" if idx < 14 else "A"} for idx, q in enumerate(verbal_questions)]
    res_rahul_verbal = AssessmentScoringEngine.calculate_assessment_score(db_session, st_rahul.id, ass_verbal.id, rahul_verbal_subs)

    # Technical: 11 correct (Q41-51='C', Q52-60='A')
    rahul_tech_subs = [{"question_id": q.id, "selected_answer": "C" if idx < 11 else "A"} for idx, q in enumerate(tech_questions)]
    res_rahul_tech = AssessmentScoringEngine.calculate_assessment_score(db_session, st_rahul.id, ass_tech.id, rahul_tech_subs)

    assert res_rahul_apt.score == 10.0
    assert res_rahul_apt.percentage == 50.0
    assert res_rahul_verbal.score == 14.0
    assert res_rahul_verbal.percentage == 70.0
    assert res_rahul_tech.score == 11.0
    assert res_rahul_tech.percentage == 55.0

    rahul_tot_marks = res_rahul_apt.score + res_rahul_verbal.score + res_rahul_tech.score
    rahul_tot_max = 20.0 + 20.0 + 20.0
    rahul_overall_pct = round((rahul_tot_marks / rahul_tot_max * 100.0), 1)

    assert rahul_tot_marks == 35.0
    assert rahul_tot_max == 60.0
    assert rahul_overall_pct == 58.3

    # Create Priya Sharma student
    st_priya = Student(
        college_id=college.id,
        student_code="COL002002",
        usn="1MS21CS002",
        name="Priya Sharma",
        email="priya.sharma.test@example.com",
        department="Computer Science and Engineering",
        branch="Computer Science and Engineering",
        semester=6
    )
    db_session.add(st_priya)
    db_session.flush()

    # Priya responses:
    # Aptitude: 14 correct (Q1-14='A', Q15-20='B')
    priya_apt_subs = [{"question_id": q.id, "selected_answer": "A" if idx < 14 else "B"} for idx, q in enumerate(apt_questions)]
    res_priya_apt = AssessmentScoringEngine.calculate_assessment_score(db_session, st_priya.id, ass_apt.id, priya_apt_subs)

    # Verbal: 13 correct (Q21-33='B', Q34-40='A')
    priya_verbal_subs = [{"question_id": q.id, "selected_answer": "B" if idx < 13 else "A"} for idx, q in enumerate(verbal_questions)]
    res_priya_verbal = AssessmentScoringEngine.calculate_assessment_score(db_session, st_priya.id, ass_verbal.id, priya_verbal_subs)

    # Technical: 10 correct (Q41-50='C', Q51-60='A')
    priya_tech_subs = [{"question_id": q.id, "selected_answer": "C" if idx < 10 else "A"} for idx, q in enumerate(tech_questions)]
    res_priya_tech = AssessmentScoringEngine.calculate_assessment_score(db_session, st_priya.id, ass_tech.id, priya_tech_subs)

    assert res_priya_apt.score == 14.0
    assert res_priya_apt.percentage == 70.0
    assert res_priya_verbal.score == 13.0
    assert res_priya_verbal.percentage == 65.0
    assert res_priya_tech.score == 10.0
    assert res_priya_tech.percentage == 50.0

    priya_tot_marks = res_priya_apt.score + res_priya_verbal.score + res_priya_tech.score
    priya_tot_max = 20.0 + 20.0 + 20.0
    priya_overall_pct = round((priya_tot_marks / priya_tot_max * 100.0), 1)

    assert priya_tot_marks == 37.0
    assert priya_tot_max == 60.0
    assert priya_overall_pct == 61.7

    # Create Sneha Patil student (COL002004)
    st_sneha = Student(
        college_id=college.id,
        student_code="COL002004",
        usn="1MS21CS004",
        name="Sneha Patil",
        email="sneha.patil.test@example.com",
        department="Computer Science and Engineering",
        branch="Computer Science and Engineering",
        semester=6
    )
    db_session.add(st_sneha)
    db_session.flush()

    # Sneha responses:
    # Aptitude: 13 correct (Q1-13='A', Q14-20='B') -> 13/20 = 65.0%
    sneha_apt_subs = [{"question_id": q.id, "selected_answer": "A" if idx < 13 else "B"} for idx, q in enumerate(apt_questions)]
    res_sneha_apt = AssessmentScoringEngine.calculate_assessment_score(db_session, st_sneha.id, ass_apt.id, sneha_apt_subs)

    # Verbal: 16 correct (Q21-36='B', Q37-40='A') -> 16/20 = 80.0%
    sneha_verbal_subs = [{"question_id": q.id, "selected_answer": "B" if idx < 16 else "A"} for idx, q in enumerate(verbal_questions)]
    res_sneha_verbal = AssessmentScoringEngine.calculate_assessment_score(db_session, st_sneha.id, ass_verbal.id, sneha_verbal_subs)

    # Technical: 13 correct (Q41-53='C', Q54-60='A') -> 13/20 = 65.0%
    sneha_tech_subs = [{"question_id": q.id, "selected_answer": "C" if idx < 13 else "A"} for idx, q in enumerate(tech_questions)]
    res_sneha_tech = AssessmentScoringEngine.calculate_assessment_score(db_session, st_sneha.id, ass_tech.id, sneha_tech_subs)

    assert res_sneha_apt.score == 13.0
    assert res_sneha_apt.percentage == 65.0
    assert res_sneha_verbal.score == 16.0
    assert res_sneha_verbal.percentage == 80.0
    assert res_sneha_tech.score == 13.0
    assert res_sneha_tech.percentage == 65.0

    sneha_tot_marks = res_sneha_apt.score + res_sneha_verbal.score + res_sneha_tech.score
    sneha_tot_max = 20.0 + 20.0 + 20.0
    sneha_overall_pct = round((sneha_tot_marks / sneha_tot_max * 100.0), 1)

    assert sneha_tot_marks == 42.0
    assert sneha_tot_max == 60.0
    assert sneha_overall_pct == 70.0

    # Differentiation verification across students:
    assert rahul_overall_pct != priya_overall_pct != sneha_overall_pct
    assert rahul_overall_pct == 58.3
    assert priya_overall_pct == 61.7
    assert sneha_overall_pct == 70.0

# ---------------------------------------------------------------------------
# TEST 3: Answer Key Validation Diagnostics
# ---------------------------------------------------------------------------
def test_answer_key_validation_diagnostics(db_session):
    admin_token = get_admin_token()
    headers = {"Authorization": f"Bearer {admin_token}"}

    college = db_session.query(College).first()
    batch = AssessmentBatch(
        college_id=college.id,
        batch_code="BATCH-AK-REG-001",
        name="Answer Key Diagnostics Batch",
        assessment_date="2026-09-29",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.DRAFT,
        stats={}
    )
    db_session.add(batch)
    db_session.commit()
    batch_id = batch.id

    # 1. Create Question Paper with 10 questions (5 Aptitude, 5 Verbal)
    qp_rows = []
    for i in range(1, 6):
        qp_rows.append({
            "Question No": i,
            "Question Text": f"Apt Question {i}",
            "Section": "Aptitude",
            "Topic": "Percentages",
            "Option A": "A", "Option B": "B", "Option C": "C", "Option D": "D",
            "Correct Option": "A", "Marks": 1.0
        })
    for i in range(6, 11):
        qp_rows.append({
            "Question No": i,
            "Question Text": f"Verbal Question {i}",
            "Section": "Verbal",
            "Topic": "Grammar",
            "Option A": "A", "Option B": "B", "Option C": "C", "Option D": "D",
            "Correct Option": "B", "Marks": 1.0
        })

    buf_qp = io.BytesIO()
    pd.DataFrame(qp_rows).to_excel(buf_qp, index=False)
    buf_qp.seek(0)
    res_qp = client.post(
        f"/api/v1/batches/{batch_id}/question-paper/upload",
        headers=headers,
        files={"file": ("qp.xlsx", buf_qp.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res_qp.status_code == 200

    # 2. Upload Matching Answer Key
    ak_rows = []
    for i in range(1, 6):
        ak_rows.append({"Question No": i, "Section": "Aptitude", "Correct Option": "A"})
    for i in range(6, 11):
        ak_rows.append({"Question No": i, "Section": "Verbal", "Correct Option": "B"})

    buf_ak = io.BytesIO()
    pd.DataFrame(ak_rows).to_excel(buf_ak, index=False)
    buf_ak.seek(0)

    res_ak = client.post(
        f"/api/v1/batches/{batch_id}/answer-key/upload",
        headers=headers,
        files={"file": ("ak.xlsx", buf_ak.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    )
    assert res_ak.status_code == 200
    ak_data = res_ak.json()["data"]
    assert ak_data["matched_count"] == 10
    assert ak_data["missing_in_key_count"] == 0
    assert ak_data["invalid_answers_count"] == 0
    assert ak_data["section_mismatches_count"] == 0

# ---------------------------------------------------------------------------
# TEST 4: Exact 6-Page PDF Generation Validation
# ---------------------------------------------------------------------------
def test_pdf_report_exact_6_pages(tmp_path):
    student_data = {
        "student_id": "COL002001",
        "name": "Rahul Kumar",
        "usn": "1MS21CS001",
        "college_name": "Bangalore Institute of Technology",
        "department": "Computer Science & Engineering",
        "semester": "6th Semester"
    }
    scores_data = {
        "technical": 55.0,
        "technical_score": 11.0,
        "technical_max": 20.0,
        "verbal": 70.0,
        "verbal_score": 14.0,
        "verbal_max": 20.0,
        "aptitude": 50.0,
        "aptitude_score": 10.0,
        "aptitude_max": 20.0,
        "overall": 58.3,
        "overall_score": 35.0,
        "overall_max": 60.0,
        "topic_breakdown": {
            "Percentages": {"score": 3, "total": 5, "percentage": 60.0},
            "Grammar": {"score": 4, "total": 5, "percentage": 80.0},
            "Data Structures": {"score": 3, "total": 5, "percentage": 60.0}
        }
    }
    psychometric_data = {
        "trait_scores": {"Openness": 82.0, "Conscientiousness": 78.0, "Extraversion": 65.0, "Agreeableness": 70.0, "Emotional Stability": 75.0},
        "dominant_traits": ["Openness", "Conscientiousness"],
        "development_traits": ["Extraversion"]
    }
    skill_gaps_data = {
        "technical_gaps": ["Graph Algorithms", "Distributed Systems"],
        "recommended_skills": ["Docker", "Kubernetes", "Redis"]
    }
    career_data = {
        "primary_career_domains": ["Software Engineering", "Cloud Computing"],
        "recommended_target_roles": ["Full Stack Engineer", "Cloud Solutions Architect"],
        "five_year_trajectory": {"Year 1": "Junior Engineer", "Year 3": "Senior Engineer", "Year 5": "Lead Architect"}
    }
    ai_synthesis = {
        "page_1_executive_summary": {
            "overall_candidacy_narrative": "Strong candidate with balanced aptitude and domain capabilities.",
            "top_strengths": ["Quick learning", "Analytical thinking"],
            "immediate_growth_areas": ["System design", "Cloud deployment"],
            "career_readiness_index": 78.5,
            "readiness_band": "Career Ready",
            "tier_summary": "Top Tier Contender"
        },
        "page_2_academic_diagnostics": {
            "technical_competency_analysis": "Solid fundamentals in data structures.",
            "verbal_communication_analysis": "High verbal clarity and comprehension.",
            "aptitude_logical_analysis": "Consistent quantitative problem-solving.",
            "critical_topic_gaps": ["Dynamic Programming"],
            "topic_remediation_strategies": ["Daily LeetCode medium practice"]
        },
        "page_3_psychometric_profile": {
            "behavioral_archetype": "The Analytical Problem Solver",
            "workplace_style": "Detail-oriented and collaborative.",
            "stress_resilience": "High composure under project deadlines.",
            "collaboration_potential": "Excellent peer code review engagement.",
            "leadership_readiness": "Emerging technical lead qualities."
        },
        "page_4_industry_benchmarking": {
            "industry_fit_score": 82.0,
            "tier_alignment": "Tier-1 Product Companies",
            "competitive_percentile": 84.5,
            "strengths_vs_industry": ["Algorithmic efficiency", "Clean code"],
            "gaps_vs_industry": ["Microservices deployment"]
        },
        "page_5_career_pathways": {
            "primary_career_path": "Full Stack Software Engineer",
            "alternative_career_path": "DevOps / Cloud Engineer",
            "emerging_tech_opportunities": ["AI Application Development"],
            "role_fit_rationales": ["Strong alignment with coding and architecture requirements."]
        },
        "page_6_action_roadmap": {
            "immediate_30_day_milestones": ["Build portfolio microservice project"],
            "medium_term_60_day_goals": ["Complete AWS Cloud Practitioner certification"],
            "final_90_day_placement_readiness": ["Conduct 5 mock technical interviews"],
            "recommended_certifications": ["AWS Certified Developer"],
            "curated_learning_resources": ["Official AWS Documentation", "System Design Primer"]
        }
    }

    out_file = str(tmp_path / "rahul_kumar_report.pdf")
    generate_student_pdf_report(
        student_data=student_data,
        scores_data=scores_data,
        psychometric_data=psychometric_data,
        skill_gaps_data=skill_gaps_data,
        career_data=career_data,
        ai_synthesis=ai_synthesis,
        output_path=out_file,
        status=ReportStatus.UNDER_REVIEW
    )

    assert os.path.exists(out_file)
    val_res = validate_pdf_report(out_file)
    assert val_res["valid"] is True, val_res.get("error")
    assert val_res["page_count"] == 6

    reader = PdfReader(out_file)
    assert len(reader.pages) == 6

# ---------------------------------------------------------------------------
# TEST 5: Student Login First-Time Credentials & Force Password Change
# ---------------------------------------------------------------------------
def test_student_login_credentials():
    # Login with seeded temporary password
    res = client.post("/api/v1/auth/login", json={
        "username_or_email": "student001@example.com",
        "password": "Genesis@2026"
    })
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["role"] == "student"
    assert data["must_change_password"] is True


# ---------------------------------------------------------------------------
# TEST 6: Batch Review Summary, Exceptions, Bulk Operations & ZIP Manifest
# ---------------------------------------------------------------------------
def test_batch_review_exceptions_and_bulk_operations(db_session, tmp_path):
    import zipfile
    from backend.app.config.settings import settings

    admin_token = get_admin_token()
    headers = {"Authorization": f"Bearer {admin_token}"}

    college = db_session.query(College).first()
    batch = AssessmentBatch(
        college_id=college.id,
        batch_code="BATCH-REV-OPS-001",
        name="Batch Review Ops Verification",
        assessment_date="2026-09-29",
        assessment_types=["Technical", "Verbal", "Aptitude"],
        status=BatchStatus.REPORTS_GENERATED,
        is_reports_generated=True,
        stats={}
    )
    db_session.add(batch)
    db_session.flush()

    # Create 2 students with reports in this batch
    st1 = Student(
        college_id=college.id,
        student_code="COL002010",
        usn="1MS21CS010",
        name="Ananya Roy",
        email="ananya.roy@example.com",
        department="Computer Science",
        branch="Computer Science",
        semester=6
    )
    st2 = Student(
        college_id=college.id,
        student_code="COL002011",
        usn="1MS21CS011",
        name="Karan Mehta",
        email="karan.mehta@example.com",
        department="Computer Science",
        branch="Computer Science",
        semester=6
    )
    db_session.add_all([st1, st2])
    db_session.flush()

    bs1 = BatchStudent(batch_id=batch.id, student_id=st1.id, status="ACTIVE")
    bs2 = BatchStudent(batch_id=batch.id, student_id=st2.id, status="ACTIVE")
    db_session.add_all([bs1, bs2])
    db_session.flush()

    # Create physical dummy PDF files in uploads/reports
    rep_dir = Path(settings.UPLOAD_DIR) / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)

    pdf1_path = rep_dir / "ananya_report.pdf"
    pdf2_path = rep_dir / "karan_report.pdf"
    pdf1_path.write_bytes(b"%PDF-1.4 dummy content 1")
    pdf2_path.write_bytes(b"%PDF-1.4 dummy content 2")

    # Clean report for st1
    rep1 = Report(
        student_id=st1.id,
        college_id=college.id,
        batch_id=batch.id,
        pdf_path=str(pdf1_path),
        status=ReportStatus.UNDER_REVIEW,
        generated_at=datetime.now(timezone.utc)
    )
    # Exception report for st2 (not approved/reviewed yet)
    rep2 = Report(
        student_id=st2.id,
        college_id=college.id,
        batch_id=batch.id,
        pdf_path=str(pdf2_path),
        status=ReportStatus.REPORT_GENERATED,
        generated_at=datetime.now(timezone.utc)
    )
    db_session.add_all([rep1, rep2])
    db_session.commit()

    # 1. Review Summary Endpoint
    res_sum = client.get(f"/api/v1/batches/{batch.id}/reports/review-summary", headers=headers)
    assert res_sum.status_code == 200
    sum_data = res_sum.json()["data"]
    assert sum_data["total_students"] == 2
    assert sum_data["reports_generated_count"] == 2
    assert sum_data["exceptions_count"] >= 1

    # 2. Exceptions Endpoint
    res_exc = client.get(f"/api/v1/batches/{batch.id}/reports/exceptions", headers=headers)
    assert res_exc.status_code == 200
    exc_data = res_exc.json()["data"]
    assert exc_data["exceptions_count"] >= 1

    # 3. Bulk Approve
    res_app = client.post(f"/api/v1/batches/{batch.id}/reports/bulk-approve", headers=headers)
    assert res_app.status_code == 200
    app_data = res_app.json()["data"]
    assert app_data["approved_count"] == 2

    # 4. Bulk Publish
    res_pub = client.post(f"/api/v1/batches/{batch.id}/reports/bulk-publish", headers=headers)
    assert res_pub.status_code == 200
    pub_data = res_pub.json()["data"]
    assert pub_data["published_count"] == 2

    # 5. Download Batch ZIP and inspect manifest
    res_zip = client.get(f"/api/v1/batches/{batch.id}/reports/download-zip", headers=headers)
    assert res_zip.status_code == 200
    assert res_zip.headers["content-type"] == "application/zip"

    zip_bytes = io.BytesIO(res_zip.content)
    with zipfile.ZipFile(zip_bytes, "r") as zf:
        namelist = zf.namelist()
        assert "batch_report_manifest.csv" in namelist
        manifest_content = zf.read("batch_report_manifest.csv").decode("utf-8")
        assert "USN" in manifest_content
        assert "1MS21CS010" in manifest_content
        assert "BATCH-REV-OPS-001_1MS21CS010_Ananya_Roy_Report_v1.pdf" in namelist
        assert "BATCH-REV-OPS-001_1MS21CS011_Karan_Mehta_Report_v1.pdf" in namelist

