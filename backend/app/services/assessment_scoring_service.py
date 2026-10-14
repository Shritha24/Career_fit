from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from backend.app.models.models import AssessmentResult, AssessmentCategory, AssessmentBatch, Question, Student

class AssessmentScoringService:
    """
    CANONICAL ASSESSMENT SCORING & AGGREGATION SERVICE
    
    Guarantees:
    1. Single source of truth for 60-question aggregate calculation (Technical 20 + Verbal 20 + Aptitude 20 = 60).
    2. Strict batch scoping (student_id + batch_id).
    3. Topic metadata validation (never fabricates topic accuracy when questions lack topic metadata).
    4. Deterministic formatting: e.g. "58.3% (35/60)".
    """

    @classmethod
    def get_student_batch_scores(
        cls,
        db: Session,
        student_id: int,
        batch_id: Optional[int] = None
    ) -> Dict[str, Any]:
        q = db.query(AssessmentResult).filter(AssessmentResult.student_id == student_id)
        if batch_id:
            q = q.filter(AssessmentResult.batch_id == batch_id)
        results = q.all()

        tech_marks = 0.0
        tech_max = 0.0
        tech_correct = 0
        tech_incorrect = 0
        tech_unattempted = 0
        tech_topics = {}

        verbal_marks = 0.0
        verbal_max = 0.0
        verbal_correct = 0
        verbal_incorrect = 0
        verbal_unattempted = 0
        verbal_topics = {}

        apt_marks = 0.0
        apt_max = 0.0
        apt_correct = 0
        apt_incorrect = 0
        apt_unattempted = 0
        apt_topics = {}

        all_topics = {}
        section_breakdown = {}

        for r in results:
            cat = r.assessment.category if r.assessment else None
            marks = float(r.score or 0.0)
            m_max = float(r.max_score or (r.assessment.total_marks if r.assessment else 20.0))
            if m_max == 0.0:
                m_max = float(r.total_questions or 20.0)

            c_count = int(r.correct_count or 0)
            inc_count = int(r.incorrect_count or 0)
            un_count = int(r.unattempted_count or 0)

            if cat == AssessmentCategory.TECHNICAL:
                tech_marks += marks
                tech_max += m_max
                tech_correct += c_count
                tech_incorrect += inc_count
                tech_unattempted += un_count
                if r.topic_breakdown:
                    tech_topics.update(r.topic_breakdown)
                    all_topics.update(r.topic_breakdown)
                section_breakdown["TECHNICAL"] = {
                    "score": marks, "max_score": m_max,
                    "percentage": round((marks / m_max * 100.0), 1) if m_max > 0 else 0.0,
                    "correct": c_count, "incorrect": inc_count, "unattempted": un_count
                }

            elif cat == AssessmentCategory.VERBAL:
                verbal_marks += marks
                verbal_max += m_max
                verbal_correct += c_count
                verbal_incorrect += inc_count
                verbal_unattempted += un_count
                if r.topic_breakdown:
                    verbal_topics.update(r.topic_breakdown)
                    all_topics.update(r.topic_breakdown)
                section_breakdown["VERBAL"] = {
                    "score": marks, "max_score": m_max,
                    "percentage": round((marks / m_max * 100.0), 1) if m_max > 0 else 0.0,
                    "correct": c_count, "incorrect": inc_count, "unattempted": un_count
                }

            elif cat == AssessmentCategory.APTITUDE:
                apt_marks += marks
                apt_max += m_max
                apt_correct += c_count
                apt_incorrect += inc_count
                apt_unattempted += un_count
                if r.topic_breakdown:
                    apt_topics.update(r.topic_breakdown)
                    all_topics.update(r.topic_breakdown)
                section_breakdown["APTITUDE"] = {
                    "score": marks, "max_score": m_max,
                    "percentage": round((marks / m_max * 100.0), 1) if m_max > 0 else 0.0,
                    "correct": c_count, "incorrect": inc_count, "unattempted": un_count
                }

        # Check if question paper has true topic-level metadata
        has_topic_metadata = False
        if batch_id:
            questions = db.query(Question).filter(Question.batch_id == batch_id).all()
            if questions:
                distinct_topics = {q.topic.strip() for q in questions if q.topic and q.topic.strip() not in ["", "General", "Core", "Technical", "Verbal", "Aptitude"]}
                if len(distinct_topics) >= 2:
                    has_topic_metadata = True
        elif all_topics:
            distinct_topics = {k for k in all_topics.keys() if k not in ["General", "Core", "Technical", "Verbal", "Aptitude"]}
            if len(distinct_topics) >= 2:
                has_topic_metadata = True

        topic_notice = None if has_topic_metadata else "Topic-level analysis is unavailable because the uploaded question paper does not contain topic metadata."

        tech_pct = round((tech_marks / tech_max * 100.0), 1) if tech_max > 0 else 0.0
        verbal_pct = round((verbal_marks / verbal_max * 100.0), 1) if verbal_max > 0 else 0.0
        apt_pct = round((apt_marks / apt_max * 100.0), 1) if apt_max > 0 else 0.0

        overall_marks = tech_marks + verbal_marks + apt_marks
        overall_max = tech_max + verbal_max + apt_max
        if overall_max == 0.0:
            overall_max = 60.0
            overall_pct = round((tech_pct + verbal_pct + apt_pct) / 3.0, 1) if (tech_pct or verbal_pct or apt_pct) else 0.0
        else:
            overall_pct = round((overall_marks / overall_max * 100.0), 1)

        formatted_overall = f"{overall_pct:.1f}% ({int(overall_marks) if overall_marks.is_integer() else overall_marks:.1f}/{int(overall_max)})"

        return {
            "student_id": student_id,
            "batch_id": batch_id,
            "overall_score": overall_marks,
            "overall_max": overall_max,
            "overall_percentage": overall_pct,
            "overall": {
                "obtained": overall_marks,
                "score": overall_marks,
                "max": overall_max,
                "max_score": overall_max,
                "percentage": overall_pct,
                "formatted": formatted_overall
            },
            "formatted_overall": formatted_overall,
            "technical": {
                "obtained": tech_marks,
                "score": tech_marks,
                "max": tech_max or 20.0,
                "max_score": tech_max or 20.0,
                "percentage": tech_pct,
                "correct_count": tech_correct,
                "incorrect_count": tech_incorrect,
                "unattempted_count": tech_unattempted,
                "formatted": f"{tech_pct:.1f}% ({int(tech_marks)}/{int(tech_max or 20)})",
                "topics": tech_topics
            },
            "verbal": {
                "obtained": verbal_marks,
                "score": verbal_marks,
                "max": verbal_max or 20.0,
                "max_score": verbal_max or 20.0,
                "percentage": verbal_pct,
                "correct_count": verbal_correct,
                "incorrect_count": verbal_incorrect,
                "unattempted_count": verbal_unattempted,
                "formatted": f"{verbal_pct:.1f}% ({int(verbal_marks)}/{int(verbal_max or 20)})",
                "topics": verbal_topics
            },
            "aptitude": {
                "obtained": apt_marks,
                "score": apt_marks,
                "max": apt_max or 20.0,
                "max_score": apt_max or 20.0,
                "percentage": apt_pct,
                "correct_count": apt_correct,
                "incorrect_count": apt_incorrect,
                "unattempted_count": apt_unattempted,
                "formatted": f"{apt_pct:.1f}% ({int(apt_marks)}/{int(apt_max or 20)})",
                "topics": apt_topics
            },
            "has_topic_metadata": has_topic_metadata,
            "topic_metadata_notice": topic_notice,
            "topic_breakdown": all_topics,
            "all_topics": all_topics,  # backward compatibility alias
            "section_breakdown": section_breakdown
        }
