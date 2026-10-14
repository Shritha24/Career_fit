import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import {
  Brain,
  Sparkles,
  CheckCircle2,
  Layers,
  ChevronRight,
  Loader2,
  TrendingUp
} from 'lucide-react';
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Tooltip
} from 'recharts';

export const StudentPsychometricPage: React.FC = () => {
  const { user } = useAuth();
  const [questions, setQuestions] = useState<any[]>([]);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [profileResult, setProfileResult] = useState<any | null>(null);

  useEffect(() => {
    fetchData();
  }, [user]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const qRes = await api.get('/psychometric/questions');
      if (qRes.data.success) {
        setQuestions(qRes.data.data);
      }

      if (user?.student_id) {
        const dRes = await api.get(`/students/${user.student_id}/dashboard`);
        if (dRes.data.success && dRes.data.data.psychometric?.trait_scores) {
          setProfileResult(dRes.data.data.psychometric);
        }
      }
    } catch (err) {
      console.error('Failed to load psychometrics:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOption = (qId: number, key: string) => {
    setAnswers((prev) => ({ ...prev, [qId]: key }));
  };

  const handleSubmitPsychometric = async () => {
    if (!user?.student_id) return;
    setSubmitting(true);
    try {
      const payload = {
        student_id: user.student_id,
        answers: Object.entries(answers).map(([qId, key]) => ({
          question_id: Number(qId),
          selected_option_key: key,
        })),
      };

      const res = await api.post('/psychometric/submit', payload);
      if (res.data.success) {
        setProfileResult(res.data.data);
        alert('Psychometric assessment submitted! Your trait profile and AI behavioral interpretation are now updated.');
      }
    } catch (err) {
      alert('Failed to submit psychometric responses.');
    } finally {
      setSubmitting(false);
    }
  };

  const radarData = profileResult?.trait_scores
    ? Object.entries(profileResult.trait_scores).map(([trait, score]) => ({
        trait,
        score: Number(score),
      }))
    : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Psychometrics
            </span>
            <span className="text-xs font-semibold text-slate-500">13-Trait Psychological Model</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Psychometric & Behavioural Profile</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Situational judgement scenarios mapping your strengths across 13 workplace dimensions
          </p>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left: Interactive Radar Chart & Summary */}
          <div className="space-y-6">
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-black text-slate-900">Your 13-Trait Behavioural Radar</h3>
                <Brain className="w-5 h-5 text-amber-700" />
              </div>

              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                    <PolarGrid stroke="#e2e8f0" />
                    <PolarAngleAxis dataKey="trait" tick={{ fill: '#475569', fontSize: 9, fontWeight: 600 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#cbd5e1" tick={false} />
                    <Radar name="My Profile" dataKey="score" stroke="#ca8a04" fill="#eab308" fillOpacity={0.3} />
                    <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px', fontWeight: 600 }} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>

              {profileResult?.summary && (
                <div className="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-700 leading-relaxed">
                  <span className="font-bold text-amber-900 block mb-1">AI Behavioural Synthesis:</span>
                  {profileResult.summary}
                </div>
              )}
            </div>

            {/* Trait breakdown chips */}
            {profileResult?.trait_scores && (
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
                <h4 className="text-xs font-black text-slate-600 uppercase tracking-wider mb-3">Individual Trait Scores</h4>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
                  {Object.entries(profileResult.trait_scores).map(([trait, score]: any) => (
                    <div key={trait} className="p-2.5 bg-slate-50 rounded-xl border border-slate-200 flex justify-between items-center">
                      <span className="text-slate-700 font-semibold truncate">{trait}</span>
                      <span className="font-mono font-bold text-slate-900 ml-1">{score}%</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Right: Situational Judgement Questions */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-6">
            <div>
              <h3 className="text-base font-black text-slate-900">Situational Judgement Scenarios</h3>
              <p className="text-xs text-slate-500 mt-1">Select the response that best reflects your natural workplace approach.</p>
            </div>

            <div className="space-y-6 max-h-[600px] overflow-y-auto pr-2">
              {questions.map((q, idx) => (
                <div key={q.id} className="p-4.5 rounded-xl bg-slate-50 border border-slate-200 space-y-3 text-xs">
                  <div className="p-3 rounded-lg bg-white border border-slate-200 italic text-slate-700">
                    "{q.scenario}"
                  </div>

                  <p className="font-bold text-slate-900">{q.question_text}</p>

                  <div className="space-y-2">
                    {q.options?.map((opt: any) => {
                      const isSelected = answers[q.id] === opt.key;
                      return (
                        <button
                          key={opt.key}
                          onClick={() => handleSelectOption(q.id, opt.key)}
                          className={`w-full p-2.5 rounded-xl border text-left flex items-start space-x-2.5 transition-all ${
                            isSelected
                              ? 'bg-amber-100 border-amber-400 text-slate-950 font-bold'
                              : 'bg-white border-slate-200 text-slate-700 hover:border-slate-300'
                          }`}
                        >
                          <span
                            className={`w-4.5 h-4.5 rounded-full flex items-center justify-center font-black text-[9px] shrink-0 ${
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

            <button
              onClick={handleSubmitPsychometric}
              disabled={submitting || Object.keys(answers).length === 0}
              className="w-full py-3 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 transition-all flex items-center justify-center disabled:opacity-50"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Calculating Trait Profile...
                </>
              ) : (
                'Submit & Recalculate Psychometric Profile'
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
