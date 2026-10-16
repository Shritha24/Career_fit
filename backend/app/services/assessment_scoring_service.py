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

    @staticmethod
    def generate_question_fingerprint(q_num: Any, section: str, topic: str, text: str, marks: Any) -> str:
        """
        Deterministic 12-char uppercase SHA-256 fingerprint binding a question to its content.
        Formula: sha256(q_num:sec:topic:text:marks)[:12].upper()
        """
        import hashlib
        norm_num = str(q_num or "").strip()
        norm_text = " ".join((text or "").lower().split())
        norm_sec = (section or "").strip().lower()
        norm_top = (topic or "").strip().lower()
        try:
            norm_marks = f"{float(marks):.1f}"
        except (ValueError, TypeError):
            norm_marks = "1.0"
        payload = f"{norm_num}:{norm_sec}:{norm_top}:{norm_text}:{norm_marks}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12].upper()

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
            m_max = float(r.max_score or (r.assessment.total_marks if r.assessment else 0.0))
            if m_max == 0.0:
                m_max = float(r.total_questions or 0.0)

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

        # Authoritative category maxima from batch questions if batch_id is provided
        has_topic_metadata = False
        if batch_id:
            questions = db.query(Question).filter(Question.batch_id == batch_id).all()
            if questions:
                distinct_topics = {q.topic.strip() for q in questions if q.topic and q.topic.strip() not in ["", "General", "Core", "Technical", "Verbal", "Aptitude"]}
                if len(distinct_topics) >= 2:
                    has_topic_metadata = True

                qp_tech = sum(float(q.marks or 1.0) for q in questions if (q.assessment and q.assessment.category == AssessmentCategory.TECHNICAL) or ('tech' in (q.section or '').lower()))
                qp_verb = sum(float(q.marks or 1.0) for q in questions if (q.assessment and q.assessment.category == AssessmentCategory.VERBAL) or ('verb' in (q.section or '').lower() or 'comm' in (q.section or '').lower()))
                qp_apt = sum(float(q.marks or 1.0) for q in questions if (q.assessment and q.assessment.category == AssessmentCategory.APTITUDE) or ('apt' in (q.section or '').lower() or 'logic' in (q.section or '').lower() or 'quant' in (q.section or '').lower()))
                
                if qp_tech > 0:
                    tech_max = qp_tech
                if qp_verb > 0:
                    verbal_max = qp_verb
                if qp_apt > 0:
                    apt_max = qp_apt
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
        overall_pct = round((overall_marks / overall_max * 100.0), 1) if overall_max > 0 else 0.0

        formatted_overall = f"{overall_pct:.1f}% ({int(overall_marks) if overall_marks.is_integer() else overall_marks:.1f}/{int(overall_max) if overall_max.is_integer() else overall_max:.1f})"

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
                "max": tech_max,
                "max_score": tech_max,
                "percentage": tech_pct,
                "correct_count": tech_correct,
                "incorrect_count": tech_incorrect,
                "unattempted_count": tech_unattempted,
                "formatted": f"{tech_pct:.1f}% ({int(tech_marks) if tech_marks.is_integer() else tech_marks:.1f}/{int(tech_max) if tech_max.is_integer() else tech_max:.1f})",
                "topics": tech_topics
            },
            "verbal": {
                "obtained": verbal_marks,
                "score": verbal_marks,
                "max": verbal_max,
                "max_score": verbal_max,
                "percentage": verbal_pct,
                "correct_count": verbal_correct,
                "incorrect_count": verbal_incorrect,
                "unattempted_count": verbal_unattempted,
                "formatted": f"{verbal_pct:.1f}% ({int(verbal_marks) if verbal_marks.is_integer() else verbal_marks:.1f}/{int(verbal_max) if verbal_max.is_integer() else verbal_max:.1f})",
                "topics": verbal_topics
            },
            "aptitude": {
                "obtained": apt_marks,
                "score": apt_marks,
                "max": apt_max,
                "max_score": apt_max,
                "percentage": apt_pct,
                "correct_count": apt_correct,
                "incorrect_count": apt_incorrect,
                "unattempted_count": apt_unattempted,
                "formatted": f"{apt_pct:.1f}% ({int(apt_marks) if apt_marks.is_integer() else apt_marks:.1f}/{int(apt_max) if apt_max.is_integer() else apt_max:.1f})",
                "topics": apt_topics
            },
            "has_topic_metadata": has_topic_metadata,
            "topic_metadata_notice": topic_notice,
            "topic_breakdown": all_topics,
            "all_topics": all_topics,  # backward compatibility alias
            "section_breakdown": section_breakdown
        }
