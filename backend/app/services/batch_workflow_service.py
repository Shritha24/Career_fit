from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.models.models import (
    AssessmentBatch, Student, BatchStudent, Question, StudentResponse,
    AssessmentResult, PsychometricResult, AIAnalysis, Report, ReportStatus, BatchStatus
)

class BatchWorkflowService:
    @staticmethod
    def get_batch_workflow_state(batch: AssessmentBatch, db: Session) -> Dict[str, Any]:
        """
        Calculates the real-time, database-grounded workflow state for an Assessment Batch.
        The database is the SINGLE source of truth.
        """
        college_id = batch.college_id
        batch_id = batch.id

        # 1. Live Counts
        # Primary: BatchStudent membership
        batch_students_count = db.query(BatchStudent).filter(BatchStudent.batch_id == batch_id).count()
        
        # Fallback / compatibility: If no BatchStudent records exist yet, count college students only if responses/results exist
        if batch_students_count == 0:
            existing_responses_stu_count = db.query(StudentResponse.student_id).filter(
                StudentResponse.batch_id == batch_id
            ).distinct().count()
            if existing_responses_stu_count > 0:
                students_count = existing_responses_stu_count
            else:
                students_count = 0
        else:
            students_count = batch_students_count

        questions_count = db.query(Question).filter(Question.batch_id == batch_id).count()
        response_records_count = db.query(StudentResponse).filter(StudentResponse.batch_id == batch_id).count()
        
        # Distinct students with responses in this batch
        mapped_students_count = db.query(StudentResponse.student_id).filter(
            StudentResponse.batch_id == batch_id
        ).distinct().count()

        # Responses missing
        responses_missing_count = max(0, students_count - mapped_students_count)

        # Distinct evaluated students
        evaluated_students_count = db.query(AssessmentResult.student_id).filter(
            AssessmentResult.batch_id == batch_id
        ).distinct().count()

        # Psychometric records for students in this batch
        if batch_students_count > 0:
            psychometric_count = db.query(PsychometricResult.student_id).join(
                BatchStudent, BatchStudent.student_id == PsychometricResult.student_id
            ).filter(BatchStudent.batch_id == batch_id).distinct().count()
            
            ai_analyzed_count = db.query(AIAnalysis.student_id).join(
                BatchStudent, BatchStudent.student_id == AIAnalysis.student_id
            ).filter(BatchStudent.batch_id == batch_id).distinct().count()
        else:
            psychometric_count = db.query(PsychometricResult.student_id).join(
                Student, PsychometricResult.student_id == Student.id
            ).filter(Student.college_id == college_id).distinct().count()

            ai_analyzed_count = db.query(AIAnalysis.student_id).join(
                Student, AIAnalysis.student_id == Student.id
            ).filter(Student.college_id == college_id).distinct().count()

        # Reports counts
        reports_generated_count = db.query(Report).filter(Report.batch_id == batch_id).count()
        reports_approved_count = db.query(Report).filter(
            Report.batch_id == batch_id,
            Report.status.in_([ReportStatus.APPROVED, ReportStatus.PUBLISHED])
        ).count()
        reports_published_count = db.query(Report).filter(
            Report.batch_id == batch_id,
            Report.status == ReportStatus.PUBLISHED
        ).count()

        # 2. Synchronize Batch Model Flags with actual DB state if discrepancy exists
        dirty = False
        
        # Questions verified requires questions > 0
        real_questions_verified = bool(batch.is_questions_verified and questions_count > 0)
        if batch.is_questions_verified != real_questions_verified:
            batch.is_questions_verified = real_questions_verified
            dirty = True

        # Evaluation requires evaluated_students_count > 0
        real_scored = bool(batch.is_scored and evaluated_students_count > 0)
        if batch.is_scored != real_scored:
            batch.is_scored = real_scored
            dirty = True

        # AI analysis requires ai_analyzed_count > 0
        real_ai = bool(batch.is_ai_analyzed and ai_analyzed_count > 0)
        if batch.is_ai_analyzed != real_ai:
            batch.is_ai_analyzed = real_ai
            dirty = True

        # Reports generated requires reports_generated_count > 0
        real_reports = bool(batch.is_reports_generated and reports_generated_count > 0)
        if batch.is_reports_generated != real_reports:
            batch.is_reports_generated = real_reports
            dirty = True

        # Reports published requires published count > 0
        real_published = bool(batch.is_published and reports_published_count > 0)
        if batch.is_published != real_published:
            batch.is_published = real_published
            dirty = True

        # Approved flag
        real_approved = bool(batch.is_approved and reports_approved_count > 0 and reports_approved_count >= reports_generated_count)
        if batch.is_approved != real_approved and reports_generated_count > 0:
            batch.is_approved = real_approved
            dirty = True

        if dirty:
            db.commit()

        # 3. Blocking Errors & Warnings
        blocking_errors: List[str] = []
        warnings: List[str] = []

        if students_count == 0:
            blocking_errors.append("No students have been added to this assessment batch.")
        if questions_count == 0:
            blocking_errors.append("No questions extracted for this assessment batch.")
        elif not batch.is_questions_verified:
            blocking_errors.append("Question paper verification is pending.")
        if not batch.is_answer_key_verified:
            blocking_errors.append("Answer key has not been uploaded or verified.")
        if response_records_count == 0 or mapped_students_count == 0:
            blocking_errors.append("Student responses have not been uploaded.")
        elif responses_missing_count > 0:
            warnings.append(f"{responses_missing_count} student(s) in batch have no uploaded responses.")

        # 4. Stage Statuses & Lock Reasons (10-Step Pipeline)
        # 1. Batch Setup
        setup_status = "completed"

        # 2. Student Master
        student_master_status = "completed" if students_count > 0 else "pending"

        # 3. Assessment Data (QP + Answer Key + Response File)
        has_qp = questions_count > 0 and batch.is_questions_verified
        has_ak = batch.is_answer_key_verified
        has_resp = response_records_count > 0 and mapped_students_count > 0
        if has_qp and has_ak and has_resp:
            assessment_data_status = "completed"
            assessment_data_lock_reason = ""
        elif has_qp or has_ak or has_resp:
            assessment_data_status = "in_progress"
            assessment_data_lock_reason = ""
        elif students_count > 0:
            assessment_data_status = "ready"
            assessment_data_lock_reason = ""
        else:
            assessment_data_status = "locked"
            assessment_data_lock_reason = "Import Student Master first."

        # 4. Validation & Mapping
        is_mapping_ready = students_count > 0 and has_qp and has_ak and has_resp
        if is_mapping_ready and len(blocking_errors) == 0:
            validation_status = "completed"
            validation_lock_reason = ""
        elif has_resp:
            validation_status = "ready"
            validation_lock_reason = ""
        else:
            validation_status = "locked"
            validation_lock_reason = "Upload question paper, answer key, and student responses first."

        # 5. Evaluation
        is_eval_ready = is_mapping_ready and len(blocking_errors) == 0
        if batch.is_scored and evaluated_students_count > 0:
            eval_status = "completed"
            eval_lock_reason = ""
        elif is_eval_ready:
            eval_status = "ready"
            eval_lock_reason = ""
        else:
            eval_status = "locked"
            if students_count == 0:
                eval_lock_reason = "No students have been added to this assessment batch."
            elif not has_qp:
                eval_lock_reason = "Upload and verify the question paper first."
            elif not has_ak:
                eval_lock_reason = "Upload and verify the answer key first."
            elif not has_resp:
                eval_lock_reason = "Upload and validate student responses first."
            else:
                eval_lock_reason = "Resolve response mapping validation issues first."

        # 6. Psychometric
        if psychometric_count > 0 and psychometric_count >= evaluated_students_count and evaluated_students_count > 0:
            psych_status = "completed"
            psych_lock_reason = ""
        elif evaluated_students_count > 0 and batch.is_scored:
            psych_status = "ready"
            psych_lock_reason = ""
        else:
            psych_status = "locked"
            psych_lock_reason = "Complete deterministic evaluation first."

        # 7. AI Career Intelligence
        if batch.is_ai_analyzed and ai_analyzed_count > 0:
            ai_status = "completed"
            ai_lock_reason = ""
        elif evaluated_students_count > 0 and batch.is_scored and psychometric_count > 0 and psychometric_count >= evaluated_students_count:
            ai_status = "ready"
            ai_lock_reason = ""
        else:
            ai_status = "locked"
            if not (evaluated_students_count > 0 and batch.is_scored):
                ai_lock_reason = "Complete deterministic evaluation first."
            else:
                ai_lock_reason = f"Complete psychometric analysis for all evaluated students first ({psychometric_count}/{evaluated_students_count} completed)."

        # 8. Reports
        if batch.is_reports_generated and reports_generated_count > 0:
            reports_status = "completed"
            reports_lock_reason = ""
        elif batch.is_ai_analyzed and ai_analyzed_count > 0:
            reports_status = "ready"
            reports_lock_reason = ""
        else:
            reports_status = "locked"
            reports_lock_reason = "Complete AI Career Intelligence analysis first."

        # 9. Review & QA Approval
        if (batch.is_approved or (reports_approved_count >= reports_generated_count and reports_generated_count > 0)):
            approval_status = "completed"
            approval_lock_reason = ""
        elif reports_generated_count > 0 and batch.is_reports_generated:
            approval_status = "ready"
            approval_lock_reason = ""
        else:
            approval_status = "locked"
            approval_lock_reason = "Generate 6-page student reports first."

        # 10. Publication
        if batch.is_published and reports_published_count > 0:
            pub_status = "completed"
            pub_lock_reason = ""
        elif reports_generated_count > 0 and (batch.is_approved or reports_approved_count > 0):
            pub_status = "ready"
            pub_lock_reason = ""
        else:
            pub_status = "locked"
            pub_lock_reason = "Review and approve student reports first."

        # 5. Dynamic Next Immediate Step
        if students_count == 0:
            next_action = "import_student_master"
            next_action_title = "Import Student Master"
            next_action_desc = "Add or import the student master list for this assessment batch."
        elif questions_count == 0 or not batch.is_questions_verified:
            next_action = "upload_question_paper"
            next_action_title = "Upload Question Paper"
            next_action_desc = "Upload exam question paper (CSV, Excel, Word, or PDF) to configure questions."
        elif not batch.is_answer_key_verified:
            next_action = "upload_answer_key"
            next_action_title = "Upload Answer Key"
            next_action_desc = "Upload master answer key (CSV or Excel) with correct answers (A, B, C, D)."
        elif response_records_count == 0 or mapped_students_count == 0:
            next_action = "upload_student_responses"
            next_action_title = "Upload Student Responses"
            next_action_desc = "Upload student response sheet mapping USNs to their selected options."
        elif len(blocking_errors) > 0:
            next_action = "resolve_validation"
            next_action_title = "Resolve Student Mapping Issues"
            next_action_desc = "Review unknown USNs or format issues in student response mapping before evaluation."
        elif not batch.is_scored or evaluated_students_count == 0:
            next_action = "run_evaluation"
            next_action_title = "Run Deterministic Evaluation"
            next_action_desc = "Execute mathematical scoring against the verified answer key."
        elif psychometric_count == 0:
            next_action = "run_psychometric"
            next_action_title = "Complete Psychometric Analysis"
            next_action_desc = "Process situational behavioural responses and calculate trait competencies."
        elif not batch.is_ai_analyzed or ai_analyzed_count == 0:
            next_action = "run_ai_analysis"
            next_action_title = "Run AI Career Intelligence"
            next_action_desc = "Execute AI synthesis for skill gap detection and career alignment across 260+ roles."
        elif not batch.is_reports_generated or reports_generated_count == 0:
            next_action = "generate_reports"
            next_action_title = "Generate 6-Page Student Reports"
            next_action_desc = "Compile and render vector 6-page PDF diagnostic reports for all evaluated students."
        elif not batch.is_approved and reports_approved_count < reports_generated_count:
            next_action = "review_reports"
            next_action_title = "Review & Approve Reports"
            next_action_desc = "Inspect sample student reports and execute bulk QA approval."
        elif not batch.is_published:
            next_action = "publish_batch"
            next_action_title = "Publish Batch"
            next_action_desc = "Release approved reports live to College TPO and Student portals."
        else:
            next_action = "completed"
            next_action_title = "Batch Published & Live"
            next_action_desc = "All reports are published and accessible to students and institution TPOs."

        avg_score = db.query(func.avg(AssessmentResult.percentage)).filter(
            AssessmentResult.batch_id == batch_id
        ).scalar()

        return {
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "college_id": batch.college_id,
            "status": batch.status.value,
            "counts": {
                "students_in_batch": students_count,
                "questions": questions_count,
                "response_records": response_records_count,
                "responses_received": mapped_students_count,
                "responses_missing": responses_missing_count,
                "evaluated_students": evaluated_students_count,
                "psychometric_completed": psychometric_count,
                "ai_analyzed": ai_analyzed_count,
                "reports_generated": reports_generated_count,
                "reports_approved": reports_approved_count,
                "reports_published": reports_published_count,
                "mean_score": round(float(avg_score), 1) if avg_score is not None else 0.0
            },
            "stages": {
                "batch_setup": {
                    "step": 1,
                    "title": "Batch Setup",
                    "status": setup_status,
                    "lock_reason": ""
                },
                "student_master": {
                    "step": 2,
                    "title": "Student Master",
                    "status": student_master_status,
                    "count": students_count,
                    "lock_reason": ""
                },
                "assessment_data": {
                    "step": 3,
                    "title": "Assessment Data",
                    "status": assessment_data_status,
                    "questions_count": questions_count,
                    "has_qp": has_qp,
                    "has_ak": has_ak,
                    "has_resp": has_resp,
                    "lock_reason": assessment_data_lock_reason
                },
                "validation": {
                    "step": 4,
                    "title": "Validation & Mapping",
                    "status": validation_status,
                    "mapped_count": mapped_students_count,
                    "missing_count": responses_missing_count,
                    "blocking_errors": blocking_errors,
                    "warnings": warnings,
                    "lock_reason": validation_lock_reason
                },
                "evaluation": {
                    "step": 5,
                    "title": "Deterministic Evaluation",
                    "status": eval_status,
                    "evaluated_count": evaluated_students_count,
                    "lock_reason": eval_lock_reason
                },
                "psychometric": {
                    "step": 6,
                    "title": "Psychometric Analysis",
                    "status": psych_status,
                    "completed_count": psychometric_count,
                    "lock_reason": psych_lock_reason
                },
                "ai_analysis": {
                    "step": 7,
                    "title": "AI Career Intelligence",
                    "status": ai_status,
                    "analyzed_count": ai_analyzed_count,
                    "lock_reason": ai_lock_reason
                },
                "reports": {
                    "step": 8,
                    "title": "6-Page Reports",
                    "status": reports_status,
                    "generated_count": reports_generated_count,
                    "lock_reason": reports_lock_reason
                },
                "review": {
                    "step": 9,
                    "title": "Review & QA",
                    "status": approval_status,
                    "approved_count": reports_approved_count,
                    "lock_reason": approval_lock_reason
                },
                "publication": {
                    "step": 10,
                    "title": "Publish",
                    "status": pub_status,
                    "published_count": reports_published_count,
                    "lock_reason": pub_lock_reason
                }
            },
            "students": {
                "count": students_count,
                "status": "completed" if students_count > 0 else "pending"
            },
            "question_paper": {
                "status": "completed" if (questions_count > 0 and batch.is_questions_verified) else "pending",
                "question_count": questions_count,
                "file_path": batch.question_paper_path
            },
            "answer_key": {
                "status": "completed" if batch.is_answer_key_verified else "pending",
                "file_path": batch.answer_key_path
            },
            "student_responses": {
                "status": "completed" if (mapped_students_count > 0 and response_records_count > 0) else "pending",
                "student_count": mapped_students_count,
                "response_records_count": response_records_count,
                "file_path": batch.response_file_path
            },
            "validation": {
                "status": "completed" if (is_eval_ready and len(blocking_errors) == 0) else ("error" if blocking_errors else "pending"),
                "mapped_students_count": mapped_students_count,
                "unmapped_students_count": responses_missing_count,
                "blocking_errors": blocking_errors,
                "warnings": warnings
            },
            "evaluation": {
                "status": eval_status,
                "evaluated_student_count": evaluated_students_count,
                "lock_reason": eval_lock_reason
            },
            "psychometric": {
                "status": psych_status,
                "completed_count": psychometric_count,
                "lock_reason": psych_lock_reason
            },
            "ai_analysis": {
                "status": ai_status,
                "analyzed_count": ai_analyzed_count,
                "lock_reason": ai_lock_reason
            },
            "reports": {
                "status": reports_status,
                "generated_count": reports_generated_count,
                "lock_reason": reports_lock_reason
            },
            "approval": {
                "status": approval_status,
                "approved_count": reports_approved_count,
                "lock_reason": approval_lock_reason
            },
            "publication": {
                "status": pub_status,
                "published_count": reports_published_count,
                "lock_reason": pub_lock_reason
            },
            "next_action": next_action,
            "next_action_title": next_action_title,
            "next_action_desc": next_action_desc
        }
