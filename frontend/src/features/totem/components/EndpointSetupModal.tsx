import React, { useState, useEffect } from 'react';
import { Server, CheckCircle2, AlertTriangle, RotateCcw, X, Wifi } from 'lucide-react';
import {
  getApiBaseUrl,
  setApiBaseUrl,
  clearApiBaseUrl,
  testEndpointConnectivity,
  type ConnectivityTestResult,
} from '../../../core/api/endpointResolver';

interface EndpointSetupModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSaved: (newBaseUrl: string) => void;
  allowDismiss?: boolean;
}

export const EndpointSetupModal: React.FC<EndpointSetupModalProps> = ({
  isOpen,
  onClose,
  onSaved,
  allowDismiss = true,
}) => {
  const [urlInput, setUrlInput] = useState<string>(() => getApiBaseUrl());
  const [error, setError] = useState<string | null>(null);
  const [isTesting, setIsTesting] = useState<boolean>(false);
  const [testResult, setTestResult] = useState<ConnectivityTestResult | null>(null);

  useEffect(() => {
    if (isOpen) {
      setUrlInput(getApiBaseUrl());
      setError(null);
      setTestResult(null);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleTestConnection = async () => {
    setError(null);
    setTestResult(null);
    const trimmed = urlInput.trim();
    if (trimmed && !/^https?:\/\/.+/i.test(trimmed)) {
      setError('Informe uma URL válida iniciando com http:// ou https://');
      return;
    }

    setIsTesting(true);
    const result = await testEndpointConnectivity(trimmed);
    setTestResult(result);
    setIsTesting(false);
  };

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const saved = setApiBaseUrl(urlInput);
      onSaved(saved);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao salvar endpoint.');
    }
  };

  const handleClear = () => {
    clearApiBaseUrl();
    const fallback = getApiBaseUrl();
    setUrlInput(fallback);
    setTestResult(null);
    setError(null);
    onSaved(fallback);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 font-['Manrope']">
      <div className="w-full max-w-lg bg-[#0D1524] border border-[#1E2D44] rounded-3xl p-6 shadow-2xl space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-sky-500/10 text-sky-400 rounded-2xl border border-sky-500/20">
              <Server className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white">Configurar Servidor da API</h2>
              <p className="text-xs text-slate-400">
                Defina o endereço base do backend Kairós na rede local ou corporativa.
              </p>
            </div>
          </div>

          {allowDismiss && (
            <button
              type="button"
              onClick={onClose}
              className="p-2 text-slate-400 hover:text-white hover:bg-[#131E33] rounded-xl transition-all"
              aria-label="Fechar configuração de endpoint"
            >
              <X className="w-5 h-5" />
            </button>
          )}
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
              URL Base da API (apiUrl)
            </label>
            <input
              type="url"
              value={urlInput}
              onChange={e => {
                setUrlInput(e.target.value);
                setError(null);
                setTestResult(null);
              }}
              placeholder="http://192.168.1.100:8000"
              className="w-full px-4 py-3 bg-[#131E33] border border-[#1E2D44] rounded-xl text-white placeholder-slate-500 font-['Fira_Code'] text-xs focus:outline-none focus:border-sky-500"
            />
            <p className="text-[11px] text-slate-400 mt-1.5">
              Deixe em branco para usar o fallback padrão (<code className="text-sky-400">VITE_API_BASE_URL</code> ou origem relativa).
            </p>
          </div>

          {error && (
            <div className="flex items-center gap-2 p-3 bg-rose-500/10 border border-rose-500/20 text-rose-300 rounded-xl text-xs">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {testResult && (
            <div
              className={`flex items-center justify-between p-3 rounded-xl border text-xs ${
                testResult.ok
                  ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300'
                  : 'bg-rose-500/10 border-rose-500/20 text-rose-300'
              }`}
            >
              <div className="flex items-center gap-2">
                {testResult.ok ? (
                  <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
                ) : (
                  <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
                )}
                <span>
                  {testResult.ok
                    ? `Conexão estabelecida com sucesso (HTTP ${testResult.status})`
                    : `Falha na conexão: ${testResult.error}`}
                </span>
              </div>
              <span className="font-['Fira_Code'] text-[11px] opacity-80">
                {testResult.latencyMs}ms
              </span>
            </div>
          )}

          <div className="flex flex-col sm:flex-row gap-2.5 pt-1">
            <button
              type="button"
              onClick={handleTestConnection}
              disabled={isTesting}
              className="py-3 px-4 bg-[#131E33] hover:bg-[#1A2844] border border-[#1E2D44] text-sky-300 font-semibold rounded-xl text-xs flex items-center justify-center gap-2 transition-all disabled:opacity-50"
            >
              {isTesting ? (
                <>
                  <RotateCcw className="w-4 h-4 animate-spin" />
                  <span>Testando...</span>
                </>
              ) : (
                <>
                  <Wifi className="w-4 h-4" />
                  <span>Testar Conexão</span>
                </>
              )}
            </button>

            <button
              type="submit"
              className="flex-1 py-3 px-4 bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold rounded-xl text-xs transition-all shadow-lg shadow-sky-500/20"
            >
              Salvar Endpoint
            </button>
          </div>

          <div className="pt-2 border-t border-[#1E2D44] flex items-center justify-between">
            <button
              type="button"
              onClick={handleClear}
              className="text-xs text-slate-400 hover:text-white transition-colors"
            >
              Limpar e usar padrão
            </button>
            {allowDismiss && (
              <button
                type="button"
                onClick={onClose}
                className="text-xs text-slate-400 hover:text-white transition-colors"
              >
                Fechar
              </button>
            )}
          </div>
        </form>
      </div>
    </div>
  );
};
