import React from 'react';
import { CheckCircle2, AlertTriangle } from 'lucide-react';
import type { ConnectivityTestResult } from '../../../core/api/endpointResolver';

interface EndpointConnectivityBannerProps {
  testResult: ConnectivityTestResult | null;
  successPrefix?: string;
  errorPrefix?: string;
}

export const EndpointConnectivityBanner: React.FC<EndpointConnectivityBannerProps> = ({
  testResult,
  successPrefix = 'API acessível',
  errorPrefix = 'Erro',
}) => {
  if (!testResult) return null;

  return (
    <div
      className={`flex items-center justify-between p-3 rounded-xl border text-xs ${
        testResult.ok
          ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300'
          : 'bg-rose-500/10 border-rose-500/20 text-rose-300'
      }`}
    >
      <div className="flex items-center gap-2">
        {testResult.ok ? (
          <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
        ) : (
          <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
        )}
        <span>
          {testResult.ok
            ? `${successPrefix} (HTTP ${testResult.status})`
            : `${errorPrefix}: ${testResult.error}`}
        </span>
      </div>
      <span className="font-['Fira_Code'] text-[11px] opacity-80">{testResult.latencyMs}ms</span>
    </div>
  );
};
