import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  FileText,
  Download,
  CheckCircle2,
  Clock,
  ShieldCheck,
  Award,
  Layers,
  FileCheck2,
  Loader2
} from 'lucide-react';

export const StudentReportsPage: React.FC = () => {
  const { user } = useAuth();
  const [reportInfo, setReportInfo] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (user?.student_id) {
      fetchReport();
    }
  }, [user]);

  const fetchReport = async () => {
    try {
      const res = await api.get('/reports');
      if (res.data.success && res.data.data.reports?.length > 0) {
        setReportInfo(res.data.data.reports[0]);
      }
    } catch (err) {
      console.error('Failed to load student report:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadPDF = async () => {
    if (!reportInfo?.id) return;
    setDownloading(true);
    try {
      await downloadAuthenticatedFile(
        `/reports/${reportInfo.id}/download`,
        `${user?.full_name?.replace(/\s+/g, '_') || 'Student'}_Official_Career_Report.pdf`
      );
    } catch (err) {
      alert('Unable to download report. It may not be officially published yet.');
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Official Document
            </span>
            <span className="text-xs font-semibold text-slate-500">Certified Diagnostic Report</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Official Student Career Report</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Certified 6-page comprehensive diagnostic career and psychometric intelligence report
          </p>
        </div>

        {reportInfo && (
          <button
            onClick={handleDownloadPDF}
            disabled={downloading}
            className="px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all disabled:opacity-50"
          >
            {downloading ? (
              <>
                <Loader2 className="w-4 h-4 mr-1.5 animate-spin" />
                Downloading PDF...
              </>
            ) : (
              <>
                <Download className="w-4 h-4 mr-1.5" />
                Download Official PDF Report
              </>
            )}
          </button>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
        </div>
      ) : reportInfo ? (
        <div className="space-y-6">
          {/* Status Card */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 rounded-2xl bg-emerald-100 text-emerald-800 flex items-center justify-center shrink-0">
                <FileCheck2 className="w-6 h-6 text-emerald-700" />
              </div>
              <div>
                <div className="flex items-center space-x-2">
                  <h3 className="font-bold text-base text-slate-900">Report Status: {reportInfo.status}</h3>
                  <span className="px-2.5 py-0.5 rounded text-[10px] font-black bg-emerald-100 text-emerald-800 border border-emerald-300 uppercase">
                    CERTIFIED v{reportInfo.report_version}
                  </span>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  Published: {reportInfo.published_at ? new Date(reportInfo.published_at).toLocaleDateString() : 'Active'} • Access: Private to your student record
                </p>
              </div>
            </div>

            <button
              onClick={handleDownloadPDF}
              className="px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl shadow-sm transition-all flex items-center justify-center shrink-0"
            >
              <Download className="w-3.5 h-3.5 mr-1.5 text-amber-400" />
              Download Document (6 Pages)
            </button>
          </div>

          {/* 6-Page Breakdown Overview */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <h3 className="text-sm font-black text-slate-900">Diagnostic Report Structure & Content Outline</h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
              {[
                { page: 'Page 1', title: 'Executive Profile & Overview', desc: 'Readiness tier, candidate scores snapshot, and academic standing note.' },
                { page: 'Page 2', title: 'Academic & Topic Diagnostics', desc: 'Granular topic accuracy grids across Technical, Verbal, and Aptitude.' },
                { page: 'Page 3', title: 'Psychometric Behavioural Radar', desc: '13-point trait mapping, dominant collaboration habits, and stress patterns.' },
                { page: 'Page 4', title: 'Cross-Domain Skill Gap Matrix', desc: 'Severity-ranked skill deficits with actionable curriculum bridge remedies.' },
                { page: 'Page 5', title: 'Career Intelligence Alignment', desc: 'Primary career domains, target job roles, fit levels, and 5-year trajectory.' },
                { page: 'Page 6', title: 'Phased Execution Roadmap', desc: '30, 90, and 180-day milestone deliverables, certs, and capstone projects.' },
              ].map((p, i) => (
                <div key={i} className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex flex-col justify-between">
                  <div>
                    <span className="text-[10px] font-black text-amber-800 font-mono uppercase">{p.page}</span>
                    <h4 className="font-bold text-slate-900 mt-1 mb-1.5">{p.title}</h4>
                    <p className="text-slate-600 text-[11px] leading-relaxed">{p.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="p-16 rounded-2xl bg-white border border-slate-200 shadow-sm text-center space-y-3">
          <Clock className="w-12 h-12 text-slate-300 mx-auto" />
          <h3 className="text-base font-bold text-slate-900">Report Generation In Progress</h3>
          <p className="text-xs text-slate-500">
            Your career diagnostics are being processed by Operations and will be available for download once officially published.
          </p>
        </div>
      )}
    </div>
  );
};
