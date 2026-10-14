"""
Genesis Student Career Intelligence Platform
Multi-Provider AI Live Connection & Verification CLI Script
Tests: Google Gemini (Primary) -> OpenAI (Fallback) -> NVIDIA NIM (Optional)
"""

import asyncio
import sys
from backend.app.config.settings import settings
from backend.app.ai.ai_service import ai_service


async def main():
    print("=" * 75)
    print(" GENESIS PLATFORM — MULTI-PROVIDER AI LIVE VERIFICATION")
    print("=" * 75)

    providers = ai_service.get_all_providers()
    print(f"Configured Providers: {len(providers)}")
    for p in providers:
        print(f"  - [{p.provider_name.upper()}] Role: {p.role} | Model: {p.model} | Configured: {p.is_configured}")

    print("\n" + "-" * 75)
    print("1. RUNNING PROVIDER HEALTH & CONNECTION TESTS...")
    print("-" * 75)

    test_results = await ai_service.test_connection()
    for res in test_results:
        pname = res.get("provider", "unknown").upper()
        role = res.get("role", "unknown")
        success = res.get("success", False)
        status_tag = "[PASSED]" if success else "[FAILED/UNCONFIGURED]"
        print(f"\n{status_tag} Provider: {pname} ({role})")
        print(f"   Model       : {res.get('model')}")
        print(f"   Configured  : {res.get('configured')}")
        print(f"   Latency     : {res.get('latency_ms')} ms")
        print(f"   Message     : {res.get('message')}")
        if res.get("token_usage"):
            print(f"   Tokens Used : {res.get('token_usage')}")
        if res.get("estimated_cost_usd"):
            print(f"   Cost (USD)  : ${res.get('estimated_cost_usd'):.6f} | INR: Rs.{res.get('estimated_cost_inr', 0):.4f}")

    print("\n" + "-" * 75)
    print("2. TESTING LIVE CAREER ANALYSIS (END-TO-END PIPELINE)...")
    print("-" * 75)

    if not any(p.is_configured for p in providers):
        print("\n[WARNING] No AI providers are configured with valid API keys.")
        print("Set GEMINI_API_KEY (primary) or OPENAI_API_KEY (fallback) in .env to enable live AI.")
        print("=" * 75)
        sys.exit(0)

    try:
        sample_input = {
            "student": {
                "student_id": "TEST_001",
                "name": "Arjun Sharma",
                "usn": "1MS21CS001",
                "college_name": "Genesis Institute of Technology",
                "department": "Computer Science & Engineering",
                "semester": 7
            },
            "assessment": {
                "overall_score": 78.5,
                "percentile": 84.0,
                "categories": [
                    {"category_name": "Technical & Coding", "score": 82.0, "percentage": 82.0, "proficiency_level": "Advanced"},
                    {"category_name": "Aptitude & Quantitative", "score": 75.0, "percentage": 75.0, "proficiency_level": "Proficient"},
                    {"category_name": "Verbal & Communication", "score": 78.0, "percentage": 78.0, "proficiency_level": "Proficient"}
                ]
            },
            "psychometric": {
                "trait_scores": {
                    "analytical_thinking": 85.0,
                    "problem_solving": 80.0,
                    "learning_agility": 78.0,
                    "teamwork": 72.0,
                    "adaptability": 75.0,
                    "stress_tolerance": 70.0,
                    "creativity": 68.0,
                    "leadership": 65.0,
                    "attention_to_detail": 82.0,
                    "resilience": 75.0,
                    "emotional_intelligence": 70.0,
                    "communication": 74.0,
                    "ethical_judgment": 88.0
                },
                "dominant_traits": ["Analytical Thinking", "Ethical Judgment", "Attention to Detail"]
            },
            "skill_evidence": {
                "strong_areas": ["Data Structures", "Algorithms", "Python"],
                "growth_areas": ["System Design", "Cloud Infrastructure"]
            },
            "career_library": {
                "target_roles": ["Full Stack Developer", "Backend Engineer", "Data Analyst"]
            }
        }

        output, meta = await ai_service.analyze_student(sample_input)
        print("\n[SUCCESS] AI Pipeline Returned Valid Structured Output!")
        print(f"   Provider Used     : {meta.get('provider')}")
        print(f"   Model Used        : {meta.get('model')}")
        print(f"   Fallback Used     : {meta.get('fallback_used', False)}")
        print(f"   Latency           : {meta.get('latency_ms')} ms")
        print(f"   Input Tokens      : {meta.get('input_tokens')}")
        print(f"   Output Tokens     : {meta.get('output_tokens')}")
        print(f"   Estimated USD     : ${meta.get('estimated_usd_cost', 0):.6f}")
        print(f"   Estimated INR     : Rs.{meta.get('estimated_inr_cost', 0):.4f}")
        print(f"\n   Executive Summary : {output.executive_summary[:150]}...")
        print("=" * 75)
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] Pipeline test failed: {e}")
        print("=" * 75)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
