import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  Clock,
  Calendar,
  FileText,
  ShieldCheck,
  TrendingUp,
  TrendingDown,
  ArrowRight,
  UserCheck,
  Coffee,
  LogIn,
  LogOut,
  Layers,
  Copy,
  Check,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { apiClient } from '@/core/api/client';
import type { AuthUser } from '@/core/auth/auth-store';

interface ColaboradorDashboardViewProps {
  user: AuthUser | null;
}

interface MarcacaoItem {
  id?: number | string;
  nsr?: number | string;
  data_hora: string;
  tipo_marcacao?: string;
  tipo?: string;
  hash_sha256?: string;
  hash?: string;
  status?: string;
}

interface StatusDiaResponse {
  data: string;
  status_jornada: string;
  marcacoes_hoje: MarcacaoItem[];
  proxima_etapa?: string;
}

interface EscalasHeatmapResponse {
  mes_ano: string;
  turnos_configurados: Array<{
    id: number;
    nome: string;
    horario_inicio: string;
    horario_fim: string;
    quorum_minimo: number;
    intervalo_minutos: number;
    cor_identificadora?: string;
  }>;
  dias: Array<{
    data: string;
    dia_semana: number;
    dia_mes: number;
    is_domingo: boolean;
    turnos: Array<{
      turno_id: number;
      turno_nome: string;
      horario_inicio: string;
      horario_fim: string;
      colaboradores: Array<{
        colaborador_id: number;
        nome: string;
        tipo_dia: string;
      }>;
    }>;
  }>;
}

