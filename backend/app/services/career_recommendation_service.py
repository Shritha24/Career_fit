from typing import List, Dict, Any, Optional
from backend.app.services.career_library import CareerLibraryService


class CareerRecommendationService:
    @classmethod
    def _normalize_department(cls, department: Optional[str]) -> str:
        if not department:
            return "GENERIC"
        key = department.strip().upper()
        alias_map = {
            "COMPUTER SCIENCE": "CSE",
            "COMPUTER SCIENCE AND ENGINEERING": "CSE",
            "INFORMATION TECHNOLOGY": "IT",
            "ELECTRONICS AND COMMUNICATION": "ECE",
            "ELECTRICAL AND ELECTRONICS": "EEE",
            "MECHANICAL ENGINEERING": "MECHANICAL",
            "CIVIL ENGINEERING": "CIVIL",
            "CHEMICAL ENGINEERING": "CHEMICAL",
            "AI & ML": "AIML",
            "ARTIFICIAL INTELLIGENCE": "AIML",
            "ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING": "AIML",
            "ARTIFICIAL INTELLIGENCE AND DATA SCIENCE": "AIML",
            "INFORMATION SCIENCE AND ENGINEERING": "CSE",
        }
        return alias_map.get(key, key)

    @classmethod
    def recommend_roles(
        cls,
        scores: Dict[str, Any],
        psychometric_traits: Dict[str, float],
        department: Optional[str] = None,
        catalog_roles: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        def _num(v, d=50.0):
            try:
                return float(v)
            except (TypeError, ValueError):
                return d

        tech_score = _num(scores.get("technical", scores.get("technical_score", 0.0)))
        if isinstance(scores.get("technical"), dict):
            tech_score = _num(scores["technical"].get("percentage", 0.0))
        verbal_score = _num(scores.get("verbal", scores.get("verbal_score", 0.0)))
        if isinstance(scores.get("verbal"), dict):
            verbal_score = _num(scores["verbal"].get("percentage", 0.0))
        apt_score = _num(scores.get("aptitude", scores.get("aptitude_score", 0.0)))
        if isinstance(scores.get("aptitude"), dict):
            apt_score = _num(scores["aptitude"].get("percentage", 0.0))
        overall_score = _num(
            scores.get(
                "overall",
                scores.get(
                    "overall_percentage", (tech_score + verbal_score + apt_score) / 3.0
                ),
            )
        )

        branch_data = CareerLibraryService.get_branch_roles(
            department or cls._normalize_department(department)
        )
        tech_roles = branch_data.get("technical_roles", [])
        non_tech_roles = branch_data.get("non_tech_roles", [])
        higher_ed_opts = branch_data.get("higher_education", [])
        govt_opts = branch_data.get("govt_careers", [])

        def score_role(role, is_tech):
            traits = role.get("psychometric_traits", []) or []
            if traits:
                trait_fit = sum(
                    _num(psychometric_traits.get(t, 50.0)) for t in traits
                ) / len(traits)
            else:
                trait_fit = _num(psychometric_traits.get("psychometric_avg", 65.0))
            if is_tech:
                base = (
                    0.45 * tech_score
                    + 0.20 * apt_score
                    + 0.15 * verbal_score
                    + 0.20 * trait_fit
                )
            else:
                base = (
                    0.15 * tech_score
                    + 0.25 * apt_score
                    + 0.30 * verbal_score
                    + 0.30 * trait_fit
                )
            nudges = 0
            if role.get("aptitude_relevance") == "High":
                if apt_score >= 75:
                    nudges += 2
                elif apt_score < 50:
                    nudges -= 2
            if role.get("communication_relevance") == "High":
                if verbal_score >= 75:
                    nudges += 2
                elif verbal_score < 50:
                    nudges -= 2
            final = round(max(10.0, min(99.0, base + nudges)), 1)
            if final >= 75:
                level = "Strong Alignment"
                color = "emerald"
            elif final >= 60:
                level = "Moderate Alignment"
                color = "amber"
            else:
                level = "Development Required"
                color = "slate"
            strengths = []
            if tech_score >= 60:
                strengths.append(f"{tech_score:.0f}% technical competency")
            if apt_score >= 60:
                strengths.append(f"{apt_score:.0f}% aptitude accuracy")
            if verbal_score >= 60:
                strengths.append(f"{verbal_score:.0f}% communication readiness")
            top_psy = sorted(
                psychometric_traits.items(), key=lambda x: _num(x[1]), reverse=True
            )[:2]
            for tr_name, tr_score in top_psy:
                if _num(tr_score) >= 65:
                    strengths.append(f"strong {tr_name} ({_num(tr_score):.0f}/100)")
            evidence = (
                " and ".join(strengths)
                if strengths
                else "balanced foundational assessment standing"
            )
            reason = f"Recommended because candidate demonstrates {evidence} suitable for entry-level {role['title']} positions."
            return {
                "title": role["title"],
                "domain": "Technical" if is_tech else "Non-Technical",
                "category": "technical" if is_tech else "non_technical",
                "description": role.get("description", ""),
                "hard_skills": role.get("hard_skills", []),
                "soft_skills": role.get("soft_skills", []),
                "key_skills": role.get("hard_skills", []) + role.get("soft_skills", []),
                "aptitude_relevance": role.get("aptitude_relevance"),
                "communication_relevance": role.get("communication_relevance"),
                "psychometric_traits": traits,
                "match_score": final,
                "alignment_percentage": final,
                "alignment_level": level,
                "badge_color": color,
                "reason": reason,
                "fit_reason": reason,
                "required_skills": role.get("hard_skills", []),
                "bridge_skills": (role.get("hard_skills", []) or [])[:4],
            }

        scored_tech = sorted(
            [score_role(r, True) for r in tech_roles],
            key=lambda x: x["alignment_percentage"],
            reverse=True,
        )
        scored_non = sorted(
            [score_role(r, False) for r in non_tech_roles],
            key=lambda x: x["alignment_percentage"],
            reverse=True,
        )

        if overall_score >= 75:
            band = "high"
            t_n, n_n = 5, 1
        elif overall_score >= 60:
            band = "mid_high"
            t_n, n_n = 3, 2
        elif overall_score >= 50:
            band = "mid"
            t_n, n_n = 3, 3
        else:
            band = "low"
            t_n, n_n = 2, 4

        recommended_target_roles = scored_tech[:t_n] + scored_non[:n_n]

        primary_domains = [
            {
                "domain_name": (
                    "Technical" if r["category"] == "technical" else "Non-Technical"
                ),
                "domain": r["category"],
                "alignment_score": r["alignment_percentage"],
            }
            for r in recommended_target_roles[:4]
        ]

        top_role = (
            recommended_target_roles[0]["title"]
            if recommended_target_roles
            else "Software Engineer"
        )
        trajectory = {
            "year_1_2": f"Associate / Entry-Level ({top_role}): Focus on hands-on execution, automated unit testing, code standards, and agile collaboration.",
            "year_3_4": f"Mid-Level Professional ({top_role}): Core feature ownership, modular design, performance tuning, and cross-functional project delivery.",
            "year_5_plus": f"Senior / Lead Specialist: System architecture, strategic design, mentorship, and institutional domain leadership.",
        }

        def pick_higher_ed():
            if tech_score >= 70:
                idx = [0, 1]
            elif verbal_score >= 70 and apt_score >= 70 and tech_score < 70:
                idx = [2, 1]
            else:
                idx = [0, 2]
            out = []
            for i in idx:
                if i < len(higher_ed_opts):
                    o = higher_ed_opts[i]
                    out.append(
                        {
                            "option": o.get("option"),
                            "description": (
                                o.get("best_for", "")
                                + " | Prep: "
                                + o.get("core_prep", "")
                            ),
                            "best_for": o.get("best_for"),
                            "core_prep": o.get("core_prep"),
                        }
                    )
            return out[:2]

        def pick_govt():
            if tech_score >= 70:
                idx = [0, 1]
            elif tech_score < 70 and apt_score >= 70:
                idx = [2, 0]
            else:
                idx = [0, 2]
            out = []
            for i in idx:
                if i < len(govt_opts):
                    o = govt_opts[i]
                    out.append(
                        {
                            "exam": o.get("exam"),
                            "description": (
                                o.get("best_for", "")
                                + " | Focus: "
                                + o.get("focus", "")
                            ),
                            "best_for": o.get("best_for"),
                            "focus": o.get("focus"),
                        }
                    )
            return out[:2]

        return {
            "score_band": band,
            "recommended_target_roles": recommended_target_roles,
            "primary_career_domains": primary_domains,
            "five_year_trajectory": trajectory,
            "emerging_specializations": [
                r["title"] for r in recommended_target_roles[:3]
            ],
            "higher_education": pick_higher_ed(),
            "govt_careers": pick_govt(),
        }
