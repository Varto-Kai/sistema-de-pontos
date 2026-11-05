import React from 'react';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Download, CheckCircle2 } from 'lucide-react';

export const TimesheetPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Espelho de Ponto Eletrônico
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Visualização consolidada de jornada mensal e assinatura do trabalhador conforme Portaria 671.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm">
            <Download className="w-4 h-4 mr-1.5 inline" /> Exportar PDF
          </Button>
          <Button size="sm">
            <CheckCircle2 className="w-4 h-4 mr-1.5 inline" /> Assinar Digitalmente
          </Button>
        </div>
      </div>

      <Card>
        <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
          <div>
            <div className="font-semibold text-slate-800 dark:text-slate-200">Competência: Novembro/2026</div>
            <div className="text-xs text-slate-500 font-mono">Regime: CLT Mensalista (44h semanais)</div>
          </div>
          <Badge variant="blue">Banco de Horas: +04:15</Badge>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase text-slate-400 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="py-2.5 px-3">Data</th>
                <th className="py-2.5 px-3">Entrada 1</th>
                <th className="py-2.5 px-3">Saída 1</th>
                <th className="py-2.5 px-3">Entrada 2</th>
                <th className="py-2.5 px-3">Saída 2</th>
                <th className="py-2.5 px-3">Total</th>
                <th className="py-2.5 px-3">Saldo</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 font-mono text-xs">
              <tr>
                <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">01/11 (Sex)</td>
                <td className="py-3 px-3">08:00</td>
                <td className="py-3 px-3">12:00</td>
                <td className="py-3 px-3">13:00</td>
                <td className="py-3 px-3">17:00</td>
                <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">08:00</td>
                <td className="py-3 px-3 text-emerald-600">00:00</td>
              </tr>
              <tr>
                <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">04/11 (Seg)</td>
                <td className="py-3 px-3">08:05</td>
                <td className="py-3 px-3">12:02</td>
                <td className="py-3 px-3">13:00</td>
                <td className="py-3 px-3">17:15</td>
                <td className="py-3 px-3 font-semibold text-slate-800 dark:text-slate-200">08:12</td>
                <td className="py-3 px-3 text-emerald-600">+00:12</td>
              </tr>
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};