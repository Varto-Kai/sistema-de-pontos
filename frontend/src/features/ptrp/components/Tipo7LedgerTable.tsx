import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import {
  FileText,
  RefreshCw,
  Search,
  ShieldCheck,
  AlertTriangle,
  Copy,
  Check,
  Wifi,
  WifiOff,
  Smartphone,
  Globe,
  Monitor,
  Clock,
} from 'lucide-react';
import { apiClient } from '@/core/api/client';
import { Tipo7Marking } from '../types';
import { ReceiptModal } from './ReceiptModal';

export interface Tipo7LedgerTableProps {
  colaboradorId?: number | null;
  className?: string;
  onSelectRecibo?: (marcacao: Tipo7Marking) => void;
}

const GENESIS_HASH = '0'.repeat(64);

const COLETOR_LABELS: Record<string, string> = {
  '01': '01 • App (Mobile)',
  '02': '02 • Web (Navegador)',
  '03': '03 • Desk (Desktop)',
  '04': '04 • REP (Físico)',
  '05': '05 • Totem Compartilhado',
};

export const Tipo7LedgerTable: React.FC<Tipo7LedgerTableProps> = ({
  colaboradorId,
  className = '',
  onSelectRecibo,
}) => {
  const [limite, setLimite] = useState<number>(30);
  const [search, setSearch] = useState<string>('');
  const [coletorFiltro, setColetorFiltro] = useState<string>('todos');
  const [alertaFiltro, setAlertaFiltro] = useState<string>('todos');
  const [copiedHash, setCopiedHash] = useState<string | null>(null);
  const [modalMarcacao, setModalMarcacao] = useState<Tipo7Marking | null>(null);

  // Consulta do razão de marcações brutas REP-P
  const { data: marcacoes, isLoading, isFetching, refetch } = useQuery<Tipo7Marking[]>({
    queryKey: ['ptrp-marcacoes-brutas', colaboradorId, limite],
    queryFn: () => {
      const params = new URLSearchParams();
      params.append('limite', String(limite));
      if (colaboradorId) {
        params.append('colaborador_id', String(colaboradorId));
      }
      return apiClient(`/api/marcacoes?${params.toString()}`);
    },
    refetchInterval: 30000,
  });

  // Consulta da integridade fiscal global da cadeia SHA-256
  const { data: integridade } = useQuery<{
    status: string;
    total_marcacoes: number;
    inconsistencias: string[];
  }>({
    queryKey: ['fiscal-integridade-resumo'],
    queryFn: () => apiClient('/api/fiscal/verificar-integridade'),
    staleTime: 60000,
  });

  const handleCopyHash = (hash: string, e: React.MouseEvent) => {
    e.stopPropagation();
    navigator.clipboard.writeText(hash);
    setCopiedHash(hash);
    setTimeout(() => setCopiedHash(null), 2000);
  };

  const handleAbrirRecibo = (marcacao: Tipo7Marking) => {
    if (onSelectRecibo) {
      onSelectRecibo(marcacao);
    } else {
      setModalMarcacao(marcacao);
    }
  };

  // Filtragem local
  const marcacoesFiltradas = useMemo(() => {
    if (!marcacoes) return [];
    return marcacoes.filter((m) => {
      const matchSearch =
        search === '' ||
        (m.colaborador_nome && m.colaborador_nome.toLowerCase().includes(search.toLowerCase())) ||
        (m.cpf && m.cpf.includes(search)) ||
        String(m.nsr).includes(search);

      const matchColetor =
        coletorFiltro === 'todos' || m.tipo_coletor === coletorFiltro;

      const isOnline = String(m.indicador_conexao) === '0' || String(m.indicador_conexao) === 'ONLINE';
      const matchAlerta =
        alertaFiltro === 'todos'
          ? true
          : alertaFiltro === 'com_alerta'
          ? !!m.alerta_auditoria
          : alertaFiltro === 'online'
          ? isOnline
          : alertaFiltro === 'offline'
          ? !isOnline
          : true;

      return matchSearch && matchColetor && matchAlerta;
    });
  }, [marcacoes, search, coletorFiltro, alertaFiltro]);

  const totalRegistros = marcacoes?.length ?? 0;
  const ultimoNsr = totalRegistros > 0 ? marcacoes![0].nsr : 0;

  const getColetorIcon = (tipo: string) => {
    switch (tipo) {
      case '01':
        return <Smartphone className="w-3.5 h-3.5 text-blue-500" />;
      case '02':
        return <Globe className="w-3.5 h-3.5 text-indigo-500" />;
      case '03':
        return <Monitor className="w-3.5 h-3.5 text-purple-500" />;
      default:
        return <Clock className="w-3.5 h-3.5 text-slate-500" />;
    }
  };

  return (
    <Card className={`overflow-hidden border border-slate-200/80 dark:border-slate-800 rounded-2xl shadow-sm ${className}`.trim()}>
      {/* Cabeçalho da Tabela do Razão com Telemetria Criptográfica */}
      <div className="p-6 pb-4 border-b border-slate-100 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5">
              <h2 className="text-lg font-display font-bold text-slate-900 dark:text-white">
                Razão de Marcações Brutas (REP-P Tipo 7)
              </h2>
              <span className="px-2 py-0.5 rounded text-[11px] font-mono font-bold bg-[#FF4800]/10 text-[#FF4800] dark:bg-[#FF4800]/20">
                Portaria 671
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Livro razão imutável de eventos fiscais numerados por NSR sequencial e encadeados via SHA-256
            </p>
          </div>

          {/* Badges de Telemetria e Botão de Atualização */}
          <div className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono">
              <span className="text-slate-400">NSR Atual:</span>
              <span className="font-bold text-slate-900 dark:text-white">
                #{String(ultimoNsr).padStart(9, '0')}
              </span>
            </div>

            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/60 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
              <ShieldCheck className="w-4 h-4 text-[#46C655]" />
              <span>{integridade?.status === 'INTEGRO' ? 'Cadeia Íntegra' : 'Verificando...'}</span>
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={() => refetch()}
              disabled={isFetching}
              className="cursor-pointer"
              title="Recarregar livro razão"
            >
              <RefreshCw className={`w-3.5 h-3.5 mr-1.5 inline ${isFetching ? 'animate-spin' : ''}`} />
              Recarregar
            </Button>
          </div>
        </div>

        {/* Barra de Filtros e Busca Rápida */}
        <div className="mt-4 pt-3 border-t border-slate-200/60 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Buscar por colaborador, CPF ou NSR..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-3 py-2 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-[#FF4800]/50"
            />
          </div>

          <div>
            <select
              value={coletorFiltro}
              onChange={(e) => setColetorFiltro(e.target.value)}
              className="w-full py-2 px-3 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-xs text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-[#FF4800]/50"
            >
              <option value="todos">Todos os Coletores</option>
              <option value="01">01 • App (Mobile)</option>
              <option value="02">02 • Web (Navegador)</option>
              <option value="03">03 • Desk (Desktop)</option>
              <option value="04">04 • REP (Físico)</option>
            </select>
          </div>

          <div>
            <select
              value={alertaFiltro}
              onChange={(e) => setAlertaFiltro(e.target.value)}
              className="w-full py-2 px-3 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-xs text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-[#FF4800]/50"
            >
              <option value="todos">Todos os Status</option>
              <option value="online">Somente Online</option>
              <option value="offline">Somente Offline Sync</option>
              <option value="com_alerta">Apenas com Alertas de Auditoria</option>
            </select>
          </div>

          <div className="flex items-center justify-end gap-2 text-slate-500">
            <span>Exibir:</span>
            <select
              value={limite}
              onChange={(e) => setLimite(Number(e.target.value))}
              className="py-1 px-2.5 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-xs text-slate-900 dark:text-white focus:outline-none"
            >
              <option value={15}>15 registros</option>
              <option value={30}>30 registros</option>
              <option value={50}>50 registros</option>
              <option value={100}>100 registros</option>
            </select>
          </div>
        </div>
      </div>

      {/* Conteúdo da Tabela do Razão Fiscal */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-100/60 dark:bg-slate-800/40 text-slate-500 uppercase font-semibold text-[11px] tracking-wider">
              <th className="py-3 px-4 font-mono">NSR</th>
              <th className="py-3 px-4">Colaborador / CPF</th>
              <th className="py-3 px-4 font-mono text-right">Carimbo Coleta (UTC-03)</th>
              <th className="py-3 px-3">Coletor</th>
              <th className="py-3 px-3">Modo / Auditoria</th>
              <th className="py-3 px-4 font-mono">Digest SHA-256</th>
              <th className="py-3 px-4 text-right">Comprovante</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 font-mono-num">
            {isLoading ? (
              <tr>
                <td colSpan={7} className="py-12 text-center text-slate-400">
                  <div className="w-6 h-6 border-2 border-[#FF4800] border-t-transparent rounded-full animate-spin mx-auto mb-2" />
                  <p className="font-mono text-xs">Lendo razão imutável REP-P...</p>
                </td>
              </tr>
            ) : marcacoesFiltradas.length > 0 ? (
              marcacoesFiltradas.map((m) => {
                const coletorTxt = COLETOR_LABELS[m.tipo_coletor] || `${m.tipo_coletor} • Outro`;
                const isOnline = String(m.indicador_conexao) === '0' || String(m.indicador_conexao) === 'ONLINE';
                const formattedTime = m.data_hora_marcacao
                  ? m.data_hora_marcacao.replace('T', ' ').slice(0, 19)
                  : '--';
                const hashTruncado = `${m.hash_sha256.slice(0, 10)}…${m.hash_sha256.slice(-6)}`;
                const isCopied = copiedHash === m.hash_sha256;

                return (
                  <tr
                    key={m.id || m.nsr}
                    className="hover:bg-slate-50/80 dark:hover:bg-slate-800/30 transition-colors"
                  >
                    {/* NSR 9 Dígitos Monospaçado */}
                    <td className="py-3 px-4 font-mono font-bold text-slate-900 dark:text-white">
                      #{String(m.nsr).padStart(9, '0')}
                    </td>

                    {/* Colaborador e CPF Mascarado */}
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-800 dark:text-slate-200">
                        {m.colaborador_nome || `Colaborador #${m.colaborador_id}`}
                      </div>
                      <div className="text-[11px] font-mono text-slate-500">
                        {m.cpf}
                      </div>
                    </td>

                    {/* Carimbo de Tempo com Fuso Horário Oficial */}
                    <td className="py-3 px-4 font-mono text-right text-slate-700 dark:text-slate-300">
                      {formattedTime}
                    </td>

                    {/* Coletor Portaria 671 */}
                    <td className="py-3 px-3">
                      <div className="inline-flex items-center gap-1.5 text-xs text-slate-700 dark:text-slate-300 font-sans">
                        {getColetorIcon(m.tipo_coletor)}
                        <span>{coletorTxt}</span>
                      </div>
                    </td>

                    {/* Modo Conexão e Alertas de Auditoria Fiscal */}
                    <td className="py-3 px-3">
                      <div className="flex flex-col gap-1 items-start">
                        {isOnline ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
                            <Wifi className="w-3 h-3" /> Online
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                            <WifiOff className="w-3 h-3" /> Offline Sync
                          </span>
                        )}

                        {m.alerta_auditoria && (
                          <span
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300 border border-rose-200 dark:border-rose-800"
                            title={m.alerta_auditoria}
                          >
                            <AlertTriangle className="w-3 h-3" />
                            {m.alerta_auditoria.includes('FORA_GEOFENCE')
                              ? 'Fora do Raio 200m'
                              : m.alerta_auditoria}
                          </span>
                        )}
                      </div>
                    </td>

                    {/* Digest SHA-256 com Cópia Rápida */}
                    <td className="py-3 px-4 font-mono">
                      <div className="flex items-center gap-1.5">
                        <span
                          className="text-[#46C655] font-semibold hover:underline cursor-pointer"
                          title={m.hash_sha256}
                          onClick={(e) => handleCopyHash(m.hash_sha256, e)}
                        >
                          {hashTruncado}
                        </span>
                        <button
                          type="button"
                          onClick={(e) => handleCopyHash(m.hash_sha256, e)}
                          className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors cursor-pointer p-0.5"
                          title="Copiar Hash SHA-256"
                        >
                          {isCopied ? (
                            <Check className="w-3.5 h-3.5 text-emerald-500" />
                          ) : (
                            <Copy className="w-3.5 h-3.5" />
                          )}
                        </button>
                      </div>
                    </td>

                    {/* Botão de Ver Comprovante Fiscal */}
                    <td className="py-3 px-4 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleAbrirRecibo(m)}
                        className="text-xs hover:border-[#FF4800] hover:text-[#FF4800] transition-colors cursor-pointer"
                      >
                        <FileText className="w-3.5 h-3.5 mr-1 inline" /> Recibo
                      </Button>
                    </td>
                  </tr>
                );
              })
            ) : (
              /* Estado Inaugural (Genesis) Conforme Referência Legada */
              <tr>
                <td colSpan={7} className="p-8">
                  <div className="border border-dashed border-slate-300 dark:border-slate-700 rounded-2xl p-6 text-center space-y-2 bg-slate-50/50 dark:bg-slate-900/40">
                    <ShieldCheck className="w-8 h-8 text-[#FF4800] mx-auto opacity-80" />
                    <div className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                      Instrumento REP-P Inicializado (0 Marcações Gravadas)
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto">
                      Pronto para registrar a marcação inaugural{' '}
                      <strong className="font-mono text-slate-900 dark:text-white">
                        NSR #000000001
                      </strong>{' '}
                      sobre o{' '}
                      <span className="font-mono text-[#46C655]">
                        Genesis Hash ({GENESIS_HASH.slice(0, 8)}...0000)
                      </span>.
                    </p>
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Modal Embutido para Inspeção do Comprovante */}
      {modalMarcacao && (
        <ReceiptModal
          isOpen={!!modalMarcacao}
          onClose={() => setModalMarcacao(null)}
          receiptData={modalMarcacao}
        />
      )}
    </Card>
  );
};
