import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import { ShieldAlert, RotateCw, Clock, User, Globe, Loader2 } from 'lucide-react';

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLogs();
  }, []);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const res = await api.get('/admin/audit-logs');
      if (res.data.success) {
        setLogs(res.data.data.logs || []);
      }
    } catch (err) {
      console.error('Failed to fetch audit logs:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Governance
            </span>
            <span className="text-xs font-semibold text-slate-500">Security & Compliance Log</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Platform Audit Trail</h1>
          <p className="text-xs text-slate-600 mt-0.5">Immutable transactional record of system actions, logins, and report downloads</p>
        </div>

        <button
          onClick={fetchLogs}
          className="px-4 py-2 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 border border-slate-300 rounded-xl flex items-center shadow-sm transition-all"
        >
          <RotateCw className="w-3.5 h-3.5 mr-1.5" />
          Refresh Trail
        </button>
      </div>

      {/* Audit Log Table */}
      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
          </div>
        ) : logs.length === 0 ? (
          <div className="p-12 text-center text-slate-500 text-xs">No audit logs recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-black text-slate-600 uppercase tracking-wider">
                  <th className="py-3.5 px-4">Timestamp</th>
                  <th className="py-3.5 px-4">Action</th>
                  <th className="py-3.5 px-4">Role & User</th>
                  <th className="py-3.5 px-4">Resource</th>
                  <th className="py-3.5 px-4 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3.5 px-4 text-slate-500 font-mono text-[11px]">
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="px-2.5 py-0.5 rounded text-[10px] font-black font-mono bg-amber-100 text-amber-900 border border-amber-300">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="font-bold text-slate-900 uppercase text-[11px]">{log.role || 'SYSTEM'}</span>
                      {log.user_id && <span className="text-slate-400 text-[10px] ml-1">#{log.user_id}</span>}
                    </td>
                    <td className="py-3.5 px-4 text-slate-700 font-medium">
                      {log.resource} {log.resource_id && <span className="font-mono text-slate-400">({log.resource_id})</span>}
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono text-[11px] text-slate-500 truncate max-w-xs">
                      {JSON.stringify(log.details || {})}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
