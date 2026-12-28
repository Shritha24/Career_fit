import React, { useEffect, useState, useRef } from 'react';
import { Link } from 'react-router-dom';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  Brain, FileSpreadsheet, Upload, CheckCircle2, AlertTriangle, XCircle,
  Download, ArrowRight, RefreshCw, Shield, AlertCircle, Building2,
  Users, ChevronDown, ChevronUp, Check, Info, FileText, ArrowUpDown, Copy,
  HelpCircle, Eye, ExternalLink, CheckSquare, Layers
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
  file_student_name?: string;
  name_mismatch?: boolean;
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
  name_mismatch_count?: number;
  name_mismatches?: Array<{ row_number: number; usn: string; file_name: string; db_name: string }>;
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

const EXACT_AI_CONVERSION_PROMPT = `ROLE:

You are a data transformation assistant for the Genesis Career Intelligence Platform. Convert genuine Google Forms or Google Sheets psychometric assessment data into the platform's canonical 13-trait CSV format.

REQUIRED OUTPUT HEADER:

USN,Student Name,Communication,Leadership,Teamwork,Problem Solving,Analytical Thinking,Decision Making,Adaptability,Creativity,Time Management,Learning Orientation,Risk Orientation,Work Style,Workplace Behaviour

RULES:

1. Use only genuine student identities and responses present in the supplied files.
2. Never invent student names, USNs, questionnaire answers, scores or missing values.
3. Use USN as the primary identity key when available. Flag missing USNs for manual resolution.
4. Report duplicate identities and conflicting records. Do not silently merge or discard them.
5. Produce one row per student.
6. Use only the 13 canonical traits and their exact names.
7. Every completed trait score must be numeric and between 0 and 100.
8. First determine whether the source already contains calculated trait scores or contains raw questionnaire answers.
9. If valid trait scores already exist, map them to the canonical fields only when their meaning and scale are clear.
10. If the source contains Likert responses, use a scoring formula only when the official questionnaire methodology authorizes it.
11. If the source contains multiple-choice or situational judgement answers, use the supplied official answer key, scoring rubric and trait-to-question mapping.
12. Never invent scoring rules or infer scientifically validated psychological traits from unsupported assumptions.
13. If scoring documentation is missing, explain what is required and flag the affected records as unresolved.
14. Do not fabricate scores to fill missing columns.
15. Preserve the source data needed to interpret answers, map identities and validate results.
16. Report the source row count, converted row count, unresolved rows, duplicate identities, missing USNs and excluded records.
17. Escape commas, quotation marks and line breaks correctly in CSV fields.
18. Do not add extra columns to the final canonical CSV.
19. Do not include Markdown fences or explanatory commentary inside the CSV data.
20. Do not describe unresolved or unverified scores as validated.

WORKFLOW:

A. Inspect the source columns and representative records.

B. Identify the student identity fields, question fields, existing trait scores and available scoring documentation.

C. Determine whether the source contains already-calculated trait scores or raw answers.

D. Map data to the 13 canonical traits only when the source and documented scoring methodology support the mapping.

E. Generate canonical rows only when all required values can be validly established.

F. Separately list records that need manual review and explain why.

G. Verify the exact 15-column header and the 0–100 score range.

OUTPUT:

1. A concise conversion summary.
2. The canonical CSV dataset with the exact required header.
3. A separate validation summary.
4. A list of unresolved records and the reason each needs attention.
5. Any missing scoring documentation or manual action required.

IMPORTANT:

A syntactically valid CSV is not proof of valid psychometric scoring. Never invent values to make the file appear complete.

END OF PROMPT.`;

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
  const [activePreviewTab, setActivePreviewTab] = useState<'valid' | 'errors' | 'all'>('valid');

  // Execution
  const [replaceExisting, setReplaceExisting] = useState<boolean>(false);
  const [importing, setImporting] = useState<boolean>(false);
  const [importSuccess, setImportSuccess] = useState<any | null>(null);
  const [importError, setImportError] = useState<string | null>(null);

  // Accordions & Guidance state
  const [showPromptSection, setShowPromptSection] = useState<boolean>(true);
  const [showFaqSection, setShowFaqSection] = useState<boolean>(false);
  const [expandedFaq, setExpandedFaq] = useState<number | null>(null);
  const [promptCopied, setPromptCopied] = useState<boolean>(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Load Colleges on mount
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
      setSelectedFile(null);
      setValidationData(null);
      setImportSuccess(null);
      setImportError(null);
      return;
    }
    // When college changes, clear previous batch, uploaded file, preview and validation state
    setSelectedBatchId('');
    setSelectedFile(null);
    setValidationData(null);
    setImportSuccess(null);
    setImportError(null);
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

  // Download AI Conversion Prompt as .txt file
  const handleDownloadPromptTxt = () => {
    const blob = new Blob([EXACT_AI_CONVERSION_PROMPT], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'Genesis_Psychometric_AI_Conversion_Prompt.txt';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  // Copy AI Prompt
  const handleCopyPrompt = () => {
    navigator.clipboard.writeText(EXACT_AI_CONVERSION_PROMPT);
    setPromptCopied(true);
    setTimeout(() => setPromptCopied(false), 3000);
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

  const FAQ_ITEMS = [
    {
      q: 'Where do I download Google Forms responses?',
      a: 'Open the Google Form used for your psychometric assessment, navigate to the Responses tab, click the green Google Sheets icon to open the linked response spreadsheet, then click File → Download → Comma-separated values (.csv) or Microsoft Excel (.xlsx).'
    },
    {
      q: 'Which file format should I upload?',
      a: 'Genesis accepts both standard Comma-Separated Values (.csv) and Microsoft Excel (.xlsx) files containing the canonical 15-column format with USN, Student Name, and the 13 required behavioural trait scores.'
    },
    {
      q: 'What should I do when the sheet contains raw questionnaire answers?',
      a: 'Raw Google Sheets exports contain timestamps, questions, Likert options, or text responses. Use the AI Conversion Prompt tool below with ChatGPT or Gemini along with your official scoring rubric to compute normalized scores on a 0–100 scale before uploading.'
    },
    {
      q: 'What should I do if student USN is missing?',
      a: 'USN is the primary identity key in Genesis. Rows missing a USN will be flagged as invalid during validation. Re-check your Google Form responses, add the student\'s verified USN, and re-upload the file.'
    },
    {
      q: 'How do I correct invalid scores outside the 0–100 range?',
      a: 'Every trait score must be a number between 0 and 100 inclusive. Download the Error Report CSV from the validation diagnostics section, inspect the rejected rows, normalize values to the 0–100 scale, and re-upload.'
    },
    {
      q: 'How are duplicate records handled?',
      a: 'If a USN appears more than once in the uploaded file, the duplicate occurrence is flagged as invalid and rejected to prevent ambiguous scores from silently overwriting each other.'
    },
    {
      q: 'What happens when a student already has psychometric data?',
      a: 'Genesis detects existing records in the batch and displays an overwrite warning. Records are never silently overwritten; you must explicitly check the confirmation box before existing scores can be updated.'
    },
    {
      q: 'How do I download and correct validation errors?',
      a: 'Click the "Download Error Report" button in Step 4. This exports a CSV listing each rejected row number, student USN, and the specific rejection reason so you can correct errors and re-upload with zero guesswork.'
    }
  ];

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-16">
      {/* Platform Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Admin Operations
            </span>
            <span className="text-xs font-semibold text-slate-500">Psychometric Pipeline</span>
          </div>
          <h1 className="text-2xl font-black text-navy-950 mt-1 tracking-tight">
            Psychometric Response Conversion & Import Wizard
          </h1>
          <p className="text-xs text-slate-600 mt-0.5 max-w-3xl">
            Guided 5-step workflow to convert Google Sheets responses, validate identities against enrolled batches, and import canonical 13-trait behavioural profiles.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-bold px-3.5 py-2 rounded-xl bg-amber-100 text-amber-900 border border-amber-200 shadow-sm shrink-0">
          <Brain className="w-4 h-4 mr-1 text-amber-600" />
          13 Canonical Traits • 15 Columns
        </div>
      </div>

      {/* Main 2-Column Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">

        {/* LEFT COLUMN: Setup & Upload (Steps 1 & 2 & 4) */}
        <div className="space-y-6 lg:col-span-1">

          {/* STEP 1: Select College and Batch */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center space-x-2">
              <span className="w-6 h-6 rounded-full bg-navy-950 text-amber-400 text-xs font-black flex items-center justify-center">1</span>
              <h2 className="text-sm font-black text-navy-950 uppercase tracking-wider">Select College & Batch</h2>
            </div>
            <p className="text-xs text-slate-600">
              Responses are matched using USN and verified against student enrollment in the selected batch.
            </p>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1">Target College</label>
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
              <label className="block text-xs font-bold text-slate-700 mb-1">Assessment Batch</label>
              <select
                value={selectedBatchId}
                onChange={(e) => {
                  const bId = e.target.value;
                  setSelectedBatchId(bId);
                  setValidationData(null);
                  setImportSuccess(null);
                  setImportError(null);
                  if (selectedFile && bId) {
                    runPreview(selectedFile, Number(bId));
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
                <p className="font-bold text-amber-950">Active Batch Selection:</p>
                <p className="text-amber-900 font-semibold">Batch #{selectedBatch.id} — {selectedBatch.name}</p>
                <div className="flex items-center justify-between text-[11px] text-amber-800 pt-1 border-t border-amber-200/60">
                  <span>Enrolled Students:</span>
                  <span className="font-bold font-mono">{selectedBatch.total_students ?? 'Batch Roster Active'}</span>
                </div>
                <p className="text-[10px] text-amber-700 pt-0.5">Strict batch isolation: student responses must match enrolled USNs.</p>
              </div>
            )}
          </div>

          {/* STEP 2: Google Sheets Export Guide */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-3">
            <div className="flex items-center space-x-2">
              <span className="w-6 h-6 rounded-full bg-navy-950 text-amber-400 text-xs font-black flex items-center justify-center">2</span>
              <h2 className="text-sm font-black text-navy-950 uppercase tracking-wider">Google Sheets Export Guide</h2>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              To export student assessment responses from Google Forms:
            </p>

            <ol className="text-xs text-slate-700 space-y-1.5 list-decimal list-inside bg-slate-50 p-3 rounded-xl border border-slate-200">
              <li>Open the Google Form used for the assessment.</li>
              <li>Open the <b>Responses</b> tab.</li>
              <li>Open the linked spreadsheet using the Google Sheets icon.</li>
              <li>Confirm the sheet contains actual submitted responses.</li>
              <li>Select <b>File → Download</b>.</li>
              <li>Choose <b>Microsoft Excel (.xlsx)</b> or <b>CSV (.csv)</b>.</li>
              <li>Save the file locally.</li>
            </ol>

            <div className="p-3 bg-blue-50 border border-blue-200 rounded-xl text-[11px] text-blue-900 flex items-start gap-2">
              <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
              <span>
                <b>Note:</b> Raw exports typically include timestamps, email addresses, and questionnaire questions. They are not directly compatible with Genesis without converting to the canonical 15-column format.
              </span>
            </div>
          </div>

          {/* Canonical Templates Download */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-3">
            <h3 className="text-xs font-black text-navy-950 uppercase tracking-wider">
              Canonical Templates (15 Columns)
            </h3>
            <p className="text-xs text-slate-600">
              Download the official 15-column templates with USN, Student Name, and the 13 canonical traits (0–100 scale):
            </p>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => handleDownloadTemplate('xlsx')}
                className="px-3 py-2 bg-navy-950 hover:bg-navy-900 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 shadow-sm transition-all"
              >
                <FileSpreadsheet className="w-3.5 h-3.5 text-amber-400" />
                <span>Download XLSX Template</span>
              </button>
              <button
                type="button"
                onClick={() => handleDownloadTemplate('csv')}
                className="px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-800 border border-slate-300 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 shadow-xs transition-all"
              >
                <FileText className="w-3.5 h-3.5 text-slate-600" />
                <span>Download CSV Template</span>
              </button>
            </div>
          </div>

          {/* STEP 4: Upload File */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center space-x-2">
              <span className="w-6 h-6 rounded-full bg-navy-950 text-amber-400 text-xs font-black flex items-center justify-center">4</span>
              <h2 className="text-sm font-black text-navy-950 uppercase tracking-wider">Upload & Validate File</h2>
            </div>
            <p className="text-xs text-slate-600">
              Upload your canonical CSV or XLSX response file for independent validation.
            </p>

            <input
              ref={fileInputRef}
              type="file"
              accept=".xlsx,.xls,.csv"
              onChange={handleFileChange}
              disabled={!selectedBatchId}
              className="hidden"
            />

            <div
              onClick={() => {
                if (!selectedBatchId) {
                  alert('Please select a target college and batch in Step 1 first.');
                  return;
                }
                fileInputRef.current?.click();
              }}
              className={`border-2 border-dashed rounded-2xl p-6 text-center transition-all ${
                !selectedBatchId
                  ? 'border-slate-200 bg-slate-50 opacity-60 cursor-not-allowed'
                  : 'border-slate-300 hover:border-amber-400 cursor-pointer bg-slate-50/50 hover:bg-amber-50/20'
              }`}
            >
              <Upload className={`w-8 h-8 mx-auto mb-2 ${selectedBatchId ? 'text-amber-500' : 'text-slate-400'}`} />
              <p className="text-xs font-bold text-slate-800">
                {selectedFile ? selectedFile.name : 'Click to browse response file'}
              </p>
              <p className="text-[11px] text-slate-500 mt-1">Supports .xlsx, .xls, .csv</p>
            </div>

            {selectedFile && (
              <div className="space-y-2">
                <div className="flex items-center justify-between p-3 bg-slate-100 rounded-xl text-xs">
                  <div>
                    <span className="font-semibold text-slate-800 block truncate max-w-[180px]">{selectedFile.name}</span>
                    <span className="text-[10px] text-slate-500">{(selectedFile.size / 1024).toFixed(1)} KB</span>
                  </div>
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

                <button
                  type="button"
                  onClick={() => selectedFile && selectedBatchId && runPreview(selectedFile, Number(selectedBatchId))}
                  disabled={analyzing}
                  className="w-full py-2 bg-navy-950 hover:bg-navy-900 text-white font-bold text-xs rounded-xl shadow-sm transition-all flex items-center justify-center gap-1.5"
                >
                  {analyzing ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Shield className="w-3.5 h-3.5 text-amber-400" />}
                  <span>Validate File</span>
                </button>
              </div>
            )}

            {!selectedBatchId && (
              <p className="text-xs text-amber-700 font-semibold flex items-center gap-1">
                <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
                Select a college and batch in Step 1 to enable file upload.
              </p>
            )}
          </div>

        </div>

        {/* RIGHT COLUMN: Validation Diagnostics, Confirmation & Import (Steps 4 & 5) */}
        <div className="space-y-6 lg:col-span-2">

          {/* STEP 3 PROMINENT SECTION: Convert Google Sheets Responses into Genesis Format */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-100">
              <div className="flex items-center space-x-2">
                <span className="w-6 h-6 rounded-full bg-navy-950 text-amber-400 text-xs font-black flex items-center justify-center">3</span>
                <h2 className="text-base font-black text-navy-950">
                  Convert Google Sheets Responses into Genesis Format
                </h2>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={handleCopyPrompt}
                  className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all flex items-center gap-1.5 ${
                    promptCopied
                      ? 'bg-emerald-600 text-white shadow-xs'
                      : 'bg-amber-400 hover:bg-amber-500 text-navy-950'
                  }`}
                >
                  {promptCopied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{promptCopied ? 'Copied Prompt!' : 'Copy AI Conversion Prompt'}</span>
                </button>

                <button
                  type="button"
                  onClick={handleDownloadPromptTxt}
                  className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl text-xs font-bold border border-slate-300 flex items-center gap-1.5 transition-colors"
                >
                  <Download className="w-3.5 h-3.5 text-slate-600" />
                  <span>Download Prompt (.txt)</span>
                </button>

                <button
                  type="button"
                  onClick={() => setShowPromptSection(!showPromptSection)}
                  className="p-1.5 text-slate-500 hover:text-slate-800 rounded-lg"
                  title="Toggle Prompt View"
                >
                  {showPromptSection ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {/* Ops Step-by-Step Instructions */}
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 text-xs text-slate-700 space-y-2">
              <p className="font-bold text-navy-950 uppercase tracking-wider text-[11px]">Instructions for Operations Staff:</p>
              <ol className="list-decimal list-inside space-y-1 text-slate-600">
                <li>Download the Google Sheets response file from Step 2.</li>
                <li>Open ChatGPT or Google Gemini.</li>
                <li>Upload the original response file and paste the conversion prompt below.</li>
                <li>Supply the official scoring methodology, answer key, and trait mapping if required.</li>
                <li>Download the resulting CSV when the data can be validly mapped.</li>
                <li>Review the conversion summary and any unresolved records.</li>
                <li>Upload the converted file into Step 4 below for independent platform validation.</li>
              </ol>
            </div>

            {/* Prompt Preview Accordion */}
            {showPromptSection && (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs font-bold text-slate-700">
                  <span>Exact AI Conversion Prompt:</span>
                  <span className="text-[11px] text-slate-500 font-normal">20 Non-Negotiable Rules • Canonical 15-Column Header</span>
                </div>
                <pre className="text-[11px] font-mono text-slate-200 bg-slate-950 p-4 rounded-xl overflow-x-auto max-h-56 whitespace-pre-wrap leading-relaxed border border-slate-800">
                  {EXACT_AI_CONVERSION_PROMPT}
                </pre>
              </div>
            )}
          </div>

          {/* Loading state */}
          {analyzing && (
            <div className="p-12 rounded-2xl bg-white border border-slate-200 text-center space-y-3">
              <RefreshCw className="w-8 h-8 text-amber-500 animate-spin mx-auto" />
              <h3 className="text-sm font-black text-navy-950">Validating Psychometric Data</h3>
              <p className="text-xs text-slate-500">Checking USN enrollment in selected batch and verifying 13 trait scores (0–100 range)...</p>
            </div>
          )}

          {/* Import Error alert */}
          {importError && (
            <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-900 flex items-start gap-3">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
              <div>
                <p className="font-bold">Validation / Import Notice</p>
                <p className="mt-0.5 text-rose-800">{importError}</p>
              </div>
            </div>
          )}

          {/* Success card */}
          {importSuccess && (
            <div className="p-6 rounded-2xl bg-emerald-50 border border-emerald-200 space-y-4">
              <div className="flex items-center space-x-2 text-emerald-900 font-black text-sm">
                <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                <span>Psychometric Import Completed Successfully</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Imported</span>
                  <p className="text-xl font-black text-emerald-700">{importSuccess.imported_count}</p>
                </div>
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Replaced</span>
                  <p className="text-xl font-black text-slate-800">{importSuccess.updated_count}</p>
                </div>
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Skipped / Invalid</span>
                  <p className="text-xl font-black text-slate-800">{importSuccess.invalid_count || 0}</p>
                </div>
                <div className="bg-white p-3 rounded-xl border border-emerald-200">
                  <span className="text-[10px] text-slate-500 font-bold uppercase">Target Batch</span>
                  <p className="text-xl font-black text-navy-950">#{importSuccess.batch_id}</p>
                </div>
              </div>
              <p className="text-xs text-emerald-900 font-medium">
                {importSuccess.message} Psychometric results are recorded and linked to this assessment batch.
              </p>
              {selectedCollegeId && selectedBatchId && (
                <div className="pt-2">
                  <Link
                    to={`/admin/colleges/${selectedCollegeId}/batches/${selectedBatchId}`}
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-xs rounded-xl shadow-sm transition-colors"
                  >
                    <span>Open Batch Workspace</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              )}
            </div>
          )}

          {/* When no file selected */}
          {!validationData && !analyzing && !importSuccess && (
            <div className="p-12 rounded-2xl bg-white border border-slate-200 text-center space-y-3">
              <div className="w-12 h-12 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-center mx-auto text-amber-700">
                <Brain className="w-6 h-6" />
              </div>
              <h3 className="text-base font-black text-navy-950">Awaiting Response File for Validation</h3>
              <p className="text-xs text-slate-500 max-w-md mx-auto leading-relaxed">
                Select your college and batch on the left, download the template or convert your Google Sheets data, then upload to view detailed validation diagnostics.
              </p>
            </div>
          )}

          {/* Validation Diagnostics & Confirmation Container */}
          {validationData && !analyzing && (
            <div className="space-y-6">

              {/* Detected Columns & Mapping */}
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-black text-navy-950 uppercase tracking-wider">
                    Detected Sheet & Column Mapping
                  </h3>
                  {validationData.sheet_names && validationData.sheet_names.length > 0 && (
                    <span className="text-xs font-semibold px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg">
                      Worksheet: <b>{validationData.sheet_names[0]}</b>
                    </span>
                  )}
                </div>

                {validationData.missing_columns && validationData.missing_columns.length > 0 && (
                  <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-900">
                    <span className="font-bold">Missing Required Headers:</span> {validationData.missing_columns.join(', ')}
                  </div>
                )}

                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
                  <div className="p-2.5 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] text-slate-500 font-bold uppercase block">USN Column</span>
                    <span className="font-bold text-navy-950 font-mono">{validationData.mapped_columns['USN'] || 'Unmapped'}</span>
                  </div>
                  <div className="p-2.5 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] text-slate-500 font-bold uppercase block">Name Column</span>
                    <span className="font-bold text-navy-950">{validationData.mapped_columns['Student Name'] || 'Optional / Unmapped'}</span>
                  </div>
                  <div className="p-2.5 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] text-slate-500 font-bold uppercase block">Traits Mapped</span>
                    <span className="font-bold text-emerald-700">
                      {CANONICAL_TRAITS.filter(t => Boolean(validationData.mapped_columns[t])).length} / 13 Dimensions
                    </span>
                  </div>
                </div>
              </div>

              {/* Validation Summary Cards */}
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <h3 className="text-sm font-black text-navy-950 uppercase tracking-wider">
                    Validation Diagnostics
                  </h3>
                  <div className="flex items-center gap-2">
                    {validationData.invalid_count > 0 && (
                      <button
                        type="button"
                        onClick={handleExportRejected}
                        className="px-3 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-xl text-xs font-bold flex items-center gap-1.5 transition-all"
                      >
                        <Download className="w-3.5 h-3.5" />
                        <span>Download Error Report</span>
                      </button>
                    )}
                  </div>
                </div>

                {/* Metrics Grid */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
                    <span className="text-[10px] font-bold text-slate-500 uppercase">Total Rows</span>
                    <p className="text-xl font-black text-slate-900">{validationData.total_rows}</p>
                  </div>
                  <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl">
                    <span className="text-[10px] font-bold text-emerald-800 uppercase">Valid Records</span>
                    <p className="text-xl font-black text-emerald-700">{validationData.valid_count}</p>
                  </div>
                  <div className={`p-3 rounded-xl border ${validationData.invalid_count > 0 ? 'bg-rose-50 border-rose-200' : 'bg-slate-50 border-slate-200'}`}>
                    <span className={`text-[10px] font-bold uppercase ${validationData.invalid_count > 0 ? 'text-rose-800' : 'text-slate-500'}`}>
                      Invalid Records
                    </span>
                    <p className={`text-xl font-black ${validationData.invalid_count > 0 ? 'text-rose-700' : 'text-slate-900'}`}>
                      {validationData.invalid_count}
                    </p>
                  </div>
                  <div className={`p-3 rounded-xl border ${validationData.existing_count > 0 ? 'bg-amber-50 border-amber-200' : 'bg-slate-50 border-slate-200'}`}>
                    <span className={`text-[10px] font-bold uppercase ${validationData.existing_count > 0 ? 'text-amber-800' : 'text-slate-500'}`}>
                      May Be Replaced
                    </span>
                    <p className={`text-xl font-black ${validationData.existing_count > 0 ? 'text-amber-700' : 'text-slate-900'}`}>
                      {validationData.existing_count}
                    </p>
                  </div>
                </div>

                {/* Sub-breakdown badges */}
                {(validationData.duplicate_count > 0 || validationData.unmatched_count > 0 || validationData.missing_usn_count > 0 || (validationData.name_mismatch_count || 0) > 0) && (
                  <div className="flex flex-wrap gap-2 text-xs pt-1">
                    {validationData.duplicate_count > 0 && (
                      <span className="px-2.5 py-1 bg-rose-100 text-rose-800 rounded-md font-bold">
                        {validationData.duplicate_count} Duplicate USNs
                      </span>
                    )}
                    {validationData.unmatched_count > 0 && (
                      <span className="px-2.5 py-1 bg-amber-100 text-amber-800 rounded-md font-bold">
                        {validationData.unmatched_count} Not Found in Selected Batch
                      </span>
                    )}
                    {validationData.missing_usn_count > 0 && (
                      <span className="px-2.5 py-1 bg-rose-100 text-rose-800 rounded-md font-bold">
                        {validationData.missing_usn_count} Missing USNs
                      </span>
                    )}
                    {(validationData.name_mismatch_count || 0) > 0 && (
                      <span className="px-2.5 py-1 bg-blue-100 text-blue-800 rounded-md font-bold">
                        {validationData.name_mismatch_count} Student Name Mismatches
                      </span>
                    )}
                  </div>
                )}

                {/* Preview Tabs: Valid Samples vs Errors */}
                <div className="border-b border-slate-200 flex items-center gap-4 pt-2">
                  <button
                    type="button"
                    onClick={() => setActivePreviewTab('valid')}
                    className={`pb-2 text-xs font-bold transition-colors border-b-2 ${
                      activePreviewTab === 'valid'
                        ? 'border-emerald-600 text-emerald-800'
                        : 'border-transparent text-slate-500 hover:text-slate-800'
                    }`}
                  >
                    Valid Records Preview ({validationData.valid_count})
                  </button>
                  <button
                    type="button"
                    onClick={() => setActivePreviewTab('errors')}
                    className={`pb-2 text-xs font-bold transition-colors border-b-2 ${
                      activePreviewTab === 'errors'
                        ? 'border-rose-600 text-rose-800'
                        : 'border-transparent text-slate-500 hover:text-slate-800'
                    }`}
                  >
                    Validation Errors ({validationData.invalid_count})
                  </button>
                </div>

                {/* Valid Rows Table */}
                {activePreviewTab === 'valid' && (
                  <div className="overflow-x-auto max-h-56 border border-slate-200 rounded-xl">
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
                        {validationData.valid_samples.length > 0 ? (
                          validationData.valid_samples.map((row, i) => (
                            <tr key={i} className="hover:bg-slate-50">
                              <td className="py-2 px-3 font-mono text-slate-500">{row.row_number}</td>
                              <td className="py-2 px-3 font-mono font-bold text-navy-950">{row.usn}</td>
                              <td className="py-2 px-3 text-slate-800">
                                {row.student_name}
                                {row.name_mismatch && row.file_student_name && (
                                  <span className="block text-[10px] text-amber-700">File: {row.file_student_name}</span>
                                )}
                              </td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Communication']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Leadership']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Teamwork']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Problem Solving']}%</td>
                              <td className="py-2 px-3 text-slate-600">{row.trait_scores?.['Analytical Thinking']}%</td>
                            </tr>
                          ))
                        ) : (
                          <tr>
                            <td colSpan={8} className="py-4 text-center text-slate-500 italic">No valid records found in file.</td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Invalid Rows Table */}
                {activePreviewTab === 'errors' && (
                  <div className="overflow-x-auto max-h-56 border border-rose-200 rounded-xl">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-rose-50 text-rose-900 font-bold sticky top-0 border-b border-rose-200">
                        <tr>
                          <th className="py-2 px-3">Row #</th>
                          <th className="py-2 px-3">USN</th>
                          <th className="py-2 px-3">Student Name</th>
                          <th className="py-2 px-3">Validation Error Reason</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-rose-100 bg-white">
                        {validationData.invalid_rows.length > 0 ? (
                          validationData.invalid_rows.slice(0, 15).map((err, i) => (
                            <tr key={i} className="hover:bg-rose-50/50">
                              <td className="py-2 px-3 font-mono font-bold text-slate-700">{err.row_number}</td>
                              <td className="py-2 px-3 font-mono font-bold text-rose-700">{err.usn || '-'}</td>
                              <td className="py-2 px-3 text-slate-700">{err.student_name || '-'}</td>
                              <td className="py-2 px-3 text-rose-800 font-medium">{err.reason}</td>
                            </tr>
                          ))
                        ) : (
                          <tr>
                            <td colSpan={4} className="py-4 text-center text-emerald-700 font-bold">0 validation errors! All rows are valid.</td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {/* STEP 5: Confirm Import & Verify Results */}
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
                <div className="flex items-center space-x-2">
                  <span className="w-6 h-6 rounded-full bg-navy-950 text-amber-400 text-xs font-black flex items-center justify-center">5</span>
                  <h3 className="text-sm font-black text-navy-950 uppercase tracking-wider">Confirm Import & Save Results</h3>
                </div>

                {/* Overwrite Confirmation */}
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
                  <div className="text-xs text-slate-600">
                    Target: <b className="text-slate-900">Batch #{selectedBatchId} ({validationData.batch_name})</b> | Records to Import:{' '}
                    <b className="text-emerald-700 font-bold">{validationData.valid_count}</b>
                  </div>

                  <button
                    type="button"
                    onClick={handleExecuteImport}
                    disabled={
                      importing ||
                      validationData.valid_count === 0 ||
                      (validationData.existing_count > 0 && !replaceExisting)
                    }
                    className="w-full sm:w-auto px-6 py-2.5 bg-amber-400 hover:bg-amber-500 disabled:opacity-50 text-navy-950 font-bold text-xs rounded-xl shadow-sm flex items-center justify-center gap-2 transition-all"
                  >
                    {importing ? (
                      <>
                        <RefreshCw className="w-4 h-4 animate-spin" />
                        <span>Importing Records...</span>
                      </>
                    ) : (
                      <>
                        <Check className="w-4 h-4 text-navy-950" />
                        <span>Import Valid Records ({validationData.valid_count})</span>
                      </>
                    )}
                  </button>
                </div>
              </div>

            </div>
          )}

        </div>
      </div>

      {/* OPS GUIDANCE & FAQ ACCORDION SECTION */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between cursor-pointer" onClick={() => setShowFaqSection(!showFaqSection)}>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-slate-100 flex items-center justify-center text-slate-700">
              <HelpCircle className="w-5 h-5 text-amber-500" />
            </div>
            <div>
              <h3 className="text-sm font-black text-navy-950 uppercase tracking-wider">
                Operations Guidance & Frequently Asked Questions
              </h3>
              <p className="text-xs text-slate-500">
                Detailed instructions for Google Forms exports, scoring rubrics, and resolving validation errors.
              </p>
            </div>
          </div>
          <button type="button" className="text-slate-500 p-1">
            {showFaqSection ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
          </button>
        </div>

        {showFaqSection && (
          <div className="pt-4 border-t border-slate-100 space-y-2 text-xs">
            {FAQ_ITEMS.map((item, idx) => {
              const isOpen = expandedFaq === idx;
              return (
                <div key={idx} className="border border-slate-200 rounded-xl overflow-hidden">
                  <button
                    type="button"
                    onClick={() => setExpandedFaq(isOpen ? null : idx)}
                    className="w-full p-3.5 bg-slate-50 hover:bg-slate-100/80 text-left font-bold text-navy-950 flex items-center justify-between transition-colors"
                  >
                    <span>{idx + 1}. {item.q}</span>
                    <ChevronDown className={`w-4 h-4 text-slate-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
                  </button>
                  {isOpen && (
                    <div className="p-4 bg-white text-slate-600 leading-relaxed border-t border-slate-100">
                      {item.a}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

    </div>
  );
};

export default PsychometricPage;
