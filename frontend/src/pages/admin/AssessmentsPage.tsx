import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import {
  FileCheck,
  Plus,
  Clock,
  Award,
  Layers,
  HelpCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Loader2
} from 'lucide-react';

export const AssessmentsPage: React.FC = () => {
  const [assessments, setAssessments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedAssessment, setSelectedAssessment] = useState<any | null>(null);
  const [loadingDetails, setLoadingDetails] = useState(false);

  useEffect(() => {
    fetchAssessments();
  }, []);

  const fetchAssessments = async () => {
    try {
      const res = await api.get('/assessments');
      if (res.data.success) {
        setAssessments(res.data.data);
        if (res.data.data.length > 0) {
          fetchDetails(res.data.data[0].id);
        }
      }
    } catch (err) {
      console.error('Failed to fetch assessments:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchDetails = async (id: number) => {
    setLoadingDetails(true);
    try {
      const res = await api.get(`/assessments/${id}`);
      if (res.data.success) {
        setSelectedAssessment(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch assessment details:', err);
    } finally {
      setLoadingDetails(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Stage 4 & 5
            </span>
            <span className="text-xs font-semibold text-slate-500">Evaluation Core Bank</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Objective Assessments Bank</h1>
          <p className="text-xs text-slate-600 mt-0.5">Technical, Verbal & Aptitude evaluation modules with deterministic scoring</p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-bold px-3.5 py-2 rounded-xl bg-emerald-50 text-emerald-800 border border-emerald-200 shadow-sm">
          <CheckCircle2 className="w-4 h-4 mr-1 text-emerald-600" />
          Deterministic Rule-Based Grading Active
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Assessment List */}
        <div className="space-y-4">
          <h3 className="text-xs font-black text-slate-600 uppercase tracking-wider">Available Modules</h3>
          {loading ? (
            <div className="flex justify-center py-8">
              <Loader2 className="w-6 h-6 text-amber-500 animate-spin" />
            </div>
          ) : (
            assessments.map((a) => (
              <div
                key={a.id}
                onClick={() => fetchDetails(a.id)}
                className={`p-5 rounded-2xl border cursor-pointer transition-all ${
                  selectedAssessment?.id === a.id
                    ? 'bg-amber-50/60 border-amber-300 shadow-md ring-2 ring-amber-400/20'
                    : 'bg-white border-slate-200 shadow-sm hover:border-slate-300'
                }`}
              >
                <div className="flex items-center justify-between">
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

                <h4 className="text-sm font-black text-slate-900 mt-3">{a.title}</h4>
                <p className="text-xs text-slate-500 mt-1 line-clamp-2">{a.description}</p>

                <div className="mt-4 pt-3 border-t border-slate-100 flex justify-between text-xs text-slate-500 font-medium">
                  <span>{a.question_count} Questions</span>
                  <span className="font-bold text-amber-800">{a.total_marks} Marks Total</span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Selected Assessment Details & Questions */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
          {loadingDetails ? (
            <div className="flex justify-center py-16">
              <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
            </div>
          ) : selectedAssessment ? (
            <div className="space-y-6">
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-bold text-amber-800">
                    MODULE ID: #{selectedAssessment.id}
                  </span>
                  <span className="text-xs font-semibold text-slate-600">
                    Total Marks: <span className="font-black text-slate-900">{selectedAssessment.total_marks}</span>
                  </span>
                </div>
                <h2 className="text-xl font-black text-slate-900 mt-1">{selectedAssessment.title}</h2>
                <p className="text-xs text-slate-600 mt-1">{selectedAssessment.description}</p>
              </div>

              <div className="border-t border-slate-100 pt-4">
                <h3 className="text-xs font-black text-slate-700 uppercase tracking-wider mb-4">
                  Question Bank ({selectedAssessment.questions?.length || 0} Questions)
                </h3>

                <div className="space-y-4 max-h-[550px] overflow-y-auto pr-2">
                  {selectedAssessment.questions?.map((q: any, idx: number) => (
                    <div key={q.id} className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                      <div className="flex items-center justify-between mb-2">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-white border border-slate-200 text-slate-700">
                          Q{idx + 1} • {q.section} ({q.topic})
                        </span>
                        <span className="font-mono font-bold text-[11px] text-amber-800">{q.marks} Marks</span>
                      </div>

                      <p className="font-bold text-slate-800 mb-3">{q.question_text}</p>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-3">
                        {q.options?.map((opt: any) => (
                          <div
                            key={opt.key}
                            className={`p-2.5 rounded-lg border text-xs flex items-start space-x-2 ${
                              opt.key === q.correct_answer
                                ? 'bg-emerald-50 border-emerald-300 text-emerald-900 font-bold'
                                : 'bg-white border-slate-200 text-slate-700'
                            }`}
                          >
                            <span className="font-mono font-bold uppercase">{opt.key}.</span>
                            <span>{opt.text}</span>
                          </div>
                        ))}
                      </div>

                      {q.correct_answer && (
                        <div className="pt-2 border-t border-slate-200/80 flex justify-between text-[11px] text-slate-600">
                          <span>Correct Key: <strong className="text-emerald-700 font-mono font-black">{q.correct_answer}</strong></span>
                          {q.explanation && <span className="italic truncate max-w-xs">{q.explanation}</span>}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-16 text-slate-400 text-xs">Select an assessment module to view questions.</div>
          )}
        </div>
      </div>
    </div>
  );
};
