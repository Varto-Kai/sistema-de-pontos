import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { CheckCircle2, ShieldCheck, AlertCircle, Calendar, User, Clock, FileCheck } from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { apiClient } from '@/core/api/client';

interface ColaboradorOption {
  id: number;
  nome: string;
  matricula: string;
  cargo: string;
}

interface DiaApurado {
  data: string;
  dia_semana: string;
  eh_dia_util: boolean;
  eh_falta: boolean;
  total_trabalhado_formatado: string;
  total_previsto_formatado: string;
  saldo_banco_formatado: string;
  horas_extras_50_formatado: string;
  horas_extras_100_formatado: string;
  adicional_noturno_formatado: string;
  marcacoes: string[];
  ocorrencias?: string[];
}

interface TratamentoResponse {
  colaborador: {
    id: number;
    nome: string;
    matricula: string;
    cargo: string;
    departamento: string;
    escala_tipo: string;
    cpf_mascarado: string;
  };
  mes_ano: string;
  assinado: boolean;
  data_assinatura: string | null;
  hash_integridade: string | null;
  totais: {
    trabalhado_formatado: string;
    previsto_formatado: string;
    saldo_banco_formatado: string;
    he_50_formatado: string;
    he_100_formatado: string;
    noturno_formatado: string;
    faltas_dias: number;
  };
  dias: DiaApurado[];
}

