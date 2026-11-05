import React, { useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';

/**
 * Modal bloqueante de consentimento LGPD (Art. 7º e 11 — dados biométricos/geolocalização).
 * Exibido enquanto `termo_lgpd_aceito` for falso para o usuário autenticado.
 */
export const LgpdConsentModal: React.FC = () => {
  const { user, acceptLgpd, logout } = useAuthStore();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!user || user.termo_lgpd_aceito) return null;

  const handleAccept = async () => {
    setLoading(true);
    setError(null);
    try {
      await acceptLgpd();
    } catch (err: any) {
      setError(err?.message || 'Não foi possível registrar o consentimento.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="lgpd-title"
        className="w-full max-w-lg rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-7 space-y-5"
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#46C655]/15 text-[#2a8a36] dark:text-[#79DCA6] flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h2 id="lgpd-title" className="font-display font-bold text-lg text-slate-900 dark:text-white">
              Termo de Consentimento LGPD
            </h2>
            <p className="text-[11px] font-mono text-slate-500">Versão 1.0-2026 · Lei 13.709/2018</p>
          </div>
        </div>

        <div className="text-sm text-slate-600 dark:text-slate-300 space-y-2 leading-relaxed">
          <p>
            Para registrar sua jornada, o Kairós trata seus dados de identificação, horários de marcação
            e, quando habilitados, geolocalização e foto, com a finalidade exclusiva de cumprir a
            Portaria MTP nº 671/2021 e a CLT.
          </p>
          <p>
            Os registros são armazenados com encadeamento criptográfico e acessados apenas por você,
            sua liderança direta e o RH. Você pode solicitar informações sobre o tratamento a qualquer momento.
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl text-xs bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-300 border border-rose-200 dark:border-rose-800">
            {error}
          </div>
        )}

        <div className="flex flex-col-reverse sm:flex-row gap-2 sm:justify-end">
          <button
            type="button"
            onClick={() => logout()}
            className="px-4 py-2.5 rounded-xl text-xs font-semibold text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 transition cursor-pointer"
          >
            Recusar e sair
          </button>
          <button
            type="button"
            onClick={handleAccept}
            disabled={loading}
            className="px-4 py-2.5 rounded-xl text-xs font-semibold text-white bg-[#FF4800] hover:bg-[#E03E00] disabled:opacity-60 shadow-md shadow-[#FF4800]/20 transition cursor-pointer"
          >
            {loading ? 'Registrando…' : 'Li e aceito o termo'}
          </button>
        </div>
      </div>
    </div>
  );
};

