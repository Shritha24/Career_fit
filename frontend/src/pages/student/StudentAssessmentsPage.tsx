import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import {
  FileCheck,
  CheckCircle2,
  Clock,
  Award,
  Layers,
  ChevronRight,
  AlertCircle,
  Loader2
} from 'lucide-react';

export const StudentAssessmentsPage: React.FC = () => {
  const { user } = useAuth();
  const [assessments, setAssessments] = useState<any[]>([]);
  const [activeTest, setActiveTest] = useState<any | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [submitting, setSubmitting] = useState(false);
  const [testResult, setTestResult] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAssessments();
  }, []);

  const fetchAssessments = async () => {
    try {
      const res = await api.get('/assessments');
      if (res.data.success) {
        setAssessments(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch assessments:', err);
    } finally {
      setLoading(false);
    }
  };

  const startTest = async (id: number) => {
    setLoading(true);
    setTestResult(null);
    try {
      const res = await api.get(`/assessments/${id}`);
      if (res.data.success) {
        setActiveTest(res.data.data);
        setAnswers({});
      }
    } catch (err) {
      alert('Failed to load assessment questions');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectAnswer = (questionId: number, optionKey: string) => {
    setAnswers((prev) => ({ ...prev, [questionId]: optionKey }));
  };

  const handleSubmitTest = async () => {
    if (!activeTest || !user?.student_id) return;
    setSubmitting(true);
    try {
      const payload = {
        assessment_id: activeTest.id,
        student_id: user.student_id,
        answers: Object.entries(answers).map(([qId, ans]) => ({
          question_id: Number(qId),
          selected_answer: ans,
        })),
      };

      const res = await api.post('/assessments/submit', payload);
      if (res.data.success) {
        setTestResult(res.data.data);
        setActiveTest(null);
      }
    } catch (err) {
      alert('Failed to submit assessment.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Assessment Center
            </span>
            <span className="text-xs font-semibold text-slate-500">Academic & Core Evaluation</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Academic & Aptitude Assessments</h1>
          <p className="text-xs text-slate-600 mt-0.5">Take structured evaluation tests or review your topic diagnostic score</p>
        </div>
      </div>

      {testResult && (
        <div className="p-6 rounded-2xl bg-white border border-emerald-300 shadow-sm space-y-4">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-100 text-emerald-800 flex items-center justify-center">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-base font-black text-slate-900">Assessment Submitted & Scored Deterministically</h3>
              <p className="text-xs text-slate-500">Exact score calculated mathematically with zero AI hallucination.</p>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-2">
            <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 text-center">
              <span className="text-[10px] uppercase font-bold text-slate-500">Score</span>
              <div className="text-xl font-black text-amber-800 mt-1">{testResult.score} / {testResult.max_score}</div>
            </div>
            <div className="p-3.5 bg-emerald-50 rounded-xl border border-emerald-200 text-center">
              <span className="text-[10px] uppercase font-bold text-emerald-800">Percentage</span>
              <div className="text-xl font-black text-emerald-700 mt-1">{testResult.percentage}%</div>
            </div>
            <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 text-center">
              <span className="text-[10px] uppercase font-bold text-slate-500">Correct Answers</span>
              <div className="text-xl font-black text-slate-900 mt-1">{testResult.correct_count}</div>
            </div>
            <div className="p-3.5 bg-rose-50 rounded-xl border border-rose-200 text-center">
              <span className="text-[10px] uppercase font-bold text-rose-800">Incorrect</span>
              <div className="text-xl font-black text-rose-700 mt-1">{testResult.incorrect_count}</div>
            </div>
          </div>
        </div>
      )}

      {!activeTest ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {assessments.map((a) => (
            <div key={a.id} className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between hover:shadow-md transition-shadow">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span
                    className={`px-2.5 py-0.5 rounded text-[10px] font-black uppercase tracking-wider ${
                      a.category === 'Technical'
                        ? 'bg-blue-100 text-blue-800 border border-blue-200'
                        : a.category === 'Verbal'
                        ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                        : 'bg-amber-100 text-amber-900 border border-amber-200'
                    }`}
                  >
                    {a.category}
                  </span>
                  <span className="text-xs text-slate-500 font-medium flex items-center">
                    <Clock className="w-3.5 h-3.5 mr-1 text-slate-400" />
                    {a.duration_minutes} mins
                  </span>
                </div>

                <h3 className="text-base font-black text-slate-900 mb-2">{a.title}</h3>
                <p className="text-xs text-slate-500 leading-relaxed mb-6">{a.description}</p>
              </div>

              <button
                onClick={() => startTest(a.id)}
                className="w-full py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 transition-all flex items-center justify-center"
              >
                <span>Take Assessment</span>
                <ChevronRight className="w-4 h-4 ml-1" />
              </button>
            </div>
          ))}
        </div>
      ) : (
        /* Active Test View */
        <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-6">
          <div className="flex items-center justify-between pb-4 border-b border-slate-200">
            <div>
              <h2 className="text-xl font-black text-slate-900">{activeTest.title}</h2>
              <p className="text-xs text-slate-500">{activeTest.questions?.length} Questions • {activeTest.duration_minutes} Minutes</p>
            </div>
            <button
              onClick={() => setActiveTest(null)}
              className="text-xs font-bold text-slate-500 hover:text-slate-900"
            >
              Cancel & Exit
            </button>
          </div>

          <div className="space-y-6">
            {activeTest.questions?.map((q: any, idx: number) => (
              <div key={q.id} className="p-5 rounded-2xl bg-slate-50 border border-slate-200 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-amber-800 font-mono">
                    Question {idx + 1} of {activeTest.questions.length} ({q.section})
                  </span>
                  <span className="text-[11px] text-slate-500 font-mono font-bold">{q.marks} Marks</span>
                </div>

                <p className="text-sm font-bold text-slate-900">{q.question_text}</p>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
                  {q.options?.map((opt: any) => {
                    const isSelected = answers[q.id] === opt.key;
                    return (
                      <button
                        key={opt.key}
                        onClick={() => handleSelectAnswer(q.id, opt.key)}
                        className={`p-3 rounded-xl border text-left text-xs transition-all flex items-start space-x-2.5 ${
                          isSelected
                            ? 'bg-amber-100 border-amber-400 text-slate-950 font-bold shadow-xs'
                            : 'bg-white border-slate-200 text-slate-700 hover:border-slate-300'
                        }`}
                      >
                        <span
                          className={`w-5 h-5 rounded-full flex items-center justify-center font-black shrink-0 text-[10px] ${
                            isSelected ? 'bg-amber-500 text-slate-950' : 'bg-slate-100 text-slate-600'
                          }`}
                        >
                          {opt.key}
                        </span>
                        <span className="mt-0.5">{opt.text}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          <div className="flex justify-end pt-4 border-t border-slate-200">
            <button
              onClick={handleSubmitTest}
              disabled={submitting}
              className="px-6 py-3 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 transition-all flex items-center disabled:opacity-50"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Calculating Deterministic Score...
                </>
              ) : (
                'Submit Assessment & View Results'
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
