import React from 'react';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Users, Clock, AlertTriangle, CheckCircle, XCircle } from 'lucide-react';

export const ManagerDashboardPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          Painel de Gestão e Apuração (PTRP)
        </h1>
        <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
          Aprovação de inconsistências, validação de atestados com sigilo de CID e apuração de espelhos.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <Card className="flex items-center gap-4">
          <div className="p-3 bg-blue-100 dark:bg-blue-950 text-[#141CC9] dark:text-blue-400 rounded-xl">
            <Users className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900 dark:text-white">14</div>
            <div className="text-xs text-slate-500">Colaboradores Presentes</div>
          </div>
        </Card>
        <Card className="flex items-center gap-4">
          <div className="p-3 bg-orange-100 dark:bg-orange-950 text-[#FF4800] rounded-xl">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900 dark:text-white">3</div>
            <div className="text-xs text-slate-500">Ajustes Pendentes</div>
          </div>
        </Card>
        <Card className="flex items-center gap-4">
          <div className="p-3 bg-emerald-100 dark:bg-emerald-950 text-[#46C655] rounded-xl">
            <Clock className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900 dark:text-white">98.2%</div>
            <div className="text-xs text-slate-500">Conformidade de Escala</div>
          </div>
        </Card>
      </div>

      <Card>
        <h2 className="font-display font-bold text-lg text-slate-900 dark:text-white mb-4">
          Solicitações de Ajuste de Marcação
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 text-xs uppercase">
              <tr>
                <th className="py-3 px-4">Colaborador</th>
                <th className="py-3 px-4">Data Ocorrência</th>
                <th className="py-3 px-4">Motivo / Justificativa</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Ação</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
              <tr>
                <td className="py-3.5 px-4 font-medium text-slate-800 dark:text-slate-200">Carlos Eduardo Silva</td>
                <td className="py-3.5 px-4 font-mono text-slate-600 dark:text-slate-400">04/11/2026</td>
                <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">Esquecimento ao retornar do intervalo</td>
                <td className="py-3.5 px-4"><Badge variant="orange">Pendente</Badge></td>
                <td className="py-3.5 px-4 text-right space-x-2">
                  <Button size="sm" variant="outline" className="text-emerald-600 hover:text-emerald-700">
                    <CheckCircle className="w-4 h-4 mr-1 inline" /> Aprovar
                  </Button>
                  <Button size="sm" variant="outline" className="text-rose-600 hover:text-rose-700">
                    <XCircle className="w-4 h-4 mr-1 inline" /> Recusar
                  </Button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};