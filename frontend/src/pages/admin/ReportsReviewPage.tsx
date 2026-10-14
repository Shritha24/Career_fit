import React, { useEffect, useState } from 'react';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  FileText,
  CheckCircle2,
  XCircle,
  Eye,
  Download,
  RotateCw,
  Clock,
  Sparkles,
  Building2,
  Filter,
  Loader2,
  FileCheck2,
  AlertCircle,
  CheckSquare,
  Square,
  Archive,
  X,
  User,
  Brain,
  Compass,
  ArrowRight,
  ShieldCheck
} from 'lucide-react';

export const ReportsReviewPage: React.FC = () => {
  const [reports, setReports] = useState<any[]>([]);
  const [colleges, setColleges] = useState<any[]>([]);
  const [selectedCollegeId, setSelectedCollegeId] = useState<number | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [selectedReportIds, setSelectedReportIds] = useState<number[]>([]);
  const [previewStudentId, setPreviewStudentId] = useState<number | null>(null);
  const [previewData, setPreviewData] = useState<any | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [batchActionLoading, setBatchActionLoading] = useState(false);

  useEffect(() => {
    fetchColleges();
  }, []);

  useEffect(() => {
    fetchReports();
  }, [selectedCollegeId, statusFilter]);

  const fetchColleges = async () => {
    try {
      const res = await api.get('/colleges');
      if (res.data.success) {
        setColleges(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch colleges:', err);
    }
  };

  const fetchReports = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (selectedCollegeId) params.college_id = selectedCollegeId;
      if (statusFilter) params.status_filter = statusFilter;

      const res = await api.get('/reports', { params });
      if (res.data.success) {
        setReports(res.data.data.reports || []);
      }
    } catch (err) {
      console.error('Failed to fetch reports:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateStatus = async (reportId: number, newStatus: string) => {
    setActionLoading(reportId);
    try {
      const res = await api.put(`/reports/${reportId}/status`, { status: newStatus });
      if (res.data.success) {
        fetchReports();
      }
    } catch (err) {
      console.error('Failed to update status:', err);
    } finally {
      setActionLoading(null);
    }
  };

  const handleDownloadPDF = async (reportId: number, studentName: string) => {
    try {
      await downloadAuthenticatedFile(
        `/reports/${reportId}/download`,
        `${studentName.replace(/\s+/g, '_')}_Career_Report.pdf`
      );
    } catch (err) {
      alert('Failed to download PDF report. Ensure the report has been synthesized.');
    }
  };

  const handleOpenDiagnosticModal = async (studentId: number) => {
    setPreviewStudentId(studentId);
    setPreviewLoading(true);
    try {
      const res = await api.get(`/reports/student/${studentId}/full-diagnostic`);
      if (res.data.success) {
        setPreviewData(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load diagnostic:', err);
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleToggleSelectAll = () => {
    if (selectedReportIds.length === reports.length) {
      setSelectedReportIds([]);
    } else {
      setSelectedReportIds(reports.map(r => r.id));
    }
  };

  const handleToggleSelectOne = (id: number) => {
    if (selectedReportIds.includes(id)) {
      setSelectedReportIds(selectedReportIds.filter(item => item !== id));
    } else {
      setSelectedReportIds([...selectedReportIds, id]);
    }
  };

  const handleBatchPublish = async () => {
    if (selectedReportIds.length === 0) return;
    setBatchActionLoading(true);
    try {
      for (const repId of selectedReportIds) {
        await api.put(`/reports/${repId}/status`, { status: 'PUBLISHED' });
      }
      setSelectedReportIds([]);
      fetchReports();
    } catch (err) {
      console.error('Batch publish error:', err);
    } finally {
      setBatchActionLoading(false);
    }
  };

  const handleBatchApprove = async () => {
    if (selectedReportIds.length === 0) return;
    setBatchActionLoading(true);
    try {
      for (const repId of selectedReportIds) {
        await api.put(`/reports/${repId}/status`, { status: 'APPROVED' });
      }
      setSelectedReportIds([]);
      fetchReports();
    } catch (err) {
      console.error('Batch approve error:', err);
    } finally {
      setBatchActionLoading(false);
    }
  };

  const handleDownloadSelectedZip = async () => {
    if (selectedReportIds.length === 0) return;
    try {
      await downloadAuthenticatedFile(
        '/reports/download-zip',
        `Batch_Reports_${new Date().toISOString().slice(0, 10)}.zip`,
        'POST',
        { report_ids: selectedReportIds }
      );
    } catch (err) {
      alert('Failed to download ZIP archive.');
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'PUBLISHED':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-black bg-emerald-100 text-emerald-800 border border-emerald-300">
            PUBLISHED
          </span>
        );
      case 'APPROVED':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-black bg-blue-100 text-blue-800 border border-blue-300">
            APPROVED
          </span>
        );
      case 'UNDER_REVIEW':
      case 'REPORT_GENERATED':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-black bg-amber-100 text-amber-900 border border-amber-300">
            UNDER REVIEW
          </span>
        );
      case 'UNPUBLISHED':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-black bg-rose-100 text-rose-800 border border-rose-300">
            UNPUBLISHED
          </span>
        );
      default:
        return <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700">{status}</span>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Operations QA
            </span>
            <span className="text-xs font-semibold text-slate-500">Stage 10, 11 & 12</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">
            Report Review, Approval & Publishing Center
          </h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Audit synthesized 6-page diagnostics, approve institutional quality, and publish to student & TPO portals.
          </p>
        </div>

        <button
          onClick={fetchReports}
          className="px-3.5 py-2 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 border border-slate-300 rounded-xl flex items-center shadow-sm transition-all"
        >
          <RotateCw className="w-3.5 h-3.5 mr-1.5" />
          Refresh Reports
        </button>
      </div>

      {/* Filter & Batch Actions Bar */}
      <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center space-x-2 w-full sm:w-60">
            <Building2 className="w-4 h-4 text-slate-500 shrink-0" />
            <select
              value={selectedCollegeId || ''}
              onChange={(e) => setSelectedCollegeId(e.target.value ? Number(e.target.value) : null)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-800 outline-none focus:border-amber-500"
            >
              <option value="">All Partner Colleges</option>
              {colleges.map((col) => (
                <option key={col.id} value={col.id}>
                  {col.code} — {col.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center space-x-2 w-full sm:w-48">
            <Filter className="w-4 h-4 text-slate-500 shrink-0" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-800 outline-none focus:border-amber-500"
            >
              <option value="">All Statuses</option>
              <option value="UNDER_REVIEW">UNDER REVIEW</option>
              <option value="APPROVED">APPROVED</option>
              <option value="PUBLISHED">PUBLISHED</option>
              <option value="UNPUBLISHED">UNPUBLISHED</option>
            </select>
          </div>
        </div>

        {/* Batch Operations */}
        {selectedReportIds.length > 0 && (
          <div className="flex items-center space-x-2 bg-amber-50 border border-amber-200 p-2 rounded-xl">
            <span className="text-xs font-bold text-amber-900 px-2">
              {selectedReportIds.length} Selected
            </span>
            <button
              onClick={handleBatchApprove}
              disabled={batchActionLoading}
              className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-lg shadow-sm"
            >
              Approve
            </button>
            <button
              onClick={handleBatchPublish}
              disabled={batchActionLoading}
              className="px-3 py-1.5 bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold text-xs rounded-lg shadow-sm"
            >
              Publish
            </button>
            <button
              onClick={handleDownloadSelectedZip}
              className="px-3 py-1.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-lg flex items-center shadow-sm"
            >
              <Archive className="w-3.5 h-3.5 mr-1 text-amber-400" />
              ZIP Export
            </button>
          </div>
        )}
      </div>

      {/* Reports Table */}
      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
          </div>
        ) : reports.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="w-12 h-12 text-slate-300 mx-auto mb-3" />
            <h3 className="text-base font-bold text-slate-900">No Reports Found</h3>
            <p className="text-xs text-slate-500 mt-1">Generated student career reports will appear here for review and publishing.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-black text-slate-600 uppercase tracking-wider">
                  <th className="py-3.5 px-4 w-10 text-center">
                    <button onClick={handleToggleSelectAll} className="text-slate-600 hover:text-slate-900">
                      {selectedReportIds.length === reports.length && reports.length > 0 ? (
                        <CheckSquare className="w-4 h-4 text-amber-600" />
                      ) : (
                        <Square className="w-4 h-4" />
                      )}
                    </button>
                  </th>
                  <th className="py-3.5 px-4">Student & USN</th>
                  <th className="py-3.5 px-4">College</th>
                  <th className="py-3.5 px-4">Version</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Generated Date</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {reports.map((rep) => {
                  const isSelected = selectedReportIds.includes(rep.id);
                  return (
                    <tr key={rep.id} className={`hover:bg-slate-50/80 transition-colors ${isSelected ? 'bg-amber-50/30' : ''}`}>
                      <td className="py-3.5 px-4 text-center">
                        <button onClick={() => handleToggleSelectOne(rep.id)} className="text-slate-500 hover:text-slate-800">
                          {isSelected ? (
                            <CheckSquare className="w-4 h-4 text-amber-600" />
                          ) : (
                            <Square className="w-4 h-4" />
                          )}
                        </button>
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="font-bold text-slate-900">{rep.student_name}</span>
                        <div className="text-[11px] font-mono text-amber-800 font-semibold">{rep.usn} ({rep.student_code})</div>
                      </td>
                      <td className="py-3.5 px-4 text-slate-700 font-medium">{rep.college_name}</td>
                      <td className="py-3.5 px-4 font-mono font-bold text-slate-500">v{rep.report_version}</td>
                      <td className="py-3.5 px-4">{getStatusBadge(rep.status)}</td>
                      <td className="py-3.5 px-4 text-slate-500 text-[11px]">
                        {rep.generated_at ? new Date(rep.generated_at).toLocaleDateString() : 'N/A'}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <div className="inline-flex items-center space-x-1.5">
                          {/* Diagnostic Preview Modal Trigger */}
                          <button
                            onClick={() => handleOpenDiagnosticModal(rep.student_id)}
                            title="Split-Screen Diagnostic Preview"
                            className="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold text-[11px] transition-colors flex items-center"
                          >
                            <Eye className="w-3.5 h-3.5 mr-1 text-amber-600" />
                            Review
                          </button>

                          {/* Download PDF button */}
                          {rep.has_pdf && (
                            <button
                              onClick={() => handleDownloadPDF(rep.id, rep.student_name)}
                              title="Download Official 6-Page PDF"
                              className="p-1.5 rounded-lg bg-amber-100 hover:bg-amber-200 text-amber-900 transition-colors"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </button>
                          )}

                          {/* Status Transitions */}
                          {rep.status !== 'PUBLISHED' ? (
                            <button
                              disabled={actionLoading === rep.id}
                              onClick={() => handleUpdateStatus(rep.id, 'PUBLISHED')}
                              className="px-3 py-1.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-[11px] rounded-lg shadow-sm transition-all"
                            >
                              Publish
                            </button>
                          ) : (
                            <button
                              disabled={actionLoading === rep.id}
                              onClick={() => handleUpdateStatus(rep.id, 'UNPUBLISHED')}
                              className="px-2.5 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-bold text-[11px] rounded-lg transition-all"
                            >
                              Unpublish
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Split Screen Diagnostic Preview Modal */}
      {previewStudentId && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-5xl w-full max-h-[90vh] overflow-hidden flex flex-col shadow-2xl border border-slate-200">
            {/* Modal Header */}
            <div className="p-5 bg-slate-900 text-white flex items-center justify-between border-b border-slate-800">
              <div className="flex items-center space-x-3">
                <div className="p-2 bg-amber-400 text-slate-950 rounded-xl font-bold">
                  <FileText className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-base">
                    Diagnostic Quality Review: {previewData?.student?.name || 'Loading...'}
                  </h3>
                  <p className="text-xs text-slate-400">
                    USN: {previewData?.student?.usn} • {previewData?.student?.college_name}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setPreviewStudentId(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Modal Content */}
            <div className="flex-1 overflow-y-auto p-6 space-y-6">
              {previewLoading ? (
                <div className="flex justify-center py-20">
                  <Loader2 className="w-10 h-10 text-amber-500 animate-spin" />
                </div>
              ) : previewData ? (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  {/* Left: Test Marks Breakdown */}
                  <div className="bg-slate-50 p-4.5 rounded-2xl border border-slate-200">
                    <h4 className="font-black text-xs text-slate-700 uppercase tracking-wider mb-3">
                      1. Core Test Marks
                    </h4>
                    <div className="space-y-3">
                      {previewData.assessment_results?.map((res: any) => (
                        <div key={res.id} className="p-3 bg-white rounded-xl border border-slate-200/80">
                          <div className="flex justify-between items-center mb-1">
                            <span className="font-bold text-xs text-slate-800">{res.assessment_title}</span>
                            <span className="font-black text-xs text-amber-700">{res.percentage}%</span>
                          </div>
                          <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                            <div className="bg-amber-500 h-full" style={{ width: `${res.percentage}%` }} />
                          </div>
                          <p className="text-[10px] text-slate-500 mt-1">
                            Correct: {res.correct_count} • Incorrect: {res.incorrect_count} • Unattempted: {res.unattempted_count}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Middle: 13 Psychometric Traits */}
                  <div className="bg-slate-50 p-4.5 rounded-2xl border border-slate-200">
                    <h4 className="font-black text-xs text-slate-700 uppercase tracking-wider mb-3">
                      2. 13-Trait Behavioral Profile
                    </h4>
                    <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                      {previewData.psychometric_results?.trait_scores &&
                        Object.entries(previewData.psychometric_results.trait_scores).map(([trait, score]: any) => (
                          <div key={trait} className="flex justify-between items-center py-1 border-b border-slate-200/60 text-xs">
                            <span className="font-semibold text-slate-700">{trait}</span>
                            <span className="font-mono font-bold text-slate-900 bg-white px-2 py-0.5 rounded border border-slate-200">
                              {score}/100
                            </span>
                          </div>
                        ))}
                    </div>
                    {previewData.psychometric_results?.behavioural_summary && (
                      <p className="text-[11px] text-slate-600 bg-white p-3 rounded-xl border border-slate-200 mt-3 italic">
                        "{previewData.psychometric_results.behavioural_summary}"
                      </p>
                    )}
                  </div>

                  {/* Right: AI Career Synthesis */}
                  <div className="bg-slate-50 p-4.5 rounded-2xl border border-slate-200">
                    <h4 className="font-black text-xs text-slate-700 uppercase tracking-wider mb-3">
                      3. AI Career Intelligence
                    </h4>
                    <div className="space-y-3">
                      <div>
                        <p className="text-[11px] font-bold text-slate-600">Top Career Domains:</p>
                        {previewData.career_analysis?.primary_career_domains?.map((d: any, i: number) => (
                          <div key={i} className="mt-1.5 p-2 bg-white rounded-lg border border-slate-200 text-xs flex justify-between items-center">
                            <span className="font-bold text-slate-800">{d.domain_name}</span>
                            <span className="text-amber-800 font-black text-[11px]">{d.alignment_score}% Fit</span>
                          </div>
                        ))}
                      </div>

                      <div>
                        <p className="text-[11px] font-bold text-slate-600">Identified Skill Gaps:</p>
                        <div className="mt-1 space-y-1">
                          {previewData.skill_gaps?.technical_gaps?.map((g: any, i: number) => (
                            <div key={i} className="p-2 bg-white rounded-lg border border-slate-200 text-[11px]">
                              <span className="font-bold text-rose-700">[{g.severity}] </span>
                              <span className="text-slate-800 font-medium">{g.skill_or_topic}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              ) : null}
            </div>

            {/* Modal Footer with Previous / Next Controls */}
            <div className="p-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <button
                  disabled={reports.findIndex(r => r.student_id === previewStudentId) <= 0}
                  onClick={() => {
                    const idx = reports.findIndex(r => r.student_id === previewStudentId);
                    if (idx > 0) handleOpenDiagnosticModal(reports[idx - 1].student_id);
                  }}
                  className="px-3.5 py-2 bg-white hover:bg-slate-100 text-slate-800 font-bold text-xs rounded-xl border border-slate-300 disabled:opacity-40"
                >
                  ← Previous Student
                </button>
                <button
                  disabled={reports.findIndex(r => r.student_id === previewStudentId) >= reports.length - 1}
                  onClick={() => {
                    const idx = reports.findIndex(r => r.student_id === previewStudentId);
                    if (idx < reports.length - 1) handleOpenDiagnosticModal(reports[idx + 1].student_id);
                  }}
                  className="px-3.5 py-2 bg-white hover:bg-slate-100 text-slate-800 font-bold text-xs rounded-xl border border-slate-300 disabled:opacity-40"
                >
                  Next Student →
                </button>
              </div>

              <div className="flex items-center space-x-2">
                {previewData?.report?.id && (
                  <button
                    onClick={async () => {
                      await handleUpdateStatus(previewData.report.id, 'APPROVED');
                      const idx = reports.findIndex(r => r.student_id === previewStudentId);
                      if (idx < reports.length - 1) {
                        handleOpenDiagnosticModal(reports[idx + 1].student_id);
                      } else {
                        setPreviewStudentId(null);
                      }
                    }}
                    className="px-4 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-sm"
                  >
                    Approve & Next →
                  </button>
                )}
                <button
                  onClick={() => setPreviewStudentId(null)}
                  className="px-4 py-2 bg-white hover:bg-slate-100 text-slate-700 font-bold text-xs rounded-xl border border-slate-300"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
