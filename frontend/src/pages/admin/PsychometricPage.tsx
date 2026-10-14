import React, { useEffect, useState, useRef } from 'react';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  Brain, FileSpreadsheet, Upload, CheckCircle2, AlertTriangle, XCircle,
  Download, ArrowRight, RefreshCw, Shield, AlertCircle, Building2,
  Users, ChevronDown, Check, Info, FileText, ArrowUpDown, Copy
} from 'lucide-react';

interface College {
  id: number;
  code: string;
  name: string;
}

interface Batch {
  id: number;
  name: string;
  college_id: number;
  status: string;
  total_students?: number;
}

interface ValidationRow {
  row_number: number;
  usn: string;
  student_name: string;
  reason?: string;
  trait_scores?: Record<string, number>;
}

interface ValidationData {
  batch_id: number;
  batch_name: string;
  college_name: string;
  sheet_names: string[];
  detected_columns: string[];
  mapped_columns: Record<string, string>;
  missing_columns: string[];
  total_rows: number;
  valid_count: number;
  invalid_count: number;
  duplicate_count: number;
  unmatched_count: number;
  missing_usn_count: number;
  existing_count: number;
  error?: string;
  valid_rows: ValidationRow[];
  invalid_rows: ValidationRow[];
  valid_samples: ValidationRow[];
  invalid_samples: ValidationRow[];
  preview_rows: Record<string, any>[];
}

const CANONICAL_TRAITS = [
  'Communication', 'Leadership', 'Teamwork', 'Problem Solving',
  'Analytical Thinking', 'Decision Making', 'Adaptability', 'Creativity',
  'Time Management', 'Learning Orientation', 'Risk Orientation',
  'Work Style', 'Workplace Behaviour'
];

