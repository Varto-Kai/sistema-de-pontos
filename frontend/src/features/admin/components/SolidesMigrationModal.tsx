import React, { useState, useRef } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  UploadCloud,
  FileSpreadsheet,
  CheckCircle2,
  AlertTriangle,
  Send,
  X,
  RefreshCw,
} from 'lucide-react';
import { apiClient, ApiError } from '@/core/api/client';

interface InconsistenciaLinha {
  linha: number;
  motivo: string;
}

interface MigracaoSolidesResponse {
  sucesso: boolean;
  arquivo: string;
  total_linhas: number;
  validos: number;
  inseridos: number;
  atualizados: number;
  ignorados: number;
  colaborador_ids: number[];
  inconsistencias: InconsistenciaLinha[];
}

interface BulkInviteTriggerResponse {
  batch_id: string;
  total: number;
  status: string;
}

interface BulkInviteStatusResponse {
  batch_id: string;
  total: number;
  enviados: number;
  falhas: number;
  status: string;
  criado_em: string;
}

interface SolidesMigrationModalProps {
  isOpen: boolean;
  onClose?: () => void;
  inline?: boolean;
}

export const SolidesMigrationModal: React.FC<SolidesMigrationModalProps> = ({
  isOpen,
  onClose,
  inline = false,
}) => {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [autoSendInvites, setAutoSendInvites] = useState<boolean>(false);
  const [report, setReport] = useState<MigracaoSolidesResponse | null>(null);
  const [activeBatchId, setActiveBatchId] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const bulkTriggerMutation = useMutation<BulkInviteTriggerResponse, ApiError, number[]>({
    mutationFn: (colaboradorIds: number[]) =>
      apiClient<BulkInviteTriggerResponse>('/api/auth/invites/bulk', {
        method: 'POST',
        body: JSON.stringify({ colaborador_ids: colaboradorIds }),
      }),
    onSuccess: (data) => {
      setActiveBatchId(data.batch_id);
      queryClient.invalidateQueries({ queryKey: ['admin-invites'] });
    },
  });

  const uploadMutation = useMutation<MigracaoSolidesResponse, ApiError, File>({
    mutationFn: (file: File) => {
      const formData = new FormData();
      formData.append('arquivo', file);
      return apiClient<MigracaoSolidesResponse>('/api/admin/migracao/solides', {
        method: 'POST',
        body: formData,
      });
    },
    onSuccess: (data) => {
      setReport(data);
      queryClient.invalidateQueries({ queryKey: ['colaboradores'] });
      queryClient.invalidateQueries({ queryKey: ['admin-governance'] });
      if (autoSendInvites && data.colaborador_ids?.length > 0) {
        bulkTriggerMutation.mutate(data.colaborador_ids);
      }
    },
  });

  const batchStatusQuery = useQuery<BulkInviteStatusResponse, ApiError>({
    queryKey: ['bulk-invite-status', activeBatchId],
    queryFn: () =>
      apiClient<BulkInviteStatusResponse>(`/api/auth/invites/bulk/${activeBatchId}`),
    enabled: Boolean(activeBatchId),
    refetchInterval: (query) => {
      const st = query.state.data?.status;
      return st === 'concluido' ? false : 1000;
    },
  });

  if (!isOpen && !inline) return null;

  const handleFileSelect = (file: File | undefined) => {
    if (!file) return;
    setSelectedFile(file);
    setReport(null);
    setActiveBatchId(null);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const dropped = e.dataTransfer.files?.[0];
    handleFileSelect(dropped);
  };

  const progressPct =
    batchStatusQuery.data && batchStatusQuery.data.total > 0
      ? Math.round(
          ((batchStatusQuery.data.enviados + batchStatusQuery.data.falhas) /
            batchStatusQuery.data.total) *
            100
        )
      : batchStatusQuery.data?.status === 'concluido'
        ? 100
        : 0;

  const content = (
    <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xl p-6 sm:p-8 space-y-6 w-full max-w-3xl mx-auto">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-2xl bg-gradient-to-tr from-[#FF4800] to-[#FF671C] flex items-center justify-center text-white shadow-md shadow-[#FF4800]/25">
            <UploadCloud className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-xl font-display font-extrabold text-slate-900 dark:text-white">
              Importador Cadastral Solides Ponto (ETL)
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Carga resiliente de colaboradores, empresas e escalas (.csv ou .xlsx) com validação de CPF Módulo 11
            </p>
          </div>
        </div>
        {!inline && onClose && (
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition cursor-pointer"
            aria-label="Fechar modal"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>

      {/* Área de Drag-and-Drop */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-2xl p-6 text-center cursor-pointer transition ${
          isDragging
            ? 'border-[#FF4800] bg-[#FF4800]/5'
            : 'border-slate-300 dark:border-slate-700 hover:border-[#FF4800] bg-slate-50/70 dark:bg-slate-800/40'
        }`}
      >
        <input
          ref={fileInputRef}
          id="input-arquivo-solides"
          type="file"
          accept=".csv,.xlsx"
          className="hidden"
          onChange={(e) => handleFileSelect(e.target.files?.[0])}
        />
        <FileSpreadsheet className="w-9 h-9 text-[#FF4800] mx-auto mb-2" />
        {selectedFile ? (
          <div className="space-y-1">
            <p className="text-sm font-semibold text-slate-900 dark:text-white">
              {selectedFile.name}
            </p>
            <p className="text-xs font-mono text-slate-500">
              {(selectedFile.size / 1024).toFixed(1)} KB · Clique para trocar o arquivo
            </p>
          </div>
        ) : (
          <div className="space-y-1">
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Arraste a planilha exportada do Solides Ponto ou clique para selecionar
            </p>
            <p className="text-xs font-mono text-slate-500">
              Formatos aceitos: CSV (UTF-8 / Windows-1252 / Latin-1) e Excel (.xlsx)
            </p>
          </div>
        )}
      </div>

      {/* Opção de disparo automático de convites */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/70">
        <label className="flex items-center gap-2.5 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={autoSendInvites}
            onChange={(e) => setAutoSendInvites(e.target.checked)}
            className="w-4 h-4 rounded accent-[#FF4800] cursor-pointer"
          />
          <span className="text-xs font-medium text-slate-800 dark:text-slate-200">
            Disparar convites de ativação por e-mail automaticamente após a carga
          </span>
        </label>

        <button
          type="button"
          id="btn-executar-migracao-solides"
          disabled={!selectedFile || uploadMutation.isPending}
          onClick={() => selectedFile && uploadMutation.mutate(selectedFile)}
          className="px-5 py-2.5 rounded-xl bg-[#FF4800] hover:bg-[#E03E00] disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-[#FF4800]/20 flex items-center justify-center gap-2 transition cursor-pointer"
        >
          {uploadMutation.isPending ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin" />
              <span>Processando ETL...</span>
            </>
          ) : (
            <>
              <UploadCloud className="w-4 h-4" />
              <span>Importar Cadastro Solides</span>
            </>
          )}
        </button>
      </div>

      {uploadMutation.isError && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-xs text-rose-800 dark:text-rose-200 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-[#E95095] shrink-0" />
          <span>{uploadMutation.error.message}</span>
        </div>
      )}

      {/* Relatório Pós-Upload */}
      {report && (
        <div id="relatorio-migracao-solides" className="space-y-4 pt-2 border-t border-slate-200 dark:border-slate-800">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
              <span className="text-[10px] font-mono uppercase text-slate-500 block">
                Total de Linhas
              </span>
              <span className="text-xl font-display font-extrabold text-slate-900 dark:text-white">
                {report.total_linhas}
              </span>
            </div>
            <div className="p-3.5 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/60">
              <span className="text-[10px] font-mono uppercase text-emerald-700 dark:text-emerald-300 block">
                Válidos Importados
              </span>
              <span className="text-xl font-display font-extrabold text-[#46C655]">
                {report.validos}
              </span>
            </div>
            <div className="p-3.5 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800/60">
              <span className="text-[10px] font-mono uppercase text-indigo-700 dark:text-indigo-300 block">
                Novos / Atualizados
              </span>
              <span className="text-xl font-display font-extrabold text-[#5646CE] dark:text-indigo-300">
                {report.inseridos} / {report.atualizados}
              </span>
            </div>
            <div className="p-3.5 rounded-xl bg-amber-50/70 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60">
              <span className="text-[10px] font-mono uppercase text-amber-700 dark:text-amber-300 block">
                Inconsistências
              </span>
              <span className="text-xl font-display font-extrabold text-amber-600 dark:text-amber-400">
                {report.ignorados}
              </span>
            </div>
          </div>

          {/* Botão manual de disparo em lote caso não tenha marcado autoSendInvites */}
          {report.colaborador_ids.length > 0 && !activeBatchId && (
            <div className="flex items-center justify-between p-4 rounded-xl bg-[#5646CE]/10 border border-[#5646CE]/25">
              <div className="text-xs text-slate-800 dark:text-slate-200">
                <strong>{report.colaborador_ids.length} colaborador(es)</strong> prontos para
                receber convite de ativação por e-mail.
              </div>
              <button
                type="button"
                id="btn-disparar-lote-convites"
                disabled={bulkTriggerMutation.isPending}
                onClick={() => bulkTriggerMutation.mutate(report.colaborador_ids)}
                className="px-4 py-2 rounded-xl bg-[#5646CE] hover:bg-[#4535B8] text-white text-xs font-semibold flex items-center gap-2 transition cursor-pointer"
              >
                <Send className="w-3.5 h-3.5" />
                <span>Disparar Convites em Lote</span>
              </button>
            </div>
          )}

          {/* Barra de Progresso do Lote Assíncrono */}
          {activeBatchId && batchStatusQuery.data && (
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                  {batchStatusQuery.data.status === 'concluido' ? (
                    <CheckCircle2 className="w-4 h-4 text-[#46C655]" />
                  ) : (
                    <RefreshCw className="w-4 h-4 text-[#FF4800] animate-spin" />
                  )}
                  Despacho de Convites em Lote ({batchStatusQuery.data.status.toUpperCase()})
                </span>
                <span className="font-mono text-slate-600 dark:text-slate-400">
                  {batchStatusQuery.data.enviados}/{batchStatusQuery.data.total} enviados ·{' '}
                  {batchStatusQuery.data.falhas} falhas ({progressPct}%)
                </span>
              </div>
              <div className="w-full h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-[#FF4800] to-[#46C655] transition-all duration-300"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>
          )}

          {/* Lista de Inconsistências por Linha */}
          {report.inconsistencias.length > 0 && (
            <div className="space-y-2">
              <h3 className="text-xs font-mono uppercase tracking-wider text-amber-700 dark:text-amber-400 font-semibold">
                Relatório de Linhas Ignoradas ({report.inconsistencias.length})
              </h3>
              <div className="max-h-44 overflow-y-auto rounded-xl border border-amber-200 dark:border-amber-800/60 divide-y divide-amber-100 dark:divide-amber-900/40 bg-amber-50/40 dark:bg-amber-950/20">
                {report.inconsistencias.map((inc, idx) => (
                  <div
                    key={`${inc.linha}-${idx}`}
                    className="px-3.5 py-2 text-xs flex items-center justify-between gap-3"
                  >
                    <span className="font-mono font-bold text-amber-800 dark:text-amber-300 shrink-0">
                      Linha #{inc.linha}
                    </span>
                    <span className="text-slate-700 dark:text-slate-300 text-right">
                      {inc.motivo}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );

  if (inline) {
    return <div className="py-6 px-4">{content}</div>;
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm overflow-y-auto">
      {content}
    </div>
  );
};
