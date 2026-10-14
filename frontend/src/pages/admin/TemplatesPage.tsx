import React, { useEffect, useState } from 'react';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  FileSpreadsheet,
  Download,
  CheckCircle2,
  HelpCircle,
  FileText,
  Table,
  Layers,
  ArrowDownToLine,
  BookOpen
} from 'lucide-react';

interface TemplateItem {
  id: string;
  category: string;
  name: string;
  description: string;
  template_file_excel?: string;
  template_file_csv?: string;
  sample_file_excel?: string;
  sample_file_csv?: string;
  template_file_json?: string;
  sample_file_json?: string;
  prompt_files?: string[];
  format?: string;
  required_columns?: string[];
}

export const TemplatesPage: React.FC = () => {
  const [templates, setTemplates] = useState<TemplateItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState<string>('ALL');

  useEffect(() => {
    fetchTemplates();
  }, []);

  const fetchTemplates = async () => {
    try {
      const res = await api.get('/admin/templates');
      if (res.data.success) {
        setTemplates(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch templates:', err);
    } finally {
      setLoading(false);
    }
  };

  const downloadFile = async (filename: string) => {
    try {
      await downloadAuthenticatedFile(`/admin/templates/download/${filename}`, filename);
    } catch (err) {
      console.error('Failed to download template:', err);
      alert(`Failed to download template: ${filename}`);
    }
  };

  const categories = ['ALL', ...Array.from(new Set(templates.map(t => t.category)))];

  const filtered = selectedCategory === 'ALL'
    ? templates
    : templates.filter(t => t.category.toLowerCase() === selectedCategory.toLowerCase());

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Template Center
            </span>
            <span className="text-xs font-semibold text-slate-500">Standard Operations Ingestion Formats</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-black text-slate-900 mt-1 tracking-tight">
            Data Ingestion Templates & Samples
          </h1>
          <p className="text-xs md:text-sm text-slate-600 mt-0.5">
            Download pre-formatted blank spreadsheets, schemas, and filled sample files for 100% error-free data operations.
          </p>
        </div>
      </div>

      {/* Category Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => setSelectedCategory(cat)}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              selectedCategory === cat
                ? 'bg-amber-400 text-slate-950 shadow-md shadow-amber-400/20'
                : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-50'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Template Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {filtered.map((item) => (
          <div
            key={item.id}
            className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="px-2.5 py-1 bg-amber-100 text-amber-900 border border-amber-300 rounded-lg text-xs font-bold uppercase tracking-wider">
                  {item.category}
                </span>
                <span className="text-xs text-slate-500 font-medium">
                  {item.format ? `${item.format} format` : '.xlsx, .csv, .json supported'}
                </span>
              </div>

              <h3 className="text-base font-black text-slate-900">{item.name}</h3>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">{item.description}</p>

              {item.required_columns && item.required_columns.length > 0 && (
                <div className="mt-4 bg-slate-50 p-3 rounded-xl border border-slate-200">
                  <p className="text-[11px] font-bold text-slate-700 uppercase tracking-wider mb-1.5 flex items-center">
                    <Table className="w-3.5 h-3.5 mr-1 text-amber-500" />
                    {item.format === 'JSON' ? 'Root JSON Fields / Keys:' : 'Required Column Headers:'}
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {item.required_columns.map((col) => (
                      <span
                        key={col}
                        className="px-2 py-0.5 bg-white border border-slate-300 text-slate-800 rounded font-mono text-[11px] font-bold"
                      >
                        {col}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Download Buttons */}
            <div className="mt-6 pt-4 border-t border-slate-100">
              {item.template_file_excel && item.sample_file_excel && (
                <div className="grid grid-cols-2 gap-2 mb-2">
                  <button
                    onClick={() => downloadFile(item.template_file_excel!)}
                    className="px-3 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-sm flex items-center justify-center transition-colors"
                  >
                    <Download className="w-3.5 h-3.5 mr-1.5" />
                    Blank (.xlsx)
                  </button>
                  <button
                    onClick={() => downloadFile(item.sample_file_excel!)}
                    className="px-3 py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl shadow-sm flex items-center justify-center transition-colors"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5 mr-1.5 text-amber-400" />
                    Sample (.xlsx)
                  </button>
                </div>
              )}

              {item.template_file_csv && item.sample_file_csv && (
                <div className="grid grid-cols-2 gap-2">
                  <button
                    onClick={() => downloadFile(item.template_file_csv!)}
                    className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-[11px] rounded-lg flex items-center justify-center transition-colors"
                  >
                    <ArrowDownToLine className="w-3 h-3 mr-1" />
                    Blank (.csv)
                  </button>
                  <button
                    onClick={() => downloadFile(item.sample_file_csv!)}
                    className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-[11px] rounded-lg flex items-center justify-center transition-colors"
                  >
                    <BookOpen className="w-3 h-3 mr-1" />
                    Sample (.csv)
                  </button>
                </div>
              )}

              {item.template_file_json && item.sample_file_json && (
                <div className="grid grid-cols-2 gap-2">
                  <button
                    onClick={() => downloadFile(item.template_file_json!)}
                    className="px-3 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-sm flex items-center justify-center transition-colors"
                  >
                    <Download className="w-3.5 h-3.5 mr-1.5" />
                    Schema / Blank (.json)
                  </button>
                  <button
                    onClick={() => downloadFile(item.sample_file_json!)}
                    className="px-3 py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl shadow-sm flex items-center justify-center transition-colors"
                  >
                    <FileText className="w-3.5 h-3.5 mr-1.5 text-amber-400" />
                    Sample Payload (.json)
                  </button>
                </div>
              )}

              {item.prompt_files && item.prompt_files.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {item.prompt_files.map((pfile) => (
                    <button
                      key={pfile}
                      onClick={() => downloadFile(pfile)}
                      className="px-2.5 py-1 bg-slate-100 hover:bg-amber-100 border border-slate-200 hover:border-amber-300 text-slate-800 font-mono text-[11px] rounded flex items-center transition-colors"
                    >
                      <Download className="w-3 h-3 mr-1 text-amber-600" />
                      {pfile}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
