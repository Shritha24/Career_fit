from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from backend.app.models.models import Assessment, Question, StudentResponse, AssessmentResult, Student

class AssessmentScoringEngine:
    @staticmethod
    def calculate_assessment_score(
        db: Session,
        student_id: int,
        assessment_id: int,
        submissions: List[Dict[str, Any]] # [{"question_id": 1, "selected_answer": "A"}]
    ) -> AssessmentResult:
        assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
        if not assessment:
            raise ValueError("Assessment not found")

        questions = db.query(Question).filter(Question.assessment_id == assessment_id).all()
        q_map = {q.id: q for q in questions}

        total_questions = len(questions)
        correct_count = 0
        incorrect_count = 0
        unattempted_count = 0
        total_score = 0.0
        max_score = sum(q.marks for q in questions) or 100.0

        section_stats = {} # section -> {"score": 0, "max": 0, "correct": 0, "total": 0}
        topic_stats = {} # topic -> {"score": 0, "max": 0, "correct": 0, "total": 0}

        # Initialize section and topic structures
        for q in questions:
            sec = q.section or "General"
            top = q.topic or "Core"
            if sec not in section_stats:
                section_stats[sec] = {"score": 0.0, "max_score": 0.0, "correct": 0, "total": 0, "accuracy": 0.0}
            section_stats[sec]["max_score"] += q.marks
            section_stats[sec]["total"] += 1

            if top not in topic_stats:
                topic_stats[top] = {"score": 0.0, "max_score": 0.0, "correct": 0, "total": 0, "accuracy": 0.0, "section": sec}
            topic_stats[top]["max_score"] += q.marks
            topic_stats[top]["total"] += 1

        # Delete previous responses for this student & assessment
        db.query(StudentResponse).filter(
            StudentResponse.student_id == student_id,
            StudentResponse.assessment_id == assessment_id
        ).delete()

        sub_map = {s["question_id"]: s.get("selected_answer") for s in submissions}

        # Evaluate each question
        for q in questions:
            user_ans = sub_map.get(q.id)
            is_correct = False
            marks_awarded = 0.0

            if not user_ans or user_ans.strip() == "":
                unattempted_count += 1
            elif user_ans.strip().upper() == q.correct_answer.strip().upper():
                is_correct = True
                marks_awarded = q.marks
                correct_count += 1
                total_score += marks_awarded
                
                sec = q.section or "General"
                top = q.topic or "Core"
                section_stats[sec]["correct"] += 1
                section_stats[sec]["score"] += marks_awarded
                topic_stats[top]["correct"] += 1
                topic_stats[top]["score"] += marks_awarded
            else:
                incorrect_count += 1

            # Save student response record
            resp = StudentResponse(
                student_id=student_id,
                assessment_id=assessment_id,
                question_id=q.id,
                selected_answer=user_ans.strip().upper() if user_ans else None,
                is_correct=is_correct,
                marks_awarded=marks_awarded
            )
            db.add(resp)

        # Calculate percentages & accuracy
        percentage = (total_score / max_score * 100.0) if max_score > 0 else 0.0

        for sec, data in section_stats.items():
            data["accuracy"] = round((data["score"] / data["max_score"] * 100.0), 1) if data["max_score"] > 0 else 0.0

        for top, data in topic_stats.items():
            data["accuracy"] = round((data["score"] / data["max_score"] * 100.0), 1) if data["max_score"] > 0 else 0.0

        # Create or update AssessmentResult
        result = db.query(AssessmentResult).filter(
            AssessmentResult.student_id == student_id,
            AssessmentResult.assessment_id == assessment_id
        ).first()

        if not result:
            result = AssessmentResult(
                student_id=student_id,
                assessment_id=assessment_id
            )
            db.add(result)

        result.total_questions = total_questions
        result.correct_count = correct_count
        result.incorrect_count = incorrect_count
        result.unattempted_count = unattempted_count
        result.score = round(total_score, 2)
        result.max_score = round(max_score, 2)
        result.percentage = round(percentage, 2)
        result.section_breakdown = section_stats
        result.topic_breakdown = topic_stats

        db.commit()
        db.refresh(result)
        return result