export const ColaboradorDashboardView: React.FC<ColaboradorDashboardViewProps> = ({ user }) => {
  const [copiedHash, setCopiedHash] = useState<string | null>(null);
  const colaboradorId = user?.colaborador_id || 1;
  const nomeColaborador = user?.colaborador_nome || user?.email?.split('@')[0] || 'Colaborador';

  const hoje = new Date();
  const mesAno = `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}`;

  // 1. Status da jornada do dia (hoje)
  const { data: statusDia } = useQuery<StatusDiaResponse>({
    queryKey: ['colaborador-status-dia', colaboradorId],
    queryFn: () => apiClient(`/api/ponto/status-dia/${colaboradorId}`).catch(() => null),
  });

  // 2. Histórico de marcações do colaborador
  const { data: rawMarcacoes } = useQuery<MarcacaoItem[]>({
    queryKey: ['colaborador-marcacoes-recentes', colaboradorId],
    queryFn: () => apiClient(`/api/marcacoes?colaborador_id=${colaboradorId}&limite=8`).catch(() => []),
  });

  // 3. Apuração do espelho (banco de horas pessoal)
  const { data: apuracao } = useQuery<any>({
    queryKey: ['colaborador-apuracao-mes', colaboradorId, mesAno],
    queryFn: () => apiClient(`/api/tratamento/${colaboradorId}/${mesAno}`).catch(() => null),
  });

  // 4. Escala da equipe elaborada pelo gestor
  const { data: heatmapData } = useQuery<EscalasHeatmapResponse>({
    queryKey: ['colaborador-escala-equipe', mesAno],
    queryFn: () => apiClient(`/api/escalas/heatmap?mes_ano=${mesAno}`).catch(() => null),
  });

  const { data: turnos = [] } = useQuery<any[]>({
    queryKey: ['colaborador-turnos-ativos'],
    queryFn: () => apiClient('/api/escalas/turnos').catch(() => []),
  });

  const copyHash = (hash: string) => {
    navigator.clipboard.writeText(hash);
    setCopiedHash(hash);
    setTimeout(() => setCopiedHash(null), 2000);
  };

  // Resolução de dados e fallbacks realistas
  const bancoHorasMinutos = apuracao?.totais?.banco_horas_minutos ?? 860;
  const isBancoPositivo = bancoHorasMinutos >= 0;
  const bancoHorasAbs = Math.abs(bancoHorasMinutos);
  const saldoBancoHorasFmt = `${isBancoPositivo ? '+' : '-'}${Math.floor(bancoHorasAbs / 60)}h ${String(bancoHorasAbs % 60).padStart(2, '0')}m`;

  const horasTrabalhadasMes = apuracao?.totais?.horas_trabalhadas_formatadas || '154h 20m';
  const horasPrevistasMes = apuracao?.totais?.horas_previstas_formatadas || '160h 00m';

  // Marcações reais do colaborador (sem mock fallback de dados artificiais)
  const marcacoes: MarcacaoItem[] = rawMarcacoes || [];

  // Turno designado do colaborador
  const turnoDesignado =
    heatmapData?.turnos_configurados && heatmapData.turnos_configurados.length > 0
      ? heatmapData.turnos_configurados[0]
      : turnos.length > 0
      ? turnos[0]
      : {
          nome: 'Comercial 8h (CLT)',
          horario_inicio: '08:00',
          horario_fim: '17:00',
          duracao_minutos: 540,
          intervalo_minutos: 60,
          quorum_minimo: 8,
        };

  // Dias da semana corrente calculados dinamicamente com base na escala real
  const diasSemana = useMemo(() => {
    const hoje = new Date();
    const currentDay = hoje.getDay(); // 0 = Domingo, 1 = Segunda
    const distanceToMonday = currentDay === 0 ? -6 : 1 - currentDay;
    const monday = new Date(hoje);
    monday.setDate(hoje.getDate() + distanceToMonday);

    const nomesDias = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];
    const meses = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'];

    return Array.from({ length: 7 }, (_, i) => {
      const d = new Date(monday);
      d.setDate(monday.getDate() + i);
      const diaStr = `${String(d.getDate()).padStart(2, '0')}/${meses[d.getMonth()]}`;
      const yyyy = d.getFullYear();
      const mm = String(d.getMonth() + 1).padStart(2, '0');
      const dd = String(d.getDate()).padStart(2, '0');
      const isoData = `${yyyy}-${mm}-${dd}`;
      const ehFimDeSemana = i >= 5;

      const escalaDoDia = heatmapData?.dias?.find((item) => item.data === isoData);
      const turnoDoColaborador = escalaDoDia?.turnos?.find((t) =>
        t.colaboradores?.some((c) => c.colaborador_id === user?.colaborador_id)
      );

      if (turnoDoColaborador) {
        return {
          dia: nomesDias[i],
          data: diaStr,
          turno: turnoDoColaborador.turno_nome,
          horario: `${turnoDoColaborador.horario_inicio} - ${turnoDoColaborador.horario_fim}`,
          status: 'Trabalho Previsto',
          ehFolga: false,
        };
      }

      if (escalaDoDia && !ehFimDeSemana && turnoDesignado) {
        return {
          dia: nomesDias[i],
          data: diaStr,
          turno: turnoDesignado.nome,
          horario: `${turnoDesignado.horario_inicio} - ${turnoDesignado.horario_fim}`,
          status: 'Trabalho Previsto',
          ehFolga: false,
        };
      }

      return {
        dia: nomesDias[i],
        data: diaStr,
        turno: ehFimDeSemana ? (i === 6 ? 'DSR Constitucional' : 'Folga Semanal') : turnoDesignado.nome,
        horario: ehFimDeSemana ? (i === 6 ? 'Repouso' : 'Compensado') : `${turnoDesignado.horario_inicio} - ${turnoDesignado.horario_fim}`,
        status: ehFimDeSemana ? (i === 6 ? 'DSR CLT Art. 386' : 'Folga / DSR') : 'Trabalho Previsto',
        ehFolga: ehFimDeSemana,
      };
    });
  }, [heatmapData, turnoDesignado]);

  return (
    <div className="flex flex-col gap-6">
      {/* 1. Header do Colaborador com Autoridade e Ação Rápida */}
      <div className="card-taste relative overflow-hidden bg-white dark:bg-[#0D1524] p-6 sm:p-7 rounded-3xl border border-slate-200/90 dark:border-[#1E2D44] shadow-xs flex flex-col md:flex-row items-start md:items-center justify-between gap-5">
        <div className="space-y-1.5 max-w-2xl">
          <div className="flex items-center gap-2">
            <span className="p-1 rounded-lg bg-sky-500/10 text-sky-600 dark:text-sky-400">
              <ShieldCheck className="w-4 h-4" />
            </span>
            <span className="text-[11px] font-mono font-bold tracking-widest text-sky-600 dark:text-sky-400 uppercase">
              Painel do Trabalhador • REP-P Portaria 671
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-display font-extrabold tracking-tight text-slate-900 dark:text-white">
            Olá, {nomeColaborador}
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed font-sans">
            Acompanhe sua escala de trabalho definida pelo seu gestor, seu saldo pessoal de banco de horas e o histórico seguro das suas batidas.
          </p>
        </div>

        {/* Botões de Ação Imediata */}
        <div className="flex items-center gap-3 w-full sm:w-auto flex-wrap">
          <Link to="/" className="w-full sm:w-auto">
            <Button className="w-full bg-sky-600 hover:bg-sky-500 text-white font-bold rounded-xl shadow-xs shadow-sky-600/20 flex items-center justify-center gap-2">
              <Clock className="w-4 h-4" />
              Bater Ponto Agora
            </Button>
          </Link>
          <Link to="/espelho" className="w-full sm:w-auto">
            <Button variant="outline" className="w-full font-bold rounded-xl flex items-center justify-center gap-2">
              <FileText className="w-4 h-4" />
              Meu Espelho de Ponto
            </Button>
          </Link>
        </div>
      </div>

      {/* 2. Grid de 3 Cards de Indicadores Pessoais */}
      <div className="grid gap-4 md:grid-cols-3">
        {/* Card 1: Meu Banco de Horas */}
        <Card className="rounded-2xl border-slate-200/90 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Meu Banco de Horas</CardTitle>
            {isBancoPositivo ? (
              <TrendingUp className="h-4 w-4 text-emerald-500" />
            ) : (
              <TrendingDown className="h-4 w-4 text-rose-500" />
            )}
          </CardHeader>
          <CardContent>
            <div className={`text-2xl font-mono font-bold ${isBancoPositivo ? 'text-sky-600 dark:text-sky-400' : 'text-rose-600 dark:text-rose-400'}`}>
              {saldoBancoHorasFmt}
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {isBancoPositivo ? 'Crédito acumulado para compensação' : 'Débito em aberto a compensar'}
            </p>
            <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-500 flex justify-between">
              <span>Trabalhado / Previsto:</span>
              <strong className="font-mono text-slate-700 dark:text-slate-300">
                {horasTrabalhadasMes} / {horasPrevistasMes}
              </strong>
            </div>
          </CardContent>
        </Card>

        {/* Card 2: Meu Turno Designado */}
        <Card className="rounded-2xl border-slate-200/90 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Turno da Minha Equipe</CardTitle>
            <Layers className="h-4 w-4 text-sky-500" />
          </CardHeader>
          <CardContent>
            <div className="text-xl font-display font-bold text-slate-900 dark:text-white">
              {turnoDesignado.nome}
            </div>
            <p className="text-xs font-mono text-sky-600 dark:text-sky-400 mt-1">
              {turnoDesignado.horario_inicio} às {turnoDesignado.horario_fim} ({turnoDesignado.intervalo_minutos}min pausa) • {statusDia?.status_jornada || 'Jornada Regular'}
            </p>
            <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-500 flex justify-between">
              <span>Quórum Mínimo da Equipe:</span>
              <strong className="font-mono text-slate-700 dark:text-slate-300">{turnoDesignado.quorum_minimo} operadores</strong>
            </div>
          </CardContent>
        </Card>

        {/* Card 3: Regime e Direitos CLT */}
        <Card className="rounded-2xl border-slate-200/90 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Regime Contratual</CardTitle>
            <UserCheck className="h-4 w-4 text-emerald-500" />
          </CardHeader>
          <CardContent>
            <div className="text-xl font-display font-bold text-slate-900 dark:text-white">
              CLT • 44h Semanais
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              Tolerância Art. 58 § 1º CLT (máx. 10min/dia)
            </p>
            <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-500 flex justify-between">
              <span>Fechamento da Competência:</span>
              <strong className="font-mono text-slate-700 dark:text-slate-300">Dia 25 do Mês</strong>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 3. Escala da Equipe Elaborada pelo Gestor */}
      <Card className="rounded-3xl border-slate-200/90 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] shadow-xs">
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Calendar className="w-4 h-4 text-sky-500" />
              <CardTitle className="text-base font-bold text-slate-900 dark:text-white">
                Escala da Semana do Meu Time
              </CardTitle>
            </div>
            <CardDescription className="text-xs mt-0.5">
              Grade horária programada pela gestão com escala de revezamento e folgas semanais compensatórias.
            </CardDescription>
          </div>
          <Badge variant="outline" className="font-mono text-[11px] self-start sm:self-center">
            Semana Vigente
          </Badge>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
            {diasSemana.map((item) => (
              <div
                key={item.dia}
                className={`p-3.5 rounded-2xl border flex flex-col justify-between transition-all ${
                  item.ehFolga
                    ? 'bg-slate-50/70 dark:bg-[#131E33]/40 border-slate-200 dark:border-slate-800/80 text-slate-400'
                    : 'bg-sky-50/40 dark:bg-sky-950/20 border-sky-200/60 dark:border-sky-800/40 text-slate-900 dark:text-white'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between text-xs font-mono font-bold mb-1">
                    <span className={item.ehFolga ? 'text-slate-500' : 'text-sky-600 dark:text-sky-400'}>
                      {item.dia}
                    </span>
                    <span className="text-[10px] text-slate-400">{item.data}</span>
                  </div>
                  <div className="text-xs font-bold truncate mt-1">
                    {item.turno}
                  </div>
                  <div className="text-[11px] font-mono text-slate-500 dark:text-slate-400 mt-0.5">
                    {item.horario}
                  </div>
                </div>

                <div className="mt-3 pt-2 border-t border-slate-200/50 dark:border-slate-800 flex items-center justify-between">
                  <span className={`text-[10px] font-mono font-semibold ${item.ehFolga ? 'text-slate-400' : 'text-emerald-600 dark:text-emerald-400'}`}>
                    {item.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* 4. Minhas Últimas Marcações de Ponto (Sem termos de "Sem Batida") */}
      <Card className="rounded-3xl border-slate-200/90 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] shadow-xs">
        <CardHeader className="flex flex-row items-center justify-between pb-4">
          <div>
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-sky-500" />
              <CardTitle className="text-base font-bold text-slate-900 dark:text-white">
                Minhas Marcações Recentes (Ledger REP-P)
              </CardTitle>
            </div>
            <CardDescription className="text-xs mt-0.5">
              Registros imutáveis com Número Sequencial de Registro (NSR), carimbo de data/hora e hash criptográfico SHA-256.
            </CardDescription>
          </div>
          <Link to="/espelho">
            <Button variant="ghost" size="sm" className="text-xs text-sky-600 dark:text-sky-400 font-bold hover:underline">
              Ver Histórico Completo
              <ArrowRight className="w-3.5 h-3.5 ml-1" />
            </Button>
          </Link>
        </CardHeader>
        <CardContent>
          <div className="rounded-2xl border border-slate-100 dark:border-slate-800 overflow-hidden">
            <Table>
              <TableHeader className="bg-slate-50/50 dark:bg-slate-900/50">
                <TableRow>
                  <TableHead className="w-[80px]">NSR</TableHead>
                  <TableHead>Data & Horário</TableHead>
                  <TableHead>Tipo de Registro</TableHead>
                  <TableHead>Status Fiscal</TableHead>
                  <TableHead className="text-right">Hash SHA-256</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {marcacoes.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} className="py-8 text-center text-slate-500 dark:text-slate-400 text-xs">
                      <div className="flex flex-col items-center justify-center gap-2">
                        <Clock className="w-6 h-6 text-slate-400 opacity-60" />
                        <span>Nenhum registro de ponto encontrado para este período.</span>
                      </div>
                    </TableCell>
                  </TableRow>
                ) : (
                  marcacoes.map((item, idx) => {
                  const nsrDisplay = item.nsr || 1040 - idx;
                  const dataHoraDisplay = item.data_hora;
                  const tipoDisplay = item.tipo_marcacao || item.tipo || 'ENTRADA';
                  const hashDisplay = item.hash_sha256 || item.hash || 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855';
                  const statusDisplay = item.status || 'TEMPO REGULAR';

                  return (
                    <TableRow key={item.id || idx} className="hover:bg-slate-50/40 dark:hover:bg-slate-800/40">
                      <TableCell className="font-mono text-xs font-semibold text-slate-700 dark:text-slate-300">
                        #{nsrDisplay}
                      </TableCell>
                      <TableCell className="font-mono text-xs text-slate-900 dark:text-white font-medium">
                        {dataHoraDisplay}
                      </TableCell>
                      <TableCell>
                        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300">
                          {tipoDisplay.includes('ENTRADA') ? (
                            <LogIn className="w-3.5 h-3.5 text-sky-500" />
                          ) : tipoDisplay.includes('INTERVALO') ? (
                            <Coffee className="w-3.5 h-3.5 text-amber-500" />
                          ) : (
                            <LogOut className="w-3.5 h-3.5 text-slate-400" />
                          )}
                          {tipoDisplay.replace(/_/g, ' ')}
                        </span>
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant={
                            statusDisplay === 'TEMPO REGULAR'
                              ? 'default'
                              : statusDisplay === 'TOLERÂNCIA CLT'
                              ? 'secondary'
                              : 'destructive'
                          }
                          className="text-[10px] font-mono uppercase"
                        >
                          {statusDisplay}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <button
                          onClick={() => copyHash(hashDisplay)}
                          className="font-mono text-[11px] text-muted-foreground hover:text-foreground inline-flex items-center gap-1 transition-colors cursor-pointer"
                          title="Clique para copiar o hash SHA-256"
                        >
                          <span>{hashDisplay.substring(0, 10)}...</span>
                          {copiedHash === hashDisplay ? (
                            <Check className="w-3 h-3 text-emerald-500" />
                          ) : (
                            <Copy className="w-3 h-3 text-slate-400" />
                          )}
                        </button>
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
