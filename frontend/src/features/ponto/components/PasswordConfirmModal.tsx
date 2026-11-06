import React, { useState, useEffect, useRef } from 'react';
import { Lock, Eye, EyeOff, ShieldCheck, X, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { CollectorType, COLLECTOR_NAMES } from '../types';

export interface PasswordConfirmModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (senha: string, justificativa?: string) => Promise<void>;
  colaboradorNome: string;
  colaboradorCpf?: string | null;
  collector: CollectorType;
  timeString: string;
  isInsidePerimeter: boolean;
  distanceMeters: number | null;
  isSkewed?: boolean;
  loading?: boolean;
  error?: string | null;
}

export const PasswordConfirmModal: React.FC<PasswordConfirmModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  colaboradorNome,
  colaboradorCpf,
  collector,
  timeString,
  isInsidePerimeter,
  distanceMeters,
  isSkewed = false,
  loading = false,
  error = null,
}) => {
  const [senha, setSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [justificativa, setJustificativa] = useState('');
  const passwordInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (isOpen) {
      setSenha('');
      setJustificativa('');
      setShowPassword(false);
      // Auto-focus no campo de senha
      setTimeout(() => {
        passwordInputRef.current?.focus();
      }, 50);
    }
  }, [isOpen]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (!isOpen) return;
      if (e.key === 'Escape' && !loading) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, loading, onClose]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!senha.trim() || loading) return;
    await onConfirm(senha, justificativa.trim() || undefined);
  };

  const showJustificationField = !isInsidePerimeter || isSkewed;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-in fade-in duration-200"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
    >
      <div className="relative w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6 overflow-hidden">
        {/* Linha decorativa no topo */}
        <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-[#FF4800] via-[#5646CE] to-[#141CC9]" />

        {/* Header */}
        <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-[#141CC9]/10 text-[#141CC9] dark:bg-[#141CC9]/20 flex items-center justify-center">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div>
              <h2 id="modal-title" className="font-display font-bold text-base text-slate-900 dark:text-white">
                Confirmação de Não-Repúdio
              </h2>
              <p className="text-[11px] text-slate-500 font-mono">
                Portaria MTP nº 671/2021 • Art. 74 CLT
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            disabled={loading}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition cursor-pointer"
            aria-label="Fechar modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Resumo da Marcação */}
        <div className="mt-4 p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200/80 dark:border-slate-800/80 space-y-2 text-xs font-mono">
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Colaborador:</span>
            <span className="font-semibold text-slate-800 dark:text-slate-200">
              {colaboradorNome} {colaboradorCpf ? `(${colaboradorCpf})` : ''}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Horário Oficial:</span>
            <span className="font-bold text-[#FF4800]">{timeString} BRT</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Coletor REP-P:</span>
            <span className="text-slate-700 dark:text-slate-300 font-medium">
              {COLLECTOR_NAMES[collector]}
            </span>
          </div>
          <div className="flex items-center justify-between pt-1 border-t border-slate-200 dark:border-slate-800">
            <span className="text-slate-500">Telemetria GPS:</span>
            <span
              className={`font-semibold flex items-center gap-1 ${
                isInsidePerimeter
                  ? 'text-[#288333] dark:text-[#79DCA6]'
                  : 'text-amber-600 dark:text-amber-400'
              }`}
            >
              {isInsidePerimeter ? (
                <>
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Sede (200m)</span>
                </>
              ) : (
                <>
                  <AlertTriangle className="w-3.5 h-3.5" />
                  <span>Externo ({distanceMeters ? `${distanceMeters}m` : '6km'})</span>
                </>
              )}
            </span>
          </div>
        </div>

        {/* Mensagem de Erro se houver */}
        {error && (
          <div className="mt-3 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-xs flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Formulário de Senha */}
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label
              htmlFor="ponto-confirm-password"
              className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5"
            >
              Senha Pessoal de Não-Repúdio:
            </label>
            <div className="relative">
              <input
                ref={passwordInputRef}
                id="ponto-confirm-password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                placeholder="Digite sua senha pessoal"
                disabled={loading}
                required
                className="w-full px-3.5 py-2.5 pr-10 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 text-sm focus:outline-none focus:ring-2 focus:ring-[#FF4800] focus:border-transparent transition"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                disabled={loading}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition cursor-pointer"
                aria-label={showPassword ? 'Ocultar senha' : 'Ver senha'}
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
            <p className="text-[11px] text-slate-400 mt-1">
              A senha autentica sua identidade no razão imutável e jamais é armazenada em texto claro.
            </p>
          </div>

          {/* Campo de Justificativa Opcional (se externo ou skew) */}
          {showJustificationField && (
            <div>
              <label
                htmlFor="ponto-confirm-justificativa"
                className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1"
              >
                Justificativa Operacional (Opcional):
              </label>
              <textarea
                id="ponto-confirm-justificativa"
                value={justificativa}
                onChange={(e) => setJustificativa(e.target.value)}
                placeholder="Ex: Trabalho externo autorizado em cliente, home office, etc."
                disabled={loading}
                rows={2}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 text-xs focus:outline-none focus:ring-2 focus:ring-[#FF4800] focus:border-transparent transition resize-none"
              />
            </div>
          )}

          {/* Ações */}
          <div className="flex items-center justify-end gap-2.5 pt-2 border-t border-slate-100 dark:border-slate-800">
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={!senha.trim() || loading}
              className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#FF4800] to-[#FF671C] text-white font-semibold text-xs shadow-md shadow-orange-500/25 hover:from-[#e03f00] hover:to-[#e55914] focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-[#FF4800] transition disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer flex items-center gap-1.5"
            >
              {loading ? (
                <>
                  <span className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Assinando...</span>
                </>
              ) : (
                <>
                  <Lock className="w-3.5 h-3.5" />
                  <span>Confirmar & Assinar Marcação</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
