from typing import List, Dict, Any, Optional
from backend.app.services.career_library import CareerLibraryService


class CareerRecommendationService:
    @classmethod
    def _normalize_department(cls, department: Optional[str]) -> str:
        if not department:
            return "GENERIC"
        key = department.strip().upper()
        # Normalize "&" and whitespace so ampersand forms match the "AND" aliases
        key = " ".join(key.replace("&", "AND").split())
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
            "AI AND ML": "AIML",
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
        _overall_raw = scores.get("overall", scores.get("overall_percentage", (tech_score + verbal_score + apt_score) / 3.0))
        if isinstance(_overall_raw, dict):
            overall_score = _num(_overall_raw.get("percentage", _overall_raw.get("score", (tech_score + verbal_score + apt_score) / 3.0)))
        else:
            overall_score = _num(_overall_raw)

        branch_data = CareerLibraryService.get_branch_roles(
            department or cls._normalize_department(department)
        )
        tech_roles = branch_data.get("technical_roles", [])
        non_tech_roles = branch_data.get(
            "non_technical_roles", branch_data.get("non_tech_roles", [])
        )
        higher_ed_opts = branch_data.get("higher_education", [])
        govt_opts = branch_data.get("govt_careers", [])

        # Normalize incoming psychometric traits from 0-5 raw scale to 0-100
        normalized_traits = {}
        for _k, _v in (psychometric_traits or {}).items():
            try:
                _val = float(_v)
            except (TypeError, ValueError):
                _val = 0.0
            if _val <= 5.0 and _val > 0:
                _val = (_val / 5.0) * 100.0
            normalized_traits[_k] = _val

        def score_role(role, is_tech):
            traits = role.get("psychometric_traits", []) or []
            if traits:
                trait_fit = sum(
                    _num(normalized_traits.get(t, 50.0)) for t in traits
                ) / len(traits)
            else:
                trait_fit = _num(normalized_traits.get("psychometric_avg", 65.0))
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

            # Trait delta bonus: reward roles whose psychometric_traits match
            # the student's top dominant traits (bounded +/-6).
            if traits:
                top_student_traits = sorted(
                    normalized_traits.items(), key=lambda x: _num(x[1]), reverse=True
                )[:3]
                top_trait_names = [t[0] for t in top_student_traits]
                overlap = sum(1 for t in traits if t in top_trait_names)
                trait_delta = min(6.0, overlap * 2.0)
                nudges += trait_delta

            # Deterministic per-student jitter (0..2.5) keyed by scores+traits
            # to break dead ties among high scorers; reproducible on re-runs.
            import hashlib
            seed_str = f"{tech_score}|{verbal_score}|{apt_score}|{sorted(normalized_traits.items())}"
            digest = hashlib.md5(seed_str.encode()).hexdigest()
            jitter = (int(digest[:4], 16) / 65535.0) * 2.5
            final = round(max(10.0, min(99.0, base + nudges + jitter)), 1)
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
            # Concise 1-sentence role summary. Prefer a hand-written summary from
            # the library (role_summary field); fall back to a title-driven template
            # so roles without a summary still render cleanly.
            role_summary = role.get("role_summary") or role.get("short_description")
            if not role_summary:
                title_l = (role.get("title", "") or "").lower()
                if "machine learning" in title_l or "ml " in title_l or title_l.startswith("ml"):
                    role_summary = "Develops, trains, evaluates, and deploys machine learning models and pipelines into real-world workflows."
                elif "data scientist" in title_l or "data science" in title_l:
                    role_summary = "Explores and models data to extract insights and build predictive solutions."
                elif "data engineer" in title_l:
                    role_summary = "Builds and maintains data pipelines, warehouses, and infrastructure for analytics and ML."
                elif "data analyst" in title_l or "analyst" in title_l:
                    role_summary = "Analyzes data and processes to surface insights that support business decisions."
                elif "product manager" in title_l:
                    role_summary = "Translates user and business problems into product requirements and release priorities."
                elif "product analyst" in title_l:
                    role_summary = "Tracks funnels, retention, and experiments to guide product iterations."
                elif "manager" in title_l or "lead" in title_l:
                    role_summary = "Coordinates teams and delivery to meet business and technical goals."
                elif "engineer" in title_l or "developer" in title_l or "sde" in title_l:
                    role_summary = "Designs, builds, tests, and maintains production systems and services."
                elif "tester" in title_l or "qa" in title_l or "quality" in title_l:
                    role_summary = "Validates software quality through testing, automation, and defect tracking."
                elif "designer" in title_l or "ux" in title_l or "ui" in title_l:
                    role_summary = "Designs intuitive, user-centered interfaces and experiences."
                elif "consultant" in title_l:
                    role_summary = "Advises clients and delivers solutions across technical and business domains."
                elif "researcher" in title_l or "research" in title_l:
                    role_summary = "Conducts research to advance knowledge and inform product or engineering decisions."
                else:
                    role_summary = f"Performs core responsibilities in the {role.get('title', 'target')} domain."
            return {
                "title": role["title"],
                "domain": "Technical" if is_tech else "Non-Technical",
                "category": "technical" if is_tech else "non_technical",
                "description": role.get("description", ""),
                "role_summary": role_summary,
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

        # Per-pool relative normalization: rescale each pool's scores so the
        # top role lands at a band-appropriate ceiling, and the rest scale
        # proportionally. Tech and non-tech pools are normalized independently.
        def _normalize_pool(pool, ceiling):
            if not pool:
                return pool
            top = pool[0]["alignment_percentage"] or 1.0
            out = []
            for r in pool:
                scaled = ceiling * (r["alignment_percentage"] / top) if top > 0 else ceiling
                scaled = round(max(10.0, min(99.0, scaled)), 1)
                r = dict(r)
                r["match_score"] = scaled
                r["alignment_percentage"] = scaled
                out.append(r)
            return out

        if overall_score >= 75:
            tech_ceiling, non_ceiling = 95.0, 90.0
        elif overall_score >= 60:
            tech_ceiling, non_ceiling = 90.0, 88.0
        elif overall_score >= 50:
            tech_ceiling, non_ceiling = 85.0, 85.0
        else:
            tech_ceiling, non_ceiling = 65.0, 82.0

        scored_tech = _normalize_pool(scored_tech, tech_ceiling)
        scored_non = _normalize_pool(scored_non, non_ceiling)

        if overall_score >= 75:
            band = "high"
            t_n, n_n = 5, 1
        elif overall_score >= 60:
            band = "mid_high"
            t_n, n_n = 4, 2
        elif overall_score >= 50:
            band = "mid"
            t_n, n_n = 3, 3
        else:
            band = "low"
            t_n, n_n = 2, 4

        recommended_target_roles = scored_tech[:t_n] + scored_non[:n_n]

        # Unique Primary Domains summary
        primary_domains = []
        seen_domains = set()
        for r in recommended_target_roles:
            d_name = "Technical" if r["category"] == "technical" else "Non-Technical"
            if d_name not in seen_domains:
                primary_domains.append({
                    "domain_name": d_name,
                    "alignment_score": r["alignment_percentage"],  # Top score for this domain
                    "rationale": f"Strong alignment with candidate's {d_name.lower()} assessment diagnostic signals."
                })
                seen_domains.add(d_name)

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
                            "description": o.get("best_for", ""),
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
                            "description": o.get("best_for", ""),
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
