import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  FileSpreadsheet,
  Download,
  Calendar,
  Building2,
  Layers,
  FileCheck2,
  Clock,
  TrendingDown,
  AlertTriangle,
  CheckCircle2,
  Sparkles,
} from 'lucide-react';
import { apiClient, downloadBlob } from '@/core/api/client';

interface EstruturaResponse {
  unidades: Array<{ id: number; nome: string; cidade?: string }>;
  setores: Array<{ id: number; unidade_id: number; nome: string }>;
}

export const RelatoriosGerenciaisPage: React.FC = () => {
  const [competencia, setCompetencia] = useState(new Date().toISOString().slice(0, 7)); // YYYY-MM
  const [unidadeId, setUnidadeId] = useState<string>('');
  const [setorId, setSetorId] = useState<string>('');
  const [relatorioSelecionado, setRelatorioSelecionado] = useState<string>('espelho_consolidado');
  const [baixando, setBaixando] = useState<string | null>(null);
  const [mensagem, setMensagem] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  const { data: estrutura } = useQuery<EstruturaResponse>({
    queryKey: ['organograma-estrutura'],
    queryFn: () => apiClient<EstruturaResponse>('/api/organograma/estrutura'),
  });

  const relatorios = [
    {
      id: 'espelho_consolidado',
      titulo: 'Espelho da Competência Consolidado',
      descricao:
        'Totalização mensal de horas normais, extras 50%/100%, adicional noturno, atrasos e saldo DSR por colaborador.',
      icone: Clock,
      destaque: 'Mais Utilizado pelo DP',
      badge: 'Mensal',
    },
    {
      id: 'banco_horas_consolidado',
      titulo: 'Extrato de Banco de Horas Consolidado',
      descricao:
        'Visão analítica de saldo anterior, créditos, débitos, saldo acumulado líquido e prazo de expiração do acordo.',
      icone: FileCheck2,
      destaque: 'Gestão de Passivo',
      badge: 'Acordos CLT',
    },
    {
      id: 'desvios_inconsistencias',
      titulo: 'Desvios & Inconsistências de Coleta',
      descricao:
        'Auditoria ativa de batidas ímpares, intervalos intrajornada (<1h) e interjornada (<11h) e marcações anômalas.',
      icone: AlertTriangle,
      destaque: 'Compliance Portaria 671',
      badge: 'Auditoria',
    },
    {
      id: 'absenteismo_atestados',
      titulo: 'Absenteísmo & Atestados Médicos',
      descricao:
        'Mapeamento de dias úteis, ausências justificadas via PTRP, faltas injustificadas e taxa percentual de absenteísmo.',
      icone: TrendingDown,
      destaque: 'Saúde Ocupacional',
      badge: 'Indicadores RH',
    },
  ];

  const handleExportar = async (tipo: string, formato: 'xlsx' | 'csv') => {
    const key = `${tipo}-${formato}`;
    setBaixando(key);
    setMensagem(null);

    try {
      const params = new URLSearchParams();
      params.set('tipo', tipo);
      params.set('formato', formato);
      if (competencia) params.set('competencia', competencia);
      if (unidadeId) params.set('unidade_id', unidadeId);
      if (setorId) params.set('setor_id', setorId);

      const ext = formato === 'xlsx' ? 'xlsx' : 'csv';
      const filename = `kairos_${tipo}_${competencia || 'geral'}.${ext}`;
      await downloadBlob(`/api/relatorios/exportar?${params.toString()}`, filename);

      setMensagem({
        tipo: 'ok',
        texto: `Relatório '${filename}' exportado com sucesso com trilha de integridade SHA-256!`,
      });
    } catch (err: any) {
      setMensagem({
        tipo: 'erro',
        texto: err.message || 'Falha ao exportar relatório gerencial.',
      });
    } finally {
      setBaixando(null);
    }
  };

  const setoresFiltrados = estrutura?.setores.filter((s) =>
    unidadeId ? s.unidade_id === Number(unidadeId) : true
  );

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-2xl bg-sky-500/10 dark:bg-sky-500/20 text-[#0284C7] dark:text-[#38BDF8] flex items-center justify-center">
              <FileSpreadsheet className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
                Hub de Relatórios Gerenciais (DP)
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Exportação de planilhas formatadas no padrão Deep Oceanic (XLSX) e CSV brasileiro com SHA-256.
              </p>
            </div>
          </div>
        </div>

        <Badge
          variant="outline"
          className="font-mono text-xs bg-sky-500/10 text-sky-600 dark:text-sky-400 border-sky-500/20 px-3 py-1"
        >
          <Sparkles className="w-3.5 h-3.5 mr-1" />
          Conformidade CLT & Portaria 671
        </Badge>
      </div>

      {mensagem && (
        <div
          className={`p-3.5 rounded-2xl text-xs flex items-center gap-2 border ${
            mensagem.tipo === 'ok'
              ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border-emerald-500/30'
              : 'bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-300 border-rose-500/30'
          }`}
        >
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{mensagem.texto}</span>
        </div>
      )}

      {/* Painel de Filtros Operacionais */}
      <Card className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] shadow-sm">
        <div className="flex items-center gap-2 pb-3 mb-4 border-b border-slate-100 dark:border-[#1E2D44]">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 font-display">
            Filtros & Parâmetros de Emissão
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1 flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-sky-500" />
              Competência (Mês / Ano)
            </label>
            <input
              type="month"
              value={competencia}
              onChange={(e) => setCompetencia(e.target.value)}
              className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3.5 py-2.5 text-xs text-slate-900 dark:text-white font-mono"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1 flex items-center gap-1.5">
              <Building2 className="w-3.5 h-3.5 text-sky-500" />
              Filial / Unidade
            </label>
            <select
              value={unidadeId}
              onChange={(e) => {
                setUnidadeId(e.target.value);
                setSetorId('');
              }}
              className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3.5 py-2.5 text-xs text-slate-900 dark:text-white"
            >
              <option value="">Todas as Unidades (Global)</option>
              {estrutura?.unidades.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.nome} {u.cidade ? `(${u.cidade})` : ''}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1 flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-sky-500" />
              Setor / Departamento
            </label>
            <select
              value={setorId}
              onChange={(e) => setSetorId(e.target.value)}
              className="w-full rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3.5 py-2.5 text-xs text-slate-900 dark:text-white"
            >
              <option value="">Todos os Setores</option>
              {setoresFiltrados?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.nome}
                </option>
              ))}
            </select>
          </div>
        </div>
      </Card>

      {/* Grid de Relatórios Disponíveis */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {relatorios.map((r) => {
          const Icone = r.icone;
          const isSelected = relatorioSelecionado === r.id;
          const isBaixandoXlsx = baixando === `${r.id}-xlsx`;
          const isBaixandoCsv = baixando === `${r.id}-csv`;

          return (
            <Card
              key={r.id}
              onClick={() => setRelatorioSelecionado(r.id)}
              className={`p-5 rounded-3xl border transition-all cursor-pointer space-y-4 ${
                isSelected
                  ? 'bg-sky-50/40 dark:bg-sky-950/20 border-sky-500/50 shadow-md ring-1 ring-sky-500/30'
                  : 'bg-white dark:bg-[#0D1524] border-slate-200 dark:border-[#1E2D44] hover:border-slate-300 dark:hover:border-slate-700'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="h-10 w-10 rounded-2xl bg-sky-500/10 text-sky-600 dark:text-sky-400 flex items-center justify-center shrink-0">
                    <Icone className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="font-bold text-sm text-slate-900 dark:text-white font-display">
                      {r.titulo}
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">
                      {r.descricao}
                    </p>
                  </div>
                </div>
                <Badge variant="outline" className="text-[10px] font-mono shrink-0">
                  {r.badge}
                </Badge>
              </div>

              <div className="pt-2 border-t border-slate-100 dark:border-[#1E2D44] flex items-center justify-between gap-2">
                <span className="text-[11px] font-mono text-slate-400">
                  {r.destaque}
                </span>

                <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                  <button
                    type="button"
                    disabled={Boolean(baixando)}
                    onClick={() => handleExportar(r.id, 'csv')}
                    className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#131E33] hover:bg-slate-100 dark:hover:bg-[#1E2D44] text-[11px] font-bold text-slate-700 dark:text-slate-200 inline-flex items-center gap-1.5 transition-colors cursor-pointer disabled:opacity-50"
                    title="Exportar no formato CSV (ponto e vírgula com BOM utf-8)"
                  >
                    <Download className="w-3.5 h-3.5 text-slate-400" />
                    {isBaixandoCsv ? 'Gerando...' : 'CSV'}
                  </button>

                  <button
                    type="button"
                    disabled={Boolean(baixando)}
                    onClick={() => handleExportar(r.id, 'xlsx')}
                    className="px-3.5 py-1.5 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-[11px] font-bold inline-flex items-center gap-1.5 shadow-sm transition-colors cursor-pointer disabled:opacity-50"
                    title="Exportar planilha formatada em Excel (XLSX) Deep Oceanic"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5" />
                    {isBaixandoXlsx ? 'Gerando...' : 'Excel (XLSX)'}
                  </button>
                </div>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
};
