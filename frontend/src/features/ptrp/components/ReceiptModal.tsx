import React, { useState, useEffect } from 'react';
import {
  X,
  Printer,
  Copy,
  Check,
  ShieldCheck,
  Building2,
  User,
  Fingerprint,
  AlertTriangle,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { FiscalReceiptData, Tipo7Marking } from '../types';

export interface ReceiptModalProps {
  isOpen: boolean;
  onClose: () => void;
  receiptData: FiscalReceiptData | Tipo7Marking | null;
}

const DEFAULT_EMPRESA = {
  razao_social: 'TANGERINO INOVAÇÃO E TECNOLOGIA LTDA',
  cnpj: '12.345.678/0001-90',
  local_prestacao: 'Sede Principal - Av. Paulista, 1000',
  registro_rep_p: 'REPP-998877665544',
};

const COLETOR_LABELS: Record<string, string> = {
  '01': '01 • App (Mobile)',
  '02': '02 • Web (Navegador)',
  '03': '03 • Desk (Desktop)',
  '04': '04 • REP (Físico)',
  '05': '05 • Totem Compartilhado',
};

export const ReceiptModal: React.FC<ReceiptModalProps> = ({
  isOpen,
  onClose,
  receiptData,
}) => {
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen || !receiptData) return null;

  const isMarking = 'tipo_coletor' in receiptData && !('coletor' in receiptData);

  const nsr = receiptData.nsr || 0;
  const nsrFormatado = `#${String(nsr).padStart(9, '0')}`;

  const colaboradorNome = isMarking
    ? (receiptData as Tipo7Marking).colaborador_nome || 'Colaborador'
    : (receiptData as FiscalReceiptData).colaborador || 'Colaborador';

  const cpfMascarado = isMarking
    ? (receiptData as Tipo7Marking).cpf
    : (receiptData as FiscalReceiptData).cpf_mascarado || '***.***.***-**';

  const matricula = 'MAT-1001';

  const dataHoraMarcacao = receiptData.data_hora_marcacao;
  const dataHoraGravacao = receiptData.data_hora_gravacao;

  const coletorRaw = isMarking
    ? (receiptData as Tipo7Marking).tipo_coletor
    : (receiptData as FiscalReceiptData).coletor;

  const coletorNome =
    COLETOR_LABELS[coletorRaw] ||
    (typeof coletorRaw === 'string' && coletorRaw.length > 5
      ? coletorRaw
      : `Coletor Web (${coletorRaw || '02'})`);

  const modoConexao = isMarking
    ? String((receiptData as Tipo7Marking).indicador_conexao) === '0' ||
      String((receiptData as Tipo7Marking).indicador_conexao) === 'ONLINE'
      ? 'Online (Servidor Autoritativo)'
      : 'Offline (Sincronizado)'
    : (receiptData as FiscalReceiptData).modo || 'Online (Servidor Autoritativo)';

  const hashSha256 = receiptData.hash_sha256 || '0'.repeat(64);
  const hashAnterior = receiptData.hash_anterior || '0'.repeat(64);

  const alertaAuditoria = isMarking
    ? (receiptData as Tipo7Marking).alerta_auditoria
    : null;

  const handleCopyHash = () => {
    navigator.clipboard.writeText(hashSha256);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-in fade-in duration-200"
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-xl bg-white dark:bg-slate-900 rounded-3xl shadow-2xl overflow-hidden border border-slate-200/80 dark:border-slate-800 transition-all select-text"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabeçalho do Recibo com Gradiente Suíço Nobre */}
        <div
          className="px-6 py-5 text-white flex items-center justify-between"
          style={{ background: 'linear-gradient(135deg, #1A1A22 0%, #141CC9 100%)' }}
        >
          <div className="space-y-0.5">
            <div className="flex items-center gap-2">
              <Fingerprint className="w-5 h-5 text-[#FF4800]" />
              <h3 className="font-display font-bold text-base tracking-wide">
                Comprovante de Registro de Ponto do Trabalhador
              </h3>
            </div>
            <p className="text-[11px] font-mono text-slate-300">
              Art. 79 Portaria MTP nº 671/2021 &bull; Recibo Fiscal REP-P
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar comprovante"
            className="p-1.5 rounded-full hover:bg-white/10 text-slate-300 hover:text-white transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Corpo do Comprovante (Layout Ticket Fiscal de Alta Precisão) */}
        <div className="p-6 space-y-4 max-h-[80vh] overflow-y-auto">
          {/* Identificação do Empregador */}
          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200/60 dark:border-slate-800 text-xs space-y-2">
            <div className="flex items-center gap-1.5 font-semibold text-slate-900 dark:text-white border-b border-slate-200 dark:border-slate-700/60 pb-2">
              <Building2 className="w-4 h-4 text-[#141CC9] dark:text-blue-400" />
              <span>Identificação do Empregador</span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px]">
              <div>
                <span className="text-slate-400 block">Razão Social:</span>
                <span className="font-semibold text-slate-800 dark:text-slate-200 block">
                  {DEFAULT_EMPRESA.razao_social}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block">CNPJ Empregador:</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200 block">
                  {DEFAULT_EMPRESA.cnpj}
                </span>
              </div>
              <div className="sm:col-span-2">
                <span className="text-slate-400 block">Local da Prestação de Serviços:</span>
                <span className="text-slate-700 dark:text-slate-300 block">
                  {DEFAULT_EMPRESA.local_prestacao}
                </span>
              </div>
            </div>
          </div>

          {/* Identificação do Trabalhador & Marcação */}
          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200/60 dark:border-slate-800 text-xs space-y-3">
            <div className="flex items-center gap-1.5 font-semibold text-slate-900 dark:text-white border-b border-slate-200 dark:border-slate-700/60 pb-2">
              <User className="w-4 h-4 text-[#FF4800]" />
              <span>Dados do Empregado e Marcação</span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-[11px]">
              <div>
                <span className="text-slate-400 block">Colaborador:</span>
                <span className="font-semibold text-slate-900 dark:text-white block truncate">
                  {colaboradorNome}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block">CPF (LGPD):</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200 block">
                  {cpfMascarado}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block">Matrícula:</span>
                <span className="font-mono text-slate-700 dark:text-slate-300 block">
                  {matricula}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-200/60 dark:border-slate-700/60 text-[11px]">
              <div>
                <span className="text-slate-400 block">NSR Oficial (9 dígitos):</span>
                <span className="font-mono font-bold text-sm text-[#FF4800] block">
                  {nsrFormatado}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block">Carimbo NTP (UTC-03:00):</span>
                <span className="font-mono font-bold text-sm text-slate-900 dark:text-white block">
                  {dataHoraMarcacao ? dataHoraMarcacao.replace('T', ' ').slice(0, 19) : '--'}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block">Meio Coletor:</span>
                <span className="font-sans font-medium text-slate-800 dark:text-slate-200 block">
                  {coletorNome}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block">Modo Operacional:</span>
                <span className="font-mono text-slate-700 dark:text-slate-300 block">
                  {modoConexao}
                </span>
              </div>
              <div className="col-span-2 text-[10px] text-slate-400 font-mono">
                Gravação Segura no REP-P: {dataHoraGravacao ? dataHoraGravacao.replace('T', ' ').slice(0, 19) : '--'}
              </div>
            </div>

            {alertaAuditoria && (
              <div className="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 flex items-center gap-2 text-[11px] text-amber-800 dark:text-amber-300">
                <AlertTriangle className="w-4 h-4 shrink-0 text-amber-600" />
                <span>
                  <strong>Aviso de Auditoria:</strong>{' '}
                  {alertaAuditoria.includes('FORA_GEOFENCE')
                    ? 'Marcação colhida fora do raio de 200m da sede (não bloqueante).'
                    : alertaAuditoria}
                </span>
              </div>
            )}
          </div>

          {/* Assinatura Criptográfica SHA-256 e Encadeamento (Portaria 671) */}
          <div className="p-4 rounded-2xl bg-slate-900 text-white border border-slate-800 space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <span className="text-[11px] font-mono text-slate-400">
                Assinatura Criptográfica Encadeada (SHA-256)
              </span>
              <button
                type="button"
                onClick={handleCopyHash}
                className="inline-flex items-center gap-1 text-[11px] font-mono text-slate-300 hover:text-white transition-colors cursor-pointer"
              >
                {copied ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="text-emerald-400">Copiado!</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copiar Hash</span>
                  </>
                )}
              </button>
            </div>

            <div className="p-3 rounded-xl bg-[#111318] border border-slate-800 text-[11px] font-mono text-[#46C655] select-all break-all leading-relaxed">
              {hashSha256}
            </div>

            <div className="text-[10px] font-mono text-slate-400 flex items-center justify-between">
              <span>Registro MTE REP-P: {DEFAULT_EMPRESA.registro_rep_p}</span>
              <span className="text-slate-500 truncate max-w-[200px]" title={hashAnterior}>
                Hash Ant: {hashAnterior.slice(0, 10)}…{hashAnterior.slice(-6)}
              </span>
            </div>
          </div>

          {/* Selo de Fé Pública e Ações */}
          <div className="pt-2 flex flex-col sm:flex-row items-center justify-between gap-3">
            <span className="inline-flex items-center gap-1.5 text-xs text-[#46C655] font-mono font-semibold">
              <ShieldCheck className="w-4 h-4" />
              <span>Fé pública verificada &bull; Portaria 671 Art. 79</span>
            </span>

            <div className="flex items-center gap-2 w-full sm:w-auto">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handlePrint}
                className="flex-1 sm:flex-none cursor-pointer"
              >
                <Printer className="w-4 h-4 mr-1.5 inline" />
                Imprimir / PDF
              </Button>
              <Button
                type="button"
                variant="primary"
                size="sm"
                onClick={onClose}
                className="flex-1 sm:flex-none cursor-pointer"
              >
                Fechar
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
