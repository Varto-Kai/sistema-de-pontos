import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { ShieldCheck, Download, CheckCircle, AlertTriangle, RefreshCw } from 'lucide-react';
import { apiClient, downloadBlob } from '@/core/api/client';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { SealMark } from '@/components/cockpit/SealMark';
import { StatusChip } from '@/components/cockpit/StatusChip';

interface IntegridadeFiscalResponse {
  status: 'INTEGRO' | 'CORROMPIDO';
  total_marcacoes: number;
  primeiro_nsr_afetado: number | null;
  inconsistencias: string[];
}

export const AuditCompliancePage: React.FC = () => {
  const { data: integridade, isLoading, refetch, isFetching } = useQuery<IntegridadeFiscalResponse>({
    queryKey: ['fiscal-integridade'],
    queryFn: () => apiClient('/api/fiscal/verificar-integridade'),
  });

  const handleDownload = async (endpoint: string, filename: string) => {
    try {
      await downloadBlob(endpoint, filename);
    } catch (err: any) {
      alert(err.message);
    }
  };

  const isIntegro = integridade?.status === 'INTEGRO';
  const total = integridade?.total_marcacoes ?? 0;

  const mastheadVisual = (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-[var(--p-line)]">
        <span className="t-label text-[var(--p-muted)]">Cadeia Criptográfica REP-P</span>
        <SealMark
          integro={Boolean(isIntegro)}
          label={isLoading ? 'Verificando' : isIntegro ? 'Cadeia íntegra' : 'Inconsistência'}
        />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Marcações Verificadas</span>
          <span className="t-stat-sm font-mono text-[var(--p-ink)]">#{total}</span>
        </div>
        <div className="p-3 rounded-[var(--r-md)] bg-[var(--p-surface)] border border-[var(--p-line)]">
          <span className="t-micro text-[var(--p-muted)] block">Status</span>
          <div className="mt-1">
            <StatusChip
              variant={isLoading ? 'neutral' : isIntegro ? 'ok' : 'danger'}
              label={integridade?.status || 'VERIFICANDO'}
            />
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-8">
      <PageMasthead
        eyebrow="Auditoria Fiscal · Portaria MTP nº 671/2021"
        title="Auditoria Fiscal & Criptografia"
        lead="Validação contínua da cadeia de hashes SHA-256 e emissão de arquivos fiscais oficiais AFD e AEJ."
        factLabel="marcações auditadas"
        factValue={total}
        action={
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => refetch()}
            disabled={isFetching}
          >
            <RefreshCw className={`w-4 h-4 mr-1.5 ${isFetching ? 'animate-spin' : ''}`} />
            Revalidar Ledger SHA-256
          </Button>
        }
        visual={mastheadVisual}
      />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card
          className={`p-6 rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] border-l-4 ${
            isIntegro ? 'border-l-[var(--ok)]' : 'border-l-[var(--danger)]'
          }`}
        >
          <div className="flex items-center justify-between gap-2 mb-3">
            <div
              className={`flex items-center gap-2 font-semibold text-sm ${
                isIntegro ? 'text-[var(--ok)]' : 'text-[var(--danger)]'
              }`}
            >
              {isIntegro ? (
                <>
                  <CheckCircle className="w-5 h-5" />
                  <span>Integridade Criptográfica 100% Válida</span>
                </>
              ) : (
                <>
                  <AlertTriangle className="w-5 h-5" />
                  <span>Inconsistência Detectada no Ledger</span>
                </>
              )}
            </div>
            <SealMark integro={Boolean(isIntegro)} label={isIntegro ? 'Íntegro' : 'Alerta'} />
          </div>

          <p className="text-xs text-[var(--p-muted)] leading-relaxed mb-4">
            {isLoading
              ? 'Calculando integridade dos hashes encadeados...'
              : isIntegro
                ? `Todos os ${total} registros no REP-P possuem continuidade matemática estrita nos hashes SHA-256 encadeados. Não foram detectadas adulterações ou deleções.`
                : `Foram detectadas inconsistências no encadeamento criptográfico a partir do NSR #${integridade?.primeiro_nsr_afetado}.`}
          </p>

          <div className="space-y-1.5 text-xs t-mono bg-[var(--p-surface)] border border-[var(--p-line)] p-3.5 rounded-[var(--r-md)]">
            <div className="text-[var(--p-muted)] flex justify-between">
              <span>Total de Marcações Verificadas:</span>
              <span className="text-[var(--p-ink)] font-semibold">#{total}</span>
            </div>
            <div className="text-[var(--p-muted)] flex justify-between">
              <span>Status do Encadeamento:</span>
              <span className={`font-semibold ${isIntegro ? 'text-[var(--ok)]' : 'text-[var(--danger)]'}`}>
                {integridade?.status || 'VERIFICANDO'}
              </span>
            </div>
          </div>
        </Card>

        <Card className="p-6 rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] border-l-4 border-l-[var(--p-accent)]">
          <div className="flex items-center gap-2 text-[var(--p-accent)] font-semibold text-sm mb-3">
            <ShieldCheck className="w-5 h-5" />
            <span>Arquivos Fiscais Oficiais (MTP)</span>
          </div>
          <p className="text-xs text-[var(--p-muted)] leading-relaxed mb-4">
            Gere os relatórios exigidos pelos Auditores-Fiscais do Trabalho conforme os layouts padronizados da Portaria 671.
          </p>
          <div className="flex flex-col sm:flex-row gap-2.5">
            <Button
              size="sm"
              variant="outline"
              className="flex-1"
              onClick={() => handleDownload('/api/fiscal/afd', 'AFD_KAIROS.txt')}
            >
              <Download className="w-4 h-4 mr-1.5" /> Baixar AFD (REP-P)
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="flex-1"
              onClick={() => handleDownload('/api/fiscal/aej', 'AEJ_KAIROS.txt')}
            >
              <Download className="w-4 h-4 mr-1.5" /> Baixar AEJ (PTRP)
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
};
