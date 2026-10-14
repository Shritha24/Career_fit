from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import (
    PsychometricAssessment, PsychometricQuestion,
    PsychometricResponse, PsychometricResult
)

TRAITS_LIST = [
    "Communication",
    "Leadership",
    "Teamwork",
    "Problem Solving",
    "Analytical Thinking",
    "Decision Making",
    "Adaptability",
    "Creativity",
    "Time Management",
    "Learning Orientation",
    "Risk Orientation",
    "Work Style",
    "Workplace Behaviour"
]

class PsychometricEngine:
    @staticmethod
    def calculate_psychometric_profile(
        db: Session,
        student_id: int,
        submissions: List[Dict[str, Any]],  # [{"question_id": 1, "selected_option_key": "A"}]
        batch_id: Optional[int] = None,
        assessment_id: Optional[int] = None,
        college_id: Optional[int] = None,
        source_file: Optional[str] = None
    ) -> PsychometricResult:
        # Fetch psychometric questions (filtered by assessment/batch if specified)
        q_query = db.query(PsychometricQuestion)
        if assessment_id:
            q_query = q_query.filter(PsychometricQuestion.assessment_id == assessment_id)
        elif batch_id:
            q_query = q_query.filter((PsychometricQuestion.batch_id == batch_id) | (PsychometricQuestion.batch_id == None))
        
        questions = q_query.all()
        if not questions:
            # Fallback to all global questions if batch-specific not found
            questions = db.query(PsychometricQuestion).all()

        q_map = {q.id: q for q in questions}

        # Initialize trait accumulators
        trait_points: Dict[str, float] = {t: 0.0 for t in TRAITS_LIST}
        trait_max_points: Dict[str, float] = {t: 0.0 for t in TRAITS_LIST}

        # Calculate max possible points per trait across all questions
        for q in questions:
            options = q.options or []
            question_max_per_trait: Dict[str, float] = {t: 0.0 for t in TRAITS_LIST}
            for opt in options:
                opt_traits = opt.get("traits", {})
                for trait, weight in opt_traits.items():
                    if trait in question_max_per_trait:
                        question_max_per_trait[trait] = max(question_max_per_trait[trait], float(weight))
            for trait, max_val in question_max_per_trait.items():
                trait_max_points[trait] += max_val

        # Clear existing responses for this batch & student
        resp_delete_query = db.query(PsychometricResponse).filter(
            PsychometricResponse.student_id == student_id
        )
        if batch_id:
            resp_delete_query = resp_delete_query.filter(PsychometricResponse.batch_id == batch_id)
        resp_delete_query.delete()

        # Tally selected answers
        for idx, sub in enumerate(submissions, start=1):
            qid = sub["question_id"]
            selected_key = str(sub.get("selected_option_key", "")).strip().upper()
            q = q_map.get(qid)
            if not q:
                continue

            resp = PsychometricResponse(
                college_id=college_id,
                batch_id=batch_id,
                student_id=student_id,
                assessment_id=assessment_id or (q.assessment_id if q else None),
                question_id=qid,
                selected_option_key=selected_key,
                source_row=sub.get("source_row", idx),
                source_file=source_file
            )
            db.add(resp)

            # Find matching option traits
            for opt in (q.options or []):
                if str(opt.get("key", "")).strip().upper() == selected_key:
                    opt_traits = opt.get("traits", {})
                    for trait, weight in opt_traits.items():
                        if trait in trait_points:
                            trait_points[trait] += float(weight)

        # Normalize to 0-100 scale (NO fake 70.0/50.0 defaults)
        normalized_scores: Dict[str, float] = {}
        for trait in TRAITS_LIST:
            max_p = trait_max_points.get(trait, 0.0)
            cur_p = trait_points.get(trait, 0.0)
            if max_p > 0:
                normalized_scores[trait] = round((cur_p / max_p) * 100.0, 1)
            else:
                normalized_scores[trait] = 0.0

        return PsychometricEngine._save_result(
            db=db,
            batch_id=batch_id,
            student_id=student_id,
            college_id=college_id,
            assessment_id=assessment_id,
            normalized_scores=normalized_scores
        )

    @staticmethod
    def score_trait_matrix(
        db: Session,
        batch_id: Optional[int],
        student_id: int,
        trait_scores_dict: Dict[str, float],
        college_id: Optional[int] = None,
        assessment_id: Optional[int] = None
    ) -> PsychometricResult:
        """
        Directly score a student from a pre-calculated 13-trait matrix (Format C).
        """
        normalized_scores: Dict[str, float] = {}
        for trait in TRAITS_LIST:
            # Case-insensitive trait lookup
            val = None
            for k, v in trait_scores_dict.items():
                if k.strip().lower() == trait.lower():
                    try:
                        val = float(v)
                    except (ValueError, TypeError):
                        val = 0.0
                    break
            if val is not None:
                # Clamp between 0.0 and 100.0
                normalized_scores[trait] = round(max(0.0, min(100.0, val)), 1)
            else:
                normalized_scores[trait] = 0.0

        return PsychometricEngine._save_result(
            db=db,
            batch_id=batch_id,
            student_id=student_id,
            college_id=college_id,
            assessment_id=assessment_id,
            normalized_scores=normalized_scores
        )

    @staticmethod
    def _save_result(
        db: Session,
        batch_id: Optional[int],
        student_id: int,
        college_id: Optional[int],
        assessment_id: Optional[int],
        normalized_scores: Dict[str, float]
    ) -> PsychometricResult:
        # Sort dominant and development traits
        sorted_traits = sorted(normalized_scores.items(), key=lambda x: x[1], reverse=True)
        dominant = [t[0] for t in sorted_traits[:4]]
        development = [t[0] for t in sorted_traits[-3:]]

        top1, top2 = dominant[0], dominant[1]
        dev1, dev2 = development[0], development[1]

        summary = (
            f"Candidate exhibits pronounced strengths in {top1} ({normalized_scores[top1]}%) "
            f"and {top2} ({normalized_scores[top2]}%). Focus areas for developmental coaching include "
            f"{dev1} ({normalized_scores[dev1]}%) and {dev2} ({normalized_scores[dev2]}%)."
        )

        res_query = db.query(PsychometricResult).filter(
            PsychometricResult.student_id == student_id
        )
        if batch_id is not None:
            res_query = res_query.filter(
                (PsychometricResult.batch_id == batch_id) | (PsychometricResult.batch_id == None)
            )
        
        result = res_query.first()
        if not result:
            result = PsychometricResult(
                batch_id=batch_id,
                college_id=college_id,
                student_id=student_id,
                assessment_id=assessment_id
            )
            db.add(result)
        else:
            if batch_id is not None:
                result.batch_id = batch_id
            if college_id is not None:
                result.college_id = college_id
            if assessment_id is not None:
                result.assessment_id = assessment_id

        result.trait_scores = normalized_scores
        result.dominant_traits = dominant
        result.development_traits = development
        result.behavioural_summary = summary
        result.scoring_version = "1.0"

        db.commit()
        db.refresh(result)
        return result
