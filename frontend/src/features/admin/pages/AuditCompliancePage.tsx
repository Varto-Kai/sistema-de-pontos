import React from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { ShieldCheck, Download, CheckCircle, Database } from 'lucide-react';

export const AuditCompliancePage: React.FC = () => {
  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Auditoria Fiscal & Criptografia (Portaria 671)
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Validação da cadeia de hashes SHA-256 e emissão de arquivos fiscais oficiais AFD e AEJ.
          </p>
        </div>
        <Button variant="secondary" size="sm">
          <Database className="w-4 h-4 mr-1.5 inline" /> Revalidar Ledger SHA-256
        </Button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card className="border-l-4 border-l-[#46C655]">
          <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 font-bold mb-2">
            <CheckCircle className="w-5 h-5" /> Integridade Criptográfica 100% Válida
          </div>
          <p className="text-xs text-slate-500 leading-relaxed mb-4">
            Todos os 1.042 registros no REP-P possuem continuidade matemática estrita nos hashes encadeados. Não foram detectadas adulterações ou deleções.
          </p>
          <div className="space-y-1.5 text-xs font-mono bg-slate-100 dark:bg-slate-800/80 p-3 rounded-xl">
            <div className="text-slate-500">Último NSR Fiscal: <span className="text-slate-800 dark:text-slate-200 font-bold">#1042</span></div>
            <div className="text-slate-500">Root Merkle/Chain Hash: <span className="text-slate-800 dark:text-slate-200">7f3a9e...4c82b9</span></div>
          </div>
        </Card>

        <Card className="border-l-4 border-l-[#141CC9]">
          <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400 font-bold mb-2">
            <ShieldCheck className="w-5 h-5" /> Arquivos Fiscais Oficiais (MTP)
          </div>
          <p className="text-xs text-slate-500 leading-relaxed mb-4">
            Gere os relatórios exigidos pelos Auditores-Fiscais do Trabalho conforme os layouts padronizados da Portaria 671.
          </p>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" className="flex-1">
              <Download className="w-4 h-4 mr-1 inline" /> Baixar AFD (REP-P)
            </Button>
            <Button size="sm" variant="outline" className="flex-1">
              <Download className="w-4 h-4 mr-1 inline" /> Baixar AEJ (PTRP)
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
};