export const TimesheetPage: React.FC = () => {
  const queryClient = useQueryClient();
  const user = useAuthStore((s) => s.user);
  const isColaborador = user?.role === 'colaborador';

  const [mesAno, setMesAno] = useState('2026-11');
  const [selectedColabId, setSelectedColabId] = useState<number | null>(user?.colaborador_id ?? null);
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);

  const activeColabId = isColaborador ? (user?.colaborador_id ?? 1) : (selectedColabId ?? user?.colaborador_id ?? 1);

  // Lista de colaboradores disponíveis (restrito a gestor/admin conforme Spec 007)
  const { data: colaboradores } = useQuery<ColaboradorOption[]>({
    queryKey: ['colaboradores-lista'],
    queryFn: () => apiClient('/api/colaboradores'),
    enabled: !isColaborador,
  });

  // Apuração mensal do espelho de ponto via motor CLT
  const { data: tratamento, isLoading, error } = useQuery<TratamentoResponse>({
    queryKey: ['tratamento-mes', activeColabId, mesAno],
    queryFn: () => apiClient(`/api/tratamento/${activeColabId}/${mesAno}`),
    enabled: !!activeColabId,
  });

  // Mutação para assinatura digital do espelho (Portaria 671 Art. 84)
  const signMutation = useMutation({
    mutationFn: () =>
      apiClient('/api/espelho/assinar', {
        method: 'POST',
        body: JSON.stringify({ colaborador_id: activeColabId, mes_ano: mesAno }),
      }),
    onSuccess: (res) => {
      setFeedbackMsg(`Espelho assinado com sucesso! Hash: ${res.hash_espelho?.substring(0, 16)}...`);
      queryClient.invalidateQueries({ queryKey: ['tratamento-mes', activeColabId, mesAno] });
    },
    onError: (err: any) => {
      setFeedbackMsg(`Erro ao assinar: ${err.message}`);
    },
  });

  const formatDataBr = (iso: string) => {
    const [ano, mes, dia] = iso.split('-');
    return `${dia}/${mes}/${ano}`;
  };

  return (
    <div className="space-y-6">
      {/* Cabeçalho da Página */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white font-display">
            {isColaborador ? 'Minha Folha de Ponto' : 'Espelho de Ponto Eletrônico'}
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Conferência contínua de jornada, banco de horas e assinatura eletrônica (Art. 84 Portaria MTP 671/2021).
          </p>
        </div>

        {/* Controles de Filtro (Mês e Colaborador para Líderes) */}
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3 py-1.5 text-xs">
            <Calendar className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={mesAno}
              onChange={(e) => setMesAno(e.target.value)}
              className="bg-transparent font-medium text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer"
            >
              <option value="2026-11">Novembro / 2026</option>
              <option value="2026-10">Outubro / 2026</option>
              <option value="2026-09">Setembro / 2026</option>
            </select>
          </div>

          {!isColaborador && colaboradores && colaboradores.length > 0 && (
            <div className="flex items-center gap-1.5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3 py-1.5 text-xs">
              <User className="w-3.5 h-3.5 text-slate-400" />
              <select
                value={activeColabId}
                onChange={(e) => setSelectedColabId(Number(e.target.value))}
                className="bg-transparent font-medium text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer max-w-[180px] truncate"
              >
                {colaboradores.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.nome} ({c.matricula})
                  </option>
                ))}
              </select>
            </div>
          )}

          {tratamento?.assinado ? (
            <Badge variant="emerald" className="py-1.5 px-3">
              <FileCheck className="w-3.5 h-3.5 mr-1 inline" /> Assinado Digitalmente
            </Badge>
          ) : (
            <Button
              size="sm"
              onClick={() => signMutation.mutate()}
              disabled={signMutation.isPending || (isColaborador && user?.colaborador_id !== activeColabId)}
              className="bg-[#46C655] hover:bg-[#3bb048] text-white cursor-pointer"
            >
              <CheckCircle2 className="w-4 h-4 mr-1.5 inline" />
              {signMutation.isPending ? 'Assinando...' : 'Assinar Digitalmente'}
            </Button>
          )}
        </div>
      </div>

      {feedbackMsg && (
        <div className="p-3.5 rounded-xl text-xs font-semibold bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 flex items-center justify-between">
          <span>{feedbackMsg}</span>
          <button onClick={() => setFeedbackMsg(null)} className="text-xs hover:underline cursor-pointer">
            Fechar
          </button>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl text-xs bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-300 border border-rose-200 dark:border-rose-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>Erro ao carregar folha de ponto: {(error as any).message}</span>
        </div>
      )}

      {isLoading ? (
        <div className="p-12 text-center text-xs font-mono text-slate-400 animate-pulse">
          Calculando apuração de jornada com motor CLT...
        </div>
      ) : tratamento ? (
        <>
          {/* Card Resumo do Colaborador & Totais do Mês */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className="p-4 md:col-span-2">
              <div className="text-xs text-slate-400 uppercase font-mono">Colaborador</div>
              <div className="text-base font-bold text-slate-900 dark:text-white mt-0.5">
                {tratamento.colaborador.nome}
              </div>
              <div className="text-xs text-slate-500 font-mono mt-1 flex flex-wrap gap-2">
                <span>Mat: {tratamento.colaborador.matricula}</span>
                <span>•</span>
                <span>Cargo: {tratamento.colaborador.cargo}</span>
                <span>•</span>
                <span>CPF: {tratamento.colaborador.cpf_mascarado}</span>
              </div>
            </Card>

            <Card className="p-4">
              <div className="text-xs text-slate-400 uppercase font-mono">Horas Trabalhadas</div>
              <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white mt-0.5">
                {tratamento.totais.trabalhado_formatado}
              </div>
              <div className="text-[11px] text-slate-500 font-mono mt-1">
                Previsto: {tratamento.totais.previsto_formatado}
              </div>
            </Card>

            <Card className="p-4">
              <div className="text-xs text-slate-400 uppercase font-mono">Saldo Banco de Horas</div>
              <div
                className={`text-2xl font-bold font-mono mt-0.5 ${
                  (tratamento.totais?.saldo_banco_formatado ?? '').startsWith('-')
                    ? 'text-rose-600 dark:text-rose-400'
                    : 'text-[#46C655]'
                }`}
              >
                {tratamento.totais?.saldo_banco_formatado ?? '00:00'}
              </div>
              <div className="text-[11px] text-slate-500 font-mono mt-1">
                Faltas: {tratamento.totais.faltas_dias} dia(s)
              </div>
            </Card>
          </div>

          {/* Tabela de Marcações Diárias */}
          <Card>
            <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-[#FF4800]" />
                <h3 className="font-semibold text-slate-800 dark:text-slate-200 text-sm">
                  Detalhamento de Apuração Diária ({mesAno})
                </h3>
              </div>
              <Badge variant="blue">Escala: {tratamento.colaborador.escala_tipo}</Badge>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-xs uppercase text-slate-400 border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2.5 px-3">Data</th>
                    <th className="py-2.5 px-3">Dia</th>
                    <th className="py-2.5 px-3">Marcações Realizadas</th>
                    <th className="py-2.5 px-3">Trabalhado</th>
                    <th className="py-2.5 px-3">Previsto</th>
                    <th className="py-2.5 px-3">Saldo</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 font-mono text-xs">
                  {tratamento.dias && tratamento.dias.length > 0 ? (
                    tratamento.dias.map((d) => {
                      const marcacoes = d.marcacoes || (d as any).batidas || [];
                      const saldoFmt = d.saldo_banco_formatado ?? '00:00';
                      const trabalhadoFmt = d.total_trabalhado_formatado ?? '00:00';
                      const previstoFmt = d.total_previsto_formatado ?? '00:00';
                      const isNegativo = saldoFmt.startsWith('-');
                      return (
                        <tr key={d.data} className={!d.eh_dia_util ? 'opacity-60 bg-slate-50/50 dark:bg-slate-900/30' : ''}>
                          <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">
                            {formatDataBr(d.data)}
                          </td>
                          <td className="py-3 px-3 capitalize">{d.dia_semana || ''}</td>
                          <td className="py-3 px-3">
                            {marcacoes.length > 0 ? (
                              <div className="flex flex-wrap gap-1">
                                {marcacoes.map((m: string, idx: number) => (
                                  <span
                                    key={idx}
                                    className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold"
                                  >
                                    {m}
                                  </span>
                                ))}
                              </div>
                            ) : (
                              <span className="text-slate-400 italic">
                                {d.eh_dia_util ? 'Sem batida (falta)' : 'Folga / DSR'}
                              </span>
                            )}
                          </td>
                          <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">
                            {trabalhadoFmt}
                          </td>
                          <td className="py-3 px-3 text-slate-500">{previstoFmt}</td>
                          <td
                            className={`py-3 px-3 font-bold ${
                              isNegativo
                                ? 'text-rose-600 dark:text-rose-400'
                                : 'text-emerald-600'
                            }`}
                          >
                            {saldoFmt}
                          </td>
                        </tr>
                      );
                    })
                  ) : (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-slate-400 font-sans italic text-xs">
                        Nenhuma apuração gravada para esta competência.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Carimbo de Assinatura Eletrônica (Portaria 671) */}
            {tratamento.assinado && (
              <div className="mt-6 pt-4 border-t border-slate-200 dark:border-slate-800 bg-emerald-50/50 dark:bg-emerald-950/20 p-4 rounded-xl flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-[#46C655]/20 text-[#2a8a36] dark:text-[#79DCA6] flex items-center justify-center">
                    <ShieldCheck className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="text-xs font-bold text-emerald-800 dark:text-emerald-300">
                      Espelho de Ponto Assinado Eletronicamente
                    </div>
                    <div className="text-[11px] font-mono text-emerald-700/80 dark:text-emerald-400/80">
                      Assinado em: {tratamento.data_assinatura} · Versão {tratamento.mes_ano}
                    </div>
                  </div>
                </div>
                {tratamento.hash_integridade && (
                  <div className="text-right">
                    <div className="text-[10px] text-slate-400 font-mono">Hash SHA-256 de Inviolabilidade</div>
                    <div className="font-mono text-[10px] text-slate-600 dark:text-slate-400 break-all max-w-xs">
                      {tratamento.hash_integridade}
                    </div>
                  </div>
                )}
              </div>
            )}
          </Card>
        </>
      ) : null}
    </div>
  );
};
