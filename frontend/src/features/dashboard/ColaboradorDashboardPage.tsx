import React from 'react';
import { Link } from 'react-router-dom';
import { Clock, User, Calendar, ArrowRight, Sparkles, ShieldCheck } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { useAuthStore } from '@/core/auth/auth-store';
import { ROLE_LABEL } from '@/core/auth/rbac';

/**
 * Dashboard do Colaborador CLT (Spec 007 — RF-002, Requisito R5).
 * Estrutura base para o Milestone M1; M2 adicionará os 4 anéis SVG (Donut)
 * e o gráfico semanal de jornada apurada.
 */
export const ColaboradorDashboardPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);

  const displayName = user?.colaborador_nome || user?.email?.split('@')[0] || 'Colaborador';
  const todayFormatted = new Intl.DateTimeFormat('pt-BR', {
    weekday: 'long',
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  }).format(new Date());

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Banner de Boas-Vindas */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white p-6 sm:p-8 shadow-lg border border-slate-800">
        <div className="relative z-10 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Badge variant="emerald" className="bg-emerald-500/20 text-emerald-300 border-emerald-500/30">
                <Sparkles className="w-3 h-3 mr-1 inline" /> Sistema Ativo & Homologado
              </Badge>
              <span className="text-xs text-slate-400 capitalize">{todayFormatted}</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-display font-bold tracking-tight text-white">
              Olá, {displayName}
            </h1>
            <p className="text-sm text-slate-300 mt-1 max-w-xl">
              Bem-vindo ao seu portal de autoatendimento Kairós. Monitore sua jornada com transparência e conformidade integral à Portaria MTP 671/2021.
            </p>
          </div>

          <Link to="/ponto">
            <Button size="lg" className="shadow-lg shadow-orange-500/25 flex items-center gap-2 whitespace-nowrap">
              <Clock className="w-5 h-5" />
              <span>Bater Ponto Agora</span>
              <ArrowRight className="w-4 h-4" />
            </Button>
          </Link>
        </div>
      </div>

      {/* Grid de Cards Principais */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Card Perfil & Identificação CLT */}
        <Card className="lg:col-span-1">
          <div className="flex items-center gap-3 pb-4 border-b border-slate-100 dark:border-slate-800">
            <div className="w-10 h-10 rounded-xl bg-[#141CC9]/10 text-[#141CC9] dark:bg-blue-950/60 dark:text-blue-300 flex items-center justify-center">
              <User className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Identificação do Colaborador
              </h2>
              <p className="text-xs text-slate-500">Dados do contrato de trabalho</p>
            </div>
          </div>

          <dl className="mt-4 space-y-3 text-sm">
            <div>
              <dt className="text-xs font-mono uppercase text-slate-400">Nome Completo</dt>
              <dd className="font-semibold text-slate-800 dark:text-slate-200">
                {user?.colaborador_nome || 'Não vinculado'}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-mono uppercase text-slate-400">E-mail Corporativo</dt>
              <dd className="font-mono text-xs text-slate-600 dark:text-slate-400 truncate">
                {user?.email || '-'}
              </dd>
            </div>
            <div className="flex items-center justify-between pt-2">
              <div>
                <dt className="text-xs font-mono uppercase text-slate-400">Perfil de Acesso</dt>
                <dd className="mt-1">
                  <Badge variant="blue">{user?.role ? ROLE_LABEL[user.role] : '-'}</Badge>
                </dd>
              </div>
              <div>
                <dt className="text-xs font-mono uppercase text-slate-400">Matrícula CLT</dt>
                <dd className="font-mono text-xs font-semibold text-slate-700 dark:text-slate-300">
                  {user?.colaborador_id ? `#${String(user.colaborador_id).padStart(5, '0')}` : '-'}
                </dd>
              </div>
            </div>
          </dl>
        </Card>

        {/* Card de Ação Rápida e Telemetria de Contingência */}
        <Card className="lg:col-span-2">
          <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-orange-500/10 text-[#FF4800] dark:bg-orange-950/60 dark:text-orange-400 flex items-center justify-center">
                <Clock className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  Terminal de Registro (REP-P)
                </h2>
                <p className="text-xs text-slate-500">Registro de Ponto Eletrônico por Programa</p>
              </div>
            </div>
            <Badge variant="emerald">Online / Contingência Pronta</Badge>
          </div>

          <div className="mt-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200/60 dark:border-slate-700/60">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-[#46C655] border border-emerald-200/60 dark:border-emerald-800/60">
                  <ShieldCheck className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                    Assinatura Criptográfica Pessoal
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Credencial offline WebCrypto provisionada para este navegador
                  </p>
                </div>
              </div>

              <Link to="/ponto">
                <Button size="sm" variant="primary" className="cursor-pointer">
                  Acessar Relógio
                </Button>
              </Link>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-slate-500 dark:text-slate-400">
            <div className="flex items-center gap-2 p-3 rounded-lg border border-slate-100 dark:border-slate-800">
              <Calendar className="w-4 h-4 text-slate-400" />
              <span>Jornada padrão: 8h diárias / 44h semanais</span>
            </div>
            <div className="flex items-center gap-2 p-3 rounded-lg border border-slate-100 dark:border-slate-800">
              <ShieldCheck className="w-4 h-4 text-slate-400" />
              <span>Garantia de integridade com hash SHA-256 encadeado</span>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
