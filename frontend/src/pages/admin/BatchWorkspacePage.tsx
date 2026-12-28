import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  Layers, CheckCircle2, AlertCircle, ChevronRight,
  Upload, FileText, Sparkles, TrendingUp, Send, Download,
  Loader2, Eye, Check, RefreshCw, Lock, AlertTriangle,
  UserPlus, Users, FileCheck, FileSpreadsheet, Trash2, X, Filter, Search, KeyRound, ChevronDown, ChevronUp, Clock, ShieldCheck,
  Edit, Brain, ChevronLeft, ArrowUpDown
} from 'lucide-react';

export const BatchWorkspacePage: React.FC = () => {
  const { batchId } = useParams<{ collegeId: string; batchId: string }>();
  const navigate = useNavigate();

  const [batch, setBatch] = useState<any>(null);
  const [workflow, setWorkflow] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'student_master' | 'pipeline' | 'psychometric' | 'questions' | 'reports'>('student_master');

  // Student Master state
  const [studentMasterList, setStudentMasterList] = useState<any[]>([]);
  const [studentMasterStats, setStudentMasterStats] = useState<any>(null);
  const [loadingStudentMaster, setLoadingStudentMaster] = useState(false);
  const [studentSearch, setStudentSearch] = useState('');
  const [departmentFilter, setDepartmentFilter] = useState('');
  const [responseStatusFilter, setResponseStatusFilter] = useState<'all' | 'received' | 'missing'>('all');
  const [evalStatusFilter, setEvalStatusFilter] = useState<'all' | 'evaluated' | 'pending'>('all');
  const [reportStatusFilter, setReportStatusFilter] = useState<string>('all');
  const [studentSortField, setStudentSortField] = useState<'usn' | 'name' | 'percentage' | 'report_status'>('usn');
  const [studentSortOrder, setStudentSortOrder] = useState<'asc' | 'desc'>('asc');
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [pageSize, setPageSize] = useState<number>(25);

  // Student Detail & Edit Modal
  const [selectedStudentForModal, setSelectedStudentForModal] = useState<any | null>(null);
  const [isEditingStudent, setIsEditingStudent] = useState(false);
  const [editStudentForm, setEditStudentForm] = useState({
    name: '',
    email: '',
    phone: '',
    department: '',
    branch: '',
    semester: 6,
    section: 'A'
  });
  const [savingStudent, setSavingStudent] = useState(false);

  // Modals state
  const [showAddStudentModal, setShowAddStudentModal] = useState(false);
  const [newStudentData, setNewStudentData] = useState({
    usn: '',
    name: '',
    email: '',
    phone: '',
    branch: 'Computer Science and Engineering',
    semester: 6,
    section: 'A'
  });
  const [addingStudent, setAddingStudent] = useState(false);

  const [showImportModal, setShowImportModal] = useState(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importingStudents, setImportingStudents] = useState(false);
  const [importResult, setImportResult] = useState<any>(null);
  const [importError, setImportError] = useState<string | null>(null);

  // Psychometric state
  const [showPsychometricModal, setShowPsychometricModal] = useState(false);
  const [psychometricFile, setPsychometricFile] = useState<File | null>(null);
  const [uploadingPsychometric, setUploadingPsychometric] = useState(false);
  const [scoringPsychometric, setScoringPsychometric] = useState(false);
  const [psychometricData, setPsychometricData] = useState<any>(null);
  const [loadingPsychometric, setLoadingPsychometric] = useState(false);
  const [psychometricSearch, setPsychometricSearch] = useState('');

  // Fallback state
  const [creatingFromResponses, setCreatingFromResponses] = useState(false);

  // Validation report state
  const [validationReport, setValidationReport] = useState<any>(null);
  const [loadingValidation, setLoadingValidation] = useState(false);

  // Action states
  const [evaluating, setEvaluating] = useState(false);
  const [aiAnalyzing, setAiAnalyzing] = useState(false);
  const [generatingReports, setGeneratingReports] = useState(false);
  const [publishing, setPublishing] = useState(false);

  // File Upload states
  const [qpFile, setQpFile] = useState<File | null>(null);
  const [akFile, setAkFile] = useState<File | null>(null);
  const [respFile, setRespFile] = useState<File | null>(null);
  const [uploadingQp, setUploadingQp] = useState(false);
  const [uploadingAk, setUploadingAk] = useState(false);
  const [uploadingResp, setUploadingResp] = useState(false);

  // Questions Preview state
  const [questions, setQuestions] = useState<any[]>([]);
  const [loadingQuestions, setLoadingQuestions] = useState(false);

  // Reports state
  const [reports, setReports] = useState<any[]>([]);
  const [loadingReports, setLoadingReports] = useState(false);
  const [selectedReportIndex, setSelectedReportIndex] = useState<number | null>(null);

  // Processing Status & Telemetry
  const [processingStatus, setProcessingStatus] = useState<any>(null);
  const [showTelemetryDetails, setShowTelemetryDetails] = useState(false);
  const [showRegenerateConfirm, setShowRegenerateConfirm] = useState(false);

  // Messages
  const [bannerMsg, setBannerMsg] = useState<{ type: 'success' | 'error'; text: string; details?: any } | null>(null);

  useEffect(() => {
    if (batchId) {
      loadAllData();
    }
  }, [batchId]);

  const loadAllData = async () => {
    setLoading(true);
    await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchStudentMaster(), fetchProcessingStatus()]);
    setLoading(false);
  };

  useEffect(() => {
    if (!batchId) return;

    // Skip background refresh if a file is currently staged for upload to prevent UI state resets
    if (qpFile || akFile || respFile || importFile || psychometricFile) return;

    const interval = setInterval(() => {
      const activeStatus = processingStatus?.active_job?.status;
      if (activeStatus === 'PROCESSING' || activeStatus === 'QUEUED' || aiAnalyzing) {
        fetchProcessingStatus();
        fetchWorkflow();
        fetchBatchDetails();
      }
    }, 2500);
    return () => clearInterval(interval);
  }, [batchId, processingStatus?.active_job?.status, aiAnalyzing, qpFile, akFile, respFile, importFile, psychometricFile]);

  const fetchBatchDetails = async () => {
    try {
      const res = await api.get(`/batches/${batchId}`);
      if (res.data.success) {
        setBatch(res.data.data);
        if (res.data.data.workflow) {
          setWorkflow(res.data.data.workflow);
        }
      }
    } catch (err) {
      console.error('Failed to load batch:', err);
    }
  };

  const fetchWorkflow = async () => {
    try {
      const res = await api.get(`/batches/${batchId}/workflow`);
      if (res.data.success) {
        setWorkflow(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load workflow state:', err);
    }
  };

  const fetchStudentMaster = async () => {
    setLoadingStudentMaster(true);
    try {
      const res = await api.get(`/batches/${batchId}/student-master`);
      if (res.data.success) {
        setStudentMasterList(res.data.data.students || []);
        setStudentMasterStats(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load student master:', err);
    } finally {
      setLoadingStudentMaster(false);
    }
  };

  const fetchValidationReport = async () => {
    setLoadingValidation(true);
    try {
      const res = await api.get(`/batches/${batchId}/responses/validation`);
      if (res.data.success) {
        setValidationReport(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load validation report:', err);
    } finally {
      setLoadingValidation(false);
    }
  };

  const fetchQuestions = async () => {
    setLoadingQuestions(true);
    try {
      const res = await api.get(`/batches/${batchId}/questions/preview`);
      if (res.data.success) {
        setQuestions(res.data.data.questions);
      }
    } catch (err) {
      console.error('Failed to load questions:', err);
    } finally {
      setLoadingQuestions(false);
    }
  };

  const fetchReports = async () => {
    setLoadingReports(true);
    try {
      const res = await api.get(`/batches/${batchId}/reports`);
      if (res.data.success) {
        setReports(res.data.data.reports);
      }
    } catch (err) {
      console.error('Failed to load reports:', err);
    } finally {
      setLoadingReports(false);
    }
  };

  // Student Master Handlers
  const handleAddSingleStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newStudentData.usn || !newStudentData.name) {
      setBannerMsg({ type: 'error', text: 'USN and Student Name are required.' });
      return;
    }
    setAddingStudent(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/batches/${batchId}/student-master/add`, newStudentData);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        setShowAddStudentModal(false);
        setNewStudentData({
          usn: '',
          name: '',
          email: '',
          phone: '',
          branch: 'Computer Science and Engineering',
          semester: 6,
          section: 'A'
        });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchStudentMaster()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to add student' });
    } finally {
      setAddingStudent(false);
    }
  };

  const handleImportStudentMaster = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) return;
    setImportingStudents(true);
    setBannerMsg(null);
    setImportResult(null);
    setImportError(null);
    try {
      const formData = new FormData();
      formData.append('file', importFile);
      const res = await api.post(`/batches/${batchId}/student-master/import`, formData);
      if (res.data.success) {
        setImportResult(res.data.data);
        setBannerMsg({ type: 'success', text: res.data.message || 'Student Master imported successfully.' });
        setImportFile(null);
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchStudentMaster()]);
      } else {
        setImportError(res.data.message || 'Import failed to process.');
      }
    } catch (err: any) {
      const errorText = err.response?.data?.message || err.response?.data?.detail || err.message || 'Failed to import student master';
      setImportError(errorText);
      setBannerMsg({ type: 'error', text: errorText });
    } finally {
      setImportingStudents(false);
    }
  };

  const handleRemoveStudentFromBatch = async (studentId: number, studentName: string) => {
    if (!window.confirm(`Are you sure you want to remove ${studentName} from this assessment batch?`)) return;
    try {
      const res = await api.delete(`/batches/${batchId}/students/${studentId}`);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchStudentMaster()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to remove student' });
    }
  };

  const handleCreateStudentMasterFromResponses = async () => {
    setCreatingFromResponses(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/batches/${batchId}/student-master/from-responses`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchStudentMaster(), fetchValidationReport()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to create student master from responses' });
    } finally {
      setCreatingFromResponses(false);
    }
  };

  const fetchProcessingStatus = async () => {
    try {
      const res = await api.get(`/batches/${batchId}/processing-status`);
      if (res.data.success) {
        setProcessingStatus(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch processing status:', err);
    }
  };

  const downloadTemplateFile = async (filename: string) => {
    try {
      await downloadAuthenticatedFile(`/admin/templates/download/${filename}`, filename);
    } catch (err) {
      console.error('Download failed:', err);
      setBannerMsg({ type: 'error', text: `Failed to download ${filename}` });
    }
  };

  const downloadBatchAnswerKeyTemplate = async (format: 'xlsx' | 'csv' = 'xlsx') => {
    try {
      await downloadAuthenticatedFile(
        `/batches/${batchId}/answer-key/template?format=${format}`,
        `batch_${batch?.batch_code || batchId}_answer_key_template.${format}`
      );
    } catch (err: any) {
      console.error('Download batch answer key template failed:', err);
      // Fallback to static template if questions not yet uploaded
      await downloadTemplateFile(`answer_key_template.${format}`);
    }
  };

  const exportStudentCredentials = async () => {
    try {
      await downloadAuthenticatedFile(`/batches/${batchId}/students/credentials/export`, `Student_Credentials_${batch?.batch_code || 'BATCH'}.csv`);
    } catch (err) {
      console.error('Export failed:', err);
      setBannerMsg({ type: 'error', text: 'Failed to export student credentials' });
    }
  };

  const handleDownloadReportPdf = async (reportId: number, studentUsn: string) => {
    try {
      await downloadAuthenticatedFile(`/reports/${reportId}/download`, `${studentUsn}_Career_Report.pdf`);
    } catch (err) {
      console.error('PDF download failed:', err);
      setBannerMsg({ type: 'error', text: 'Failed to download report PDF' });
    }
  };

  const handleDownloadBatchZip = async () => {
    try {
      await downloadAuthenticatedFile(`/batches/${batchId}/reports/download-zip`, `Batch_${batch?.batch_code || 'BATCH'}_Reports.zip`);
    } catch (err) {
      console.error('ZIP download failed:', err);
      setBannerMsg({ type: 'error', text: 'Failed to download reports ZIP archive' });
    }
  };

  const downloadStudentMasterTemplate = () => {
    downloadTemplateFile('student_master_template.csv');
  };

  const downloadPsychometricTemplate = () => {
    const canonicalTraits = [
      'Communication', 'Leadership', 'Teamwork', 'Problem Solving',
      'Analytical Thinking', 'Decision Making', 'Adaptability', 'Creativity',
      'Time Management', 'Learning Orientation', 'Risk Orientation',
      'Work Style', 'Workplace Behaviour'
    ];
    const headers = ['USN', 'Student Name', ...canonicalTraits].join(',');
    const sampleRow1 = '1RV21CS001,Aarav Sharma,85,80,90,88,92,75,82,78,84,95,65,80,86';
    const sampleRow2 = '1RV21CS002,Ananya Rao,92,88,85,90,89,84,86,82,90,91,70,88,92';
    const csvContent = `${headers}\n${sampleRow1}\n${sampleRow2}\n`;
    
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute('download', `Psychometric_Traits_Template_${batch?.batch_code || 'BATCH'}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const downloadImportErrorReport = () => {
    if (!importResult?.errors || importResult.errors.length === 0) return;
    const headers = ['Row', 'USN', 'Field', 'Reason'];
    const rows = importResult.errors.map((e: any) => [
      e.row || '',
      `"${(e.usn || '').replace(/"/g, '""')}"`,
      `"${(e.field || 'General').replace(/"/g, '""')}"`,
      `"${(e.reason || e.message || '').replace(/"/g, '""')}"`
    ]);
    const csvContent = [headers.join(','), ...rows.map((r: any) => r.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute('download', `Student_Master_Import_Errors_${batch?.batch_code || 'BATCH'}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const fetchPsychometrics = async () => {
    setLoadingPsychometric(true);
    try {
      const res = await api.get(`/batches/${batchId}/psychometric`);
      if (res.data.success) {
        setPsychometricData(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load psychometrics:', err);
    } finally {
      setLoadingPsychometric(false);
    }
  };

  const handleUploadPsychometric = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!psychometricFile) return;
    setUploadingPsychometric(true);
    setBannerMsg(null);
    try {
      const formData = new FormData();
      formData.append('file', psychometricFile);
      const res = await api.post(`/batches/${batchId}/psychometric/upload`, formData);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        setPsychometricFile(null);
        setShowPsychometricModal(false);
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchPsychometrics()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to upload psychometric responses' });
    } finally {
      setUploadingPsychometric(false);
    }
  };

  const handleScorePsychometric = async () => {
    setScoringPsychometric(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/batches/${batchId}/psychometric/score`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchPsychometrics()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Psychometric scoring failed' });
    } finally {
      setScoringPsychometric(false);
    }
  };

  // Upload Handlers
  const handleUploadQP = async () => {
    console.log('=== UPLOAD QP BUTTON CLICKED ===');
    console.log('File input element:', document.querySelector('input[type="file"]'));
    console.log('qpFile state:', qpFile);
    console.log('batchId from URL:', batchId);
    console.log('URL pathname:', window.location.pathname);

    if (!qpFile) {
      console.error('No QP file selected - file input may not have a file');
      // Try to read file input directly
      const fileInput = document.querySelector('input[type="file"]');
      if (fileInput && fileInput.files && fileInput.files.length > 0) {
        console.log('File input has file:', fileInput.files[0]?.name || 'unknown name');
      } else {
        console.log('No file detected in input element');
      }
      return;
    }
    setUploadingQp(true);
    setBannerMsg(null);
    try {
      const formData = new FormData();
      formData.append('file', qpFile);
      console.log('Sending POST request to:', `/batches/${batchId}/question-paper/upload`);
      console.log('Full request URL:', `/api/v1/batches/${batchId}/question-paper/upload`);
      const res = await api.post(`/batches/${batchId}/question-paper/upload`, formData);
      console.log('Upload response:', res);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        setQpFile(null);
        await Promise.all([fetchBatchDetails(), fetchWorkflow()]);
      }
    } catch (err: any) {
      console.error('Upload error:', err);
      console.error('Error details:', {
        message: err.message,
        response: err.response?.data,
        status: err.response?.status,
        config: err.config?.url
      });
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to upload question paper' });
    } finally {
      setUploadingQp(false);
      console.log('=== UPLOAD QP FINISHED ===');
    }
  };

  const handleUploadAK = async () => {
    console.log('=== UPLOAD AK BUTTON CLICKED ===');
    console.log('akFile state:', akFile);
    console.log('batchId:', batchId);
    if (!akFile) {
      console.error('No AK file selected');
      return;
    }
    setUploadingAk(true);
    setBannerMsg(null);
    try {
      const formData = new FormData();
      formData.append('file', akFile);
      console.log('Sending AK POST to:', `/api/v1/batches/${batchId}/answer-key/upload`);
      const res = await api.post(`/batches/${batchId}/answer-key/upload`, formData);
      console.log('AK Upload response:', res);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        setAkFile(null);
        await Promise.all([fetchBatchDetails(), fetchWorkflow()]);
      }
    } catch (err: any) {
      console.error('AK Upload error:', err);
      console.error('AK Error details:', {
        message: err.message,
        response: err.response?.data,
        status: err.response?.status
      });
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to upload answer key' });
    } finally {
      setUploadingAk(false);
      console.log('=== UPLOAD AK FINISHED ===');
    }
  };

  const handleUploadResp = async () => {
    console.log('=== UPLOAD RESP BUTTON CLICKED ===');
    console.log('respFile state:', respFile);
    console.log('batchId:', batchId);
    if (!respFile) {
      console.error('No Resp file selected');
      return;
    }
    setUploadingResp(true);
    setBannerMsg(null);
    try {
      const formData = new FormData();
      formData.append('file', respFile);
      console.log('Sending Resp POST to:', `/api/v1/batches/${batchId}/responses/upload`);
      const res = await api.post(`/batches/${batchId}/responses/upload`, formData);
      console.log('Resp Upload response:', res);
      if (res.data.success) {
        setBannerMsg({
          type: 'success',
          text: res.data.message
        });
        setRespFile(null);
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchStudentMaster(), fetchValidationReport()]);
      }
    } catch (err: any) {
      console.error('Resp Upload error:', err);
      console.error('Resp Error details:', {
        message: err.message,
        response: err.response?.data,
        status: err.response?.status
      });
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to upload student responses' });
    } finally {
      setUploadingResp(false);
      console.log('=== UPLOAD RESP FINISHED ===');
    }
  };

  // Pipeline Execution Handlers
  const handleEvaluate = async () => {
    setEvaluating(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/batches/${batchId}/evaluate`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchStudentMaster()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Evaluation failed' });
    } finally {
      setEvaluating(false);
    }
  };

  const handleStartAIJob = async (forceRegenerate: boolean = false) => {
    setAiAnalyzing(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/ai/batches/${batchId}/jobs`, {
        batch_id: Number(batchId),
        force_regenerate: forceRegenerate
      });
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchProcessingStatus(), fetchWorkflow(), fetchBatchDetails()]);
      }
    } catch (err: any) {
      setBannerMsg({
        type: 'error',
        text: err.response?.data?.message || err.response?.data?.detail || 'Failed to start AI analysis job'
      });
    } finally {
      setAiAnalyzing(false);
      setShowRegenerateConfirm(false);
    }
  };

  const handleRunAI = () => handleStartAIJob(false);

  const handleRetryFailedAI = async () => {
    const activeJob = processingStatus?.active_job;
    if (!activeJob) return;
    setAiAnalyzing(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/ai/jobs/${activeJob.job_id}/retry-failed`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchProcessingStatus(), fetchWorkflow(), fetchBatchDetails()]);
      }
    } catch (err: any) {
      setBannerMsg({
        type: 'error',
        text: err.response?.data?.message || err.response?.data?.detail || 'Failed to retry failed items'
      });
    } finally {
      setAiAnalyzing(false);
    }
  };

  const handleCancelAIJob = async () => {
    const activeJob = processingStatus?.active_job;
    if (!activeJob) return;
    try {
      const res = await api.post(`/ai/jobs/${activeJob.job_id}/cancel`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchProcessingStatus(), fetchWorkflow(), fetchBatchDetails()]);
      }
    } catch (err: any) {
      setBannerMsg({
        type: 'error',
        text: err.response?.data?.message || err.response?.data?.detail || 'Failed to cancel AI job'
      });
    }
  };

  const handleGenerateReports = async () => {
    setGeneratingReports(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/batches/${batchId}/reports/generate`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchReports(), fetchStudentMaster()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Report generation failed' });
    } finally {
      setGeneratingReports(false);
    }
  };

  const handleBulkApprove = async () => {
    try {
      const res = await api.post(`/batches/${batchId}/reports/bulk-approve`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchReports()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Bulk approval failed' });
    }
  };

  const handlePublish = async () => {
    setPublishing(true);
    setBannerMsg(null);
    try {
      const res = await api.post(`/batches/${batchId}/publish`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        await Promise.all([fetchBatchDetails(), fetchWorkflow(), fetchReports()]);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Publication failed' });
    } finally {
      setPublishing(false);
    }
  };

  if (loading && !batch) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh]">
        <Loader2 className="w-12 h-12 animate-spin text-amber-500 mb-4" />
        <p className="text-slate-600 font-medium">Loading Batch Operations Workspace...</p>
      </div>
    );
  }

  const counts = workflow?.counts || {};
  const stages = workflow?.stages || {};
  const validation = workflow?.validation || {};

  const filteredStudents = studentMasterList.filter(s => {
    const sName = (s.name || '').toLowerCase();
    const sUsn = (s.usn || '').toLowerCase();
    const sDept = (s.department || s.branch || '').toLowerCase();
    const q = studentSearch.toLowerCase();
    const matchesSearch = studentSearch === '' || sName.includes(q) || sUsn.includes(q) || sDept.includes(q);

    const matchesDept = departmentFilter === '' || (s.department === departmentFilter || s.branch === departmentFilter);

    let matchesResponse = true;
    if (responseStatusFilter === 'received') matchesResponse = Boolean(s.has_responses);
    else if (responseStatusFilter === 'missing') matchesResponse = !s.has_responses;

    let matchesEval = true;
    if (evalStatusFilter === 'evaluated') matchesEval = Boolean(s.evaluated);
    else if (evalStatusFilter === 'pending') matchesEval = !s.evaluated;

    let matchesReport = true;
    if (reportStatusFilter !== 'all') {
      matchesReport = (s.report_status || 'NOT_GENERATED') === reportStatusFilter;
    }

    return matchesSearch && matchesDept && matchesResponse && matchesEval && matchesReport;
  }).sort((a, b) => {
    let comp = 0;
    if (studentSortField === 'usn') {
      comp = (a.usn || '').localeCompare(b.usn || '');
    } else if (studentSortField === 'name') {
      comp = (a.name || '').localeCompare(b.name || '');
    } else if (studentSortField === 'percentage') {
      comp = (Number(a.percentage) || 0) - (Number(b.percentage) || 0);
    } else if (studentSortField === 'report_status') {
      comp = (a.report_status || '').localeCompare(b.report_status || '');
    }
    return studentSortOrder === 'asc' ? comp : -comp;
  });

  const totalPages = Math.max(1, Math.ceil(filteredStudents.length / pageSize));
  const paginatedStudents = filteredStudents.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const uniqueDepartments = Array.from(new Set(studentMasterList.map(s => s.department || s.branch))).filter(Boolean);

  const exportStudentMasterCsv = () => {
    if (studentMasterList.length === 0) return;
    const safeCell = (val: any) => {
      if (val === null || val === undefined) return '""';
      const str = String(val).replace(/"/g, '""');
      if (str.length > 0 && ['=', '+', '-', '@', '\t', '\r'].includes(str[0])) {
        return `"'${str}"`;
      }
      return `"${str}"`;
    };

    const headers = [
      'USN',
      'Student Name',
      'Department / Branch',
      'Semester',
      'Section',
      'Email',
      'Phone',
      'Responses',
      'Evaluated',
      'Score',
      'Max Score',
      'Percentage',
      'Psychometrics',
      'Report Status'
    ];

    const rows = filteredStudents.map(s => [
      safeCell(s.usn),
      safeCell(s.name),
      safeCell(s.branch || s.department),
      safeCell(s.semester),
      safeCell(s.section || 'A'),
      safeCell(s.email),
      safeCell(s.phone),
      safeCell(s.has_responses ? 'YES' : 'NO'),
      safeCell(s.evaluated ? 'YES' : 'NO'),
      safeCell(s.score !== null && s.score !== undefined ? s.score : 'N/A'),
      safeCell(s.max_score !== null && s.max_score !== undefined ? s.max_score : 'N/A'),
      safeCell(s.percentage !== null && s.percentage !== undefined ? `${s.percentage}%` : 'N/A'),
      safeCell(s.has_psychometrics ? 'COMPLETED' : 'PENDING'),
      safeCell(s.report_status || 'NOT_GENERATED')
    ].join(','));

    const csvContent = [headers.join(','), ...rows].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `Batch_${batch?.batch_code || 'MASTER'}_Student_Roster.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleOpenStudentDetailModal = (student: any) => {
    setSelectedStudentForModal(student);
    setIsEditingStudent(false);
    setEditStudentForm({
      name: student.name || '',
      email: student.email || '',
      phone: student.phone || '',
      department: student.department || '',
      branch: student.branch || student.department || '',
      semester: student.semester || 6,
      section: student.section || 'A'
    });
  };

  const handleSaveStudentEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStudentForModal) return;
    setSavingStudent(true);
    try {
      const res = await api.put(`/students/${selectedStudentForModal.id}`, editStudentForm);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: 'Student details updated successfully' });
        setIsEditingStudent(false);
        setSelectedStudentForModal({ ...selectedStudentForModal, ...editStudentForm });
        await fetchStudentMaster();
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || 'Failed to update student profile' });
    } finally {
      setSavingStudent(false);
    }
  };

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-16">
      {/* Top Breadcrumb & Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <Link
            to={batch ? `/admin/colleges/${batch.college_id}` : '/admin/colleges'}
            className="text-sm font-semibold text-slate-500 hover:text-navy-900 inline-flex items-center gap-1 mb-2 transition-colors"
          >
            ← Back to College Batches
          </Link>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl sm:text-3xl font-bold text-navy-950">
              {batch?.name || 'Assessment Batch Workspace'}
            </h1>
            <span className="px-2.5 py-1 text-xs font-bold uppercase rounded-md bg-amber-100 text-amber-900 border border-amber-300">
              {batch?.batch_code}
            </span>
            <span className={`px-2.5 py-1 text-xs font-bold uppercase rounded-md border ${
              batch?.status === 'PUBLISHED'
                ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                : 'bg-slate-100 text-slate-700 border-slate-300'
            }`}>
              {batch?.status || 'DRAFT'}
            </span>
          </div>
          <p className="text-sm text-slate-600 mt-1">
            <span className="font-semibold text-slate-900">{batch?.college_name}</span> ({batch?.college_code}) • Assessment Date: {batch?.assessment_date || '2026-10-01'}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadAllData}
            className="px-3.5 py-2 text-slate-700 hover:text-navy-950 hover:bg-slate-100 rounded-xl border border-slate-200 font-bold text-xs inline-flex items-center gap-1.5 transition-colors shadow-2xs"
            title="Refresh Batch State from Live Database"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-amber-600' : 'text-slate-600'}`} />
            <span>Refresh State</span>
          </button>
        </div>
      </div>

      {/* Global Banner Notification */}
      {bannerMsg && (
        <div className={`p-4 rounded-xl border flex items-start gap-3 shadow-sm ${
          bannerMsg.type === 'success'
            ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
            : 'bg-red-50 border-red-200 text-red-900'
        }`}>
          {bannerMsg.type === 'success' ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-600 mt-0.5 shrink-0" />
          ) : (
            <AlertCircle className="w-5 h-5 text-red-600 mt-0.5 shrink-0" />
          )}
          <div className="flex-1">
            <p className="font-semibold">{bannerMsg.text}</p>
            {bannerMsg.details && (
              <p className="text-xs mt-1 text-slate-600">{bannerMsg.details}</p>
            )}
          </div>
          <button
            onClick={() => setBannerMsg(null)}
            className="text-slate-400 hover:text-slate-600 text-sm font-bold"
          >
            ×
          </button>
        </div>
      )}

      {/* Key Metrics Strip (Real Database State) */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider">Students in Batch</span>
            <Users className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-navy-950">
            {counts.students_in_batch ?? counts.enrolled_students ?? 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">Student Master Roster</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider">Responses</span>
            <FileCheck className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-emerald-700">
            {counts.responses_received ?? counts.mapped_students ?? 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">Mapped by USN</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider">Missing</span>
            <AlertCircle className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-amber-700">
            {counts.responses_missing ?? 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">No Response Sheet</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider">Evaluated</span>
            <CheckCircle2 className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold text-indigo-700">
            {counts.evaluated_students ?? 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">Mean: {counts.mean_score || 0}%</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider">Reports</span>
            <FileText className="w-4 h-4 text-purple-600" />
          </div>
          <div className="text-2xl font-bold text-purple-700">
            {counts.reports_generated ?? 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">{counts.reports_approved || 0} Approved</p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider">Published</span>
            <Send className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-bold text-emerald-600">
            {counts.reports_published ?? 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-0.5">Live to Portal</p>
        </div>
      </div>

      {/* 10-Step Visual Pipeline Tracker */}
      <div className="bg-white p-4 sm:p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wider text-navy-950">
              10-Stage Assessment & Career Intelligence Pipeline
            </h3>
            <p className="text-xs text-slate-500">Live database-backed execution sequence from onboarding to report publication.</p>
          </div>
          <span className="text-xs font-semibold px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg shrink-0">
            Live Database State
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 xl:grid-cols-10 gap-2.5">
          {[
            { key: 'batch_setup', num: '1', title: 'Setup', status: 'completed', tab: 'student_master' },
            { key: 'student_master', num: '2', title: 'Student Master', status: (counts.students_in_batch || 0) > 0 ? 'completed' : 'pending', tab: 'student_master' },
            { key: 'assessment_data', num: '3', title: 'Exam Data', status: (counts.questions || 0) > 0 && batch?.is_answer_key_verified ? 'completed' : 'pending', tab: 'pipeline' },
            { key: 'validation', num: '4', title: 'Validation', status: (counts.responses_received || 0) > 0 ? 'completed' : 'locked', tab: 'pipeline' },
            { key: 'evaluation', num: '5', title: 'Evaluation', status: (counts.evaluated_students || 0) > 0 ? 'completed' : (batch?.is_scored ? 'ready' : 'locked'), tab: 'pipeline' },
            { key: 'psychometric', num: '6', title: 'Psychometrics', status: (counts.psychometric_completed || 0) > 0 ? 'completed' : 'locked', tab: 'psychometric' },
            { key: 'ai_analysis', num: '7', title: 'AI Career', status: (counts.ai_analyzed || 0) > 0 ? 'completed' : 'locked', tab: 'pipeline' },
            { key: 'reports', num: '8', title: 'Reports', status: (counts.reports_generated || 0) > 0 ? 'completed' : 'locked', tab: 'reports' },
            { key: 'review', num: '9', title: 'QA Review', status: (counts.reports_approved || 0) > 0 && counts.reports_approved >= (counts.reports_generated || 1) ? 'completed' : 'locked', tab: 'reports' },
            { key: 'publication', num: '10', title: 'Publish', status: batch?.is_published ? 'completed' : 'locked', tab: 'pipeline' },
          ].map((stage) => (
            <button
              key={stage.key}
              type="button"
              onClick={() => {
                setActiveTab(stage.tab as any);
                if (stage.tab === 'psychometric') fetchPsychometrics();
                if (stage.tab === 'reports') fetchReports();
                if (stage.tab === 'questions') fetchQuestions();
              }}
              className={`p-2.5 rounded-xl border text-center text-xs transition-all flex flex-col items-center justify-between gap-1.5 cursor-pointer hover:shadow-xs focus:outline-none focus:ring-2 focus:ring-amber-400 ${
                stage.status === 'completed'
                  ? 'bg-emerald-50/80 border-emerald-300 text-emerald-950 font-bold'
                  : stage.status === 'ready'
                  ? 'bg-amber-50 border-amber-300 text-amber-950 font-bold animate-pulse'
                  : stage.status === 'pending'
                  ? 'bg-blue-50 border-blue-200 text-blue-900 font-semibold'
                  : 'bg-slate-50 border-slate-200 text-slate-400'
              }`}
              title={`Click to view Stage ${stage.num}: ${stage.title}`}
            >
              <div className="flex items-center justify-between w-full text-[10px]">
                <span className="font-bold opacity-75">#{stage.num}</span>
                {stage.status === 'completed' ? (
                  <Check className="w-3.5 h-3.5 text-emerald-600 stroke-[3]" />
                ) : stage.status === 'locked' ? (
                  <Lock className="w-3 h-3 text-slate-400" />
                ) : (
                  <span className="w-2 h-2 rounded-full bg-amber-500" />
                )}
              </div>
              <span className="font-bold text-[11px] leading-tight text-center truncate w-full">{stage.title}</span>
              <span className={`text-[9px] uppercase px-1.5 py-0.5 rounded font-black tracking-wider ${
                stage.status === 'completed'
                  ? 'bg-emerald-200/70 text-emerald-900'
                  : stage.status === 'ready'
                  ? 'bg-amber-200 text-amber-900'
                  : stage.status === 'pending'
                  ? 'bg-blue-100 text-blue-800'
                  : 'bg-slate-200 text-slate-600'
              }`}>
                {stage.status === 'completed' ? 'Done' : stage.status === 'ready' ? 'Ready' : stage.status === 'pending' ? 'Pending' : 'Locked'}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Dynamic Next Immediate Step Card */}
      {workflow?.next_action && (
        <div className="bg-white p-6 rounded-2xl shadow-sm border border-slate-200 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider bg-amber-100 text-amber-900 border border-amber-300">
              <Sparkles className="w-3 h-3 text-amber-700" />
              Next Immediate Step
            </div>
            <h3 className="text-xl font-bold text-slate-950">
              {workflow.next_action_title || 'Continue Assessment Workflow'}
            </h3>
            <p className="text-sm text-slate-600 max-w-2xl">
              {workflow.next_action_desc || 'Advance the batch data processing pipeline according to verified requirements.'}
            </p>
          </div>

          <div className="shrink-0 flex items-center gap-3">
            {workflow.next_action === 'import_student_master' && (
              <button
                onClick={() => {
                  setActiveTab('student_master');
                  setShowImportModal(true);
                }}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2"
              >
                <UserPlus className="w-4 h-4" />
                Import Student Master
              </button>
            )}

            {workflow.next_action === 'upload_question_paper' && (
              <button
                onClick={() => setActiveTab('pipeline')}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2"
              >
                <Upload className="w-4 h-4" />
                Upload Question Paper
              </button>
            )}

            {workflow.next_action === 'upload_answer_key' && (
              <button
                onClick={() => setActiveTab('pipeline')}
                className="px-5 py-2.5 bg-amber-200 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2"
              >
                <Upload className="w-4 h-4" />
                Upload Answer Key
              </button>
            )}

            {workflow.next_action === 'upload_student_responses' && (
              <button
                onClick={() => setActiveTab('pipeline')}
                className="px-5 py-2.5 bg-amber-200 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2"
              >
                <Upload className="w-4 h-4" />
                Upload Responses
              </button>
            )}

            {(workflow.next_action === 'run_psychometric' || workflow.next_action === 'upload_psychometric') && (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setShowPsychometricModal(true)}
                  className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2"
                >
                  <Upload className="w-4 h-4" />
                  Upload Psychometric
                </button>
                <button
                  onClick={handleScorePsychometric}
                  disabled={scoringPsychometric}
                  className="px-4 py-2.5 bg-white hover:bg-slate-100 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2 disabled:opacity-50"
                >
                  {scoringPsychometric ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-amber-500" />}
                  Score Traits
                </button>
              </div>
            )}

            {workflow.next_action === 'run_evaluation' && (
              <button
                onClick={handleEvaluate}
                disabled={evaluating}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2 disabled:opacity-50"
              >
                {evaluating ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                Run Evaluation
              </button>
            )}

            {workflow.next_action === 'run_ai_analysis' && (
              <button
                onClick={handleRunAI}
                disabled={aiAnalyzing}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2 disabled:opacity-50"
              >
                {aiAnalyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                Run AI Intelligence
              </button>
            )}

            {workflow.next_action === 'generate_reports' && (
              <button
                onClick={handleGenerateReports}
                disabled={generatingReports}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2 disabled:opacity-50"
              >
                {generatingReports ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileText className="w-4 h-4" />}
                Generate 6-Page Reports
              </button>
            )}

            {workflow.next_action === 'review_reports' && (
              <button
                onClick={handleBulkApprove}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2"
              >
                <CheckCircle2 className="w-4 h-4" />
                Bulk Approve Reports
              </button>
            )}

            {workflow.next_action === 'publish_batch' && (
              <button
                onClick={handlePublish}
                disabled={publishing}
                className="px-5 py-2.5 bg-emerald-500 hover:bg-emerald-600 text-white font-bold rounded-xl shadow-sm transition-all inline-flex items-center gap-2 disabled:opacity-50"
              >
                {publishing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                Publish Batch
              </button>
            )}
          </div>
        </div>
      )}

      {/* Missing Psychometric Action Alert */}
      {(counts.evaluated_students || 0) > 0 && (counts.psychometric_completed || 0) === 0 && (
        <div className="p-4 sm:p-5 rounded-2xl bg-amber-50 border-2 border-amber-300 text-amber-950 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-6 h-6 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <h4 className="font-black text-sm uppercase tracking-wider text-amber-900">
                Psychometric Assessment Required
              </h4>
              <p className="text-xs text-amber-800 mt-0.5">
                Evaluation is complete for {counts.evaluated_students} students. Upload candidate psychometric response export or SJT survey responses to unlock AI Career Intelligence.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => setShowPsychometricModal(true)}
              className="px-4 py-2 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold text-xs rounded-xl shadow-sm inline-flex items-center gap-1.5 transition-colors"
            >
              <Upload className="w-3.5 h-3.5" />
              Upload Psychometric Responses
            </button>
            <button
              onClick={downloadPsychometricTemplate}
              className="px-3 py-2 bg-white hover:bg-amber-100 text-amber-900 border border-amber-300 font-bold text-xs rounded-xl shadow-sm inline-flex items-center gap-1.5 transition-colors"
            >
              <Download className="w-3.5 h-3.5" />
              Template (.csv)
            </button>
          </div>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-200 gap-8 overflow-x-auto">
        <button
          onClick={() => setActiveTab('student_master')}
          className={`pb-3 text-sm font-bold flex items-center gap-2 border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'student_master'
              ? 'border-amber-500 text-navy-950'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Users className="w-4 h-4" />
          Student Master ({counts.students_in_batch || 0})
        </button>

        <button
          onClick={() => setActiveTab('pipeline')}
          className={`pb-3 text-sm font-bold flex items-center gap-2 border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'pipeline'
              ? 'border-amber-500 text-navy-950'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Layers className="w-4 h-4" />
          Assessment Data & Pipeline
        </button>

        <button
          onClick={() => {
            setActiveTab('psychometric');
            fetchPsychometrics();
          }}
          className={`pb-3 text-sm font-bold flex items-center gap-2 border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'psychometric'
              ? 'border-amber-500 text-navy-950'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Sparkles className="w-4 h-4" />
          Psychometric Assessment ({counts.psychometric_completed || (psychometricData?.scored_count ?? 0)})
        </button>

        <button
          onClick={() => {
            setActiveTab('questions');
            fetchQuestions();
          }}
          className={`pb-3 text-sm font-bold flex items-center gap-2 border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'questions'
              ? 'border-amber-500 text-navy-950'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <FileSpreadsheet className="w-4 h-4" />
          Question Paper Preview ({counts.questions || 0})
        </button>

        <button
          onClick={() => {
            setActiveTab('reports');
            fetchReports();
          }}
          className={`pb-3 text-sm font-bold flex items-center gap-2 border-b-2 transition-colors ${
            activeTab === 'reports'
              ? 'border-amber-500 text-navy-950'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <FileText className="w-4 h-4" />
          Student Reports ({counts.reports_generated || 0})
        </button>
      </div>

      {/* TAB 1: STUDENT MASTER */}
      {activeTab === 'student_master' && (
        <div className="space-y-6">
          {/* Top Metric Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
            <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1">Total Enrolled</span>
              <div className="text-2xl font-black font-mono text-navy-950">{studentMasterList.length}</div>
              <span className="text-[11px] text-slate-500 mt-0.5 block">Batch Roster</span>
            </div>

            <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1">Responses</span>
              <div className="text-2xl font-black font-mono text-blue-700">
                {studentMasterStats?.responses_received ?? studentMasterList.filter(s => s.has_responses).length}
              </div>
              <span className="text-[11px] text-slate-500 mt-0.5 block">
                {studentMasterList.length > 0
                  ? `${Math.round(((studentMasterStats?.responses_received ?? studentMasterList.filter(s => s.has_responses).length) / studentMasterList.length) * 100)}% Coverage`
                  : '0% Coverage'}
              </span>
            </div>

            <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1">Evaluated</span>
              <div className="text-2xl font-black font-mono text-indigo-700">
                {studentMasterStats?.evaluated_count ?? studentMasterList.filter(s => s.evaluated).length}
              </div>
              <span className="text-[11px] text-slate-500 mt-0.5 block">Scored Deterministically</span>
            </div>

            <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1">Psychometrics</span>
              <div className="text-2xl font-black font-mono text-purple-700">
                {studentMasterStats?.psychometrics_count ?? studentMasterList.filter(s => s.has_psychometrics).length}
              </div>
              <span className="text-[11px] text-slate-500 mt-0.5 block">13 Trait Matrices</span>
            </div>

            <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs col-span-2 sm:col-span-1">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1">Reports Published</span>
              <div className="text-2xl font-black font-mono text-emerald-700">
                {studentMasterStats?.published_reports_count ?? studentMasterList.filter(s => s.report_status === 'PUBLISHED').length}
              </div>
              <span className="text-[11px] text-slate-500 mt-0.5 block">Certified 6-Page PDFs</span>
            </div>
          </div>

          {/* Action Toolbar & Filters */}
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-3">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              {/* Search & Main Filter */}
              <div className="flex flex-1 flex-wrap items-center gap-2">
                <div className="relative flex-1 min-w-[200px] max-w-sm">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    placeholder="Search USN, Name, Department..."
                    value={studentSearch}
                    onChange={(e) => {
                      setStudentSearch(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  />
                  {studentSearch && (
                    <button
                      onClick={() => setStudentSearch('')}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>

                {uniqueDepartments.length > 0 && (
                  <select
                    value={departmentFilter}
                    onChange={(e) => {
                      setDepartmentFilter(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="py-2 px-3 text-xs rounded-lg border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  >
                    <option value="">All Branches</option>
                    {uniqueDepartments.map((d: any) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                )}

                {/* Response Status Filter */}
                <select
                  value={responseStatusFilter}
                  onChange={(e: any) => {
                    setResponseStatusFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="py-2 px-3 text-xs rounded-lg border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                >
                  <option value="all">All Responses</option>
                  <option value="received">Responses Received</option>
                  <option value="missing">Responses Missing</option>
                </select>

                {/* Eval Status Filter */}
                <select
                  value={evalStatusFilter}
                  onChange={(e: any) => {
                    setEvalStatusFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="py-2 px-3 text-xs rounded-lg border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                >
                  <option value="all">All Evaluation</option>
                  <option value="evaluated">Evaluated</option>
                  <option value="pending">Pending Eval</option>
                </select>

                {/* Report Status Filter */}
                <select
                  value={reportStatusFilter}
                  onChange={(e) => {
                    setReportStatusFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="py-2 px-3 text-xs rounded-lg border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                >
                  <option value="all">All Report States</option>
                  <option value="PUBLISHED">PUBLISHED</option>
                  <option value="APPROVED">APPROVED</option>
                  <option value="UNDER_REVIEW">UNDER_REVIEW</option>
                  <option value="NOT_GENERATED">NOT_GENERATED</option>
                </select>
              </div>

              {/* Action Buttons */}
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => downloadTemplateFile('student_master_template.xlsx')}
                  className="px-2.5 py-1.5 text-xs font-semibold text-slate-700 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-lg transition-colors inline-flex items-center gap-1"
                  title="Download Excel Template"
                >
                  <Download className="w-3.5 h-3.5 text-slate-600" />
                  Download Template (.xlsx)
                </button>

                <button
                  type="button"
                  onClick={exportStudentMasterCsv}
                  disabled={filteredStudents.length === 0}
                  className="px-2.5 py-1.5 text-xs font-semibold text-blue-800 bg-blue-50 hover:bg-blue-100 border border-blue-200 rounded-lg transition-colors inline-flex items-center gap-1 disabled:opacity-40"
                  title="Export Filtered Student Master Roster CSV"
                >
                  <FileSpreadsheet className="w-3.5 h-3.5 text-blue-600" />
                  Export Roster (.csv)
                </button>

                <button
                  type="button"
                  onClick={exportStudentCredentials}
                  disabled={filteredStudents.length === 0}
                  className="px-2.5 py-1.5 text-xs font-bold text-emerald-900 bg-emerald-100 hover:bg-emerald-200 border border-emerald-300 rounded-lg transition-colors inline-flex items-center gap-1 disabled:opacity-40"
                  title="Export Student Logins & Initial Passwords CSV"
                >
                  <KeyRound className="w-3.5 h-3.5 text-emerald-700" />
                  Export Credentials (.csv)
                </button>

                <button
                  onClick={() => setShowImportModal(true)}
                  className="px-3 py-1.5 text-xs font-bold text-navy-950 bg-amber-400 hover:bg-amber-500 rounded-lg shadow-2xs transition-colors inline-flex items-center gap-1.5"
                >
                  <Upload className="w-3.5 h-3.5" />
                  Import Roster
                </button>

                <button
                  onClick={() => setShowAddStudentModal(true)}
                  className="px-3 py-1.5 text-xs font-bold text-white bg-navy-950 hover:bg-navy-900 rounded-lg shadow-2xs transition-colors inline-flex items-center gap-1.5"
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  Add Student
                </button>
              </div>
            </div>

            {/* Sort & Pagination Bar */}
            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 text-xs text-slate-500">
              <div className="flex items-center gap-3">
                <span className="font-medium">
                  Showing <b>{filteredStudents.length > 0 ? (currentPage - 1) * pageSize + 1 : 0}</b>–<b>{Math.min(currentPage * pageSize, filteredStudents.length)}</b> of <b>{filteredStudents.length}</b> students
                </span>

                <div className="flex items-center gap-1.5">
                  <span className="text-slate-400">Sort:</span>
                  <select
                    value={studentSortField}
                    onChange={(e: any) => setStudentSortField(e.target.value)}
                    className="py-1 px-2 text-xs rounded border border-slate-200 bg-white"
                  >
                    <option value="usn">USN</option>
                    <option value="name">Student Name</option>
                    <option value="percentage">Score %</option>
                    <option value="report_status">Report Status</option>
                  </select>
                  <button
                    onClick={() => setStudentSortOrder(studentSortOrder === 'asc' ? 'desc' : 'asc')}
                    className="px-2 py-1 text-slate-700 hover:text-slate-900 border border-slate-200 rounded bg-white text-xs font-bold inline-flex items-center gap-1"
                    title={`Sort ${studentSortOrder === 'asc' ? 'Descending' : 'Ascending'}`}
                  >
                    <ArrowUpDown className="w-3 h-3 text-slate-500" />
                    <span>{studentSortOrder === 'asc' ? 'Asc' : 'Desc'}</span>
                  </button>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <span className="text-slate-400">Rows per page:</span>
                <select
                  value={pageSize}
                  onChange={(e) => {
                    setPageSize(Number(e.target.value));
                    setCurrentPage(1);
                  }}
                  className="py-1 px-2 text-xs rounded border border-slate-200 bg-white"
                >
                  <option value={25}>25</option>
                  <option value={50}>50</option>
                  <option value={100}>100</option>
                </select>

                <div className="flex items-center gap-1 pl-2">
                  <button
                    onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                    disabled={currentPage <= 1}
                    className="p-1 rounded border border-slate-200 bg-white disabled:opacity-30 hover:bg-slate-50"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </button>
                  <span className="px-2 py-0.5 text-xs font-semibold">
                    Page {currentPage} of {totalPages}
                  </span>
                  <button
                    onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                    disabled={currentPage >= totalPages}
                    className="p-1 rounded border border-slate-200 bg-white disabled:opacity-30 hover:bg-slate-50"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Student Master Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            {loadingStudentMaster ? (
              <div className="p-12 text-center text-slate-500">
                <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2 text-amber-500" />
                Loading Student Master...
              </div>
            ) : paginatedStudents.length === 0 ? (
              <div className="p-12 text-center text-slate-500 space-y-3">
                <Users className="w-12 h-12 text-slate-300 mx-auto" />
                <h4 className="font-bold text-slate-800">No students match your current criteria</h4>
                <p className="text-sm text-slate-500 max-w-md mx-auto">
                  Try adjusting your search filters, or import a student roster to build this assessment batch.
                </p>
                <div className="pt-2 flex items-center justify-center gap-3">
                  <button
                    onClick={() => {
                      setStudentSearch('');
                      setDepartmentFilter('');
                      setResponseStatusFilter('all');
                      setEvalStatusFilter('all');
                      setReportStatusFilter('all');
                    }}
                    className="px-3.5 py-1.5 text-xs font-bold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg"
                  >
                    Reset Filters
                  </button>
                </div>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-600 text-xs uppercase tracking-wider border-b border-slate-200">
                    <tr>
                      <th className="px-4 py-3">USN</th>
                      <th className="px-4 py-3">Student Name</th>
                      <th className="px-4 py-3">Branch / Dept</th>
                      <th className="px-4 py-3">Sem / Sec</th>
                      <th className="px-4 py-3">Responses</th>
                      <th className="px-4 py-3">Evaluation</th>
                      <th className="px-4 py-3">Psychometrics</th>
                      <th className="px-4 py-3">Report Status</th>
                      <th className="px-4 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {paginatedStudents.map((s: any) => (
                      <tr key={s.id} className="hover:bg-slate-50/75 transition-colors">
                        <td className="px-4 py-3 font-mono font-bold text-navy-900 text-xs">
                          {s.usn}
                        </td>
                        <td className="px-4 py-3 font-semibold text-slate-900">
                          {s.name}
                          {s.email && <span className="block text-[11px] text-slate-400 font-normal">{s.email}</span>}
                        </td>
                        <td className="px-4 py-3 text-slate-600 text-xs">
                          {s.branch || s.department}
                        </td>
                        <td className="px-4 py-3 text-slate-600 text-xs">
                          Sem {s.semester} • Sec {s.section || 'A'}
                        </td>
                        <td className="px-4 py-3">
                          {s.has_responses ? (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                              <Check className="w-3 h-3 text-emerald-600" />
                              Received
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800">
                              Missing
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {s.evaluated ? (
                            <span className="font-bold text-indigo-900 text-xs">
                              {s.percentage}% ({s.score}/{s.max_score})
                            </span>
                          ) : (
                            <span className="text-slate-400 text-xs">Pending</span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          {s.has_psychometrics ? (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-purple-100 text-purple-800">
                              <Brain className="w-3 h-3 text-purple-600" />
                              Scored
                            </span>
                          ) : (
                            <span className="text-slate-400 text-xs">Pending</span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                            s.report_status === 'PUBLISHED'
                              ? 'bg-emerald-100 text-emerald-800'
                              : s.report_status === 'APPROVED'
                              ? 'bg-blue-100 text-blue-800'
                              : s.report_status === 'UNDER_REVIEW'
                              ? 'bg-purple-100 text-purple-800'
                              : 'bg-slate-100 text-slate-600'
                          }`}>
                            {s.report_status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <button
                              onClick={() => handleOpenStudentDetailModal(s)}
                              className="p-1.5 text-slate-500 hover:text-navy-950 hover:bg-slate-100 rounded transition-colors"
                              title="View / Edit Student Profile"
                            >
                              <Edit className="w-3.5 h-3.5" />
                            </button>
                            <button
                              onClick={() => handleRemoveStudentFromBatch(s.id, s.name)}
                              className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded transition-colors"
                              title="Remove from batch"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: ASSESSMENT DATA & PIPELINE */}
      {activeTab === 'pipeline' && (
        <div className="space-y-6">
          {/* Upload Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* 1. Question Paper Card */}
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider bg-blue-100 text-blue-900">
                    Stage 3A: Question Paper
                  </span>
                  {counts.questions > 0 ? (
                    <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-600">
                      <CheckCircle2 className="w-4 h-4" /> Extracted
                    </span>
                  ) : (
                    <span className="text-xs font-semibold text-amber-600">Required</span>
                  )}
                </div>
                <h4 className="font-bold text-navy-950">Master Question Paper</h4>
                <p className="text-xs text-slate-500 mt-1 mb-2">
                  Upload examination questions with sections and topics (.xlsx, .csv, .docx, .pdf).
                </p>

                <div className="flex flex-wrap gap-1.5 mb-3">
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('assessment_question_template.xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-blue-600" /> Download Template (.xlsx)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('assessment_question_template.csv')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-blue-600" /> Download Template (.csv)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('assessment_question_sample.xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-blue-800 bg-blue-50 hover:bg-blue-100 border border-blue-200 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <FileSpreadsheet className="w-3 h-3" /> Sample Question Paper (.xlsx)
                  </button>
                </div>

                {counts.questions > 0 && (
                  <div className="p-3 bg-slate-50 rounded-xl mb-4 border border-slate-200 text-xs space-y-1">
                    <p className="font-semibold text-slate-800">{counts.questions} Questions Configured</p>
                    <p className="text-slate-500">Technical • Verbal • Aptitude</p>
                  </div>
                )}
              </div>

              <div className="space-y-2">
                <input
                  type="file"
                  accept=".csv,.xlsx,.xls,.docx,.pdf"
                  onChange={(e) => setQpFile(e.target.files?.[0] || null)}
                  className="block w-full text-xs text-navy-950 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                />
             <button
  type="button"
  onClick={handleUploadQP}
  disabled={!qpFile || uploadingQp}
  className="w-full py-2 font-bold rounded-xl text-xs shadow-sm transition-all flex items-center justify-center gap-2"
  style={{
    backgroundColor: !qpFile || uploadingQp ? '#e2e8f0' : '#1e244f',
    color: !qpFile || uploadingQp ? '#334155' : '#ffffff',
    opacity: 1,
    cursor: !qpFile || uploadingQp ? 'not-allowed' : 'pointer'
  }}
>
  {uploadingQp ? (
    <Loader2 className="w-3.5 h-3.5 animate-spin" />
  ) : (
    <Upload className="w-3.5 h-3.5" />
  )}
  <span>Upload Question Paper</span>
</button>
                {counts.questions > 0 && (
                  <button
                    type="button"
                    onClick={() => setActiveTab('questions')}
                    className="w-full py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-xl text-xs transition-colors flex items-center justify-center gap-1.5"
                  >
                    <Eye className="w-3.5 h-3.5 text-blue-600" /> Preview Extracted Questions ({counts.questions})
                  </button>
                )}
              </div>
            </div>

            {/* 2. Answer Key Card */}
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider bg-purple-100 text-purple-900">
                    Stage 3B: Answer Key
                  </span>
                  {batch?.is_answer_key_verified ? (
                    <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-600">
                      <CheckCircle2 className="w-4 h-4" /> Verified
                    </span>
                  ) : (
                    <span className="text-xs font-semibold text-amber-600">Required</span>
                  )}
                </div>
                <h4 className="font-bold text-navy-950">Exam Answer Key</h4>
                <p className="text-xs text-slate-500 mt-1 mb-2">
                  Upload key mapping Question Number to Correct Option (A, B, C, D) (.csv, .xlsx).
                </p>

                <div className="flex flex-wrap gap-1.5 mb-3">
                  <button
                    type="button"
                    onClick={() => downloadBatchAnswerKeyTemplate('xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-purple-600" /> Download Template (.xlsx)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadBatchAnswerKeyTemplate('csv')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-purple-600" /> Download Template (.csv)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('answer_key_sample.xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-purple-800 bg-purple-50 hover:bg-purple-100 border border-purple-200 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <FileSpreadsheet className="w-3 h-3" /> Sample Answer Key (.xlsx)
                  </button>
                </div>

                {batch?.is_answer_key_verified && (
                  <div className="p-3 bg-emerald-50 rounded-xl mb-4 border border-emerald-200 text-xs space-y-1">
                    <p className="font-semibold text-emerald-900">Answer Key Attached & Verified</p>
                    <p className="text-emerald-700">Validated for evaluation</p>
                  </div>
                )}
                <div className="p-3 bg-amber-50 rounded-xl border border-amber-200 text-xs space-y-1 mt-2">
                  <p className="font-semibold text-amber-900">Before uploading the Exam Answer Key</p>
                  <p className="text-amber-800">
                    Download the above template first so the generated Fingerprints align with your uploaded Question Paper.
                  </p>
                </div>
              </div>

             <div className="space-y-2">
  <input
    type="file"
    accept=".csv,.xlsx,.xls"
    onChange={(e) => setAkFile(e.target.files?.[0] || null)}
    className="block w-full text-xs text-navy-950 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-purple-50 file:text-purple-700 hover:file:bg-purple-100"
  />

  <button
    type="button"
    onClick={handleUploadAK}
    disabled={!akFile || uploadingAk}
    className="w-full py-2 font-bold rounded-xl text-xs shadow-sm transition-all flex items-center justify-center gap-2"
    style={{
      backgroundColor: !akFile || uploadingAk ? '#e2e8f0' : '#1e244f',
      color: !akFile || uploadingAk ? '#334155' : '#ffffff',
      opacity: 1,
      cursor: !akFile || uploadingAk ? 'not-allowed' : 'pointer'
    }}
  >
    {uploadingAk ? (
      <Loader2 className="w-3.5 h-3.5 animate-spin" />
    ) : (
      <Upload className="w-3.5 h-3.5" />
    )}
    <span>Upload Answer Key</span>
  </button>
</div>
            </div>

            {/* 3. Student Responses Card */}
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider bg-emerald-100 text-emerald-900">
                    Stage 3C: Student Responses
                  </span>
                  {counts.responses_received > 0 ? (
                    <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-600">
                      <CheckCircle2 className="w-4 h-4" /> Uploaded
                    </span>
                  ) : (
                    <span className="text-xs font-semibold text-amber-600">Required</span>
                  )}
                </div>
                <h4 className="font-bold text-navy-950">Student Response Sheet</h4>
                <p className="text-xs text-slate-500 mt-1 mb-2">
                  Upload submitted student answer matrix matching USNs to answers (.csv, .xlsx).
                </p>

                <div className="flex flex-wrap gap-1.5 mb-3">
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('student_response_template.xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-emerald-600" /> Download Template (.xlsx)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('student_response_template.csv')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-emerald-600" /> Download Template (.csv)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('student_response_sample.xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-emerald-800 bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <FileSpreadsheet className="w-3 h-3" /> Sample Response Sheet (.xlsx)
                  </button>
                </div>

                {counts.responses_received > 0 && (
                  <div className="p-3 bg-emerald-50 rounded-xl mb-4 border border-emerald-200 text-xs space-y-1">
                    <p className="font-semibold text-emerald-900">{counts.responses_received} Students Mapped</p>
                    <p className="text-emerald-700">{counts.response_records || 0} Total Records</p>
                  </div>
                )}
              </div>

             <div className="space-y-2">
  <input
    type="file"
    accept=".csv,.xlsx,.xls"
    onChange={(e) => setRespFile(e.target.files?.[0] || null)}
    className="block w-full text-xs text-navy-950 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-emerald-50 file:text-emerald-700 hover:file:bg-emerald-100"
  />

  <button
    type="button"
    onClick={handleUploadResp}
    disabled={!respFile || uploadingResp}
    className="w-full py-2 font-bold rounded-xl text-xs shadow-sm transition-all flex items-center justify-center gap-2"
    style={{
      backgroundColor: !respFile || uploadingResp ? '#e2e8f0' : '#1e244f',
      color: !respFile || uploadingResp ? '#334155' : '#ffffff',
      opacity: 1,
      cursor: !respFile || uploadingResp ? 'not-allowed' : 'pointer'
    }}
  >
    {uploadingResp ? (
      <Loader2 className="w-3.5 h-3.5 animate-spin" />
    ) : (
      <Upload className="w-3.5 h-3.5" />
    )}
    <span>Upload Student Responses</span>
  </button>
</div>

            </div>
          </div>

          {/* Stage 4: Validation & Response Mapping Card */}
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider bg-teal-100 text-teal-900 border border-teal-200">
                  Stage 4: Validation & Response Mapping
                </span>
                {counts.responses_received > 0 && counts.students_in_batch > 0 ? (
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-600">
                    <CheckCircle2 className="w-4 h-4" /> Mapped
                  </span>
                ) : counts.responses_received > 0 ? (
                  <span className="text-xs font-semibold text-amber-600">Responses Staged</span>
                ) : (
                  <span className="text-xs font-semibold text-slate-400">Waiting for Data</span>
                )}
              </div>
              <h4 className="font-bold text-navy-950">Candidate Response Mapping & Integrity Check</h4>
              <p className="text-xs text-slate-500 mt-1 mb-3">
                Verifies submitted USNs against the official Student Master roster, checking for duplicate submissions and missing students.
              </p>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-3">
                <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Enrolled Roster</span>
                  <span className="text-base font-bold text-navy-950 font-mono">{counts.students_in_batch || 0}</span>
                </div>
                <div className="p-2.5 bg-emerald-50 rounded-xl border border-emerald-200">
                  <span className="text-[10px] uppercase font-bold text-emerald-800 block">Mapped Responses</span>
                  <span className="text-base font-bold text-emerald-700 font-mono">{counts.responses_received || 0}</span>
                </div>
                <div className="p-2.5 bg-purple-50 rounded-xl border border-purple-200">
                  <span className="text-[10px] uppercase font-bold text-purple-800 block">Answer Key</span>
                  <span className="text-base font-bold text-purple-700">{batch?.is_answer_key_verified ? 'Verified' : 'Pending'}</span>
                </div>
                <div className="p-2.5 bg-blue-50 rounded-xl border border-blue-200">
                  <span className="text-[10px] uppercase font-bold text-blue-800 block">Questions Config</span>
                  <span className="text-base font-bold text-navy-950 font-mono">{counts.questions || 0}</span>
                </div>
              </div>

              {counts.students_in_batch === 0 && counts.responses_received > 0 && (
                <div className="p-3 bg-amber-50 rounded-xl border border-amber-300 text-xs text-amber-900 mb-3 space-y-1">
                  <p className="font-bold flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4 text-amber-600" />
                    Student Master is empty for this batch
                  </p>
                  <p className="text-amber-800">
                    We detected response records in the uploaded file. You can populate the batch Student Master directly from these records.
                  </p>
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100">
              <button
                type="button"
                onClick={() => {
                  fetchBatchDetails();
                  fetchStudentMaster();
                  fetchValidationReport();
                }}
                className="px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-xl text-xs transition-colors inline-flex items-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5 text-slate-500" /> Validate & Sync Mapping
              </button>

              <button
                type="button"
                onClick={() => setActiveTab('student_master')}
                className="px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-xl text-xs transition-colors inline-flex items-center gap-1.5"
              >
                <Users className="w-3.5 h-3.5 text-slate-500" /> View Student Roster
              </button>

              {counts.students_in_batch === 0 && counts.responses_received > 0 && (
                <button
                  type="button"
                  onClick={handleCreateStudentMasterFromResponses}
                  disabled={creatingFromResponses}
                  className="px-4 py-2 bg-amber-500 hover:bg-amber-600 text-navy-950 font-bold rounded-xl text-xs shadow-sm transition-all inline-flex items-center gap-1.5"
                >
                  {creatingFromResponses ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <UserPlus className="w-3.5 h-3.5" />}
                  Create Student Master from Responses
                </button>
              )}
            </div>
          </div>

          {/* Pipeline Execution Stages Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Stage 5: Deterministic Evaluation */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Stage 5: Evaluation</span>
                <span className={`px-2.5 py-1 text-xs font-bold rounded-full ${
                  counts.evaluated_students > 0 ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
                }`}>
                  {counts.evaluated_students > 0 ? `${counts.evaluated_students} Evaluated` : 'Pending'}
                </span>
              </div>
              <div>
                <h4 className="text-lg font-bold text-navy-950">Deterministic Algorithmic Evaluation</h4>
                <p className="text-xs text-slate-500 mt-1">
                  Scores student responses against the verified answer key to calculate exact module accuracy, section marks, and topic breakdowns.
                </p>
              </div>

              {stages.evaluation?.lock_reason && (
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 flex items-start gap-2">
                  <Lock className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                  <span>{stages.evaluation.lock_reason}</span>
                </div>
              )}

             <div className="flex flex-wrap gap-2">
  <button
    type="button"
    onClick={handleEvaluate}
    disabled={evaluating || Boolean(stages.evaluation?.lock_reason)}
    className="flex-1 py-2.5 font-bold rounded-xl text-sm shadow-sm transition-all flex items-center justify-center gap-2"
    style={{
      backgroundColor:
        evaluating || Boolean(stages.evaluation?.lock_reason)
          ? '#e2e8f0'
          : '#1e244f',
      color:
        evaluating || Boolean(stages.evaluation?.lock_reason)
          ? '#334155'
          : '#ffffff',
      opacity: 1,
      cursor:
        evaluating || Boolean(stages.evaluation?.lock_reason)
          ? 'not-allowed'
          : 'pointer'
    }}
  >
    {evaluating ? (
      <Loader2 className="w-4 h-4 animate-spin" />
    ) : (
      <CheckCircle2 className="w-4 h-4" />
    )}
    <span>Run Evaluation</span>
  </button>

  {counts.evaluated_students > 0 && (
    <button
      type="button"
      onClick={() => setActiveTab('student_master')}
      className="px-4 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold rounded-xl text-sm transition-colors inline-flex items-center gap-1.5"
    >
      View Marks
    </button>
  )}
</div>
            </div>

            {/* Stage 6: Psychometric Assessment */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Stage 6: Psychometric</span>
                <span className={`px-2.5 py-1 text-xs font-bold rounded-full ${
                  counts.psychometric_completed > 0 ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
                }`}>
                  {counts.psychometric_completed > 0 ? `${counts.psychometric_completed} Scored` : 'Pending'}
                </span>
              </div>
              <div>
                <h4 className="text-lg font-bold text-navy-950">Psychometric Assessment & 13-Trait Engine</h4>
                <p className="text-xs text-slate-500 mt-1 mb-2">
                  Upload candidate psychometric response export or SJT survey responses and evaluate 13 behavioural competencies.
                </p>

                <div className="flex flex-wrap gap-1.5 mb-3">
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('psychometric_response_template.xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-purple-600" /> Download Template (.xlsx)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('psychometric_response_template.csv')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-300 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3 text-purple-600" /> Download Template (.csv)
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('psychometric_response_sample.xlsx')}
                    className="px-2.5 py-1 text-[11px] font-semibold text-purple-800 bg-purple-50 hover:bg-purple-100 border border-purple-200 rounded-md transition-colors inline-flex items-center gap-1"
                  >
                    <FileSpreadsheet className="w-3 h-3" /> Sample Responses (.xlsx)
                  </button>
                </div>
              </div>

              {stages.psychometric?.lock_reason && (
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 flex items-start gap-2">
                  <Lock className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                  <span>{stages.psychometric.lock_reason}</span>
                </div>
              )}

              <div className="flex flex-wrap gap-2">

  {/* Upload Psychometric Responses */}
  <button
    type="button"
    onClick={() => setShowPsychometricModal(true)}
    disabled={Boolean(stages.psychometric?.lock_reason)}
    className="flex-1 py-2.5 font-bold rounded-xl text-xs sm:text-sm shadow-sm transition-all flex items-center justify-center gap-1.5"
    style={{
      backgroundColor: stages.psychometric?.lock_reason
        ? '#e2e8f0'
        : '#fbbf24',
      color: stages.psychometric?.lock_reason
        ? '#334155'
        : '#1e244f',
      opacity: 1,
      cursor: stages.psychometric?.lock_reason
        ? 'not-allowed'
        : 'pointer'
    }}
  >
    <Upload className="w-4 h-4" />
    <span>Upload Responses</span>
  </button>

  {/* Score Psychometric Traits */}
  <button
    type="button"
    onClick={handleScorePsychometric}
    disabled={scoringPsychometric || Boolean(stages.psychometric?.lock_reason)}
    className="flex-1 py-2.5 font-bold rounded-xl text-xs sm:text-sm shadow-sm transition-all flex items-center justify-center gap-1.5"
    style={{
      backgroundColor:
        scoringPsychometric || Boolean(stages.psychometric?.lock_reason)
          ? '#e2e8f0'
          : '#1e244f',
      color:
        scoringPsychometric || Boolean(stages.psychometric?.lock_reason)
          ? '#334155'
          : '#ffffff',
      opacity: 1,
      cursor:
        scoringPsychometric || Boolean(stages.psychometric?.lock_reason)
          ? 'not-allowed'
          : 'pointer'
    }}
  >
    {scoringPsychometric ? (
      <Loader2 className="w-4 h-4 animate-spin" />
    ) : (
      <Sparkles className="w-4 h-4 text-amber-400" />
    )}
    <span>Score Traits</span>
  </button>

  {/* Open Conversion Wizard */}
  <button
    type="button"
    onClick={() => navigate('/admin/psychometric')}
    className="px-3 py-2.5 bg-purple-50 hover:bg-purple-100 text-purple-900 border border-purple-200 font-bold rounded-xl text-xs transition-colors inline-flex items-center gap-1"
  >
    <Brain className="w-3.5 h-3.5 text-purple-700" />
    <span>Open Conversion Wizard</span>
  </button>

</div>
            </div>

            {/* Stage 7 & 8: Unified Asynchronous AI Career Intelligence & 6-Page Reports */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Stage 7 & 8</span>
                  <span className="px-2 py-0.5 bg-indigo-50 text-indigo-700 font-bold text-xs rounded-md border border-indigo-200">
                    Unified Autonomous Worker
                  </span>
                </div>
                <span className={`px-2.5 py-1 text-xs font-bold rounded-full ${
                  (processingStatus?.reports?.generated || counts.reports_generated) > 0
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-slate-100 text-slate-600'
                }`}>
                  {processingStatus?.reports?.generated || counts.reports_generated || 0} / {processingStatus?.total_students || counts.total_students || 0} Reports Generated
                </span>
              </div>

              <div>
                <h4 className="text-lg font-bold text-slate-900">AI Career Intelligence & 6-Page Reports</h4>
                <p className="text-xs text-slate-500 mt-1">
                  Executes structured AI career analysis per student, calculates skill gaps, and immediately compiles verified 6-page PDF diagnostic reports.
                </p>
              </div>

              {/* Real-time Progress Bar & Telemetry */}
              {processingStatus && (
                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
                  <div className="flex items-center justify-between text-xs font-bold text-slate-700">
                    <span>Batch AI & Report Pipeline Progress</span>
                    <span className="font-mono text-indigo-900">{processingStatus.overall_progress}%</span>
                  </div>

                  <div className="w-full bg-slate-200 h-2.5 rounded-full overflow-hidden">
                    <div
                      className="bg-indigo-600 h-2.5 rounded-full transition-all duration-300"
                      style={{ width: `${Math.min(100, processingStatus.overall_progress)}%` }}
                    />
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1 text-center">
                    <div className="bg-white p-2 rounded-lg border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Completed</span>
                      <span className="text-sm font-bold text-emerald-600 font-mono">
                        {processingStatus.reports?.generated || 0}
                      </span>
                    </div>
                    <div className="bg-white p-2 rounded-lg border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Processing</span>
                      <span className="text-sm font-bold text-blue-600 font-mono">
                        {processingStatus.ai?.processing || 0}
                      </span>
                    </div>
                    <div className="bg-white p-2 rounded-lg border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Remaining</span>
                      <span className="text-sm font-bold text-slate-700 font-mono">
                        {processingStatus.reports?.remaining || 0}
                      </span>
                    </div>
                    <div className="bg-white p-2 rounded-lg border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Failed</span>
                      <span className="text-sm font-bold text-rose-600 font-mono">
                        {processingStatus.ai?.failed || 0}
                      </span>
                    </div>
                  </div>

                  {/* AI Provider Telemetry Row */}
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-200 text-[11px] text-slate-600">
                    <div className="flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5 text-amber-500" />
                      <span>Provider: <b className="text-slate-800">{processingStatus.provider}</b> ({processingStatus.model})</span>
                    </div>
                    <div>
                      <span>Tokens: <b className="font-mono text-slate-800">{processingStatus.api_usage?.total_tokens?.toLocaleString() || 0}</b></span>
                      <span className="mx-1.5">•</span>
                      <span>Cost: <b className="font-mono text-slate-800">₹{processingStatus.api_usage?.estimated_inr?.toFixed(2) || '0.00'}</b></span>
                    </div>
                  </div>

                  {/* Telemetry Toggle */}
                  <button
                    type="button"
                    onClick={() => setShowTelemetryDetails(!showTelemetryDetails)}
                    className="text-indigo-600 hover:text-indigo-800 text-[11px] font-bold inline-flex items-center gap-1 pt-1 cursor-pointer"
                  >
                    {showTelemetryDetails ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                    {showTelemetryDetails ? 'Hide AI Execution Telemetry' : 'View AI Execution Telemetry'}
                  </button>

                  {/* Expandable Telemetry Table */}
                  {showTelemetryDetails && (
                    <div className="overflow-x-auto max-h-48 border border-slate-200 rounded-lg bg-white mt-2">
                      <table className="w-full text-left text-[11px]">
                        <thead className="bg-slate-100 text-slate-600 uppercase font-bold sticky top-0">
                          <tr>
                            <th className="p-2">USN</th>
                            <th className="p-2">Provider</th>
                            <th className="p-2">Tokens</th>
                            <th className="p-2">Cost (INR)</th>
                            <th className="p-2">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {processingStatus.students?.map((st: any) => (
                            <tr key={st.student_id}>
                              <td className="p-2 font-mono font-bold text-slate-800">{st.usn}</td>
                              <td className="p-2 text-slate-600">{st.provider}</td>
                              <td className="p-2 font-mono text-slate-700">{st.total_tokens?.toLocaleString() || 0}</td>
                              <td className="p-2 font-mono text-slate-700">₹{st.estimated_inr?.toFixed(2) || '0.00'}</td>
                              <td className="p-2">
                                <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                                  st.ai_status === 'COMPLETED' ? 'bg-emerald-100 text-emerald-800' :
                                  st.ai_status === 'PROCESSING' ? 'bg-blue-100 text-blue-800 animate-pulse' :
                                  st.ai_status === 'FAILED' ? 'bg-rose-100 text-rose-800' : 'bg-slate-100 text-slate-600'
                                }`}>
                                  {st.ai_status}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}

              {stages.ai_analysis?.lock_reason && (
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 flex items-start gap-2">
                  <Lock className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                  <span>{stages.ai_analysis.lock_reason}</span>
                </div>
              )}

              {/* Dynamic Action Buttons */}
              <div className="flex flex-wrap gap-2">
                {processingStatus?.active_job?.status === 'PROCESSING' ? (
                  <>
                    <button
                      disabled
                      className="flex-1 py-2.5 bg-indigo-900 text-white font-bold rounded-xl text-sm shadow-sm opacity-90 flex items-center justify-center gap-2 cursor-wait"
                    >
                      <Loader2 className="w-4 h-4 animate-spin" />
                      AI Analysis & Reports Processing...
                    </button>
                    <button
                      type="button"
                      onClick={handleCancelAIJob}
                      className="px-4 py-2.5 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-bold rounded-xl text-sm transition-colors cursor-pointer"
                    >
                      Cancel Job
                    </button>
                  </>
                ) : (processingStatus?.ai?.failed || 0) > 0 ? (
                  <>
                    <button
                      type="button"
                      onClick={handleRetryFailedAI}
                      disabled={aiAnalyzing}
                      className="flex-1 py-2.5 bg-rose-600 hover:bg-rose-700 text-white font-bold rounded-xl text-sm shadow-sm transition-all flex items-center justify-center gap-2 cursor-pointer"
                    >
                      {aiAnalyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
                      Retry {processingStatus.ai.failed} Failed Students
                    </button>
                    {(processingStatus?.reports?.remaining || 0) > 0 && (
                      <button
                        type="button"
                        onClick={() => handleStartAIJob(false)}
                        disabled={aiAnalyzing}
                        className="px-4 py-2.5 bg-indigo-900 hover:bg-indigo-950 text-white font-bold rounded-xl text-sm shadow-sm transition-all flex items-center justify-center gap-2 cursor-pointer"
                      >
                        Continue Processing
                      </button>
                    )}
                  </>
                ) : (processingStatus?.reports?.remaining || 0) > 0 ? (
                  <button
                    type="button"
                    onClick={() => handleStartAIJob(false)}
                    disabled={aiAnalyzing || Boolean(stages.ai_analysis?.lock_reason)}
                    className="w-full py-2.5 bg-indigo-900 hover:bg-indigo-950 text-white font-bold rounded-xl text-sm shadow-sm transition-all disabled:opacity-40 flex items-center justify-center gap-2 cursor-pointer"
                  >
                    {aiAnalyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-amber-400" />}
                    {(processingStatus?.reports?.generated || 0) > 0 ? 'Continue Processing Remaining Students' : 'Start AI Career Analysis & Reports'}
                  </button>
                ) : (
                  <div className="w-full space-y-2">
                    <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 font-semibold flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                        <span>All student reports successfully generated & ready for review.</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => setShowRegenerateConfirm(true)}
                        className="text-xs font-bold text-emerald-900 hover:underline cursor-pointer"
                      >
                        Regenerate All
                      </button>
                    </div>

                    {showRegenerateConfirm && (
                      <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900 space-y-2">
                        <p className="font-bold">Are you sure you want to re-run AI for all completed students?</p>
                        <p className="text-[11px] text-amber-800">This will call the AI provider again and increment report versions.</p>
                        <div className="flex gap-2 pt-1">
                          <button
                            type="button"
                            onClick={() => handleStartAIJob(true)}
                            className="px-3 py-1.5 bg-amber-600 hover:bg-amber-700 text-white font-bold rounded-lg cursor-pointer"
                          >
                            Confirm Regenerate
                          </button>
                          <button
                            type="button"
                            onClick={() => setShowRegenerateConfirm(false)}
                            className="px-3 py-1.5 bg-white border border-slate-300 text-slate-700 font-semibold rounded-lg cursor-pointer"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => setActiveTab('reports')}
                  className="w-full py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-xl text-xs transition-colors flex items-center justify-center gap-1.5"
                >
                  <FileText className="w-3.5 h-3.5 text-indigo-600" /> View Report Status & Inventory
                </button>
              </div>
            </div>

            {/* Stage 9 & 10: Review & Publish */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Stage 9 & 10</span>
                <span className={`px-2.5 py-1 text-xs font-bold rounded-full ${
                  batch?.is_published ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
                }`}>
                  {batch?.is_published ? 'Published & Live' : 'Pending QA'}
                </span>
              </div>
              <div>
                <h4 className="text-lg font-bold text-navy-950">Review, Approve & Publish</h4>
                <p className="text-xs text-slate-500 mt-1">
                  Perform operations QA approval and publish the batch live to Institutional TPO and Student dashboards.
                </p>
              </div>

              {stages.publication?.lock_reason && (
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 flex items-start gap-2">
                  <Lock className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                  <span>{stages.publication.lock_reason}</span>
                </div>
              )}

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setActiveTab('reports')}
                  className="px-3 py-2.5 bg-slate-100 hover:bg-slate-200 text-navy-950 font-bold rounded-xl text-xs transition-colors flex items-center justify-center gap-1.5"
                >
                  <Eye className="w-3.5 h-3.5 text-slate-600" />
                  Review Reports
                </button>

                <button
                  onClick={handleBulkApprove}
                  disabled={counts.reports_generated === 0}
                  className="flex-1 py-2.5 bg-slate-100 hover:bg-slate-200 text-navy-950 font-bold rounded-xl text-xs sm:text-sm transition-all disabled:opacity-40 flex items-center justify-center gap-1.5"
                >
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  Bulk Approve
                </button>

                <button
                  onClick={handlePublish}
                  disabled={publishing || counts.reports_approved === 0}
                  className="flex-1 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-xl text-xs sm:text-sm shadow-sm transition-all disabled:opacity-40 flex items-center justify-center gap-2"
                >
                  {publishing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                  Publish Live
                </button>
              </div>

              {(processingStatus?.reports?.generated || counts.reports_generated || 0) > 0 && (
                <button
                  type="button"
                  onClick={handleDownloadBatchZip}
                  className="w-full py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold rounded-xl text-xs shadow-sm transition-all flex items-center justify-center gap-1.5 cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download All Reports (ZIP Archive)
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB: PSYCHOMETRIC ASSESSMENT */}
      {activeTab === 'psychometric' && (
        <div className="space-y-6">
          {/* Psychometric Header Card */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider bg-purple-100 text-purple-800 border border-purple-200">
                    Stage 6 Module
                  </span>
                  <span className="text-xs font-semibold text-slate-500">13-Trait Behavioural Engine</span>
                </div>
                <h3 className="text-xl font-bold text-navy-950 mt-1">Psychometric Assessment & Trait Profiles</h3>
                <p className="text-xs text-slate-500 mt-0.5 max-w-2xl">
                  Evaluates 13 behavioural competencies including Leadership, Analytical Thinking, Teamwork, Adaptability, and Resilience for candidate career mapping.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => setShowPsychometricModal(true)}
                  className="px-4 py-2.5 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold text-xs rounded-xl shadow-sm inline-flex items-center gap-1.5 transition-colors"
                >
                  <Upload className="w-4 h-4" />
                  Upload Responses
                </button>
                <button
                  onClick={handleScorePsychometric}
                  disabled={scoringPsychometric}
                  className="px-4 py-2.5 bg-navy-950 hover:bg-navy-900 text-white font-bold text-xs rounded-xl shadow-sm inline-flex items-center gap-1.5 transition-colors disabled:opacity-50"
                >
                  {scoringPsychometric ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-amber-400" />}
                  Run Scoring
                </button>
                <button
                  onClick={downloadPsychometricTemplate}
                  className="px-3 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs rounded-xl inline-flex items-center gap-1.5 transition-colors"
                >
                  <Download className="w-3.5 h-3.5" />
                  Template (.csv)
                </button>
              </div>
            </div>

            {/* Psychometric Stats Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-4 border-t border-slate-100">
              <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Students in Batch</span>
                <div className="text-xl font-bold text-navy-950 mt-0.5">
                  {psychometricData?.total_students ?? counts.students_in_batch ?? 0}
                </div>
              </div>
              <div className="p-3.5 bg-emerald-50 rounded-xl border border-emerald-200">
                <span className="text-xs font-semibold text-emerald-800 uppercase tracking-wider">Scored Profiles</span>
                <div className="text-xl font-bold text-emerald-700 mt-0.5">
                  {psychometricData?.scored_count ?? counts.psychometric_completed ?? 0}
                </div>
              </div>
              <div className="p-3.5 bg-amber-50 rounded-xl border border-amber-200">
                <span className="text-xs font-semibold text-amber-800 uppercase tracking-wider">Unassessed</span>
                <div className="text-xl font-bold text-amber-700 mt-0.5">
                  {Math.max(0, (psychometricData?.total_students ?? counts.students_in_batch ?? 0) - (psychometricData?.scored_count ?? counts.psychometric_completed ?? 0))}
                </div>
              </div>
              <div className="p-3.5 bg-purple-50 rounded-xl border border-purple-200">
                <span className="text-xs font-semibold text-purple-800 uppercase tracking-wider">Trait Dimensions</span>
                <div className="text-xl font-bold text-purple-800 mt-0.5">
                  13 Traits
                </div>
              </div>
            </div>
          </div>

          {/* Student Trait Matrix */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden p-6 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <h4 className="font-bold text-navy-950 text-base">Student Psychometric Matrix</h4>
                <p className="text-xs text-slate-500">Calculated trait competencies and dominant behavioural strengths</p>
              </div>

              <div className="w-full sm:w-64">
                <div className="relative">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    placeholder="Search by USN or Name..."
                    value={psychometricSearch}
                    onChange={(e) => setPsychometricSearch(e.target.value)}
                    className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-1 focus:ring-amber-500"
                  />
                </div>
              </div>
            </div>

            {loadingPsychometric ? (
              <div className="p-12 text-center text-slate-500">
                <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2 text-amber-500" />
                Loading Psychometric Profiles...
              </div>
            ) : (!psychometricData?.students || psychometricData.students.length === 0) ? (
              <div className="p-12 text-center text-slate-500 space-y-3">
                <Sparkles className="w-12 h-12 text-slate-300 mx-auto" />
                <div>
                  <p className="font-bold text-slate-700">No Psychometric Data Uploaded</p>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Upload the batch psychometric response sheet or run trait scoring.
                  </p>
                </div>
                <button
                  onClick={() => setShowPsychometricModal(true)}
                  className="px-4 py-2 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold text-xs rounded-xl shadow-sm inline-flex items-center gap-1.5"
                >
                  <Upload className="w-3.5 h-3.5" />
                  Upload Psychometric Responses
                </button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider border-b border-slate-200">
                    <tr>
                      <th className="px-4 py-3">Student Details</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Dominant Traits</th>
                      <th className="px-4 py-3">Key Trait Scores</th>
                      <th className="px-4 py-3">Behavioural Summary</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {psychometricData.students
                      .filter((s: any) =>
                        psychometricSearch === '' ||
                        s.name.toLowerCase().includes(psychometricSearch.toLowerCase()) ||
                        s.usn.toLowerCase().includes(psychometricSearch.toLowerCase())
                      )
                      .map((st: any) => (
                        <tr key={st.student_id} className="hover:bg-slate-50/75">
                          <td className="px-4 py-3">
                            <div className="font-bold text-slate-900">{st.name}</div>
                            <div className="font-mono text-[11px] text-slate-500">{st.usn} • {st.branch}</div>
                          </td>
                          <td className="px-4 py-3">
                            {st.is_scored ? (
                              <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 font-bold rounded text-[10px]">
                                Scored
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 bg-amber-100 text-amber-800 font-bold rounded text-[10px]">
                                Unassessed
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex flex-wrap gap-1 max-w-xs">
                              {st.dominant_traits && st.dominant_traits.length > 0 ? (
                                st.dominant_traits.map((trait: string, idx: number) => (
                                  <span
                                    key={idx}
                                    className="px-2 py-0.5 bg-purple-50 text-purple-900 border border-purple-200 rounded font-semibold text-[10px]"
                                  >
                                    {trait}
                                  </span>
                                ))
                              ) : (
                                <span className="text-slate-400 italic text-[11px]">Pending</span>
                              )}
                            </div>
                          </td>
                          <td className="px-4 py-3">
                            {st.trait_scores && Object.keys(st.trait_scores).length > 0 ? (
                              <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] min-w-[200px]">
                                {Object.entries(st.trait_scores).slice(0, 4).map(([tName, tScore]: any) => (
                                  <div key={tName} className="flex justify-between">
                                    <span className="text-slate-600 truncate mr-1">{tName}:</span>
                                    <span className="font-mono font-bold text-slate-900">{tScore}%</span>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <span className="text-slate-400 italic text-[11px]">—</span>
                            )}
                          </td>
                          <td className="px-4 py-3 text-slate-600 text-[11px] max-w-xs truncate">
                            {st.behavioural_summary || 'Unassessed'}
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: QUESTION PAPER PREVIEW */}
      {activeTab === 'questions' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden space-y-4 p-6">
          <div className="flex items-center justify-between border-b border-slate-200 pb-4">
            <div>
              <h3 className="font-bold text-navy-950 text-lg">Question Paper Inventory ({questions.length})</h3>
              <p className="text-xs text-slate-500">Configured exam questions with sections and topics</p>
            </div>
          </div>

          {loadingQuestions ? (
            <div className="p-12 text-center text-slate-500">
              <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2 text-amber-500" />
              Loading Question Preview...
            </div>
          ) : questions.length === 0 ? (
            <div className="p-12 text-center text-slate-500">
              <FileSpreadsheet className="w-12 h-12 text-slate-300 mx-auto mb-2" />
              <p className="font-bold text-slate-700">No questions extracted yet</p>
              <p className="text-xs text-slate-400 mt-1">Upload the Master Question Paper in the Exam Data tab.</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-slate-600 text-xs uppercase tracking-wider border-b border-slate-200">
                  <tr>
                    <th className="px-3 py-2 w-12">#</th>
                    <th className="px-3 py-2">Category</th>
                    <th className="px-3 py-2">Section & Topic</th>
                    <th className="px-3 py-2">Question Text</th>
                    <th className="px-3 py-2 text-center">Correct</th>
                    <th className="px-3 py-2 text-center">Marks</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {questions.map((q: any) => (
                    <tr key={q.id} className="hover:bg-slate-50/75">
                      <td className="px-3 py-3 font-mono font-bold text-slate-500 text-xs">
                        Q{q.question_number}
                      </td>
                      <td className="px-3 py-3">
                        <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-blue-100 text-blue-800">
                          {q.category}
                        </span>
                      </td>
                      <td className="px-3 py-3 text-xs text-slate-600">
                        <span className="font-semibold text-slate-800">{q.section}</span>
                        <span className="block text-[11px] text-slate-400">{q.topic}</span>
                      </td>
                      <td className="px-3 py-3 text-slate-900 font-medium text-xs max-w-md">
                        {q.question_text}
                      </td>
                      <td className="px-3 py-3 text-center">
                        <span className="px-2 py-0.5 rounded-full font-bold text-xs bg-emerald-100 text-emerald-800 font-mono">
                          {q.correct_answer}
                        </span>
                      </td>
                      <td className="px-3 py-3 text-center text-xs font-bold text-slate-700">
                        {q.marks}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: STUDENT REPORTS */}
      {activeTab === 'reports' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden space-y-4 p-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
            <div>
              <h3 className="font-bold text-slate-900 text-lg">
                Batch Student Reports ({processingStatus?.reports?.generated || reports.length} / {processingStatus?.total_students || studentMasterList.length || 0})
              </h3>
              <p className="text-xs text-slate-500">Incremental 6-page comprehensive diagnostic career reports appearing live as students finish</p>
            </div>
            {(processingStatus?.reports?.generated || reports.length) > 0 && (
              <button
                type="button"
                onClick={handleDownloadBatchZip}
                className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl shadow-sm transition-all inline-flex items-center gap-1.5 cursor-pointer"
              >
                <Download className="w-4 h-4" />
                Download All (ZIP)
              </button>
            )}
          </div>

          {loadingReports && !processingStatus ? (
            <div className="p-12 text-center text-slate-500">
              <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2 text-amber-500" />
              Loading Reports...
            </div>
          ) : (processingStatus?.students || reports).length === 0 ? (
            <div className="p-12 text-center text-slate-500">
              <FileText className="w-12 h-12 text-slate-300 mx-auto mb-2" />
              <p className="font-bold text-slate-700">No reports generated yet</p>
              <p className="text-xs text-slate-400 mt-1">Reports will appear here incrementally as each student is processed.</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-slate-600 text-xs uppercase tracking-wider border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-3">USN</th>
                    <th className="px-4 py-3">Student Name</th>
                    <th className="px-4 py-3">Department</th>
                    <th className="px-4 py-3">AI Status</th>
                    <th className="px-4 py-3">Report Status</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(processingStatus?.students || reports).map((r: any, idx: number) => {
                    const hasReport = (r.report_status && r.report_status !== 'NOT_STARTED' && r.report_status !== 'WAITING' && r.report_status !== 'FAILED') || r.pdf_path;
                    const reportId = r.report_id || r.id;

                    return (
                      <tr key={r.student_id || r.id || idx} className="hover:bg-slate-50/75">
                        <td className="px-4 py-3 font-mono font-bold text-slate-900 text-xs">
                          {r.usn}
                        </td>
                        <td className="px-4 py-3 font-semibold text-slate-900">
                          {r.name || r.student_name}
                        </td>
                        <td className="px-4 py-3 text-slate-600 text-xs">
                          {r.department}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                            r.ai_status === 'COMPLETED'
                              ? 'bg-emerald-100 text-emerald-800'
                              : r.ai_status === 'PROCESSING'
                              ? 'bg-blue-100 text-blue-800 animate-pulse'
                              : r.ai_status === 'FAILED'
                              ? 'bg-rose-100 text-rose-800'
                              : 'bg-slate-100 text-slate-600'
                          }`}>
                            {r.ai_status || 'READY'}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                            r.report_status === 'PUBLISHED'
                              ? 'bg-emerald-100 text-emerald-800'
                              : r.report_status === 'APPROVED'
                              ? 'bg-blue-100 text-blue-800'
                              : r.report_status === 'UNDER_REVIEW'
                              ? 'bg-purple-100 text-purple-800'
                              : r.report_status === 'FAILED'
                              ? 'bg-rose-100 text-rose-800'
                              : 'bg-slate-100 text-slate-600'
                          }`}>
                            {r.report_status || r.status || 'PENDING'}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right space-x-2">
                          {hasReport ? (
                            <>
                              <button
                                type="button"
                                onClick={() => {
                                  // Find index in reports or use selected report
                                  const repIdx = reports.findIndex((rep: any) => rep.id === reportId || rep.usn === r.usn);
                                  if (repIdx >= 0) {
                                    setSelectedReportIndex(repIdx);
                                  } else {
                                    // Fetch report details or show preview
                                    fetchReports().then(() => {
                                      setSelectedReportIndex(0);
                                    });
                                  }
                                }}
                                className="px-2.5 py-1 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-md transition-colors cursor-pointer"
                              >
                                Preview
                              </button>

                              <button
                                type="button"
                                onClick={() => handleDownloadReportPdf(reportId, r.usn)}
                                className="px-2.5 py-1 text-xs font-bold text-white bg-slate-900 hover:bg-slate-800 rounded-md transition-colors inline-flex items-center gap-1 cursor-pointer"
                              >
                                <Download className="w-3 h-3" />
                                PDF
                              </button>
                            </>
                          ) : r.ai_status === 'FAILED' ? (
                            <button
                              type="button"
                              onClick={handleRetryFailedAI}
                              className="px-2.5 py-1 text-xs font-bold text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 rounded-md transition-colors cursor-pointer"
                            >
                              Retry
                            </button>
                          ) : r.ai_status === 'PROCESSING' ? (
                            <span className="px-2.5 py-1 text-xs font-semibold text-blue-700 bg-blue-50 rounded-md inline-flex items-center gap-1">
                              <Loader2 className="w-3 h-3 animate-spin" /> Processing...
                            </span>
                          ) : (
                            <span className="px-2.5 py-1 text-xs font-semibold text-slate-400 bg-slate-50 rounded-md">
                              Waiting
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* MODAL: ADD STUDENT */}
      {showAddStudentModal && (
        <div className="fixed inset-0 bg-navy-950/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-150">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h3 className="font-bold text-navy-950 text-lg">Add Student to Assessment Batch</h3>
              <button
                onClick={() => setShowAddStudentModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleAddSingleStudent} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                    Student Name *
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Rahul Kumar"
                    value={newStudentData.name}
                    onChange={(e) => setNewStudentData({ ...newStudentData, name: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                    USN *
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. 1AP21CS001"
                    value={newStudentData.usn}
                    onChange={(e) => setNewStudentData({ ...newStudentData, usn: e.target.value.toUpperCase() })}
                    className="w-full px-3 py-2 text-sm font-mono rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                    Email
                  </label>
                  <input
                    type="email"
                    placeholder="rahul@college.edu"
                    value={newStudentData.email}
                    onChange={(e) => setNewStudentData({ ...newStudentData, email: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                    Phone
                  </label>
                  <input
                    type="tel"
                    placeholder="+91 98765 43210"
                    value={newStudentData.phone}
                    onChange={(e) => setNewStudentData({ ...newStudentData, phone: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                  Branch / Department
                </label>
                <input
                  type="text"
                  placeholder="Computer Science and Engineering"
                  value={newStudentData.branch}
                  onChange={(e) => setNewStudentData({ ...newStudentData, branch: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                    Semester
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={8}
                    value={newStudentData.semester}
                    onChange={(e) => setNewStudentData({ ...newStudentData, semester: parseInt(e.target.value) || 6 })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase mb-1">
                    Section
                  </label>
                  <input
                    type="text"
                    placeholder="A"
                    value={newStudentData.section}
                    onChange={(e) => setNewStudentData({ ...newStudentData, section: e.target.value.toUpperCase() })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowAddStudentModal(false)}
                  className="px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={addingStudent}
                  className="px-5 py-2 text-sm font-bold text-navy-950 bg-amber-400 hover:bg-amber-500 rounded-lg shadow-sm transition-colors flex items-center gap-2 disabled:opacity-50"
                >
                  {addingStudent && <Loader2 className="w-4 h-4 animate-spin" />}
                  Add to Batch
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: UPLOAD PSYCHOMETRIC RESPONSES */}
      {showPsychometricModal && (
        <div className="fixed inset-0 bg-navy-950/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-150">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="font-bold text-navy-950 text-lg">Upload Psychometric Responses</h3>
                <p className="text-xs text-slate-500">Upload situational judgment survey or 13-trait responses</p>
              </div>
              <button
                onClick={() => {
                  setShowPsychometricModal(false);
                  setPsychometricFile(null);
                }}
                disabled={uploadingPsychometric}
                className="text-slate-400 hover:text-slate-600 disabled:opacity-30"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleUploadPsychometric} className="space-y-4">
              <div className="border-2 border-dashed border-slate-200 hover:border-amber-400 rounded-xl p-6 text-center space-y-2 cursor-pointer transition-colors bg-slate-50/50">
                <Upload className="w-8 h-8 text-slate-400 mx-auto" />
                <p className="text-sm font-semibold text-slate-800">
                  {psychometricFile ? psychometricFile.name : 'Choose Psychometric CSV or Excel file'}
                </p>
                <p className="text-xs text-slate-400">
                  Supported: .csv, .xlsx, .xls
                </p>
                <input
                  type="file"
                  required
                  accept=".csv,.xlsx,.xls"
                  onChange={(e) => setPsychometricFile(e.target.files?.[0] || null)}
                  className="block w-full text-xs text-slate-500 pt-2"
                />
              </div>

              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs text-slate-600 space-y-1">
                <p className="font-bold text-slate-800">Supported Formats:</p>
                <p className="text-[11px] text-slate-600">
                  <span className="font-semibold">Wide format:</span> USN, Q1, Q2, Q3... OR Trait columns (Communication, Leadership, Teamwork...)
                </p>
                <p className="text-[11px] text-slate-600">
                  <span className="font-semibold">Long format:</span> USN, Question ID, Response
                </p>
                <div className="flex flex-wrap gap-3 pt-1">
                  <button
                    type="button"
                    onClick={downloadPsychometricTemplate}
                    className="text-amber-700 font-bold hover:underline inline-flex items-center gap-1 text-[11px]"
                  >
                    <Download className="w-3 h-3" />
                    Download Sample CSV
                  </button>
                  <button
                    type="button"
                    onClick={() => downloadTemplateFile('psychometric_response_template.xlsx')}
                    className="text-purple-700 font-bold hover:underline inline-flex items-center gap-1 text-[11px] cursor-pointer"
                  >
                    <Download className="w-3 h-3" />
                    Download Blank Excel
                  </button>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => {
                    setShowPsychometricModal(false);
                    setPsychometricFile(null);
                  }}
                  className="px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!psychometricFile || uploadingPsychometric}
                  className="px-5 py-2 text-sm font-bold text-navy-950 bg-amber-400 hover:bg-amber-500 rounded-lg shadow-sm transition-colors flex items-center gap-2 disabled:opacity-50"
                >
                  {uploadingPsychometric ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
                  Import & Score Responses
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: IMPORT STUDENT MASTER */}
      {showImportModal && (
        <div className="fixed inset-0 bg-navy-950/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-150">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="font-bold text-navy-950 text-lg">Import Student Master</h3>
                <p className="text-xs text-slate-500">Upload participating student roster for this batch</p>
              </div>
              <button
                onClick={() => {
                  setShowImportModal(false);
                  setImportResult(null);
                  setImportError(null);
                }}
                disabled={importingStudents}
                className="text-slate-400 hover:text-slate-600 disabled:opacity-30"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* ERROR STATE */}
            {importError && (
              <div className="p-4 bg-red-50 rounded-xl border border-red-200 text-red-900 space-y-2">
                <div className="flex items-center gap-2 font-bold text-sm">
                  <AlertTriangle className="w-4 h-4 text-red-600 shrink-0" />
                  Student Master Import Failed
                </div>
                <p className="text-xs text-red-700">{importError}</p>
                <button
                  type="button"
                  onClick={() => setImportError(null)}
                  className="text-xs font-bold text-red-800 underline hover:no-underline"
                >
                  Dismiss & Try Again
                </button>
              </div>
            )}

            {/* LOADING STATE */}
            {importingStudents ? (
              <div className="p-8 text-center space-y-4">
                <Loader2 className="w-10 h-10 text-amber-500 animate-spin mx-auto" />
                <div className="space-y-1">
                  <h4 className="font-bold text-navy-950 text-base">Importing Student Master...</h4>
                  <p className="text-xs text-slate-500">Normalizing student identities and updating batch membership.</p>
                </div>
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 text-left space-y-1.5 max-w-sm mx-auto">
                  <div className="flex items-center gap-2 text-emerald-700 font-semibold">
                    <Check className="w-3.5 h-3.5 text-emerald-600" />
                    <span>File parsed & headers verified</span>
                  </div>
                  <div className="flex items-center gap-2 text-blue-700 font-semibold">
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    <span>Registering students & linking batch roster...</span>
                  </div>
                  <p className="text-slate-400 text-[11px] pl-5">Please wait. Do not close this window.</p>
                </div>
              </div>
            ) : importResult ? (
              /* RESULT SUMMARY */
              <div className="space-y-4">
                <div className="p-4 bg-emerald-50 rounded-xl border border-emerald-200 text-emerald-900 space-y-3">
                  <div className="flex items-center gap-2 font-bold text-sm text-emerald-800">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    Import Completed Successfully
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-center text-xs">
                    <div className="bg-white p-2.5 rounded-lg border border-emerald-200 font-bold shadow-xs">
                      <span className="block text-xl text-emerald-700">
                        {importResult.processed_count ?? importResult.processed_rows ?? 0}
                      </span>
                      Processed
                    </div>
                    <div className="bg-white p-2.5 rounded-lg border border-emerald-200 font-bold shadow-xs">
                      <span className="block text-xl text-emerald-600">
                        {importResult.added_count ?? importResult.created_students ?? 0}
                      </span>
                      Added to Batch
                    </div>
                    <div className="bg-white p-2.5 rounded-lg border border-emerald-200 font-bold shadow-xs">
                      <span className="block text-xl text-slate-700">
                        {importResult.existing_count ?? importResult.existing_students ?? 0}
                      </span>
                      Already Existed
                    </div>
                  </div>
                  {importResult.rejected_count > 0 && (
                    <p className="text-xs text-amber-800 font-semibold text-center">
                      {importResult.rejected_count} row(s) skipped or rejected due to validation issues.
                    </p>
                  )}
                </div>

                {importResult.errors && importResult.errors.length > 0 && (
                  <div className="space-y-2">
                    <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs text-slate-700 space-y-1.5 max-h-40 overflow-y-auto">
                      <p className="font-bold text-slate-800">Notice / Errors Log ({importResult.errors.length}):</p>
                      {importResult.errors.map((err: any, i: number) => (
                        <p key={i} className="font-mono text-[11px] text-slate-600">
                          Row {err.row}: {err.usn ? `${err.usn} — ` : ''}{err.message || err.reason}
                        </p>
                      ))}
                    </div>
                    <button
                      type="button"
                      onClick={downloadImportErrorReport}
                      className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs rounded-lg border border-slate-300 flex items-center gap-1.5 transition-colors"
                    >
                      <Download className="w-3.5 h-3.5 text-slate-600" />
                      Download Error Report (.csv)
                    </button>
                  </div>
                )}

                <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
                  <button
                    onClick={() => {
                      setShowImportModal(false);
                      setImportResult(null);
                      setImportError(null);
                      setActiveTab('student_master');
                    }}
                    className="px-5 py-2 text-sm font-bold text-navy-950 bg-amber-400 hover:bg-amber-500 rounded-lg shadow-sm"
                  >
                    View Student Master
                  </button>
                  <button
                    onClick={() => {
                      setShowImportModal(false);
                      setImportResult(null);
                      setImportError(null);
                    }}
                    className="px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
                  >
                    Close
                  </button>
                </div>
              </div>
            ) : (
              /* UPLOAD FORM */
              <form onSubmit={handleImportStudentMaster} className="space-y-4">
                <div className="border-2 border-dashed border-slate-200 hover:border-amber-400 rounded-xl p-6 text-center space-y-2 cursor-pointer transition-colors bg-slate-50/50">
                  <Upload className="w-8 h-8 text-slate-400 mx-auto" />
                  <p className="text-sm font-semibold text-slate-800">
                    {importFile ? importFile.name : 'Choose CSV or Excel file'}
                  </p>
                  <p className="text-xs text-slate-400">
                    Supported: .csv, .xlsx, .xls
                  </p>
                  <input
                    type="file"
                    required
                    accept=".csv,.xlsx,.xls"
                    onChange={(e) => {
                      setImportFile(e.target.files?.[0] || null);
                      setImportError(null);
                    }}
                    className="block w-full text-xs text-slate-500 pt-2"
                  />
                </div>

                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs text-slate-600 space-y-1.5">
                  <p className="font-bold text-slate-800">Expected Column Headers:</p>
                  <p className="font-mono text-[11px] text-slate-600">USN, Student Name, Email, Phone, Branch, Semester, Section</p>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <button
                      type="button"
                      onClick={() => downloadTemplateFile('student_master_template.xlsx')}
                      className="text-navy-700 font-bold hover:underline inline-flex items-center gap-1 text-[11px]"
                    >
                      <Download className="w-3 h-3 text-blue-600" />
                      Template (.xlsx)
                    </button>
                    <button
                      type="button"
                      onClick={() => downloadTemplateFile('student_master_template.csv')}
                      className="text-navy-700 font-bold hover:underline inline-flex items-center gap-1 text-[11px]"
                    >
                      <Download className="w-3 h-3 text-blue-600" />
                      Template (.csv)
                    </button>
                    <button
                      type="button"
                      onClick={() => downloadTemplateFile('student_master_sample.xlsx')}
                      className="text-blue-700 font-bold hover:underline inline-flex items-center gap-1 text-[11px]"
                    >
                      <FileSpreadsheet className="w-3 h-3 text-blue-600" />
                      Sample with Data (.xlsx)
                    </button>
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-slate-100">
                  <button
                    type="button"
                    onClick={() => {
                      setShowImportModal(false);
                      setImportError(null);
                    }}
                    className="px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!importFile || importingStudents}
                    className="px-5 py-2 text-sm font-bold text-navy-950 bg-amber-400 hover:bg-amber-500 rounded-lg shadow-sm transition-colors flex items-center gap-2 disabled:opacity-50"
                  >
                    Start Import
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* MODAL: DIAGNOSTIC REPORT PREVIEW */}
      {selectedReportIndex !== null && reports[selectedReportIndex] && (
        <div className="fixed inset-0 bg-navy-950/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[90vh] flex flex-col shadow-2xl border border-slate-200 animate-in fade-in zoom-in duration-150">
            <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
              <div>
                <h3 className="font-bold text-navy-950 text-lg">
                  Diagnostic Preview: {reports[selectedReportIndex].student_name}
                </h3>
                <p className="text-xs text-slate-500 font-mono">
                  {reports[selectedReportIndex].usn} • {reports[selectedReportIndex].department}
                </p>
              </div>
              <button
                onClick={() => setSelectedReportIndex(null)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-6 flex-1 text-sm">
              {/* Overall Score */}
              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <span className="text-xs font-semibold text-slate-500 uppercase">Assessment Score (60 Questions)</span>
                  <div className="text-2xl font-bold text-navy-950">
                    {reports[selectedReportIndex].report_data?.scores?.formatted_overall || (reports[selectedReportIndex].overall_score != null ? `${reports[selectedReportIndex].overall_score}%` : 'N/A')}
                  </div>
                  {reports[selectedReportIndex].report_data?.scores && (
                    <div className="flex flex-wrap gap-2 mt-2 text-xs">
                      <span className="px-2 py-0.5 bg-blue-50 text-blue-800 border border-blue-200 rounded font-semibold">
                        Tech: {reports[selectedReportIndex].report_data.scores.technical_score ?? reports[selectedReportIndex].report_data.scores.technical?.score ?? 0}/{reports[selectedReportIndex].report_data.scores.technical_max ?? reports[selectedReportIndex].report_data.scores.technical?.max_score ?? 20}
                      </span>
                      <span className="px-2 py-0.5 bg-emerald-50 text-emerald-800 border border-emerald-200 rounded font-semibold">
                        Verbal: {reports[selectedReportIndex].report_data.scores.verbal_score ?? reports[selectedReportIndex].report_data.scores.verbal?.score ?? 0}/{reports[selectedReportIndex].report_data.scores.verbal_max ?? reports[selectedReportIndex].report_data.scores.verbal?.max_score ?? 20}
                      </span>
                      <span className="px-2 py-0.5 bg-amber-50 text-amber-800 border border-amber-200 rounded font-semibold">
                        Apt: {reports[selectedReportIndex].report_data.scores.aptitude_score ?? reports[selectedReportIndex].report_data.scores.aptitude?.score ?? 0}/{reports[selectedReportIndex].report_data.scores.aptitude_max ?? reports[selectedReportIndex].report_data.scores.aptitude?.max_score ?? 20}
                      </span>
                    </div>
                  )}
                </div>
                <span className="px-3 py-1 bg-emerald-100 text-emerald-800 rounded-full font-bold text-xs self-start sm:self-center">
                  {reports[selectedReportIndex].status}
                </span>
              </div>

              {/* Psychometrics Preview */}
              {reports[selectedReportIndex].report_data?.psychometrics && (
                <div className="space-y-2">
                  <h4 className="font-bold text-navy-950 text-xs uppercase tracking-wider">
                    Psychometric Dominant Traits
                  </h4>
                  <div className="flex flex-wrap gap-2">
                    {reports[selectedReportIndex].report_data.psychometrics.dominant_traits?.map((t: string, i: number) => (
                      <span key={i} className="px-2.5 py-1 bg-blue-50 text-blue-900 border border-blue-200 rounded-md text-xs font-semibold">
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Career Roles Alignment */}
              {reports[selectedReportIndex].report_data?.career_analysis && (
                <div className="space-y-2">
                  <h4 className="font-bold text-navy-950 text-xs uppercase tracking-wider">
                    Recommended Career Targets
                  </h4>
                  <div className="space-y-1.5">
                    {reports[selectedReportIndex].report_data.career_analysis.recommended_target_roles?.map((role: any, i: number) => (
                      <div key={i} className="p-2.5 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-between text-xs font-semibold">
                        <span className="text-slate-900">{role.title}</span>
                        <span className="text-amber-700 font-bold">{role.match_score}% Match</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="px-6 py-4 border-t border-slate-200 flex justify-between items-center">
              <button
                type="button"
                onClick={() => handleDownloadReportPdf(reports[selectedReportIndex].id, reports[selectedReportIndex].usn)}
                className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl inline-flex items-center gap-1.5 shadow-sm cursor-pointer"
              >
                <Download className="w-3.5 h-3.5" />
                Download PDF Report
              </button>
              <button
                onClick={() => setSelectedReportIndex(null)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg cursor-pointer"
              >
                Close Preview
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL: STUDENT DETAIL & PROFILE EDIT */}
      {selectedStudentForModal && (
        <div className="fixed inset-0 bg-navy-950/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full max-h-[90vh] flex flex-col shadow-2xl border border-slate-200 animate-in fade-in zoom-in duration-150">
            {/* Header */}
            <div className="px-6 py-4 border-b border-slate-200 bg-navy-950 text-white flex items-center justify-between rounded-t-2xl">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-amber-400 font-bold block">
                  Student Record • {selectedStudentForModal.usn}
                </span>
                <h3 className="font-bold text-lg text-white">
                  {selectedStudentForModal.name}
                </h3>
              </div>
              <button
                onClick={() => {
                  setSelectedStudentForModal(null);
                  setIsEditingStudent(false);
                }}
                className="text-slate-400 hover:text-white p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Body */}
            <div className="p-6 overflow-y-auto space-y-5 text-xs text-slate-700 flex-1">
              {!isEditingStudent ? (
                <>
                  {/* Status Banner */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
                    <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Responses</span>
                      <span className={`font-bold ${selectedStudentForModal.has_responses ? 'text-emerald-700' : 'text-amber-700'}`}>
                        {selectedStudentForModal.has_responses ? 'Received' : 'Missing'}
                      </span>
                    </div>

                    <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Evaluation</span>
                      <span className="font-bold text-indigo-700">
                        {selectedStudentForModal.evaluated ? `${selectedStudentForModal.percentage}%` : 'Pending'}
                      </span>
                    </div>

                    <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Psychometrics</span>
                      <span className={`font-bold ${selectedStudentForModal.has_psychometrics ? 'text-purple-700' : 'text-slate-400'}`}>
                        {selectedStudentForModal.has_psychometrics ? 'Scored' : 'Pending'}
                      </span>
                    </div>

                    <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
                      <span className="text-[10px] uppercase font-bold text-slate-400 block">Report</span>
                      <span className="font-bold text-slate-800">
                        {selectedStudentForModal.report_status || 'NONE'}
                      </span>
                    </div>
                  </div>

                  {/* Profile Details */}
                  <div className="space-y-3 pt-2">
                    <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                      <span className="font-bold text-slate-900 uppercase text-[11px] tracking-wider">
                        Roster Metadata
                      </span>
                      <button
                        onClick={() => setIsEditingStudent(true)}
                        className="px-2.5 py-1 bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-300 rounded-lg font-bold text-[11px] inline-flex items-center gap-1"
                      >
                        <Edit className="w-3 h-3" />
                        Edit Profile
                      </button>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <span className="text-slate-400 block text-[10px] uppercase">University Serial No (USN)</span>
                        <span className="font-mono font-bold text-slate-900">{selectedStudentForModal.usn}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-[10px] uppercase">Full Legal Name</span>
                        <span className="font-semibold text-slate-900">{selectedStudentForModal.name}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-[10px] uppercase">Branch / Department</span>
                        <span className="text-slate-800">{selectedStudentForModal.branch || selectedStudentForModal.department || 'N/A'}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-[10px] uppercase">Semester & Section</span>
                        <span className="text-slate-800">Semester {selectedStudentForModal.semester} • Section {selectedStudentForModal.section || 'A'}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-[10px] uppercase">Email Address</span>
                        <span className="text-slate-800">{selectedStudentForModal.email || 'N/A'}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-[10px] uppercase">Phone Number</span>
                        <span className="text-slate-800">{selectedStudentForModal.phone || 'N/A'}</span>
                      </div>
                    </div>
                  </div>

                  {/* Portal Login Credentials */}
                  <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 space-y-1.5 text-[11px]">
                    <span className="font-bold text-navy-950 uppercase block">Portal Authentication Identity</span>
                    <div className="grid grid-cols-2 gap-2 text-slate-600">
                      <div>
                        <span className="text-slate-400 block">Username:</span>
                        <span className="font-mono font-semibold text-slate-800">{selectedStudentForModal.username || selectedStudentForModal.usn.toLowerCase()}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block">Temp Password Hint:</span>
                        <span className="font-mono text-slate-800">Genesis@{selectedStudentForModal.usn.toUpperCase()}#</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block">Must Change Password:</span>
                        <span className="font-semibold text-slate-800">{selectedStudentForModal.must_change_password ? 'YES' : 'NO'}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block">Last Active Session:</span>
                        <span className="text-slate-800">{selectedStudentForModal.last_login_at || 'Never'}</span>
                      </div>
                    </div>
                  </div>
                </>
              ) : (
                /* EDIT FORM */
                <form onSubmit={handleSaveStudentEdit} className="space-y-4">
                  <div className="space-y-3">
                    <div>
                      <label className="block text-slate-700 font-bold mb-1">Student Full Name *</label>
                      <input
                        type="text"
                        required
                        value={editStudentForm.name}
                        onChange={(e) => setEditStudentForm({ ...editStudentForm, name: e.target.value })}
                        className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                      />
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-slate-700 font-bold mb-1">Email Address</label>
                        <input
                          type="email"
                          value={editStudentForm.email}
                          onChange={(e) => setEditStudentForm({ ...editStudentForm, email: e.target.value })}
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 font-bold mb-1">Phone Number</label>
                        <input
                          type="text"
                          value={editStudentForm.phone}
                          onChange={(e) => setEditStudentForm({ ...editStudentForm, phone: e.target.value })}
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-slate-700 font-bold mb-1">Department / Branch</label>
                      <input
                        type="text"
                        value={editStudentForm.branch}
                        onChange={(e) => setEditStudentForm({ ...editStudentForm, branch: e.target.value, department: e.target.value })}
                        className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                      />
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-slate-700 font-bold mb-1">Semester</label>
                        <input
                          type="number"
                          min={1}
                          max={8}
                          value={editStudentForm.semester}
                          onChange={(e) => setEditStudentForm({ ...editStudentForm, semester: Number(e.target.value) })}
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 font-bold mb-1">Section</label>
                        <input
                          type="text"
                          value={editStudentForm.section}
                          onChange={(e) => setEditStudentForm({ ...editStudentForm, section: e.target.value })}
                          className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                        />
                      </div>
                    </div>
                  </div>

                  <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                    <button
                      type="button"
                      onClick={() => setIsEditingStudent(false)}
                      className="px-3.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={savingStudent}
                      className="px-4 py-1.5 text-xs font-bold text-navy-950 bg-amber-400 hover:bg-amber-500 rounded-lg shadow-sm flex items-center gap-1.5 disabled:opacity-50"
                    >
                      {savingStudent ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : null}
                      Save Changes
                    </button>
                  </div>
                </form>
              )}
            </div>

            {/* Footer */}
            {!isEditingStudent && (
              <div className="px-6 py-3.5 border-t border-slate-200 bg-slate-50 flex justify-between items-center rounded-b-2xl">
                {selectedStudentForModal.report_id && (
                  <button
                    type="button"
                    onClick={() => handleDownloadReportPdf(selectedStudentForModal.report_id, selectedStudentForModal.usn)}
                    className="px-3 py-1.5 bg-slate-900 text-white rounded-lg text-xs font-bold hover:bg-slate-800 transition-colors inline-flex items-center gap-1"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Download Career Report
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => {
                    setSelectedStudentForModal(null);
                    setIsEditingStudent(false);
                  }}
                  className="px-4 py-1.5 bg-slate-200 text-slate-700 rounded-lg text-xs font-bold hover:bg-slate-300 transition-colors ml-auto"
                >
                  Close
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
