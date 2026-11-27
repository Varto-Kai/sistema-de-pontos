import React, { useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { useAuthStore } from '@/core/auth/auth-store';
import { Button } from '@/components/ui/button';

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
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[var(--p-ink)]/60 backdrop-blur-xs">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="lgpd-title"
        className="w-full max-w-lg rounded-[var(--r-xl)] bg-[var(--p-card)] border border-[var(--p-line)] shadow-[var(--shadow-float)] p-7 space-y-5 text-[var(--p-ink)]"
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-[var(--r-md)] bg-[var(--ok)]/15 text-[var(--ok)] border border-[var(--ok)]/30 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h2 id="lgpd-title" className="t-h3 text-[var(--p-ink)]">
              Termo de Consentimento LGPD
            </h2>
            <p className="t-micro text-[var(--p-muted)]">Versão 1.0-2026 · Lei 13.709/2018</p>
          </div>
        </div>

        <div className="text-sm text-[var(--p-muted)] space-y-2 leading-relaxed">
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
          <div className="p-3 rounded-[var(--r-md)] text-xs bg-[var(--danger)]/10 text-[var(--danger)] border border-[var(--danger)]/35">
            {error}
          </div>
        )}

        <div className="flex flex-col-reverse sm:flex-row gap-2 sm:justify-end">
          <Button type="button" variant="outline" size="sm" onClick={() => logout()}>
            Recusar e sair
          </Button>
          <Button type="button" size="sm" onClick={handleAccept} disabled={loading}>
            {loading ? 'Registrando…' : 'Li e aceito o termo'}
          </Button>
        </div>
      </div>
    </div>
  );
};
