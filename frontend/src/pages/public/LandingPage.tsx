import React from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import {
  Brain,
  Sparkles,
  BarChart3,
  FileCheck2,
  FileText,
  FileSearch,
  ShieldCheck,
  Building2,
  GraduationCap,
  ArrowRight,
  CheckCircle2,
  Layers,
  Award,
  Compass,
  Cpu,
  TrendingUp,
  Download,
  School,
  ChevronRight,
  Check,
  Users
} from 'lucide-react';

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      {/* 1. Navbar */}
      <header className="sticky top-0 z-50 bg-slate-950/95 backdrop-blur-md border-b border-slate-800 text-white">
        <div className="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-white p-1 flex items-center justify-center shadow-sm">
              <img src="/logo.png" alt="Genesis Logo" className="w-full h-full object-contain" />
            </div>
            <div>
              <span className="text-base font-black text-white tracking-tight">Student Career Intelligence</span>
              <span className="block text-[11px] text-amber-400 font-bold tracking-wider uppercase">Genesis Platform</span>
            </div>
          </div>

          <nav className="hidden lg:flex items-center space-x-8 text-xs font-bold uppercase tracking-wider text-slate-300">
            <a href="#overview" className="hover:text-amber-400 transition-colors">Platform Vision</a>
            <a href="#assessments" className="hover:text-amber-400 transition-colors">Assessments</a>
            <a href="#psychometric" className="hover:text-amber-400 transition-colors">Psychometrics</a>
            <a href="#career-intel" className="hover:text-amber-400 transition-colors">Career AI</a>
            <a href="#colleges" className="hover:text-amber-400 transition-colors">For Colleges</a>
            <a href="#students" className="hover:text-amber-400 transition-colors">For Students</a>
          </nav>

          <div className="flex items-center space-x-3">
            <Link
              to="/tpo/login"
              className="px-4 py-2.5 text-xs font-bold text-white bg-slate-900 hover:bg-slate-800 border border-slate-700 rounded-xl transition-all shadow-sm"
            >
              TPO Portal
            </Link>
            <Link
              to="/student/login"
              className="px-4 py-2.5 text-xs font-black text-slate-950 bg-amber-400 hover:bg-amber-300 shadow-md shadow-amber-400/20 rounded-xl transition-all flex items-center"
            >
              Student Portal
              <ArrowRight className="w-3.5 h-3.5 ml-1.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* 2. Hero Section */}
      <section className="relative pt-20 pb-24 bg-gradient-to-b from-slate-950 via-slate-900 to-slate-950 text-white border-b border-slate-800 overflow-hidden">
        <div className="max-w-7xl mx-auto px-6 relative z-10 text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="inline-flex items-center space-x-2 px-4 py-1.5 rounded-full bg-amber-400/10 border border-amber-400/30 text-amber-400 text-xs font-black uppercase tracking-wider mb-6"
          >
            <Sparkles className="w-4 h-4 text-amber-400" />
            <span>AI-Powered Career Intelligence Platform</span>
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.1 }}
            className="text-4xl sm:text-5xl lg:text-6xl font-black text-white tracking-tight leading-[1.15] max-w-4xl mx-auto"
          >
            Understand. Assess. <br className="hidden sm:inline" />
            <span className="text-amber-400">Transform Engineering Careers.</span>
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            className="text-sm sm:text-base text-slate-300 max-w-2xl mx-auto mt-5 leading-relaxed font-normal"
          >
            A high-precision institutional SaaS platform connecting college placement departments, multi-domain student evaluations, situational psychometrics, and automated 6-page certified career intelligence reports.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
            className="mt-8 flex flex-wrap justify-center items-center gap-4"
          >
            <Link
              to="/student/login"
              className="px-6 py-3.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-lg shadow-amber-400/25 flex items-center transition-all"
            >
              Student Login
              <ArrowRight className="w-4 h-4 ml-2" />
            </Link>

            <Link
              to="/tpo/login"
              className="px-6 py-3.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs uppercase tracking-wider rounded-xl border border-slate-700 transition-all flex items-center"
            >
              <School className="w-4 h-4 mr-2 text-amber-400" />
              College / TPO Access
            </Link>

            <Link
              to="/admin/login"
              className="px-6 py-3.5 bg-transparent hover:bg-slate-900/60 text-slate-300 hover:text-white font-bold text-xs uppercase tracking-wider rounded-xl border border-slate-800 transition-all flex items-center"
            >
              <ShieldCheck className="w-4 h-4 mr-2 text-slate-400" />
              Operations Admin
            </Link>
          </motion.div>
        </div>
      </section>

      {/* 3. Core Workflow Architecture */}
      <section id="overview" className="py-20 bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <span className="px-3 py-1 bg-amber-100 text-amber-900 border border-amber-300 font-bold text-xs rounded-full uppercase tracking-wider">
              Platform Architecture
            </span>
            <h2 className="text-3xl font-black text-slate-900 mt-3">From College Onboarding to Placement Success</h2>
            <p className="text-sm text-slate-600 mt-2">
              Every candidate journeys through a systematic four-tier diagnostic pipeline engineered for precision.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            <div className="p-6 rounded-2xl bg-slate-50 border border-slate-200 hover:border-amber-400 transition-all shadow-sm">
              <div className="w-12 h-12 rounded-xl bg-amber-100 text-amber-800 font-black text-base flex items-center justify-center mb-4">
                01
              </div>
              <h3 className="font-bold text-base text-slate-900 mb-2">College Cohort Ingestion</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                TPOs and Operations Admins upload student batches with automated USN validation and college multi-tenant partition mapping.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-50 border border-slate-200 hover:border-amber-400 transition-all shadow-sm">
              <div className="w-12 h-12 rounded-xl bg-amber-100 text-amber-800 font-black text-base flex items-center justify-center mb-4">
                02
              </div>
              <h3 className="font-bold text-base text-slate-900 mb-2">Core Assessments</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                Technical, Verbal, and Aptitude tests graded deterministically with section and topic-level accuracy breakdowns.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-50 border border-slate-200 hover:border-amber-400 transition-all shadow-sm">
              <div className="w-12 h-12 rounded-xl bg-amber-100 text-amber-800 font-black text-base flex items-center justify-center mb-4">
                03
              </div>
              <h3 className="font-bold text-base text-slate-900 mb-2">13 Psychometric Traits</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                Situational judgement scenarios mapping behavioral traits, teamwork, leadership, and professional adaptability.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-slate-50 border border-slate-200 hover:border-amber-400 transition-all shadow-sm">
              <div className="w-12 h-12 rounded-xl bg-amber-100 text-amber-800 font-black text-base flex items-center justify-center mb-4">
                04
              </div>
              <h3 className="font-bold text-base text-slate-900 mb-2">6-Page Certified PDF</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                Gemini AI synthesizes skill gaps and top 3 career pathways into an institutional PDF report verified by Genesis QA.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Core Modules Feature Grid */}
      <section id="assessments" className="py-20 bg-slate-100 border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <span className="px-3 py-1 bg-amber-100 text-amber-900 border border-amber-300 font-bold text-xs rounded-full uppercase tracking-wider">
              Diagnostic Modules
            </span>
            <h2 className="text-3xl font-black text-slate-900 mt-3">Comprehensive Career Intelligence Suite</h2>
            <p className="text-sm text-slate-600 mt-2">
              Engineered with zero mocked logic: real scoring, real psychometrics, and multi-provider Gemini/OpenAI analysis.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="p-8 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="w-12 h-12 rounded-xl bg-blue-100 text-blue-800 flex items-center justify-center mb-6">
                <FileCheck2 className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 mb-2">Objective Scoring Engine</h3>
              <p className="text-xs text-slate-600 leading-relaxed mb-4">
                Evaluates Data Structures, Databases, Algorithms, Verbal precision, and Quantitative aptitude with deterministic mathematical formulas.
              </p>
              <ul className="space-y-2 text-xs text-slate-700 font-medium">
                <li className="flex items-center"><Check className="w-4 h-4 text-emerald-600 mr-2 shrink-0" /> Topic-level error attribution</li>
                <li className="flex items-center"><Check className="w-4 h-4 text-emerald-600 mr-2 shrink-0" /> Real-time percentile grading</li>
              </ul>
            </div>

            <div className="p-8 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="w-12 h-12 rounded-xl bg-amber-100 text-amber-800 flex items-center justify-center mb-6">
                <Brain className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 mb-2">13-Trait Psychometrics</h3>
              <p className="text-xs text-slate-600 leading-relaxed mb-4">
                Assesses candidate behavioral patterns across 13 dimensions including Analytical Thinking, Risk Orientation, and Teamwork.
              </p>
              <ul className="space-y-2 text-xs text-slate-700 font-medium">
                <li className="flex items-center"><Check className="w-4 h-4 text-emerald-600 mr-2 shrink-0" /> Situational engineering cases</li>
                <li className="flex items-center"><Check className="w-4 h-4 text-emerald-600 mr-2 shrink-0" /> Dominant & growth trait profiles</li>
              </ul>
            </div>

            <div className="p-8 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="w-12 h-12 rounded-xl bg-purple-100 text-purple-800 flex items-center justify-center mb-6">
                <FileSearch className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 mb-2">Resume & ATS Analyzer</h3>
              <p className="text-xs text-slate-600 leading-relaxed mb-4">
                Parses PDF/DOCX resumes, benchmarks against industry job descriptions, and calculates quantifiable keyword match scores.
              </p>
              <ul className="space-y-2 text-xs text-slate-700 font-medium">
                <li className="flex items-center"><Check className="w-4 h-4 text-emerald-600 mr-2 shrink-0" /> ATS Compatibility rating</li>
                <li className="flex items-center"><Check className="w-4 h-4 text-emerald-600 mr-2 shrink-0" /> Actionable missing skill advice</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Institutional & Student Roles Breakdown */}
      <section id="colleges" className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <div>
              <span className="px-3 py-1 bg-amber-100 text-amber-900 border border-amber-300 font-bold text-xs rounded-full uppercase tracking-wider">
                For College Placement Departments
              </span>
              <h2 className="text-3xl font-black text-slate-900 mt-4 leading-tight">
                Empower Your Placement Cell with Cohort Analytics
              </h2>
              <p className="text-xs sm:text-sm text-slate-600 mt-4 leading-relaxed">
                TPOs gain immediate visibility into batch strengths, department skill gaps, and job-readiness indices with college-wide ZIP report downloads.
              </p>

              <div className="mt-6 space-y-3.5">
                <div className="flex items-start space-x-3">
                  <div className="p-1 rounded-lg bg-emerald-100 text-emerald-800 mt-0.5"><Check className="w-4 h-4" /></div>
                  <span className="text-xs font-semibold text-slate-800">Department-wise performance comparisons (CSE, ISE, ECE, AI&DS)</span>
                </div>
                <div className="flex items-start space-x-3">
                  <div className="p-1 rounded-lg bg-emerald-100 text-emerald-800 mt-0.5"><Check className="w-4 h-4" /></div>
                  <span className="text-xs font-semibold text-slate-800">Critical skill gap heatmaps for targeted training bootcamps</span>
                </div>
                <div className="flex items-start space-x-3">
                  <div className="p-1 rounded-lg bg-emerald-100 text-emerald-800 mt-0.5"><Check className="w-4 h-4" /></div>
                  <span className="text-xs font-semibold text-slate-800">One-click bulk ZIP export of all student career intelligence reports</span>
                </div>
              </div>

              <div className="mt-8">
                <Link
                  to="/tpo/login"
                  className="inline-flex items-center px-6 py-3 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl shadow-md transition-all"
                >
                  Enter TPO Portal
                  <ChevronRight className="w-4 h-4 ml-1.5 text-amber-400" />
                </Link>
              </div>
            </div>

            <div className="bg-slate-900 rounded-3xl p-8 text-white border border-slate-800 shadow-xl">
              <div className="flex items-center justify-between mb-6 pb-4 border-b border-slate-800">
                <div className="flex items-center space-x-3">
                  <Building2 className="w-6 h-6 text-amber-400" />
                  <div>
                    <h4 className="font-bold text-sm">TPO Placement Dashboard</h4>
                    <p className="text-[11px] text-slate-400">Genesis Institute of Technology</p>
                  </div>
                </div>
                <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-amber-400 text-slate-950 uppercase">
                  Live Demo
                </span>
              </div>

              <div className="space-y-4 text-xs">
                <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-slate-400">Batch Assessment Completion</span>
                    <span className="text-amber-400 font-bold">100%</span>
                  </div>
                  <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                    <div className="bg-amber-400 h-full w-full" />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800">
                    <span className="text-[10px] text-slate-400 uppercase font-semibold">Average Score</span>
                    <p className="text-xl font-black text-white mt-1">81.4%</p>
                  </div>
                  <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800">
                    <span className="text-[10px] text-slate-400 uppercase font-semibold">Ready for Placement</span>
                    <p className="text-xl font-black text-emerald-400 mt-1">88.5%</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 6. Footer */}
      <footer className="bg-slate-950 text-slate-400 py-12 border-t border-slate-800 text-xs">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded-lg bg-white p-1 flex items-center justify-center">
              <img src="/logo.png" alt="Genesis Logo" className="w-full h-full object-contain" />
            </div>
            <div>
              <p className="font-bold text-sm text-white">Student Career Intelligence Platform</p>
              <p className="text-[11px] text-slate-500">Genesis Assessment & Career Diagnostic Engine</p>
            </div>
          </div>

          <div className="flex items-center space-x-6 text-xs font-semibold">
            <Link to="/student/login" className="hover:text-amber-400 transition-colors">Student Login</Link>
            <Link to="/tpo/login" className="hover:text-amber-400 transition-colors">College TPO</Link>
            <Link to="/admin/login" className="hover:text-amber-400 transition-colors">Operations Admin</Link>
          </div>

          <p className="text-[11px] text-slate-600">
            © 2026 Genesis Platform. Multi-Tenant Enterprise Edition.
          </p>
        </div>
      </footer>
    </div>
  );
};
