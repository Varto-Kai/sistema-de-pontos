import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { ShieldCheck, Download, CheckCircle, Database, AlertTriangle, RefreshCw } from 'lucide-react';
import { apiClient } from '@/core/api/client';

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
      const token = localStorage.getItem('access_token');
      const res = await fetch(endpoint, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error(`Falha ao baixar arquivo fiscal (${res.status})`);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      alert(err.message);
    }
  };

  const isIntegro = integridade?.status === 'INTEGRO';
  const total = integridade?.total_marcacoes ?? 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            Auditoria Fiscal & Criptografia (Portaria 671)
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Validação da cadeia de hashes SHA-256 e emissão de arquivos fiscais oficiais AFD e AEJ.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => refetch()}
          disabled={isFetching}
          className="cursor-pointer"
        >
          <RefreshCw className={`w-4 h-4 mr-1.5 inline ${isFetching ? 'animate-spin' : ''}`} />
          Revalidar Ledger SHA-256
        </Button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card className={`border-l-4 ${isIntegro ? 'border-l-[#46C655]' : 'border-l-rose-500'}`}>
          <div
            className={`flex items-center gap-2 font-bold mb-2 ${
              isIntegro ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'
            }`}
          >
            {isIntegro ? (
              <>
                <CheckCircle className="w-5 h-5" /> Integridade Criptográfica 100% Válida
              </>
            ) : (
              <>
                <AlertTriangle className="w-5 h-5" /> Inconsistência Detectada no Ledger
              </>
            )}
          </div>
          <p className="text-xs text-slate-500 leading-relaxed mb-4">
            {isLoading
              ? 'Calculando integridade dos hashes encadeados...'
              : isIntegro
                ? `Todos os ${total} registros no REP-P possuem continuidade matemática estrita nos hashes SHA-256 encadeados. Não foram detectadas adulterações ou deleções.`
                : `Foram detectadas inconsistências no encadeamento criptográfico a partir do NSR #${integridade?.primeiro_nsr_afetado}.`}
          </p>
          <div className="space-y-1.5 text-xs font-mono bg-slate-100 dark:bg-slate-800/80 p-3 rounded-xl">
            <div className="text-slate-500">
              Total de Marcações Verificadas:{' '}
              <span className="text-slate-800 dark:text-slate-200 font-bold">#{total}</span>
            </div>
            <div className="text-slate-500">
              Status do Encadeamento:{' '}
              <span
                className={`font-bold ${
                  isIntegro ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600'
                }`}
              >
                {integridade?.status || 'VERIFICANDO'}
              </span>
            </div>
          </div>
        </Card>

        <Card className="border-l-4 border-l-[#141CC9]">
          <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400 font-bold mb-2">
            <ShieldCheck className="w-5 h-5" /> Arquivos Fiscais Oficiais (MTP)
          </div>
          <p className="text-xs text-slate-500 leading-relaxed mb-4">
            Gere os relatórios exigidos pelos Auditores-Fiscais do Trabalho conforme os layouts padronizados da Portaria 671.
          </p>
          <div className="flex flex-col sm:flex-row gap-2">
            <Button
              size="sm"
              variant="outline"
              className="flex-1 cursor-pointer"
              onClick={() => handleDownload('/api/fiscal/afd', 'AFD_KAIROS.txt')}
            >
              <Download className="w-4 h-4 mr-1 inline" /> Baixar AFD (REP-P)
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="flex-1 cursor-pointer"
              onClick={() => handleDownload('/api/fiscal/aej', 'AEJ_KAIROS.txt')}
            >
              <Download className="w-4 h-4 mr-1 inline" /> Baixar AEJ (PTRP)
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
};
