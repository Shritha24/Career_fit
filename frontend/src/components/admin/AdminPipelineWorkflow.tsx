import React from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import {
  Building2,
  Users,
  FileCheck,
  Cpu,
  FileText,
  Share2,
  ArrowRight,
  CheckCircle2,
  Clock,
  AlertCircle
} from 'lucide-react';

export interface WorkflowStage {
  step: number;
  title: string;
  subtitle: string;
  description: string;
  icon: React.ElementType;
  link: string;
  actionText: string;
  status: 'completed' | 'in_progress' | 'not_started' | 'error';
  statLabel: string;
}

interface AdminPipelineWorkflowProps {
  currentStageNumber?: number;
  stagesData?: {
    collegeSetupCompleted: boolean;
    studentsUploaded: boolean;
    assessmentCompleted: boolean;
    analysisCompleted: boolean;
    reportsGenerated: boolean;
    reportsPublished: boolean;
    studentCount: number;
    generatedCount: number;
    approvedCount: number;
    publishedCount: number;
  };
}

export const AdminPipelineWorkflow: React.FC<AdminPipelineWorkflowProps> = ({
  currentStageNumber = 1,
  stagesData = {
    collegeSetupCompleted: true,
    studentsUploaded: true,
    assessmentCompleted: true,
    analysisCompleted: true,
    reportsGenerated: true,
    reportsPublished: false,
    studentCount: 150,
    generatedCount: 120,
    approvedCount: 90,
    publishedCount: 0
  }
}) => {
  const stages: WorkflowStage[] = [
    {
      step: 1,
      title: 'COLLEGE SETUP',
      subtitle: 'Institution & TPO Account',
      description: 'Create college profile, provision TPO credentials, and issue unique College ID (COL001).',
      icon: Building2,
      link: '/admin/colleges',
      actionText: 'Open Setup',
      status: stagesData.collegeSetupCompleted ? 'completed' : 'in_progress',
      statLabel: stagesData.collegeSetupCompleted ? 'Configured' : 'Setup Required'
    },
    {
      step: 2,
      title: 'STUDENT DATA',
      subtitle: 'Roster Ingestion',
      description: 'Upload candidate roster via Excel/CSV, validate columns, and review duplicate USNs.',
      icon: Users,
      link: '/admin/students',
      actionText: 'Upload Students',
      status: stagesData.studentsUploaded ? 'completed' : stagesData.collegeSetupCompleted ? 'in_progress' : 'not_started',
      statLabel: stagesData.studentCount > 0 ? `${stagesData.studentCount} Students` : 'Pending Upload'
    },
    {
      step: 3,
      title: 'ASSESSMENT',
      subtitle: 'Questions & Responses',
      description: 'Setup Technical, Verbal & Aptitude question papers, answer keys, and student responses.',
      icon: FileCheck,
      link: '/admin/assessments',
      actionText: 'Manage Assessment',
      status: stagesData.assessmentCompleted ? 'completed' : stagesData.studentsUploaded ? 'in_progress' : 'not_started',
      statLabel: stagesData.assessmentCompleted ? 'Completed' : 'Pending Test'
    },
    {
      step: 4,
      title: 'ANALYSIS',
      subtitle: 'Scores & Psychometrics',
      description: 'Run deterministic scoring, 13-trait psychometrics, and multi-dimensional AI synthesis.',
      icon: Cpu,
      link: '/admin/psychometric',
      actionText: 'Run Analysis',
      status: stagesData.analysisCompleted ? 'completed' : stagesData.assessmentCompleted ? 'in_progress' : 'not_started',
      statLabel: stagesData.analysisCompleted ? '100% Evaluated' : 'Ready to Run'
    },
    {
      step: 5,
      title: 'REPORTS',
      subtitle: 'Generate & Review',
      description: 'Compile 6-page Career Intelligence PDF reports, inspect diagnostics, and approve.',
      icon: FileText,
      link: '/admin/reports',
      actionText: 'Review Reports',
      status: stagesData.reportsGenerated ? (stagesData.approvedCount >= stagesData.generatedCount && stagesData.generatedCount > 0 ? 'completed' : 'in_progress') : 'not_started',
      statLabel: `${stagesData.generatedCount} Generated`
    },
    {
      step: 6,
      title: 'PUBLISH',
      subtitle: 'Distribution & ZIP',
      description: 'Release approved reports to college TPO portal and student accounts with ZIP archive.',
      icon: Share2,
      link: '/admin/reports',
      actionText: 'Publish Reports',
      status: stagesData.reportsPublished ? 'completed' : stagesData.approvedCount > 0 ? 'in_progress' : 'not_started',
      statLabel: `${stagesData.publishedCount} Published`
    }
  ];

  const completedStagesCount = stages.filter(s => s.status === 'completed').length;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
      {/* Header with 6-stage tracker */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between pb-6 border-b border-slate-100 gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Operations Pipeline
            </span>
            <span className="text-xs font-bold text-slate-600">
              Stage {completedStagesCount < 6 ? completedStagesCount + 1 : 6} of 6
            </span>
          </div>
          <h2 className="text-xl font-black text-slate-900 mt-1">6-Stage Institutional Delivery Workflow</h2>
          <p className="text-xs text-slate-500">
            Linear progression from College Onboarding to Certified PDF Report Publication.
          </p>
        </div>

        {/* Step Progress Pill */}
        <div className="flex items-center space-x-3 bg-slate-50 px-4 py-2 rounded-xl border border-slate-200">
          <span className="text-xs font-bold text-slate-500">Overall Progress:</span>
          <span className="text-sm font-black text-slate-900">{completedStagesCount} / 6 Complete</span>
          <div className="w-24 bg-slate-200 h-2.5 rounded-full overflow-hidden">
            <div
              className="bg-amber-400 h-full rounded-full transition-all duration-500"
              style={{ width: `${(completedStagesCount / 6) * 100}%` }}
            />
          </div>
        </div>
      </div>

      {/* 6 Stage Linear Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3.5 mt-6">
        {stages.map((stage) => {
          const Icon = stage.icon;
          const isCompleted = stage.status === 'completed';
          const isInProgress = stage.status === 'in_progress';
          const isNotStarted = stage.status === 'not_started';

          return (
            <motion.div
              key={stage.step}
              whileHover={{ y: -2 }}
              className={`rounded-xl p-4 border flex flex-col justify-between transition-all ${
                isCompleted
                  ? 'bg-emerald-50/50 border-emerald-200'
                  : isInProgress
                  ? 'bg-amber-50/70 border-amber-300 ring-2 ring-amber-400/20 shadow-sm'
                  : 'bg-slate-50/60 border-slate-200 text-slate-400'
              }`}
            >
              <div>
                {/* Step number badge & status */}
                <div className="flex items-center justify-between mb-2">
                  <span
                    className={`w-6 h-6 rounded-md flex items-center justify-center text-xs font-black ${
                      isCompleted
                        ? 'bg-emerald-600 text-white'
                        : isInProgress
                        ? 'bg-amber-400 text-slate-950 shadow-sm'
                        : 'bg-slate-200 text-slate-600'
                    }`}
                  >
                    {stage.step}
                  </span>
                  <span
                    className={`text-[9px] font-black px-1.5 py-0.5 rounded uppercase tracking-wider ${
                      isCompleted
                        ? 'bg-emerald-100 text-emerald-800'
                        : isInProgress
                        ? 'bg-amber-200 text-amber-900'
                        : 'bg-slate-200 text-slate-600'
                    }`}
                  >
                    {isCompleted ? 'Done' : isInProgress ? 'Active' : 'Pending'}
                  </span>
                </div>

                <div className="flex items-center space-x-2 mt-1">
                  <Icon
                    className={`w-4 h-4 shrink-0 ${
                      isCompleted ? 'text-emerald-700' : isInProgress ? 'text-amber-800' : 'text-slate-400'
                    }`}
                  />
                  <h3 className="font-bold text-xs text-slate-900 leading-tight">{stage.title}</h3>
                </div>

                <p className="text-[11px] font-semibold text-slate-500 mt-0.5">{stage.subtitle}</p>
                <p className="text-[11px] text-slate-600 mt-2 line-clamp-3 leading-relaxed">
                  {stage.description}
                </p>
              </div>

              <div className="pt-3 mt-3 border-t border-slate-200/60 flex items-center justify-between">
                <span className="text-[10px] font-bold text-slate-600 truncate">{stage.statLabel}</span>
                <Link
                  to={stage.link}
                  className={`inline-flex items-center text-[11px] font-black transition-colors ${
                    isInProgress
                      ? 'text-amber-900 hover:text-black underline'
                      : isCompleted
                      ? 'text-emerald-800 hover:text-emerald-950'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {stage.actionText}
                  <ArrowRight className="w-3 h-3 ml-0.5" />
                </Link>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
};