export const PsychometricPage: React.FC = () => {
  // Navigation / Steps
  const [colleges, setColleges] = useState<College[]>([]);
  const [batches, setBatches] = useState<Batch[]>([]);
  const [selectedCollegeId, setSelectedCollegeId] = useState<string>('');
  const [selectedBatchId, setSelectedBatchId] = useState<string>('');
  
  // File upload & preview
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [analyzing, setAnalyzing] = useState<boolean>(false);
  const [validationData, setValidationData] = useState<ValidationData | null>(null);
  const [columnMapping, setColumnMapping] = useState<Record<string, string>>({});
  
  // Execution
  const [replaceExisting, setReplaceExisting] = useState<boolean>(false);
  const [importing, setImporting] = useState<boolean>(false);
  const [importSuccess, setImportSuccess] = useState<any | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  
  // Raw conversion accordion
  const [showRawHelper, setShowRawHelper] = useState<boolean>(false);
  const [promptCopied, setPromptCopied] = useState<boolean>(false);

  const transformationPromptText = `You are a psychometric assessment conversion specialist for the Genesis Career Intelligence Platform.
Transform the provided raw Google Form student questionnaire responses into the canonical 13 psychometric trait matrix.

Required Output Columns (CSV Format):
USN,Student Name,Communication,Leadership,Teamwork,Problem Solving,Analytical Thinking,Decision Making,Adaptability,Creativity,Time Management,Learning Orientation,Risk Orientation,Work Style,Workplace Behaviour

Scoring Conversion Rules:
1. Normalize all trait scores strictly to the 0–100 scale based on questionnaire items.
2. If Likert scale (1-5) was used: 1=20, 2=40, 3=60, 4=80, 5=100.
3. If situational multiple choice questions (A, B, C, D) were used without pre-computed numbers, evaluate each response against standard organizational competency benchmarks.
4. Ground every student row strictly in their actual recorded responses. Do NOT fabricate USNs, names, or scores.
5. Return strictly valid CSV formatted text ready to save as .csv and upload to Genesis.`;

  const handleCopyPrompt = () => {
    navigator.clipboard.writeText(transformationPromptText);
    setPromptCopied(true);
    setTimeout(() => setPromptCopied(false), 3000);
  };

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Load Colleges
  useEffect(() => {
    fetchColleges();
  }, []);

  const fetchColleges = async () => {
    try {
      const res = await api.get('/colleges');
      if (res.data.success) {
        setColleges(res.data.data || []);
      }
    } catch (err) {
      console.error('Failed to fetch colleges:', err);
    }
  };

  // Load Batches when College changes
  useEffect(() => {
    if (!selectedCollegeId) {
      setBatches([]);
      setSelectedBatchId('');
      return;
    }
    fetchBatches(Number(selectedCollegeId));
  }, [selectedCollegeId]);

  const fetchBatches = async (collegeId: number) => {
    try {
      const res = await api.get(`/colleges/${collegeId}/batches`);
      if (res.data.success) {
        setBatches(res.data.data || []);
      }
    } catch (err) {
      console.error('Failed to fetch batches:', err);
    }
  };

  // Template Downloads
  const handleDownloadTemplate = async (format: 'xlsx' | 'csv') => {
    try {
      const filename = `Psychometric_Responses_Standard_Template.${format}`;
      await downloadAuthenticatedFile(`/psychometric/template?format=${format}`, filename);
    } catch (err) {
      console.error('Template download error:', err);
      alert('Failed to download template. Please check your network connection.');
    }
  };

  // File Selection
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      setValidationData(null);
      setImportSuccess(null);
      setImportError(null);
      setReplaceExisting(false);
      // Trigger preview automatically if batch is selected
      if (selectedBatchId) {
        runPreview(file, Number(selectedBatchId));
      }
    }
  };

  // Run Preview Validation
  const runPreview = async (file: File, batchId: number, customMapping?: Record<string, string>) => {
    setAnalyzing(true);
    setImportError(null);
    try {
      const formData = new FormData();
      formData.append('batch_id', batchId.toString());
      formData.append('file', file);
      if (customMapping) {
        formData.append('column_mapping', JSON.stringify(customMapping));
      }

      const res = await api.post('/psychometric/preview-import', formData);
      if (res.data.success) {
        setValidationData(res.data.data);
        if (res.data.data.mapped_columns) {
          setColumnMapping(res.data.data.mapped_columns);
        }
      }
    } catch (err: any) {
      console.error('Preview error:', err);
      const detail = err.response?.data?.detail || err.message || 'Failed to preview file.';
      setImportError(detail);
    } finally {
      setAnalyzing(false);
    }
  };

  // Export Rejected Rows CSV
  const handleExportRejected = async () => {
    if (!selectedFile || !selectedBatchId) return;
    try {
      const formData = new FormData();
      formData.append('batch_id', selectedBatchId);
      formData.append('file', selectedFile);
      if (columnMapping) {
        formData.append('column_mapping', JSON.stringify(columnMapping));
      }

      await downloadAuthenticatedFile(
        '/psychometric/export-rejected',
        `Rejected_Psychometric_Rows_Batch_${selectedBatchId}.csv`,
        'POST',
        formData
      );
    } catch (err) {
      console.error('Failed to export rejected rows:', err);
      alert('Failed to export rejected rows.');
    }
  };

  // Execute Import
  const handleExecuteImport = async () => {
    if (!selectedFile || !selectedBatchId || !validationData) return;
    if (validationData.valid_count === 0) {
      alert('Cannot import file with 0 valid records.');
      return;
    }
    if (validationData.existing_count > 0 && !replaceExisting) {
      alert('Please check the confirmation box to overwrite existing psychometric records.');
      return;
    }

    setImporting(true);
    setImportError(null);
    try {
      const formData = new FormData();
      formData.append('batch_id', selectedBatchId);
      formData.append('file', selectedFile);
      formData.append('replace_existing', replaceExisting ? 'true' : 'false');
      if (columnMapping) {
        formData.append('column_mapping', JSON.stringify(columnMapping));
      }

      const res = await api.post('/psychometric/execute-import', formData);
      if (res.data.success) {
        setImportSuccess(res.data.data);
        // Refresh validation stats after import
        runPreview(selectedFile, Number(selectedBatchId));
      }
    } catch (err: any) {
      console.error('Execute import error:', err);
      const detail = err.response?.data?.detail || err.message || 'Failed to execute import.';
      setImportError(detail);
    } finally {
      setImporting(false);
    }
  };

  const selectedBatch = batches.find(b => b.id.toString() === selectedBatchId);

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Admin Operations
            </span>
            <span className="text-xs font-semibold text-slate-500">Post-Exam Pipeline</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">
            Psychometric Response Import Wizard
          </h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Validate and import 13-trait workplace behavioural dimensions directly into assessment batches with strict identity isolation
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-bold px-3.5 py-2 rounded-xl bg-slate-900 text-white border border-slate-800 shadow-sm">
          <Brain className="w-4 h-4 mr-1 text-amber-400" />
          13 Standardized Behavioural Dimensions
        </div>
      </div>

      {/* 6-Step Workflow Container */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left Column: Configuration & Upload (Steps 1, 2, 3) */}
        <div className="space-y-6 lg:col-span-1">
          
          {/* STEP 1: Select College & Batch */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center space-x-2">
              <span className="w-6 h-6 rounded-full bg-slate-900 text-amber-400 text-xs font-black flex items-center justify-center">1</span>
              <h2 className="text-sm font-black text-slate-900 uppercase tracking-wider">Target Scope</h2>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1">Select College</label>
              <select
                value={selectedCollegeId}
                onChange={(e) => setSelectedCollegeId(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
              >
                <option value="">-- Choose College --</option>
                {colleges.map((c) => (
                  <option key={c.id} value={c.id}>{c.name} ({c.code})</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1">Select Assessment Batch</label>
              <select
                value={selectedBatchId}
                onChange={(e) => {
                  setSelectedBatchId(e.target.value);
                  if (selectedFile && e.target.value) {
                    runPreview(selectedFile, Number(e.target.value));
                  }
                }}
                disabled={!selectedCollegeId || batches.length === 0}
                className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500 disabled:opacity-50"
              >
                <option value="">-- Choose Batch --</option>
                {batches.map((b) => (
                  <option key={b.id} value={b.id}>
                    Batch {b.id}: {b.name} ({b.status})
                  </option>
                ))}
              </select>
              {selectedCollegeId && batches.length === 0 && (
                <p className="text-[11px] text-amber-600 mt-1 font-medium">No assessment batches found for this college.</p>
              )}
            </div>

            {selectedBatch && (
              <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs space-y-1">
                <p className="font-bold text-amber-950">Active Batch Scope:</p>
                <p className="text-amber-800">Batch #{selectedBatch.id} — {selectedBatch.name}</p>
                <p className="text-[10px] text-amber-700">Strict isolation active: imports only affect enrolled students in this batch.</p>
              </div>
            )}
          </div>

          {/* STEP 2: Standard Template Download */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center space-x-2">
              <span className="w-6 h-6 rounded-full bg-slate-900 text-amber-400 text-xs font-black flex items-center justify-center">2</span>
              <h2 className="text-sm font-black text-slate-900 uppercase tracking-wider">Download Template</h2>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Use our certified standard 15-column format with USN, Student Name, and the 13 required trait dimensions (0–100 scale).
            </p>

            <div className="grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={() => handleDownloadTemplate('xlsx')}
                className="px-3 py-2.5 bg-slate-900 hover:bg-slate-800 text-amber-400 border border-slate-800 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 shadow-sm transition-all"
              >
                <FileSpreadsheet className="w-3.5 h-3.5 text-amber-400" />
                <span>Excel (.xlsx)</span>
              </button>
              <button
                type="button"
                onClick={() => handleDownloadTemplate('csv')}
                className="px-3 py-2.5 bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 shadow-xs transition-all"
              >
                <FileText className="w-3.5 h-3.5 text-slate-600" />
                <span>CSV Template</span>
              </button>
            </div>

            {/* Trait list tag preview */}
            <div className="pt-2">
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block mb-2">13 Trait Columns:</span>
              <div className="flex flex-wrap gap-1.5 max-h-28 overflow-y-auto pr-1">
                {CANONICAL_TRAITS.map((t, idx) => (
                  <span key={idx} className="text-[10px] font-semibold bg-slate-100 text-slate-700 px-2 py-0.5 rounded-md border border-slate-200">
                    {t}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* STEP 3: File Upload */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center space-x-2">
              <span className="w-6 h-6 rounded-full bg-slate-900 text-amber-400 text-xs font-black flex items-center justify-center">3</span>
              <h2 className="text-sm font-black text-slate-900 uppercase tracking-wider">Upload Response Sheet</h2>
            </div>
            <p className="text-xs text-slate-600">
              Upload an Excel (.xlsx) workbook or CSV exported from Google Sheets.
            </p>

            <input
              ref={fileInputRef}
              type="file"
              accept=".xlsx,.xls,.csv"
              onChange={handleFileChange}
              className="hidden"
            />

            <div
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-slate-300 hover:border-amber-400 rounded-2xl p-6 text-center cursor-pointer transition-all bg-slate-50/50 hover:bg-amber-50/20"
            >
              <Upload className="w-8 h-8 text-amber-500 mx-auto mb-2" />
              <p className="text-xs font-bold text-slate-800">
                {selectedFile ? selectedFile.name : 'Click to browse response file'}
              </p>
              <p className="text-[11px] text-slate-500 mt-1">Supports .xlsx, .xls, .csv</p>
            </div>

            {selectedFile && (
              <div className="flex items-center justify-between p-3 bg-slate-100 rounded-xl text-xs">
                <span className="font-semibold text-slate-700 truncate max-w-[200px]">{selectedFile.name}</span>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedFile(null);
                    setValidationData(null);
                    if (fileInputRef.current) fileInputRef.current.value = '';
                  }}
                  className="text-xs font-bold text-rose-600 hover:text-rose-800"
                >
                  Remove
                </button>
              </div>
            )}

            {!selectedBatchId && selectedFile && (
              <p className="text-xs text-amber-700 font-semibold flex items-center gap-1">
                <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
                Select a college and batch above to run preview diagnostics.
              </p>
            )}
          </div>
        </div>

        {/* Right Column: Preview, Diagnostics & Execution (Steps 4, 5, 6) */}
        <div className="space-y-6 lg:col-span-2">
          
          {/* Loading state */}
          {analyzing && (
            <div className="p-12 rounded-2xl bg-white border border-slate-200 text-center space-y-3">
              <RefreshCw className="w-8 h-8 text-amber-500 animate-spin mx-auto" />
              <h3 className="text-sm font-black text-slate-900">Validating Psychometric Data</h3>
              <p className="text-xs text-slate-500">Checking USN enrollment in selected batch and validating 13 trait scores (0–100 scale)...</p>
            </div>
          )}

          {/* Import Error alert */}
          {importError && (
            <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-900 flex items-start gap-3">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
              <div>
                <p className="font-bold">Import / Validation Error</p>
                <p className="mt-0.5 text-rose-800">{importError}</p>
              </div>
            </div>
          )}

          {/* Success card */}
          {importSuccess && (
            <div className="p-6 rounded-2xl bg-emerald-50 border border-emerald-200 space-y-3">
              <div className="flex items-center space-x-2 text-emerald-800 font-black text-sm">
                <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                <span>Psychometric Import Completed Successfully</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs pt-1">
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Imported</span>
                  <p className="text-lg font-black text-emerald-700">{importSuccess.imported_count}</p>
                </div>
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Overwritten</span>
                  <p className="text-lg font-black text-slate-800">{importSuccess.updated_count}</p>
                </div>
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Target Batch</span>
                  <p className="text-lg font-black text-slate-800">#{importSuccess.batch_id}</p>
                </div>
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Audit Trail</span>
                  <p className="text-xs font-bold text-slate-700 mt-1">Recorded</p>
                </div>
              </div>
              <p className="text-xs text-emerald-800 font-medium">
                {importSuccess.message} Student psychometric results are now locked to this batch and ready for report generation.
              </p>
            </div>
          )}

          {/* When no file selected */}
          {!validationData && !analyzing && !importSuccess && (
            <div className="p-12 rounded-2xl bg-white border border-slate-200 text-center space-y-3">
              <div className="w-12 h-12 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-center mx-auto text-amber-700">
                <Brain className="w-6 h-6" />
              </div>
              <h3 className="text-base font-black text-slate-900">Awaiting Response File</h3>
              <p className="text-xs text-slate-500 max-w-md mx-auto leading-relaxed">
                Select your college and target batch on the left, then upload the student psychometric response sheet to preview validation diagnostics.
              </p>
            </div>
          )}

          {/* STEPS 4, 5, 6: Validation Diagnostics & Confirmation */}
          {validationData && !analyzing && (
            <div className="space-y-6">
              
              {/* STEP 4: Detected Columns & Mapping */}
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <span className="w-6 h-6 rounded-full bg-slate-900 text-amber-400 text-xs font-black flex items-center justify-center">4</span>
                    <h2 className="text-sm font-black text-slate-900 uppercase tracking-wider">Detected Sheet & Column Mapping</h2>
                  </div>
                  {validationData.sheet_names && validationData.sheet_names.length > 0 && (
                    <span className="text-xs font-semibold px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg">
                      Sheet: <b>{validationData.sheet_names[0]}</b>
                    </span>
                  )}
                </div>

                {validationData.missing_columns && validationData.missing_columns.length > 0 && (
                  <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-900">
                    <span className="font-bold">Missing Required Columns:</span> {validationData.missing_columns.join(', ')}
                  </div>
                )}

                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
                  <div className="p-2.5 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] text-slate-500 font-bold uppercase block">USN Column</span>
                    <span className="font-bold text-slate-900">{validationData.mapped_columns['USN'] || 'Unmapped'}</span>
                  </div>
                  <div className="p-2.5 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] text-slate-500 font-bold uppercase block">Name Column</span>
                    <span className="font-bold text-slate-900">{validationData.mapped_columns['Student Name'] || 'Optional / Unmapped'}</span>
                  </div>
                  <div className="p-2.5 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] text-slate-500 font-bold uppercase block">Traits Mapped</span>
                    <span className="font-bold text-emerald-700">
                      {CANONICAL_TRAITS.filter(t => Boolean(validationData.mapped_columns[t])).length} / 13 Dimensions
                    </span>
                  </div>
                </div>
              </div>

              {/* STEP 5: Validation Diagnostics */}
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <span className="w-6 h-6 rounded-full bg-slate-900 text-amber-400 text-xs font-black flex items-center justify-center">5</span>
                    <h2 className="text-sm font-black text-slate-900 uppercase tracking-wider">Validation Diagnostics</h2>
                  </div>
                  {validationData.invalid_count > 0 && (
                    <button
                      type="button"
                      onClick={handleExportRejected}
                      className="px-3 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-xl text-xs font-bold flex items-center gap-1.5 transition-all"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Download Validation Errors CSV</span>
                    </button>
                  )}
                </div>

                {/* Metric Summary Cards */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] font-bold text-slate-500 uppercase">Total Rows</span>
                    <p className="text-xl font-black text-slate-900">{validationData.total_rows}</p>
                  </div>
                  <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl">
                    <span className="text-[10px] font-bold text-emerald-800 uppercase">Valid Rows</span>
                    <p className="text-xl font-black text-emerald-700">{validationData.valid_count}</p>
                  </div>
                  <div className={`p-3 rounded-xl border ${validationData.invalid_count > 0 ? 'bg-rose-50 border-rose-200' : 'bg-slate-50 border-slate-200'}`}>
                    <span className={`text-[10px] font-bold uppercase ${validationData.invalid_count > 0 ? 'text-rose-800' : 'text-slate-500'}`}>
                      Invalid Rows
                    </span>
                    <p className={`text-xl font-black ${validationData.invalid_count > 0 ? 'text-rose-700' : 'text-slate-900'}`}>
                      {validationData.invalid_count}
                    </p>
                  </div>
                  <div className={`p-3 rounded-xl border ${validationData.existing_count > 0 ? 'bg-amber-50 border-amber-200' : 'bg-slate-50 border-slate-200'}`}>
                    <span className={`text-[10px] font-bold uppercase ${validationData.existing_count > 0 ? 'text-amber-800' : 'text-slate-500'}`}>
                      Existing Records
                    </span>
                    <p className={`text-xl font-black ${validationData.existing_count > 0 ? 'text-amber-700' : 'text-slate-900'}`}>
                      {validationData.existing_count}
                    </p>
                  </div>
                </div>

                {/* Sub-breakdown if any issues */}
                {(validationData.duplicate_count > 0 || validationData.unmatched_count > 0 || validationData.missing_usn_count > 0) && (
                  <div className="flex flex-wrap gap-2 text-xs">
                    {validationData.duplicate_count > 0 && (
                      <span className="px-2.5 py-1 bg-rose-100 text-rose-800 rounded-md font-bold">
                        {validationData.duplicate_count} Duplicate USNs
                      </span>
                    )}
                    {validationData.unmatched_count > 0 && (
                      <span className="px-2.5 py-1 bg-amber-100 text-amber-800 rounded-md font-bold">
                        {validationData.unmatched_count} Unmatched Students (Not in Batch)
                      </span>
                    )}
                    {validationData.missing_usn_count > 0 && (
                      <span className="px-2.5 py-1 bg-rose-100 text-rose-800 rounded-md font-bold">
                        {validationData.missing_usn_count} Missing USNs
                      </span>
                    )}
                  </div>
                )}

                {/* Invalid rows table preview if any */}
                {validationData.invalid_rows && validationData.invalid_rows.length > 0 && (
                  <div className="space-y-2 pt-2">
                    <span className="text-xs font-bold text-rose-900 uppercase tracking-wider block">
                      Sample Validation Errors ({validationData.invalid_rows.length} total)
                    </span>
                    <div className="overflow-x-auto max-h-48 border border-rose-200 rounded-xl">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-rose-50 text-rose-900 font-bold sticky top-0 border-b border-rose-200">
                          <tr>
                            <th className="py-2 px-3">Row #</th>
                            <th className="py-2 px-3">USN</th>
                            <th className="py-2 px-3">Student</th>
                            <th className="py-2 px-3">Rejection Reason</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-rose-100 bg-white">
                          {validationData.invalid_rows.slice(0, 10).map((err, i) => (
                            <tr key={i} className="hover:bg-rose-50/50">
                              <td className="py-2 px-3 font-mono font-bold text-slate-700">{err.row_number}</td>
                              <td className="py-2 px-3 font-mono font-bold text-rose-700">{err.usn || '-'}</td>
                              <td className="py-2 px-3 text-slate-700">{err.student_name || '-'}</td>
                              <td className="py-2 px-3 text-rose-800 font-medium">{err.reason}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Valid rows preview */}
                {validationData.valid_samples && validationData.valid_samples.length > 0 && (
                  <div className="space-y-2 pt-2">
                    <span className="text-xs font-bold text-emerald-900 uppercase tracking-wider block">
                      Sample Valid Rows Ready for Import ({validationData.valid_count} total)
                    </span>
                    <div className="overflow-x-auto max-h-48 border border-slate-200 rounded-xl">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-slate-100 text-slate-800 font-bold sticky top-0 border-b border-slate-200">
                          <tr>
                            <th className="py-2 px-3">Row</th>
                            <th className="py-2 px-3">USN</th>
                            <th className="py-2 px-3">Student Name</th>
                            <th className="py-2 px-3">Comm</th>
                            <th className="py-2 px-3">Lead</th>
                            <th className="py-2 px-3">Team</th>
                            <th className="py-2 px-3">Prob Solv</th>
                            <th className="py-2 px-3">Analytics</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 bg-white">
                          {validationData.valid_samples.slice(0, 5).map((row, i) => (
                            <tr key={i} className="hover:bg-slate-50">
                              <td className="py-2 px-3 font-mono text-slate-500">{row.row_number}</td>
                              <td className="py-2 px-3 font-mono font-bold text-slate-900">{row.usn}</td>
                              <td className="py-2 px-3 text-slate-800">{row.student_name}</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Communication']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Leadership']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Teamwork']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Problem Solving']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Analytical Thinking']}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>

              {/* STEP 6: Confirmation & Execution */}
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
                <div className="flex items-center space-x-2">
                  <span className="w-6 h-6 rounded-full bg-slate-900 text-amber-400 text-xs font-black flex items-center justify-center">6</span>
                  <h2 className="text-sm font-black text-slate-900 uppercase tracking-wider">Execute Import</h2>
                </div>

                {/* Overwrite Confirmation if existing records */}
                {validationData.existing_count > 0 && (
                  <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl space-y-2">
                    <div className="flex items-center space-x-2 text-amber-900 font-bold text-xs">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      <span>Existing Records Detected ({validationData.existing_count} students)</span>
                    </div>
                    <p className="text-[11px] text-amber-800">
                      This batch already has psychometric data for {validationData.existing_count} students. To update these records, explicit confirmation is mandatory.
                    </p>
                    <label className="flex items-center space-x-2 text-xs font-bold text-slate-900 cursor-pointer pt-1">
                      <input
                        type="checkbox"
                        checked={replaceExisting}
                        onChange={(e) => setReplaceExisting(e.target.checked)}
                        className="w-4 h-4 text-amber-500 rounded border-slate-300 focus:ring-amber-400"
                      />
                      <span>I confirm overwriting existing psychometric records for Batch #{selectedBatchId}</span>
                    </label>
                  </div>
                )}

                <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
                  <div className="text-xs text-slate-500">
                    Target: <b className="text-slate-800">Batch #{selectedBatchId} ({validationData.batch_name})</b> | Valid Records:{' '}
                    <b className="text-emerald-700">{validationData.valid_count}</b>
                  </div>

                  <button
                    type="button"
                    onClick={handleExecuteImport}
                    disabled={
                      importing ||
                      validationData.valid_count === 0 ||
                      (validationData.existing_count > 0 && !replaceExisting)
                    }
                    className="w-full sm:w-auto px-6 py-3 bg-amber-400 hover:bg-amber-300 disabled:opacity-50 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 flex items-center justify-center gap-2 transition-all"
                  >
                    {importing ? (
                      <>
                        <RefreshCw className="w-4 h-4 animate-spin" />
                        <span>Importing Records...</span>
                      </>
                    ) : (
                      <>
                        <Check className="w-4 h-4 text-slate-950" />
                        <span>Import {validationData.valid_count} Valid Records</span>
                      </>
                    )}
                  </button>
                </div>
              </div>

            </div>
          )}

        </div>
      </div>

      {/* Optional: Prepare Raw Responses Flow Accordion */}
      <div className="border border-slate-200 rounded-2xl bg-white p-6 shadow-sm">
        <button
          type="button"
          onClick={() => setShowRawHelper(!showRawHelper)}
          className="w-full flex items-center justify-between text-left"
        >
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded-xl bg-slate-100 flex items-center justify-center text-slate-700">
              <FileSpreadsheet className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-xs font-black text-slate-900 uppercase tracking-wider">
                Optional: Raw Google Forms / Sheets Responses Helper
              </h3>
              <p className="text-[11px] text-slate-500 mt-0.5">
                Guidance on mapping raw free-text questionnaires vs pre-calculated trait matrices
              </p>
            </div>
          </div>
          <ChevronDown className={`w-4 h-4 text-slate-500 transition-transform ${showRawHelper ? 'rotate-180' : ''}`} />
        </button>

        {showRawHelper && (
          <div className="mt-4 pt-4 border-t border-slate-100 text-xs text-slate-600 space-y-4 leading-relaxed">
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider bg-amber-100 text-amber-900 border border-amber-300">
                Rubric Required for Raw Question Options
              </span>
              <span className="text-[11px] text-slate-500">
                Deterministic calculation constraint
              </span>
            </div>

            <p className="font-semibold text-slate-800">
              Step-by-Step Google Forms / Sheets Psychometric Import Workflow:
            </p>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <span className="font-bold text-navy-950 block text-[11px] uppercase">Step 1: Export from Sheets</span>
                <p className="text-slate-600">Open your Google Form &rarr; Responses &rarr; View in Sheets. Download as <b>Comma Separated Values (.csv)</b>.</p>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <span className="font-bold text-navy-950 block text-[11px] uppercase">Step 2: Identity Headers</span>
                <p className="text-slate-600">Ensure columns for <b>USN</b> and <b>Student Name</b> match the registered roster in your Assessment Batch.</p>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <span className="font-bold text-navy-950 block text-[11px] uppercase">Step 3: Trait Normalization</span>
                <p className="text-slate-600">Use the transformation prompt below with Gemini or OpenAI to calculate the 13 canonical scores (0–100).</p>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <span className="font-bold text-navy-950 block text-[11px] uppercase">Step 4: Wizard Upload</span>
                <p className="text-slate-600">Upload the normalized file into Step 2 above. Genesis auto-maps columns, validates identities, and stores trait matrices.</p>
              </div>
            </div>

            {/* Copyable Transformation Prompt Card */}
            <div className="p-4 rounded-xl bg-slate-900 text-slate-100 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Brain className="w-4 h-4 text-amber-400" />
                  <span className="font-bold text-xs text-white">Google Forms &rarr; Psychometric Matrix AI Transformation Prompt</span>
                </div>
                <button
                  type="button"
                  onClick={handleCopyPrompt}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
                    promptCopied
                      ? 'bg-emerald-500 text-white shadow-xs'
                      : 'bg-amber-400 hover:bg-amber-300 text-slate-950'
                  }`}
                >
                  {promptCopied ? (
                    <>
                      <Check className="w-3.5 h-3.5" />
                      Copied!
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5" />
                      Copy Transformation Prompt
                    </>
                  )}
                </button>
              </div>

              <pre className="text-[11px] font-mono text-slate-300 bg-slate-950 p-3 rounded-lg overflow-x-auto whitespace-pre-wrap leading-relaxed border border-slate-800">
                {transformationPromptText}
              </pre>

              <div className="flex items-start gap-2 text-[11px] text-slate-400">
                <Info className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                <span>
                  <b>Truth in Advertising:</b> Genesis enforces strict deterministic scoring. If question options (A, B, C, D) are uploaded raw, the platform checks for an answer key rubric and refuses to invent scores.
                </span>
              </div>
            </div>
          </div>
        )}
      </div>

    </div>
  );
};
export default PsychometricPage;
