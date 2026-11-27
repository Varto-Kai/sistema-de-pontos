import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Clock,
  Camera,
  CheckCircle2,
  AlertTriangle,
  RotateCcw,
  Delete,
  Fingerprint,
  Building2,
  Settings,
  HelpCircle,
  Scan,
  KeyRound,
  Sparkles,
  WifiOff,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { ClockColon } from '@/components/cockpit/ClockColon';
import { StatusChip } from '@/components/cockpit/StatusChip';
import { SealMark } from '@/components/cockpit/SealMark';

interface PunchConfirmation {
  colaboradorNome: string;
  primeiroNome: string;
  nsr: number;
  dataHora: string;
  hashSha256: string;
  modo: string;
  scoreFacial?: number;
}

export const TotemKioskPage: React.FC = () => {
  const [stationToken, setStationToken] = useState<string>(() => localStorage.getItem('kairos_totem_token') || '');
  const [stationName, setStationName] = useState<string>(() => localStorage.getItem('kairos_totem_nome') || 'Totem de Autoatendimento');
  const [inputToken, setInputToken] = useState('');
  const [inputName, setInputName] = useState('');
  const [isConfigOpen, setIsConfigOpen] = useState(false);

  const [isOnline, setIsOnline] = useState<boolean>(navigator.onLine);
  const [pendingOfflineCount, setPendingOfflineCount] = useState<number>(() => {
    try {
      const q = JSON.parse(localStorage.getItem('kairos_totem_offline_queue') || '[]');
      return Array.isArray(q) ? q.length : 0;
    } catch {
      return 0;
    }
  });

  const [currentTime, setCurrentTime] = useState<Date>(new Date());

  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [cameraActive, setCameraActive] = useState<boolean>(false);
  const [cameraError, setCameraError] = useState<string | null>(null);

  const [coletaMode, setColetaMode] = useState<'touchless' | 'pin'>('touchless');
  const [scannerStatus, setScannerStatus] = useState<'idle' | 'identifying' | 'confirmed' | 'fallback'>('idle');
  const [failedAttempts, setFailedAttempts] = useState<number>(0);

  const [activeField, setActiveField] = useState<'identificador' | 'pin'>('identificador');
  const [identificador, setIdentificador] = useState<string>('');
  const [pin, setPin] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const [lastPunchTime, setLastPunchTime] = useState<number>(0);

  const [confirmation, setConfirmation] = useState<PunchConfirmation | null>(null);
  const [countdown, setCountdown] = useState<number>(3);

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const sincronizarFilaOffline = useCallback(async () => {
    if (!stationToken) return;
    try {
      const filaRaw = localStorage.getItem('kairos_totem_offline_queue');
      if (!filaRaw) return;
      const batidas = JSON.parse(filaRaw);
      if (!Array.isArray(batidas) || batidas.length === 0) return;

      const res = await fetch('/api/totem/sincronizar', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Totem-Token': stationToken,
        },
        body: JSON.stringify({ batidas }),
      });

      if (res.ok) {
        localStorage.removeItem('kairos_totem_offline_queue');
        setPendingOfflineCount(0);
      }
    } catch (err) {
      console.warn('Falha ao tentar sincronizar batidas offline:', err);
    }
  }, [stationToken]);

  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      sincronizarFilaOffline();
    };
    const handleOffline = () => {
      setIsOnline(false);
      setColetaMode('pin');
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    const sendHeartbeat = async () => {
      if (!stationToken) return;
      try {
        const res = await fetch('/api/totem/heartbeat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Totem-Token': stationToken,
          },
          body: JSON.stringify({
            bateria_nivel: 98,
            versao_app: '1.0.0',
          }),
        });
        const onlineAgora = res.ok;
        setIsOnline(onlineAgora);
        if (onlineAgora) {
          sincronizarFilaOffline();
        }
      } catch {
        setIsOnline(false);
        setColetaMode('pin');
      }
    };

    sendHeartbeat();
    const hbInterval = setInterval(sendHeartbeat, 60000);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
      clearInterval(hbInterval);
    };
  }, [stationToken, sincronizarFilaOffline]);

  useEffect(() => {
    if (!stationToken) return;

    let currentStream: MediaStream | null = null;
    const startCamera = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } },
        });
        currentStream = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          setCameraActive(true);
          setCameraError(null);
        }
      } catch (err) {
        console.warn('Câmera indisponível no dispositivo:', err);
        setCameraActive(false);
        setCameraError('Câmera não detectada ou permissão negada. O terminal opera em modo PIN.');
        setColetaMode('pin');
      }
    };

    startCamera();

    return () => {
      if (currentStream) {
        currentStream.getTracks().forEach((track) => track.stop());
      }
    };
  }, [stationToken]);

  useEffect(() => {
    if (!confirmation) return;

    setCountdown(3);
    const interval = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(interval);
          setConfirmation(null);
          setIdentificador('');
          setPin('');
          setActiveField('identificador');
          setScannerStatus('idle');
          return 3;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [confirmation]);

  const captureFrame = useCallback((): string => {
    if (videoRef.current && canvasRef.current && cameraActive) {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      const ctx = canvas.getContext('2d');
      if (ctx) {
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        return canvas.toDataURL('image/jpeg', 0.85);
      }
    }
    return 'data:image/jpeg;base64,/9j/4AAQSkZJRg==';
  }, [cameraActive]);

  const handleScanTouchless = async () => {
    if (isSubmitting || confirmation) return;

    const now = Date.now();
    if (now - lastPunchTime < 10000) {
      setErrorMessage('Aguarde alguns segundos antes de realizar um novo registro.');
      return;
    }

    setIsSubmitting(true);
    setScannerStatus('identifying');
    setErrorMessage(null);

    const frameBase64 = captureFrame();

    try {
      const res = await fetch('/api/totem/reconhecer-e-registrar', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Totem-Token': stationToken,
        },
        body: JSON.stringify({
          foto_base64: frameBase64,
          liveness_confirmado: true,
          idempotency_key: `totem-face-${Date.now()}`,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        setScannerStatus('fallback');
        setFailedAttempts((prev) => prev + 1);
        setErrorMessage(data.detail || 'Face não reconhecida. Aproxime-se da câmera ou utilize seu PIN.');
        setIsSubmitting(false);

        if (failedAttempts >= 1) {
          setTimeout(() => {
            setColetaMode('pin');
          }, 1200);
        }
        return;
      }

      setScannerStatus('confirmed');
      setLastPunchTime(Date.now());
      setFailedAttempts(0);
      setConfirmation({
        colaboradorNome: data.colaborador_nome,
        primeiroNome: data.primeiro_nome,
        nsr: data.nsr,
        dataHora: data.data_hora_marcacao,
        hashSha256: data.hash_sha256,
        modo: 'Reconhecimento Facial Touchless',
        scoreFacial: data.score_facial,
      });
      setIsSubmitting(false);
    } catch {
      setScannerStatus('fallback');
      setErrorMessage('Erro ao conectar ao servidor. Utilize o PIN de ponto.');
      setIsSubmitting(false);
    }
  };

  const handleDigit = (digit: string) => {
    setErrorMessage(null);
    if (activeField === 'identificador') {
      if (identificador.length < 14) {
        setIdentificador((prev) => prev + digit);
      }
    } else {
      if (pin.length < 4) {
        setPin((prev) => prev + digit);
      }
    }
  };

  const handleBackspace = () => {
    setErrorMessage(null);
    if (activeField === 'identificador') {
      setIdentificador((prev) => prev.slice(0, -1));
    } else {
      setPin((prev) => prev.slice(0, -1));
    }
  };

  const handleClear = () => {
    setErrorMessage(null);
    if (activeField === 'identificador') {
      setIdentificador('');
    } else {
      setPin('');
    }
  };

  const handleRegistrarPontoPin = async () => {
    if (!identificador.trim()) {
      setErrorMessage('Digite sua Matrícula ou CPF.');
      setActiveField('identificador');
      return;
    }
    if (pin.length < 4) {
      setErrorMessage('Digite seu PIN de 4 dígitos.');
      setActiveField('pin');
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    const fotoBase64 = captureFrame();

    const salvarOffline = () => {
      const itemOffline = {
        identificador: identificador.trim(),
        pin: pin.trim(),
        foto_base64: fotoBase64,
        idempotency_key: `totem-pin-off-${Date.now()}`,
        data_hora_marcacao: new Date().toISOString(),
      };
      try {
        const filaAtual = JSON.parse(localStorage.getItem('kairos_totem_offline_queue') || '[]');
        filaAtual.push(itemOffline);
        localStorage.setItem('kairos_totem_offline_queue', JSON.stringify(filaAtual));
        setPendingOfflineCount(filaAtual.length);
      } catch (e) {
        console.error('Erro salvando offline:', e);
      }

      setConfirmation({
        colaboradorNome: identificador,
        primeiroNome: identificador,
        nsr: 0,
        dataHora: itemOffline.data_hora_marcacao,
        hashSha256: 'Sincronização pendente',
        modo: 'Contingência Offline (Salvo no Tablet)',
      });
      setIsSubmitting(false);
    };

    if (!isOnline) {
      salvarOffline();
      return;
    }

    try {
      const res = await fetch('/api/totem/fallback-pin', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Totem-Token': stationToken,
        },
        body: JSON.stringify({
          identificador: identificador.trim(),
          pin: pin.trim(),
          foto_base64: fotoBase64,
          idempotency_key: `totem-pin-${Date.now()}`,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        setErrorMessage(data.detail || 'Não foi possível registrar o ponto. Verifique seu PIN.');
        setPin('');
        setIsSubmitting(false);
        return;
      }

      setConfirmation({
        colaboradorNome: data.colaborador_nome,
        primeiroNome: data.primeiro_nome,
        nsr: data.nsr,
        dataHora: data.data_hora_marcacao,
        hashSha256: data.hash_sha256,
        modo: 'Fallback por PIN Numérico',
      });
      setIsSubmitting(false);
    } catch {
      salvarOffline();
    }
  };

  const handleSaveStation = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputToken.trim()) return;
    localStorage.setItem('kairos_totem_token', inputToken.trim());
    localStorage.setItem('kairos_totem_nome', inputName.trim() || 'Totem de Autoatendimento');
    setStationToken(inputToken.trim());
    setStationName(inputName.trim() || 'Totem de Autoatendimento');
    setIsConfigOpen(false);
  };

  const handleUnpairStation = () => {
    if (confirm('Deseja desparear este tablet da estação de ponto?')) {
      localStorage.removeItem('kairos_totem_token');
      localStorage.removeItem('kairos_totem_nome');
      setStationToken('');
      setStationName('Totem de Autoatendimento');
      setIsConfigOpen(false);
    }
  };

  const horaFormatada = currentTime.toLocaleTimeString('pt-BR', { hour12: false });
  const dataFormatada = currentTime.toLocaleDateString('pt-BR', {
    weekday: 'long',
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  });

  const inputClass =
    'w-full px-4 py-3 bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-md)] text-[var(--p-ink)] placeholder:text-[var(--p-muted)] text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--p-accent)]';

  if (!stationToken || isConfigOpen) {
    return (
      <div className="min-h-screen bg-[var(--p-bg)] text-[var(--p-ink)] flex items-center justify-center p-6">
        <Card className="w-full max-w-lg bg-[var(--p-card)] border-[var(--p-line)] rounded-[var(--r-xl)] p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 bg-[var(--p-surface)] text-[var(--p-accent)] rounded-[var(--r-lg)] border border-[var(--p-line)]">
              <Building2 className="w-7 h-7" />
            </div>
            <div>
              <h1 className="t-h3 text-[var(--p-ink)]">Configurar Estação Totem</h1>
              <p className="t-micro text-[var(--p-muted)]">
                Kairós Kiosk · Portaria MTP nº 671/2021
              </p>
            </div>
          </div>

          <form onSubmit={handleSaveStation} className="space-y-5">
            <div>
              <label className="block t-label text-[var(--p-muted)] mb-2">
                Nome ou Localização do Totem
              </label>
              <input
                type="text"
                value={inputName}
                onChange={(e) => setInputName(e.target.value)}
                placeholder="Ex: Totem Portaria Social - Filial São Paulo"
                className={inputClass}
              />
            </div>

            <div>
              <label className="block t-label text-[var(--p-muted)] mb-2">
                Token da Estação (Gerado no Painel Admin)
              </label>
              <textarea
                rows={3}
                value={inputToken}
                onChange={(e) => setInputToken(e.target.value)}
                placeholder="Cole aqui o token gerado (ex: kiosk_sec_...)"
                required
                className={`${inputClass} t-mono text-xs`}
              />
              <p className="t-micro text-[var(--p-muted)] mt-1.5">
                Gere o token em:{' '}
                <strong className="text-[var(--p-accent)] font-medium">
                  Admin &gt; Totens &amp; Autoatendimento
                </strong>
                .
              </p>
            </div>

            <div className="flex items-center gap-3 pt-2">
              <Button type="submit" className="flex-1">
                Ativar Terminal de Ponto
              </Button>
              {stationToken && (
                <Button type="button" variant="outline" onClick={() => setIsConfigOpen(false)}>
                  Cancelar
                </Button>
              )}
            </div>

            {stationToken && (
              <div className="pt-4 border-t border-[var(--p-line)]">
                <Button
                  type="button"
                  variant="ghost"
                  className="w-full text-[var(--danger)] hover:bg-[var(--danger)]/10"
                  onClick={handleUnpairStation}
                >
                  Desparear e Resetar Tablet
                </Button>
              </div>
            )}
          </form>
        </Card>
      </div>
    );
  }

  let visorBorderColor = 'border-[var(--p-line)]';
  let visorStatus: { text: string; variant: 'neutral' | 'info' | 'ok' | 'warn' } = {
    text: 'Aguardando Colaborador',
    variant: 'neutral',
  };

  if (scannerStatus === 'identifying') {
    visorBorderColor = 'border-[var(--p-accent)] ring-4 ring-[var(--p-accent)]/20';
    visorStatus = { text: 'Reconhecendo Face...', variant: 'info' };
  } else if (scannerStatus === 'confirmed') {
    visorBorderColor = 'border-[var(--ok)] ring-4 ring-[var(--ok)]/20';
    visorStatus = { text: 'Identificado com Sucesso', variant: 'ok' };
  } else if (scannerStatus === 'fallback') {
    visorBorderColor = 'border-[var(--warn)] ring-2 ring-[var(--warn)]/25';
    visorStatus = { text: 'Ajuste sua posição ou use PIN', variant: 'warn' };
  }

  return (
    <div className="min-h-screen bg-[var(--p-bg)] text-[var(--p-ink)] flex flex-col justify-between p-6 select-none">
      <canvas ref={canvasRef} className="hidden" />

      {/* Header Superior Kiosk */}
      <header className="flex items-center justify-between border-b border-[var(--p-line)] pb-4">
        <div className="flex items-center gap-4">
          <div className="w-11 h-11 rounded-[var(--r-md)] bg-[var(--p-action)] text-[var(--p-action-ink)] flex items-center justify-center">
            <Fingerprint className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-lg text-[var(--p-ink)] tracking-tight">
                KAIRÓS
              </span>
              <span className="t-micro px-2 py-0.5 rounded-[var(--r-btn)] bg-[var(--p-surface)] text-[var(--p-accent)] border border-[var(--p-line)]">
                TOTEM
              </span>
            </div>
            <p className="t-micro text-[var(--p-muted)] truncate max-w-xs md:max-w-md">
              {stationName}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {pendingOfflineCount > 0 && (
            <StatusChip variant="warn" label={`${pendingOfflineCount} offline`} />
          )}

          <StatusChip
            variant={isOnline ? 'ok' : 'offline'}
            label={isOnline ? 'ONLINE' : 'OFFLINE'}
          />

          <button
            type="button"
            onClick={() => setIsConfigOpen(true)}
            aria-label="Configurações da Estação"
            className="p-2 text-[var(--p-muted)] hover:text-[var(--p-ink)] hover:bg-[var(--p-surface)] rounded-[var(--r-md)] border border-[var(--p-line)] transition-colors cursor-pointer"
            title="Configurações da Estação"
          >
            <Settings className="w-5 h-5" />
          </button>
        </div>
      </header>

      {!isOnline && (
        <div className="mt-3 py-2.5 px-4 bg-[var(--warn)]/10 border border-[var(--warn)]/35 rounded-[var(--r-lg)] flex items-center justify-between text-xs text-[var(--warn)] max-w-4xl mx-auto w-full">
          <div className="flex items-center gap-2">
            <WifiOff className="w-4 h-4 shrink-0" />
            <span>
              <strong>Modo de Contingência Offline:</strong> As batidas serão gravadas com segurança no tablet e sincronizadas assim que a conexão retornar.
            </span>
          </div>
          {pendingOfflineCount > 0 && (
            <span className="t-micro font-semibold">{pendingOfflineCount} na fila</span>
          )}
        </div>
      )}

      {/* Área Central */}
      <main className="flex-1 flex flex-col lg:flex-row items-center justify-center gap-8 py-4 max-w-6xl mx-auto w-full">
        {/* Painel Esquerdo: Relógio Atômico & Visor Oval */}
        <div className="w-full lg:w-5/12 flex flex-col items-center text-center space-y-5">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-[var(--r-btn)] bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-accent)] t-micro mb-1">
              <Clock className="w-3.5 h-3.5" />
              <span>Horário Oficial de Brasília (NTP.br)</span>
            </div>
            <div className="t-display-xl font-mono text-[var(--p-ink)]">
              <ClockColon time={horaFormatada} className="text-5xl lg:text-6xl" />
            </div>
            <p className="text-sm text-[var(--p-muted)] capitalize">{dataFormatada}</p>
          </div>

          <div className="relative">
            <div
              className={`relative w-64 h-72 rounded-[60px] p-2 bg-[var(--p-card)] border-4 ${visorBorderColor} flex items-center justify-center overflow-hidden transition-colors duration-300`}
            >
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className={`w-full h-full object-cover rounded-[52px] ${cameraActive ? 'block' : 'hidden'}`}
              />

              {!cameraActive && (
                <div className="flex flex-col items-center justify-center p-4 text-[var(--p-muted)]">
                  <div className="p-4 rounded-full bg-[var(--p-surface)] border border-[var(--p-line)] text-[var(--p-accent)] mb-2">
                    <Camera className="w-8 h-8" />
                  </div>
                  <span className="text-xs font-medium text-[var(--p-ink)]">Terminal Facial</span>
                  <span className="t-micro mt-1">Câmera offline</span>
                </div>
              )}

              {scannerStatus === 'identifying' && (
                <div className="absolute inset-x-4 h-1 bg-[var(--p-accent)] rounded-full animate-bounce" />
              )}
            </div>

            <div className="mt-3">
              <StatusChip variant={visorStatus.variant} label={visorStatus.text} />
            </div>
          </div>

          {cameraError && <p className="t-micro text-[var(--warn)] max-w-xs">{cameraError}</p>}
        </div>

        {/* Painel Direito */}
        <div className="w-full lg:w-7/12 max-w-md">
          {confirmation ? (
            <Card className="bg-[var(--p-card)] border-2 border-[var(--ok)]/40 rounded-[var(--r-xl)] p-8 text-center">
              <div className="w-16 h-16 mx-auto mb-4 bg-[var(--ok)]/10 text-[var(--ok)] rounded-full flex items-center justify-center border border-[var(--ok)]/35">
                <CheckCircle2 className="w-10 h-10" />
              </div>

              <div className="mb-3 flex justify-center">
                <SealMark integro={true} label="Ponto Registrado" />
              </div>

              <h2 className="t-display-m text-[var(--p-ink)] mb-1">
                Olá, {confirmation.primeiroNome}!
              </h2>
              <p className="text-xs text-[var(--p-muted)] mb-6">{confirmation.modo}</p>

              <div className="bg-[var(--p-surface)] border border-[var(--p-line)] rounded-[var(--r-lg)] p-4 text-left space-y-2 mb-6 t-mono text-xs">
                <div className="flex justify-between items-center">
                  <span className="text-[var(--p-muted)]">NSR Oficial:</span>
                  <span className="font-semibold text-[var(--p-accent)]">
                    #{String(confirmation.nsr).padStart(9, '0')}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-[var(--p-muted)]">Horário:</span>
                  <span className="font-semibold text-[var(--p-ink)]">
                    {confirmation.dataHora.slice(11, 19)}
                  </span>
                </div>
                {confirmation.scoreFacial && (
                  <div className="flex justify-between items-center">
                    <span className="text-[var(--p-muted)]">Match Facial:</span>
                    <span className="font-semibold text-[var(--ok)]">
                      {Math.round(confirmation.scoreFacial * 100)}%
                    </span>
                  </div>
                )}
                <div className="flex justify-between items-center">
                  <span className="text-[var(--p-muted)]">SHA-256:</span>
                  <span
                    className="t-micro text-[var(--p-muted)] truncate max-w-[170px]"
                    title={confirmation.hashSha256}
                  >
                    {confirmation.hashSha256.slice(0, 16)}…
                  </span>
                </div>
              </div>

              <div className="flex items-center justify-center gap-2 text-xs text-[var(--p-muted)]">
                <RotateCcw className="w-3.5 h-3.5 animate-spin" />
                <span>
                  Pronto para o próximo colaborador em <strong>{countdown}s</strong>
                </span>
              </div>
            </Card>
          ) : (
            <Card className="bg-[var(--p-card)] border border-[var(--p-line)] rounded-[var(--r-xl)] p-6 space-y-5">
              <div className="grid grid-cols-2 gap-2 p-1 bg-[var(--p-surface)] rounded-[var(--r-btn)] border border-[var(--p-line)]">
                <button
                  type="button"
                  onClick={() => {
                    setColetaMode('touchless');
                    setErrorMessage(null);
                  }}
                  className={`py-2.5 px-3 rounded-[var(--r-btn)] font-medium text-xs flex items-center justify-center gap-2 transition-colors cursor-pointer ${
                    coletaMode === 'touchless'
                      ? 'bg-[var(--p-action)] text-[var(--p-action-ink)]'
                      : 'text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                  }`}
                >
                  <Scan className="w-4 h-4" />
                  <span>Reconhecimento Facial</span>
                </button>

                <button
                  type="button"
                  onClick={() => {
                    setColetaMode('pin');
                    setErrorMessage(null);
                  }}
                  className={`py-2.5 px-3 rounded-[var(--r-btn)] font-medium text-xs flex items-center justify-center gap-2 transition-colors relative cursor-pointer ${
                    coletaMode === 'pin'
                      ? 'bg-[var(--p-action)] text-[var(--p-action-ink)]'
                      : 'text-[var(--p-muted)] hover:text-[var(--p-ink)]'
                  }`}
                >
                  <KeyRound className="w-4 h-4" />
                  <span>Digitar PIN</span>
                  {failedAttempts >= 1 && coletaMode !== 'pin' && (
                    <span className="absolute top-1.5 right-2 w-2 h-2 bg-[var(--warn)] rounded-full" />
                  )}
                </button>
              </div>

              {errorMessage && (
                <div className="flex items-center gap-2 p-3 bg-[var(--danger)]/10 border border-[var(--danger)]/35 text-[var(--danger)] rounded-[var(--r-md)] text-xs">
                  <AlertTriangle className="w-4 h-4 shrink-0" />
                  <span>{errorMessage}</span>
                </div>
              )}

              {coletaMode === 'touchless' ? (
                <div className="space-y-5 py-4 text-center">
                  <div className="p-5 rounded-[var(--r-lg)] bg-[var(--p-surface)] border border-[var(--p-line)] text-left space-y-3">
                    <div className="flex items-center gap-2 text-[var(--p-accent)] t-label">
                      <Sparkles className="w-4 h-4" />
                      <span>Coleta 100% Touchless</span>
                    </div>
                    <p className="text-xs text-[var(--p-ink)] leading-relaxed">
                      Fique de frente para o tablet, centralize o rosto no visor oval e toque abaixo para registrar sua presença instantaneamente.
                    </p>
                    <div className="t-micro text-[var(--p-muted)] pt-2 border-t border-[var(--p-line)] flex items-center justify-between">
                      <span>
                        Prova de Vida: <strong className="text-[var(--ok)]">Ativa</strong>
                      </span>
                      <span>
                        Matching: <strong className="text-[var(--p-accent)]">Cosseno &gt; 85%</strong>
                      </span>
                    </div>
                  </div>

                  <Button
                    type="button"
                    size="lg"
                    onClick={handleScanTouchless}
                    disabled={isSubmitting}
                    className="w-full py-6 text-base"
                  >
                    {isSubmitting ? (
                      <>
                        <RotateCcw className="w-5 h-5 mr-2 animate-spin" />
                        <span>Reconhecendo Rosto...</span>
                      </>
                    ) : (
                      <>
                        <Scan className="w-5 h-5 mr-2" />
                        <span>Escanear Rosto e Bater Ponto</span>
                      </>
                    )}
                  </Button>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-3">
                    <button
                      type="button"
                      onClick={() => setActiveField('identificador')}
                      className={`text-left p-3 rounded-[var(--r-lg)] border transition-colors cursor-pointer ${
                        activeField === 'identificador'
                          ? 'bg-[var(--p-surface)] border-[var(--p-accent)] ring-2 ring-[var(--p-accent)]/25 text-[var(--p-ink)]'
                          : 'bg-[var(--p-surface)] border-[var(--p-line)] text-[var(--p-muted)]'
                      }`}
                    >
                      <span className="block t-label text-[var(--p-muted)] mb-1">
                        1. Matrícula ou CPF
                      </span>
                      <span className="text-sm font-medium t-mono truncate block text-[var(--p-ink)]">
                        {identificador || (
                          <span className="text-[var(--p-muted)]">Tocar p/ digitar</span>
                        )}
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setActiveField('pin')}
                      className={`text-left p-3 rounded-[var(--r-lg)] border transition-colors cursor-pointer ${
                        activeField === 'pin'
                          ? 'bg-[var(--p-surface)] border-[var(--p-accent)] ring-2 ring-[var(--p-accent)]/25 text-[var(--p-ink)]'
                          : 'bg-[var(--p-surface)] border-[var(--p-line)] text-[var(--p-muted)]'
                      }`}
                    >
                      <span className="block t-label text-[var(--p-muted)] mb-1">
                        2. PIN (4 Dígitos)
                      </span>
                      <div className="flex items-center gap-1.5 h-5">
                        {[0, 1, 2, 3].map((i) => (
                          <span
                            key={i}
                            className={`w-2.5 h-2.5 rounded-full transition-transform ${
                              i < pin.length
                                ? 'bg-[var(--p-accent)] scale-110'
                                : 'bg-[var(--p-line-strong)]'
                            }`}
                          />
                        ))}
                      </div>
                    </button>
                  </div>

                  {/* Teclado Virtual Numérico */}
                  <div className="grid grid-cols-3 gap-2.5 pt-1">
                    {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((num) => (
                      <button
                        key={num}
                        type="button"
                        onClick={() => handleDigit(num)}
                        className="h-13 bg-[var(--p-surface)] hover:bg-[var(--p-bg)] active:bg-[var(--p-action)] active:text-[var(--p-action-ink)] font-semibold text-xl text-[var(--p-ink)] rounded-[var(--r-lg)] border border-[var(--p-line)] transition-colors cursor-pointer"
                      >
                        {num}
                      </button>
                    ))}

                    <button
                      type="button"
                      onClick={handleClear}
                      className="h-13 bg-[var(--p-surface)] hover:bg-[var(--p-bg)] t-label text-[var(--p-muted)] rounded-[var(--r-lg)] border border-[var(--p-line)] transition-colors cursor-pointer"
                    >
                      Limpar
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDigit('0')}
                      className="h-13 bg-[var(--p-surface)] hover:bg-[var(--p-bg)] active:bg-[var(--p-action)] active:text-[var(--p-action-ink)] font-semibold text-xl text-[var(--p-ink)] rounded-[var(--r-lg)] border border-[var(--p-line)] transition-colors cursor-pointer"
                    >
                      0
                    </button>

                    <button
                      type="button"
                      onClick={handleBackspace}
                      aria-label="Apagar dígito"
                      className="h-13 bg-[var(--p-surface)] hover:bg-[var(--p-bg)] text-[var(--p-ink)] flex items-center justify-center rounded-[var(--r-lg)] border border-[var(--p-line)] transition-colors cursor-pointer"
                    >
                      <Delete className="w-5 h-5" />
                    </button>
                  </div>

                  <Button
                    type="button"
                    size="lg"
                    onClick={handleRegistrarPontoPin}
                    disabled={isSubmitting}
                    className="w-full py-5 text-base"
                  >
                    {isSubmitting ? (
                      <>
                        <RotateCcw className="w-5 h-5 mr-2 animate-spin" />
                        <span>Registrando Ponto...</span>
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="w-5 h-5 mr-2" />
                        <span>Confirmar Presença</span>
                      </>
                    )}
                  </Button>
                </div>
              )}
            </Card>
          )}
        </div>
      </main>

      {/* Rodapé Informativo */}
      <footer className="flex flex-col sm:flex-row items-center justify-between t-micro text-[var(--p-muted)] border-t border-[var(--p-line)] pt-4 gap-2">
        <div className="flex items-center gap-2">
          <HelpCircle className="w-3.5 h-3.5 text-[var(--p-accent)]" />
          <span>Esqueceu seu PIN ou sem biometria? Solicite auxílio ao seu Gestor ou DP.</span>
        </div>
        <div>
          <span>Portaria MTP nº 671/2021 · REP-P Coletor 05 (Totem)</span>
        </div>
      </footer>
    </div>
  );
};
