import React, { useState, useEffect } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Clock, Fingerprint, ShieldCheck, CheckCircle2, Wifi } from 'lucide-react';

export const PunchClockPage: React.FC = () => {
  const [time, setTime] = useState(new Date());
  const [lastPunch, setLastPunch] = useState<{ nsr: number; time: string; hash: string } | null>(null);

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const handlePunch = () => {
    const mockHash = 'a4f9c1b82e903f8a427d195cbb40ef82110c79d71c4c82b9937104b2a8d67291';
    setLastPunch({
      nsr: 1042,
      time: time.toLocaleTimeString('pt-BR'),
      hash: mockHash,
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Registro de Ponto Eletrônico (REP-P)
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Marcação de ponto com carimbo de tempo NTP e encadeamento criptográfico inviolável.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="emerald">
            <Wifi className="w-3.5 h-3.5 inline mr-1" />
            NTP Sincronizado
          </Badge>
          <Badge variant="blue">
            <ShieldCheck className="w-3.5 h-3.5 inline mr-1" />
            Chave PKI Ativa
          </Badge>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Terminal de Registro Central */}
        <Card className="lg:col-span-2 flex flex-col items-center justify-center py-12 text-center border-slate-200/80 dark:border-slate-800">
          <div className="w-16 h-16 rounded-2xl bg-orange-100 dark:bg-orange-950/40 text-[#FF4800] flex items-center justify-center mb-4">
            <Clock className="w-8 h-8" />
          </div>

          <div className="font-mono text-5xl md:text-6xl font-bold tracking-tight text-slate-900 dark:text-white">
            {time.toLocaleTimeString('pt-BR')}
          </div>
          <p className="text-sm text-slate-500 font-medium capitalize mt-1">
            {time.toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
          </p>

          <div className="mt-8 flex flex-col sm:flex-row gap-4 w-full max-w-md">
            <Button
              onClick={handlePunch}
              size="lg"
              className="flex-1 flex items-center justify-center gap-2 text-base font-bold"
            >
              <Fingerprint className="w-5 h-5" />
              Registrar Ponto
            </Button>
          </div>

          <p className="text-xs text-slate-400 mt-4">
            Ao registrar, seus metadados de telemetria e carimbo oficial serão selados sob a Portaria 671.
          </p>
        </Card>

        {/* Telemetria e Comprovante */}
        <div className="space-y-6">
          <Card>
            <h3 className="font-display font-bold text-lg text-slate-900 dark:text-white mb-3">
              Jornada do Dia
            </h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500">Entrada 1:</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">08:02</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500">Saída Almoço:</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">12:01</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500">Retorno Almoço:</span>
                <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">13:00</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-500">Saída Fim:</span>
                <span className="font-mono text-slate-400">--:--</span>
              </div>
            </div>
          </Card>

          {lastPunch && (
            <Card className="border-emerald-200 dark:border-emerald-900/60 bg-emerald-50/30 dark:bg-emerald-950/20">
              <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-400 font-bold text-sm mb-2">
                <CheckCircle2 className="w-4 h-4" />
                Comprovante Gerado com Sucesso!
              </div>
              <div className="space-y-1 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-500">NSR Fiscal:</span>
                  <span className="font-mono font-bold text-slate-800 dark:text-slate-200">#{lastPunch.nsr}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Horário:</span>
                  <span className="font-mono text-slate-800 dark:text-slate-200">{lastPunch.time}</span>
                </div>
                <div className="mt-2 pt-2 border-t border-emerald-200 dark:border-emerald-900/40">
                  <span className="text-slate-500 block mb-1">Hash SHA-256:</span>
                  <span className="font-mono text-[10px] break-all text-slate-600 dark:text-slate-400 block bg-white/60 dark:bg-black/30 p-1.5 rounded-lg">
                    {lastPunch.hash}
                  </span>
                </div>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};