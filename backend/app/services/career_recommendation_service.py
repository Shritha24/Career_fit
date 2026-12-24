from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.services.career_library import CareerLibraryService

class CareerRecommendationService:
    """
    CANONICAL CAREER RECOMMENDATION & DIVERSITY ENGINE
    
    Guarantees:
    1. Multi-factor evidence scoring: Technical, Aptitude, Verbal, Psychometric traits, Branch relevance.
    2. Role-family diversity: Prevents repeated titles (e.g., 5 cloud security titles).
    3. Grounded evidence explanations citing real scores and psychometrics.
    4. Realistic bridge skills without unsupported claims.
    5. In-family 5-year career progression trajectories.
    """

    ROLE_FAMILIES = {
        "Software Engineering": ["Software Engineer", "Full Stack Developer", "Backend Engineer", "Frontend Engineer", "Mobile App Developer"],
        "Data & Analytics": ["Data Analyst", "Business Intelligence Analyst", "Data Engineer", "Machine Learning Associate", "Analytics Specialist"],
        "Systems & Cloud": ["Cloud Engineer", "DevOps Associate", "Systems Engineer", "Site Reliability Engineer", "Network Specialist"],
        "Product & Business": ["Business Analyst", "Product Analyst", "Associate Product Manager", "Operations Analyst", "Technology Consultant"],
        "Quality & Security": ["QA Engineer", "Automation Test Engineer", "Security Analyst", "Compliance Specialist"]
    }

    # Branch-aware domain catalog: maps a student's department to the catalog domains
    # that are relevant for that branch, in priority order. Product & Business is
    # intentionally listed last everywhere so it renders last on Page 5.
    BRANCH_DOMAIN_MAP = {
        "CSE": ["Software Engineering", "Data Science & Analytics", "Artificial Intelligence & ML",
                "Cloud Computing", "Cybersecurity", "Quality Assurance", "DevOps & SRE",
                "Database Engineering", "Networking & Telecom", "Product & Business"],
        "IT": ["Software Engineering", "Cloud Computing", "Cybersecurity", "Quality Assurance",
               "DevOps & SRE", "Data Science & Analytics", "Database Engineering", "Product & Business"],
        "ECE": ["Embedded & IoT", "Networking & Telecom", "Embedded Software",
                "Firmware", "VLSI / Chip Design", "Design Verification",
                "Hardware & PCB Design", "RF & Antenna", "Telecom / Wireless",
                "FPGA Prototyping", "Electronics Test & Validation",
                "IoT & Sensor Systems", "Product & Business"],
        "EEE": ["Embedded & IoT", "Networking & Telecom", "Quality Assurance",
                "Cloud Computing", "Cybersecurity",
                "Power Systems", "Substation & Grid", "Electrical Design",
                "Testing & Commissioning", "Control & Instrumentation",
                "Industrial Automation & PLC/SCADA", "EV Powertrain & Charging",
                "Power Electronics", "Electrical Maintenance & Reliability",
                "Product & Business"],
        "MECHANICAL": ["Embedded & IoT", "Quality Assurance",
                       "Mechanical Design / CAD", "Manufacturing / Production",
                       "Quality Assurance / Metrology", "Plant Maintenance & Reliability",
                       "HVAC / Thermal Systems", "Tooling / Jig & Fixture",
                       "Industrial / Lean Process", "Supply Chain & Procurement",
                       "Automotive / Powertrain", "Product & Business"],
        "MECH": ["Embedded & IoT", "Quality Assurance",
                 "Mechanical Design / CAD", "Manufacturing / Production",
                 "Quality Assurance / Metrology", "Plant Maintenance & Reliability",
                 "HVAC / Thermal Systems", "Tooling / Jig & Fixture",
                 "Industrial / Lean Process", "Supply Chain & Procurement",
                 "Automotive / Powertrain", "Product & Business"],
        "CIVIL": ["Product & Business", "Database Engineering",
                  "Site Engineering / Construction", "Structural Design",
                  "Quantity Surveying & Estimation", "Planning & Billing",
                  "Geotechnical", "Transportation / Highway", "Construction Project",
                  "BIM / Civil CAD", "Water Resources & Hydraulic",
                  "QA/QC & Materials Testing"],
        "CHEMICAL": ["Product & Business", "Database Engineering",
                     "Process Engineering", "Plant Operations",
                     "Quality Control", "Safety / HSE", "R&D Lab",
                     "Chemical Process Design", "Petrochemical Operations",
                     "Environmental & Waste Management"],
        "AIML": ["Artificial Intelligence & ML", "Data Science & Analytics", "Software Engineering",
                 "Cloud Computing", "Cybersecurity", "Product & Business"],
        "DATA SCIENCE": ["Data Science & Analytics", "Artificial Intelligence & ML", "Software Engineering",
                         "Cloud Computing", "Product & Business"],
    }

    PRODUCT_BUSINESS_DOMAINS = {"Product & Business"}
    TECHNICAL_THRESHOLD_FOR_PRODUCT = 75.0

    @classmethod
    def _normalize_department(cls, department: Optional[str]) -> str:
        if not department:
            return "GENERIC"
        key = department.strip().upper()
        # Normalize common aliases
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
            "ARTIFICIAL INTELLIGENCE AND DATA SCIENCE": "DATA SCIENCE",
            "ARTIFICIAL INTELLIGENCE & DATA SCIENCE": "DATA SCIENCE",
            "INFORMATION SCIENCE AND ENGINEERING": "CSE",
            "ELECTRICAL AND ELECTRONICS ENGINEERING": "EEE",
            "ELECTRONICS AND COMMUNICATIONS": "ECE",
            "CSE- COMPUTER SCIENCE AND ENGINEERING": "CSE",
            "EEE- ELECTRIC AND ELECTRONICS": "EEE",
            "ECE - ELECTRONICS AND COMMUNICATIONS": "ECE",
            "ELECTRONICS AND COMMUNICATION ENGINEERING": "ECE",
            "MECHANICAL ENGINEERING": "MECHANICAL",
            "CIVIL ENGINEERING": "CIVIL",
            "ELECTRIC AND ELECTRONICS": "EEE",
            "MECHANICAL ENGINEER": "MECHANICAL",
            "CIVIL ENGINEER": "CIVIL",
        }
        return alias_map.get(key, key)

    @classmethod
    def _allowed_domains_for_branch(cls, department: Optional[str]) -> List[str]:
        key = cls._normalize_department(department)
        if key in cls.BRANCH_DOMAIN_MAP:
            return list(cls.BRANCH_DOMAIN_MAP[key])
        # Unknown/undeclared branch: allow all catalog domains (branch-agnostic fallback)
        return None

    @classmethod
    def recommend_roles(
        cls,
        scores: Dict[str, Any],
        psychometric_traits: Dict[str, float],
        department: Optional[str] = None,
        catalog_roles: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        tech_score = scores.get("technical", scores.get("technical_score", 0.0))
        if isinstance(tech_score, dict):
            tech_score = tech_score.get("percentage", 0.0)
        verbal_score = scores.get("verbal", scores.get("verbal_score", 0.0))
        if isinstance(verbal_score, dict):
            verbal_score = verbal_score.get("percentage", 0.0)
        apt_score = scores.get("aptitude", scores.get("aptitude_score", 0.0))
        if isinstance(apt_score, dict):
            apt_score = apt_score.get("percentage", 0.0)
        overall_score = scores.get("overall", scores.get("overall_percentage", (tech_score + verbal_score + apt_score) / 3.0))

        if not catalog_roles:
            catalog_roles = CareerLibraryService.DEFAULT_ROLES

        allowed_domains = cls._allowed_domains_for_branch(department)
        omit_product = tech_score >= cls.TECHNICAL_THRESHOLD_FOR_PRODUCT

        # Calculate alignment scores for all catalog roles, applying branch-aware filtering
        scored_roles = []
        for role in catalog_roles:
            # catalog_roles may be SQLAlchemy ORM objects (CareerRole) or plain dicts.
            # Read `domain` safely for both shapes instead of assuming dict .get().
            if isinstance(role, dict):
                domain = role.get("domain", "") or ""
            else:
                domain = getattr(role, "domain", "") or ""
            # Branch-aware: skip roles whose domain is not allowed for this department
            if allowed_domains is not None and domain not in allowed_domains:
                continue
            # Product & Business omitted when technical score is high (core technical background)
            if omit_product and domain in cls.PRODUCT_BUSINESS_DOMAINS:
                continue
            alignment = CareerLibraryService.calculate_evidence_based_alignment(
                scores={
                    "technical": tech_score,
                    "verbal": verbal_score,
                    "aptitude": apt_score,
                    "overall": overall_score
                },
                psy_traits=psychometric_traits,
                role=role
            )
            scored_roles.append(alignment)

        # If branch filtering removed everything (e.g. unknown branch), fall back to all roles
        if not scored_roles:
            allowed_domains = None
            omit_product = False
            for role in catalog_roles:
                alignment = CareerLibraryService.calculate_evidence_based_alignment(
                    scores={
                        "technical": tech_score,
                        "verbal": verbal_score,
                        "aptitude": apt_score,
                        "overall": overall_score
                    },
                    psy_traits=psychometric_traits,
                    role=role
                )
                scored_roles.append(alignment)

        scored_roles.sort(key=lambda x: x["alignment_percentage"], reverse=True)

        # Enforce Role-Family Diversity: Pick top roles from distinct domains/families.
        # Product & Business roles are deliberately deferred to the end so they render last.
        selected_roles = []
        seen_domains = set()

        # Pass 1: Top match per unique domain (respecting branch-allowed order)
        domain_priority = {d: i for i, d in enumerate(allowed_domains)} if allowed_domains else {}

        def domain_sort_key(r):
            return domain_priority.get(r["domain"], len(domain_priority))

        for r in sorted(scored_roles, key=domain_sort_key):
            domain = r["domain"]
            if domain not in seen_domains:
                selected_roles.append(r)
                seen_domains.add(domain)
            if len(selected_roles) >= 4:
                break

        # Pass 2: Fill remaining slots with next highest overall matches (Product & Business last)
        remaining = sorted(
            [r for r in scored_roles if r["title"] not in [sr["title"] for sr in selected_roles]],
            key=lambda x: (x["domain"] in cls.PRODUCT_BUSINESS_DOMAINS, -x["alignment_percentage"])
        )
        for r in remaining:
            if len(selected_roles) >= 5:
                break
            selected_roles.append(r)

        # Build grounded reasons & bridge skills for selected roles
        recommended_target_roles = []
        for r in selected_roles:
            title = r["title"]
            fit = r["alignment_percentage"]
            domain = r["domain"]
            req_skills = r.get("required_skills", ["Core Programming", "Problem Solving"])

            # Formulate evidence justification
            strengths = []
            if tech_score >= 60: strengths.append(f"{tech_score:.0f}% technical competency")
            if apt_score >= 60: strengths.append(f"{apt_score:.0f}% aptitude accuracy")
            if verbal_score >= 60: strengths.append(f"{verbal_score:.0f}% communication readiness")
            
            top_psy = sorted(psychometric_traits.items(), key=lambda x: x[1], reverse=True)[:2]
            for tr_name, tr_score in top_psy:
                if tr_score >= 65:
                    strengths.append(f"strong {tr_name} ({tr_score:.0f}/100)")

            evidence_str = " and ".join(strengths) if strengths else "balanced foundational assessment standing"
            justification = f"Recommended because candidate demonstrates {evidence_str} suitable for entry-level {title} positions."

            # Formulate bridge curriculum
            bridge_skills = req_skills[:4]

            recommended_target_roles.append({
                "title": title,
                "domain": domain,
                "match_score": fit,
                "alignment_percentage": fit,
                "outlook": r["alignment_level"],
                "alignment_level": r["alignment_level"],
                "reason": justification,
                "evidence": justification,
                "required_skills": req_skills,
                "bridge_skills": bridge_skills
            })

        # Calculate primary career domain breakdown
        domain_tallies: Dict[str, List[float]] = {}
        for r in scored_roles:
            domain_tallies.setdefault(r["domain"], []).append(r["alignment_percentage"])

        primary_domains = []
        for dom, dom_scores in domain_tallies.items():
            avg_score = round(sum(dom_scores) / len(dom_scores), 1)
            primary_domains.append({
                "domain_name": dom,
                "domain": dom,
                "alignment_score": avg_score
            })
        primary_domains.sort(key=lambda x: x["alignment_score"], reverse=True)

        # 5-Year Progression Trajectory within primary role family
        top_role = recommended_target_roles[0]["title"] if recommended_target_roles else "Software Engineer"
        top_domain = recommended_target_roles[0]["domain"] if recommended_target_roles else "Software Development"

        trajectory = {
            "year_1_2": f"Associate / Entry-Level ({top_role}): Focus on hands-on execution, automated unit testing, code standards, and agile collaboration.",
            "year_3_4": f"Mid-Level Professional ({top_role}): Core feature ownership, modular design, performance tuning, and cross-functional project delivery.",
            "year_5_plus": f"Senior / Lead Specialist ({top_domain}): System architecture, strategic design, junior engineer mentorship, and institutional domain leadership."
        }

        return {
            "recommended_target_roles": recommended_target_roles,
            "primary_career_domains": primary_domains[:4],
            "five_year_trajectory": trajectory,
            "emerging_specializations": [d["domain_name"] for d in primary_domains[:3]]
        }
