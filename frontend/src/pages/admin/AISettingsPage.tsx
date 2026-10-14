import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import {
  Sparkles,
  Key,
  Cpu,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  RotateCw,
  Server,
  Lock,
  Loader2,
  Play,
  Activity,
  Zap,
  CheckCircle,
  XCircle,
  Database,
  BarChart3,
  Layers,
  ArrowRight
} from 'lucide-react';

interface ProviderDetail {
  configured: boolean;
  model: string;
  reachable: boolean;
  status: string;
  masked_key?: string;
}

export const AISettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [testingProvider, setTestingProvider] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<any | null>(null);

  useEffect(() => {
    fetchAISettings();
  }, []);

  const fetchAISettings = async () => {
    setLoading(true);
    try {
      const res = await api.get('/admin/ai/status');
      if (res.data.success) {
        setSettings(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch AI settings:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleTestProvider = async (providerName?: string) => {
    const key = providerName || 'active';
    setTestingProvider(key);
    setTestResult(null);
    try {
      const url = providerName
        ? `/admin/ai/test-connection?provider=${providerName}`
        : '/admin/ai/test-connection';
      const res = await api.post(url);
      if (res.data) {
        setTestResult(res.data.data || res.data);
      }
      fetchAISettings(); // Refresh telemetry
    } catch (err: any) {
      console.error('Failed to test AI connection:', err);
      if (err.response?.data?.data) {
        setTestResult(err.response.data.data);
      } else {
        setTestResult({
          success: false,
          status: 'ERROR',
          message: err.response?.data?.message || err.message || 'Connection test failed',
          latency_ms: 0,
          tested_at: new Date().toISOString()
        });
      }
    } finally {
      setTestingProvider(null);
    }
  };

  const telemetry = settings?.telemetry || {};
  const providerDetails = settings?.provider_details || {};
  const gemini = providerDetails.gemini || {};
  const openai = providerDetails.openai || {};
  const nvidia = providerDetails.nvidia || {};

  // Compute estimated cost in USD and INR
  const totalTokens = (telemetry.total_tokens || 0);
  const inputTokens = (telemetry.total_input_tokens || 0);
  const outputTokens = (telemetry.total_output_tokens || 0);
  // Gemini 3.5/2.5 Flash-Lite rate: ~$0.075/1M input, ~$0.30/1M output
  const estimatedCostUSD = (inputTokens * 0.000000075) + (outputTokens * 0.00000030);
  const estimatedCostINR = estimatedCostUSD * 86.50;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              AI Multi-Provider Architecture
            </span>
            <span className="text-xs font-semibold text-slate-500">Gemini (Primary) + OpenAI (Fallback)</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">AI Service Configuration & Health</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Google Gemini 3.5/2.5 Flash-Lite as primary inference engine with automated failover to OpenAI GPT-5 Mini and real token usage telemetry.
          </p>
        </div>

        <button
          onClick={() => handleTestProvider()}
          disabled={testingProvider !== null}
          className="px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all disabled:opacity-50"
        >
          {testingProvider === 'active' ? (
            <>
              <Loader2 className="w-4 h-4 mr-1.5 animate-spin" />
              Testing Active Pipeline...
            </>
          ) : (
            <>
              <Play className="w-3.5 h-3.5 mr-1.5 fill-current" />
              Test Active AI Pipeline
            </>
          )}
        </button>
      </div>

      {/* Live Test Result Banner if executed */}
      {testResult && (
        <div className="p-5 rounded-2xl bg-slate-950 text-white border border-slate-800 shadow-xl space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div className="flex items-center space-x-2">
              <Activity className="w-5 h-5 text-amber-400" />
              <h3 className="text-sm font-black text-white">
                Live AI Diagnostic Result — {testResult.provider || 'AI Gateway'}
              </h3>
            </div>
            <span className="text-[11px] font-mono text-slate-400">
              Tested at: {testResult.tested_at ? new Date(testResult.tested_at).toLocaleTimeString() : new Date().toLocaleTimeString()}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
            <div className="p-3 bg-slate-900 rounded-xl border border-slate-800">
              <span className="text-slate-400 text-[11px] font-medium">Status</span>
              <div className="font-bold text-white mt-0.5 flex items-center gap-1.5">
                {testResult.success ? (
                  <CheckCircle className="w-4 h-4 text-emerald-400" />
                ) : (
                  <XCircle className="w-4 h-4 text-rose-400" />
                )}
                <span className={testResult.success ? 'text-emerald-400 font-black' : 'text-rose-400 font-black'}>
                  {testResult.status || (testResult.success ? 'SUCCESS' : 'FAILED')}
                </span>
              </div>
            </div>

            <div className="p-3 bg-slate-900 rounded-xl border border-slate-800">
              <span className="text-slate-400 text-[11px] font-medium">Latency</span>
              <div className="font-black text-amber-400 mt-0.5">
                {testResult.latency_ms || testResult.total_latency_ms || 0} ms
              </div>
            </div>

            <div className="p-3 bg-slate-900 rounded-xl border border-slate-800">
              <span className="text-slate-400 text-[11px] font-medium">Tokens Used (Live Echo)</span>
              <div className="font-black text-indigo-300 mt-0.5 font-mono">
                {testResult.tokens_used?.total_tokens || testResult.total_tokens || 0} tok
              </div>
              <div className="text-[10px] text-slate-400 mt-0.5 font-mono">
                In: {testResult.tokens_used?.prompt_tokens ?? testResult.input_tokens ?? 0} • Out: {testResult.tokens_used?.candidates_tokens ?? testResult.output_tokens ?? 0}
              </div>
            </div>

            <div className="p-3 bg-slate-900 rounded-xl border border-slate-800">
              <span className="text-slate-400 text-[11px] font-medium">Masked Key Fingerprint</span>
              <div className="font-bold font-mono text-amber-300 mt-0.5">
                {testResult.masked_key || testResult.key_masked || 'Protected'}
              </div>
              {testResult.key_slot && (
                <div className="text-[10px] text-amber-400/80 mt-0.5 font-mono">Slot: {testResult.key_slot}</div>
              )}
            </div>
          </div>

          <div className="p-3 bg-slate-900/80 rounded-xl border border-slate-800 text-xs space-y-1.5">
            <div>
              <span className="text-slate-400 text-[11px] font-medium block">Diagnostic Message:</span>
              <div className="font-mono text-slate-200 mt-0.5">
                {testResult.message || 'Diagnostic completed.'}
              </div>
            </div>
            {(testResult.response_id || testResult.model_version || testResult.genesis_execution_id) && (
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-400 font-mono pt-1 border-t border-slate-800/80">
                {testResult.response_id && (
                  <span>Response ID: <strong className="text-amber-400">{testResult.response_id}</strong></span>
                )}
                {testResult.model_version && (
                  <span>Model Version: <strong className="text-indigo-400">{testResult.model_version}</strong></span>
                )}
                {testResult.genesis_execution_id && (
                  <span>Execution ID: <strong className="text-slate-300">{testResult.genesis_execution_id}</strong></span>
                )}
              </div>
            )}
            {testResult.disclaimer && (
              <div className="text-[10px] text-slate-500 italic mt-1">
                Note: {testResult.disclaimer}
              </div>
            )}
          </div>
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
        </div>
      ) : settings ? (
        <div className="space-y-6">
          {/* Multi-Provider Gateway Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Google Gemini Card (Primary) */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between relative overflow-hidden">
              <div className="absolute top-0 right-0 bg-amber-400 text-slate-950 text-[10px] font-black uppercase px-3 py-1 rounded-bl-xl tracking-wider">
                PRIMARY PROVIDER
              </div>
              <div className="space-y-4">
                <div className="flex items-center space-x-3">
                  <div className="w-12 h-12 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-center shrink-0">
                    <Sparkles className="w-6 h-6 text-amber-600" />
                  </div>
                  <div>
                    <h3 className="text-base font-black text-slate-900">Google Gemini</h3>
                    <span className="text-[11px] font-bold text-slate-500 font-mono">
                      {gemini.model || 'gemini-3.5-flash-lite'}
                    </span>
                  </div>
                </div>

                <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Status:</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-black uppercase border ${
                      gemini.configured
                        ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                        : 'bg-rose-100 text-rose-800 border-rose-300'
                    }`}>
                      {gemini.configured ? 'CONFIGURED' : 'MISSING KEY'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Key Fingerprint:</span>
                    <span className="font-mono font-bold text-slate-800">
                      {gemini.masked_key || 'GEMINI_API_KEY'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Target Role:</span>
                    <span className="font-bold text-amber-600">Primary (1st Priority)</span>
                  </div>
                </div>
              </div>

              <div className="mt-5 pt-4 border-t border-slate-100">
                <button
                  onClick={() => handleTestProvider('gemini')}
                  disabled={testingProvider !== null}
                  className="w-full py-2 px-3 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl flex items-center justify-center transition-all disabled:opacity-50"
                >
                  {testingProvider === 'gemini' ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />
                      Testing Gemini...
                    </>
                  ) : (
                    <>
                      <Zap className="w-3.5 h-3.5 mr-1.5 text-amber-400" />
                      Test Gemini API
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* OpenAI Card (Fallback) */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between relative overflow-hidden">
              <div className="absolute top-0 right-0 bg-indigo-100 text-indigo-900 border-b border-l border-indigo-200 text-[10px] font-black uppercase px-3 py-1 rounded-bl-xl tracking-wider">
                FALLBACK PROVIDER
              </div>
              <div className="space-y-4">
                <div className="flex items-center space-x-3">
                  <div className="w-12 h-12 rounded-2xl bg-indigo-50 border border-indigo-200 flex items-center justify-center shrink-0">
                    <Cpu className="w-6 h-6 text-indigo-600" />
                  </div>
                  <div>
                    <h3 className="text-base font-black text-slate-900">OpenAI</h3>
                    <span className="text-[11px] font-bold text-slate-500 font-mono">
                      {openai.model || 'gpt-5-mini'}
                    </span>
                  </div>
                </div>

                <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Status:</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-black uppercase border ${
                      openai.configured
                        ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                        : 'bg-slate-200 text-slate-600 border-slate-300'
                    }`}>
                      {openai.configured ? 'CONFIGURED' : 'OPTIONAL / NOT SET'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Key Fingerprint:</span>
                    <span className="font-mono font-bold text-slate-800">
                      {openai.masked_key || 'OPENAI_API_KEY'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Target Role:</span>
                    <span className="font-bold text-indigo-600">Automated Failover</span>
                  </div>
                </div>
              </div>

              <div className="mt-5 pt-4 border-t border-slate-100">
                <button
                  onClick={() => handleTestProvider('openai')}
                  disabled={testingProvider !== null}
                  className="w-full py-2 px-3 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl flex items-center justify-center transition-all disabled:opacity-50"
                >
                  {testingProvider === 'openai' ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />
                      Testing OpenAI...
                    </>
                  ) : (
                    <>
                      <Zap className="w-3.5 h-3.5 mr-1.5 text-indigo-400" />
                      Test OpenAI API
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* NVIDIA Hosted NIM Card (Optional) */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between relative overflow-hidden">
              <div className="absolute top-0 right-0 bg-emerald-100 text-emerald-900 border-b border-l border-emerald-200 text-[10px] font-black uppercase px-3 py-1 rounded-bl-xl tracking-wider">
                OPTIONAL PROVIDER
              </div>
              <div className="space-y-4">
                <div className="flex items-center space-x-3">
                  <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center shrink-0">
                    <Layers className="w-6 h-6 text-emerald-600" />
                  </div>
                  <div>
                    <h3 className="text-base font-black text-slate-900">NVIDIA Hosted NIM</h3>
                    <span className="text-[11px] font-bold text-slate-500 font-mono">
                      {nvidia.model || 'meta/llama-3.3-70b-instruct'}
                    </span>
                  </div>
                </div>

                <div className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Status:</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-black uppercase border ${
                      nvidia.configured
                        ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                        : 'bg-slate-200 text-slate-600 border-slate-300'
                    }`}>
                      {nvidia.configured ? 'CONFIGURED' : 'OPTIONAL / NOT SET'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Key Fingerprint:</span>
                    <span className="font-mono font-bold text-slate-800">
                      {nvidia.masked_key || 'NVIDIA_API_KEY'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 font-medium">Target Role:</span>
                    <span className="font-bold text-emerald-600">Enterprise High-Perf</span>
                  </div>
                </div>
              </div>

              <div className="mt-5 pt-4 border-t border-slate-100">
                <button
                  onClick={() => handleTestProvider('nvidia')}
                  disabled={testingProvider !== null}
                  className="w-full py-2 px-3 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl flex items-center justify-center transition-all disabled:opacity-50"
                >
                  {testingProvider === 'nvidia' ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />
                      Testing NVIDIA...
                    </>
                  ) : (
                    <>
                      <Zap className="w-3.5 h-3.5 mr-1.5 text-emerald-400" />
                      Test NVIDIA API
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>

          {/* Database-Grounded Telemetry Stats Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
            <div className="p-4 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <span className="text-[10px] uppercase font-bold text-slate-500">Total AI Calls</span>
              <div className="text-xl font-black text-slate-900 mt-1">{telemetry.total_calls || 0}</div>
            </div>
            <div className="p-4 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <span className="text-[10px] uppercase font-bold text-slate-500">Successful</span>
              <div className="text-xl font-black text-emerald-600 mt-1">{telemetry.successful_calls || 0}</div>
            </div>
            <div className="p-4 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <span className="text-[10px] uppercase font-bold text-slate-500">Failed / Blocked</span>
              <div className="text-xl font-black text-rose-600 mt-1">{telemetry.failed_calls || 0}</div>
            </div>
            <div className="p-4 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <span className="text-[10px] uppercase font-bold text-slate-500">Input Tokens</span>
              <div className="text-xl font-black text-indigo-600 mt-1">{(telemetry.total_input_tokens || 0).toLocaleString()}</div>
            </div>
            <div className="p-4 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <span className="text-[10px] uppercase font-bold text-slate-500">Output Tokens</span>
              <div className="text-xl font-black text-indigo-600 mt-1">{(telemetry.total_output_tokens || 0).toLocaleString()}</div>
            </div>
            <div className="p-4 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <span className="text-[10px] uppercase font-bold text-slate-500">Est. Total Cost</span>
              <div className="text-xl font-black text-amber-600 mt-1">
                ${estimatedCostUSD < 0.01 ? '<$0.01' : estimatedCostUSD.toFixed(3)}
                <span className="text-[10px] block text-slate-400 font-normal">≈ ₹{estimatedCostINR.toFixed(2)}</span>
              </div>
            </div>
          </div>

          {/* Failover & Architectural Governance Notice */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center space-x-3">
              <ShieldCheck className="w-5 h-5 text-amber-600" />
              <h4 className="font-black text-sm text-slate-900">AI Failover & Strict Scoring Boundaries</h4>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <div className="font-bold text-slate-900 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  Deterministic Scoring Separation
                </div>
                <p className="text-slate-600 leading-relaxed">
                  All test marks, percentages, accuracy metrics, topic aggregations, and psychometric competency scores are computed 100% deterministically by Python scoring algorithms. AI is strictly constrained to qualitative interpretation, skill gap synthesis, and career guidance.
                </p>
              </div>

              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                <div className="font-bold text-slate-900 flex items-center gap-1.5">
                  <RotateCw className="w-4 h-4 text-indigo-600" />
                  Automated Failover Protocol
                </div>
                <p className="text-slate-600 leading-relaxed">
                  If Gemini returns HTTP 429 (Rate Limit) or 5xx, the gateway immediately fails over to OpenAI GPT-5 Mini. If all configured providers fail, the transaction fails transparently without fabricating fake AI text.
                </p>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
};
export default AISettingsPage;
