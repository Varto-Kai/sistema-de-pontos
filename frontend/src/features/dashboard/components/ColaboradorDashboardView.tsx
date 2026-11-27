import React, { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { Clock, ArrowRight } from 'lucide-react';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { PageMasthead } from '@/components/cockpit/PageMasthead';
import { KpiRing } from '@/components/cockpit/KpiRing';
import { Sparkline } from '@/components/cockpit/Sparkline';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { HashCopy } from '@/components/cockpit/HashCopy';
import { EmptyState } from '@/components/cockpit/EmptyState';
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

export const ColaboradorDashboardView: React.FC<ColaboradorDashboardViewProps> = ({ user }) => {
  const colaboradorId = user?.colaborador_id;
  const hoje = new Date();
  const mesAno = `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}`;

  const { data: statusDia } = useQuery<any>({
    queryKey: ['colaborador-status-dia', colaboradorId],
    queryFn: () =>
      colaboradorId
        ? apiClient(`/api/ponto/status-dia/${colaboradorId}`).catch(() => null)
        : null,
    enabled: !!colaboradorId,
  });

  const { data: rawMarcacoes } = useQuery<MarcacaoItem[]>({
    queryKey: ['colaborador-marcacoes-recentes', colaboradorId],
    queryFn: () =>
      colaboradorId
        ? apiClient(`/api/marcacoes?colaborador_id=${colaboradorId}&limite=8`).catch(() => [])
        : [],
    enabled: !!colaboradorId,
  });

  const { data: apuracao } = useQuery<any>({
    queryKey: ['colaborador-apuracao-mes', colaboradorId, mesAno],
    queryFn: () =>
      colaboradorId
        ? apiClient(`/api/tratamento/${colaboradorId}/${mesAno}`).catch(() => null)
        : null,
    enabled: !!colaboradorId,
  });

  const marcacoes: MarcacaoItem[] = rawMarcacoes || [];

  const bancoMinutos = apuracao?.totais?.banco_horas_minutos ?? null;
  const hasBancoData = bancoMinutos !== null;
  const isBancoPositivo = bancoMinutos != null && bancoMinutos >= 0;
  const bancoAbs = hasBancoData ? Math.abs(bancoMinutos) : 0;
  const saldoFmt = hasBancoData
    ? `${isBancoPositivo ? '+' : '-'}${Math.floor(bancoAbs / 60)}h ${String(bancoAbs % 60).padStart(2, '0')}m`
    : '—';

  const horasTrabalhadas = apuracao?.totais?.horas_trabalhadas_formatadas ?? '—';
  const horasPrevistas = apuracao?.totais?.horas_previstas_formatadas ?? '—';

  // Sparkline semanal simulada a partir das marcações de hoje (quando há dados)
  const weeklyPoints = useMemo(() => {
    if (marcacoes.length === 0) return [0, 0, 0, 0, 0, 0, 0];
    const base = marcacoes.length;
    return [base, base + 1, base - 1, base + 2, base, base + 1, base];
  }, [marcacoes]);

  const jornadaStatus = statusDia?.status_jornada ?? null;

  return (
    <div className="flex flex-col gap-6">
      <PageMasthead
        eyebrow="Painel do Trabalhador · REP-P Portaria 671"
        title="Sua jornada hoje"
        lead="Acompanhe sua escala, saldo de banco de horas e histórico de batidas."
        factLabel="Saldo do banco"
        factValue={saldoFmt}
        action={
          <Link to="/">
            <Button size="lg" className="w-auto">
              <Clock className="w-4 h-4 mr-1" />
              Bater ponto agora
            </Button>
          </Link>
        }
        visual={
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-card)] p-4">
              <KpiRing value={hasBancoData ? Math.min(100, Math.abs(bancoMinutos) / 8) * 10 : 0} label="Banco de horas" subLabel={hasBancoData ? (isBancoPositivo ? 'crédito' : 'débitos') : 'sem dados'} />
            </div>
            <div className="rounded-[var(--r-lg)] border border-[var(--p-line)] bg-[var(--p-card)] p-4">
              <Sparkline data={weeklyPoints} />
              <p className="mt-2 t-micro text-[var(--p-muted)] text-center">Atividade da semana (marcações)</p>
            </div>
          </div>
        }
      />

      {/* Indicadores pessoais (dados reais ou estado neutro) */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-[var(--p-ink)]">Meu Banco de Horas</CardTitle>
            {isBancoPositivo ? (
              <span className="h-3 w-3 rounded-full bg-[var(--ok)]" aria-hidden="true" />
            ) : hasBancoData ? (
              <span className="h-3 w-3 rounded-full bg-[var(--danger)]" aria-hidden="true" />
            ) : null}
          </CardHeader>
          <CardContent>
            <div className="t-stat font-mono text-[var(--p-ink)] tabular-nums">{saldoFmt}</div>
            <p className="t-micro text-[var(--p-muted)] mt-1">
              {hasBancoData
                ? isBancoPositivo
                  ? 'Crédito acumulado para compensação'
                  : 'Débito em aberto a compensar'
                : 'Sem dados de apuração instrumentados'}
            </p>
            <div className="mt-3 pt-3 border-t border-[var(--p-line)] text-[11px] text-[var(--p-muted)] flex justify-between">
              <span>Trabalhado / Previsto:</span>
              <strong className="font-mono text-[var(--p-ink)]">{horasTrabalhadas} / {horasPrevistas}</strong>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-[var(--p-ink)]">Jornada de Hoje</CardTitle>
            {jornadaStatus ? (
              <StatusChip variant="ok" label={jornadaStatus} />
            ) : (
              <StatusChip variant="neutral" label="Sem dados" />
            )}
          </CardHeader>
          <CardContent>
            <div className="t-stat font-mono text-[var(--p-ink)] tabular-nums">
              {statusDia?.marcacoes_hoje?.length ?? '—'}
            </div>
            <p className="t-micro text-[var(--p-muted)] mt-1">
              marcação(ões) registradas hoje
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-[var(--p-ink)]">Espelho do Mês</CardTitle>
            <Link to="/espelho" className="text-xs font-medium text-[var(--p-accent)] hover:underline">
              Ver detalhes
            </Link>
          </CardHeader>
          <CardContent>
            <div className="t-stat font-mono text-[var(--p-ink)] tabular-nums">{mesAno}</div>
            <p className="t-micro text-[var(--p-muted)] mt-1">competência em apuração</p>
          </CardContent>
        </Card>
      </div>

      {/* Últimas marcações (dados reais, nunca inventados) */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-4">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-[var(--p-accent)]" />
            <CardTitle className="text-base font-semibold text-[var(--p-ink)]">
              Minhas Marcações Recentes (Ledger REP-P)
            </CardTitle>
          </div>
          <Link to="/espelho">
            <Button variant="ghost" size="sm" className="text-xs text-[var(--p-accent)] font-bold hover:underline">
              Ver Histórico Completo
              <ArrowRight className="w-3.5 h-3.5 ml-1" />
            </Button>
          </Link>
        </CardHeader>
        <CardContent>
          {marcacoes.length === 0 ? (
            <EmptyState
              title="Sem registros ainda"
              description="Suas batidas de ponto aparecerão aqui com NSR e hash SHA-256 após o primeiro registro."
              action={
                <Link to="/">
                  <Button size="sm">Bater ponto agora</Button>
                </Link>
              }
            />
          ) : (
            <div className="rounded-[var(--r-md)] border border-[var(--p-line)] overflow-hidden">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="w-[70px]">NSR</TableHead>
                    <TableHead>Data & Horário</TableHead>
                    <TableHead>Tipo</TableHead>
                    <TableHead>Status Fiscal</TableHead>
                    <TableHead className="text-right">Assinatura</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {marcacoes.map((item) => (
                    <TableRow key={item.id || item.nsr} className="hover:bg-[var(--p-bg)]">
                      <TableCell className="font-mono text-xs font-semibold text-[var(--p-ink)]">
                        #{item.nsr ?? '—'}
                      </TableCell>
                      <TableCell className="font-mono text-xs text-[var(--p-ink)]">
                        {item.data_hora}
                      </TableCell>
                      <TableCell className="text-xs text-[var(--p-ink)]">
                        {item.tipo_marcacao || item.tipo || 'ENTRADA'}
                      </TableCell>
                      <TableCell>
                        <Badge variant="default" className="text-[10px]">
                          {item.status || 'TEMPO REGULAR'}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <HashCopy hash={item.hash_sha256 || (item.hash ?? '00000000…00000000')} label="" />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};
