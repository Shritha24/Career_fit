import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  FileText,
  Download,
  CheckSquare,
  Square,
  ShieldCheck,
  Search,
  FileCheck2,
  Loader2,
  Package,
  Layers
} from 'lucide-react';

import { extractBatchList, BatchItem } from '../../utils/batchUtils';

export const TPOReportsPage: React.FC = () => {
  const { user } = useAuth();
  const [reports, setReports] = useState<any[]>([]);
  const [batches, setBatches] = useState<BatchItem[]>([]);
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingZip, setDownloadingZip] = useState(false);
  const [search, setSearch] = useState('');

  useEffect(() => {
    if (user?.college_id) {
      fetchBatches();
    }
  }, [user]);

  useEffect(() => {
    if (user?.college_id) {
      fetchPublishedReports();
    }
  }, [user, selectedBatchId]);

  const fetchBatches = async () => {
    if (!user?.college_id) return;
    try {
      const res = await api.get(`/colleges/${user.college_id}/batches`);
      if (res.data.success) {
        const batchList = extractBatchList(res.data.data);
        setBatches(batchList);
        if (batchList.length > 0 && selectedBatchId === null) {
          const published = batchList.filter((b: BatchItem) => b.is_published);
          const defaultBatch = published.length > 0 ? published[0] : batchList[0];
          setSelectedBatchId(defaultBatch.id);
        }
      }
    } catch (err) {
      console.error('Failed to fetch batches:', err);
      setBatches([]);
    }
  };

  const fetchPublishedReports = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (selectedBatchId) params.batch_id = selectedBatchId;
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

  const toggleSelectAll = () => {
    if (selectedIds.length === filteredReports.length) {
      setSelectedIds([]);
    } else {
      setSelectedIds(filteredReports.map((r) => r.id));
    }
  };

  const toggleSelect = (id: number) => {
    if (selectedIds.includes(id)) {
      setSelectedIds(selectedIds.filter((item) => item !== id));
    } else {
      setSelectedIds([...selectedIds, id]);
    }
  };

  const handleDownloadSelectedZip = async () => {
    if (selectedIds.length === 0) return;
    setDownloadingZip(true);
    try {
      await downloadAuthenticatedFile(
        '/reports/download-zip',
        `Selected_${selectedIds.length}_Student_Reports.zip`,
        'POST',
        { report_ids: selectedIds }
      );
    } catch (err) {
      alert('Failed to generate ZIP archive for selected reports.');
    } finally {
      setDownloadingZip(false);
    }
  };

  const handleDownloadSinglePDF = async (reportId: number, studentName: string) => {
    try {
      await downloadAuthenticatedFile(
        `/reports/${reportId}/download`,
        `${studentName.replace(/\s+/g, '_')}_Report.pdf`
      );
    } catch (err) {
      alert('Failed to download PDF report.');
    }
  };

  const filteredReports = reports.filter((r) =>
    r.student_name?.toLowerCase().includes(search.toLowerCase()) ||
    r.usn?.toLowerCase().includes(search.toLowerCase()) ||
    r.department?.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Published Reports
            </span>
            <span className="text-xs font-semibold text-slate-500">{user?.college_name}</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Student Career Intelligence Reports</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Download individual publication-grade 6-page PDF diagnostics or multi-select batch ZIP packages
          </p>
        </div>

        {selectedIds.length > 0 && (
          <button
            onClick={handleDownloadSelectedZip}
            disabled={downloadingZip}
            className="px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all disabled:opacity-50"
          >
            {downloadingZip ? (
              <>
                <Loader2 className="w-4 h-4 mr-1.5 animate-spin" />
                Packaging ZIP...
              </>
            ) : (
              <>
                <Package className="w-4 h-4 mr-1.5" />
                Download Selected ZIP ({selectedIds.length})
              </>
            )}
          </button>
        )}
      </div>

      {/* Search and Batch Filter Bar */}
      <div className="p-4 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3 w-full md:w-auto">
          <div className="relative w-full md:w-80">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by student name, USN, department..."
              className="w-full pl-9 pr-4 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 font-medium outline-none focus:border-amber-500"
            />
          </div>

          <div className="flex items-center space-x-2 w-full sm:w-60">
            <Layers className="w-4 h-4 text-slate-500 shrink-0" />
            <select
              value={selectedBatchId || ''}
              onChange={(e) => setSelectedBatchId(e.target.value ? Number(e.target.value) : null)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-800 outline-none focus:border-amber-500"
            >
              <option value="">All Batches</option>
              {batches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_code} — {b.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="text-xs text-slate-500 font-semibold">
          Showing <span className="text-slate-900 font-black">{filteredReports.length}</span> Published Reports
        </div>
      </div>

      {/* Reports Table with Multi-Select Checkboxes */}
      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
          </div>
        ) : filteredReports.length === 0 ? (
          <div className="p-12 text-center text-slate-500 text-xs">No published reports found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-black text-slate-600 uppercase tracking-wider">
                  <th className="py-3.5 px-4 w-10 text-center">
                    <button onClick={toggleSelectAll} className="p-1 text-slate-500 hover:text-slate-800">
                      {selectedIds.length === filteredReports.length && filteredReports.length > 0 ? (
                        <CheckSquare className="w-4 h-4 text-amber-600" />
                      ) : (
                        <Square className="w-4 h-4" />
                      )}
                    </button>
                  </th>
                  <th className="py-3.5 px-4">Student & USN</th>
                  <th className="py-3.5 px-4">Department</th>
                  <th className="py-3.5 px-4">Version</th>
                  <th className="py-3.5 px-4">Published Date</th>
                  <th className="py-3.5 px-4 text-right">Download</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {filteredReports.map((rep) => {
                  const isSelected = selectedIds.includes(rep.id);
                  return (
                    <tr
                      key={rep.id}
                      className={`hover:bg-slate-50/80 transition-colors ${
                        isSelected ? 'bg-amber-50/40' : ''
                      }`}
                    >
                      <td className="py-3.5 px-4 text-center">
                        <button onClick={() => toggleSelect(rep.id)} className="p-1 text-slate-500 hover:text-slate-800">
                          {isSelected ? (
                            <CheckSquare className="w-4 h-4 text-amber-600" />
                          ) : (
                            <Square className="w-4 h-4" />
                          )}
                        </button>
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="font-bold text-slate-900">{rep.student_name}</span>
                        <div className="text-[11px] font-mono text-amber-800 font-bold">{rep.usn}</div>
                      </td>
                      <td className="py-3.5 px-4 text-slate-700 font-medium">{rep.department}</td>
                      <td className="py-3.5 px-4 font-mono font-bold text-slate-500">v{rep.report_version}</td>
                      <td className="py-3.5 px-4 text-slate-500 text-[11px]">
                        {rep.published_at ? new Date(rep.published_at).toLocaleDateString() : 'N/A'}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <button
                          onClick={() => handleDownloadSinglePDF(rep.id, rep.student_name)}
                          className="px-3 py-1.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-[11px] rounded-lg shadow-sm inline-flex items-center transition-all"
                        >
                          <Download className="w-3.5 h-3.5 mr-1 text-amber-400" />
                          PDF (6 Pages)
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
