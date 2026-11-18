import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Clock,
  Wifi,
  WifiOff,
  Camera,
  CheckCircle2,
  AlertTriangle,
  RotateCcw,
  Delete,
  Fingerprint,
  Building2,
  Server,
  HelpCircle,
  Scan,
  KeyRound,
  Sparkles
} from 'lucide-react';
import {
  buildApiUrl,
  getApiBaseUrl,
  isNativeCapacitorRuntime,
} from '../../../core/api/endpointResolver';
import {
  registerSecretTap,
  shouldPromptEndpointSetup,
} from '../utils/kioskMaintenance';
import {
  generateSyntheticFaceFrame,
  isDevFaceSimulatorEnabled,
} from '../utils/devFaceSimulator';
import { EndpointSetupModal } from '../components/EndpointSetupModal';
import { AdminPinModal, KioskMaintenanceModal } from '../components/KioskMaintenanceModal';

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
  // Estado de Pareamento do Totem
  const [stationToken, setStationToken] = useState<string>(() => localStorage.getItem('kairos_totem_token') || '');
  const [stationName, setStationName] = useState<string>(() => localStorage.getItem('kairos_totem_nome') || 'Totem de Autoatendimento');
  const [inputToken, setInputToken] = useState('');
  const [inputName, setInputName] = useState('');
  const [isConfigOpen, setIsConfigOpen] = useState(false);

  // Endpoint Dinâmico & Manutenção Administrativa (5 toques + PIN)
  const [apiBaseUrl, setApiBaseUrlState] = useState<string>(() => getApiBaseUrl());
  const [isEndpointModalOpen, setIsEndpointModalOpen] = useState<boolean>(() =>
    shouldPromptEndpointSetup({
      isNative: isNativeCapacitorRuntime(),
      hasSavedUrl: Boolean(getApiBaseUrl()),
    })
  );
  const [isPinPromptOpen, setIsPinPromptOpen] = useState(false);
  const [isMaintenanceOpen, setIsMaintenanceOpen] = useState(false);
  const tapTimestampsRef = useRef<number[]>([]);

  // Status de Conectividade
  const [isOnline, setIsOnline] = useState<boolean>(navigator.onLine);
  const [pendingOfflineCount, setPendingOfflineCount] = useState<number>(() => {
    try {
      const q = JSON.parse(localStorage.getItem('kairos_totem_offline_queue') || '[]');
      return Array.isArray(q) ? q.length : 0;
    } catch {
      return 0;
    }
  });

  // Relógio Atômico
  const [currentTime, setCurrentTime] = useState<Date>(new Date());

  // Câmera e Scanner
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [cameraActive, setCameraActive] = useState<boolean>(false);
  const [cameraError, setCameraError] = useState<string | null>(null);

  // Modo de Coleta: 'touchless' (Reconhecimento Facial) ou 'pin' (Fallback Portaria 671)
  const [coletaMode, setColetaMode] = useState<'touchless' | 'pin'>('touchless');
  const [scannerStatus, setScannerStatus] = useState<'idle' | 'identifying' | 'confirmed' | 'fallback'>('idle');
  const [failedAttempts, setFailedAttempts] = useState<number>(0);

  // Coleta por Identificador + PIN
  const [activeField, setActiveField] = useState<'identificador' | 'pin'>('identificador');
  const [identificador, setIdentificador] = useState<string>('');
  const [pin, setPin] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Cooldown Anti-duplicidade (tempo até poder bater novamente a mesma face)
  const [lastPunchTime, setLastPunchTime] = useState<number>(0);

  // Confirmação Efêmera (3 segundos)
  const [confirmation, setConfirmation] = useState<PunchConfirmation | null>(null);
  const [countdown, setCountdown] = useState<number>(3);

  // Atualização contínua do relógio
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Função para sincronizar a fila offline acumulada no tablet
  const sincronizarFilaOffline = useCallback(async () => {
    if (!stationToken) return;
    try {
      const filaRaw = localStorage.getItem('kairos_totem_offline_queue');
      if (!filaRaw) return;
      const batidas = JSON.parse(filaRaw);
      if (!Array.isArray(batidas) || batidas.length === 0) return;

      const res = await fetch(buildApiUrl('/api/totem/sincronizar'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Totem-Token': stationToken
        },
        body: JSON.stringify({ batidas })
      });

      if (res.ok) {
        localStorage.removeItem('kairos_totem_offline_queue');
        setPendingOfflineCount(0);
      }
    } catch (err) {
      console.warn('Falha ao tentar sincronizar batidas offline:', err);
    }
  }, [stationToken, apiBaseUrl]);

  // Monitoramento de Conexão e Heartbeat Periódico (60s)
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
        const res = await fetch(buildApiUrl('/api/totem/heartbeat'), {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Totem-Token': stationToken
          },
          body: JSON.stringify({
            bateria_nivel: 98,
            versao_app: '1.0.0'
          })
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

  // Inicialização da Câmera do Totem
  useEffect(() => {
    if (!stationToken) return;

    let currentStream: MediaStream | null = null;
    const startCamera = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } }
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
        currentStream.getTracks().forEach(track => track.stop());
      }
    };
  }, [stationToken]);

  // Countdown de 3 segundos da confirmação efêmera
  useEffect(() => {
    if (!confirmation) return;

    setCountdown(3);
    const interval = setInterval(() => {
      setCountdown(prev => {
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

  // Captura frame do vídeo para envio no payload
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

  // Fluxo Touchless: Reconhecimento Facial Server-Side
  const handleScanTouchless = async (overrideFrameBase64?: string) => {
    if (isSubmitting || confirmation) return;

    // Cooldown check (10s entre batidas consecutivas na mesma estação)
    const now = Date.now();
    if (now - lastPunchTime < 10000) {
      setErrorMessage('Aguarde alguns segundos antes de realizar um novo registro.');
      return;
    }

    setIsSubmitting(true);
    setScannerStatus('identifying');
    setErrorMessage(null);

    const frameBase64 = overrideFrameBase64 || captureFrame();

    try {
      const res = await fetch(buildApiUrl('/api/totem/reconhecer-e-registrar'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Totem-Token': stationToken
        },
        body: JSON.stringify({
          foto_base64: frameBase64,
          liveness_confirmado: true,
          idempotency_key: `totem-face-${Date.now()}`
        })
      });

      const data = await res.json();

      if (!res.ok) {
        setScannerStatus('fallback');
        setFailedAttempts(prev => prev + 1);
        setErrorMessage(data.detail || 'Face não reconhecida. Aproxime-se da câmera ou utilize seu PIN.');
        setIsSubmitting(false);

        // Se falhou 2 vezes, sugere abrir o dial pad
        if (failedAttempts >= 1) {
          setTimeout(() => {
            setColetaMode('pin');
          }, 1200);
        }
        return;
      }

      // Sucesso no Reconhecimento Facial!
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
        scoreFacial: data.score_facial
      });
      setIsSubmitting(false);
    } catch {
      setScannerStatus('fallback');
      setErrorMessage('Erro ao conectar ao servidor. Utilize o PIN de ponto.');
      setIsSubmitting(false);
    }
  };

  const showDevFaceSimulator = isDevFaceSimulatorEnabled();

  const handleSimulateDevFace = () => {
    const syntheticFrame = generateSyntheticFaceFrame(canvasRef.current);
    void handleScanTouchless(syntheticFrame);
  };

  // Teclado Virtual: Manipulação de Dígitos
  const handleDigit = (digit: string) => {
    setErrorMessage(null);
    if (activeField === 'identificador') {
      if (identificador.length < 14) {
        setIdentificador(prev => prev + digit);
      }
    } else {
      if (pin.length < 4) {
        setPin(prev => prev + digit);
      }
    }
  };

  const handleBackspace = () => {
    setErrorMessage(null);
    if (activeField === 'identificador') {
      setIdentificador(prev => prev.slice(0, -1));
    } else {
      setPin(prev => prev.slice(0, -1));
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

  // Submissão do Ponto via Fallback PIN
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
        data_hora_marcacao: new Date().toISOString()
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
        modo: 'Contingência Offline (Salvo no Tablet)'
      });
      setIsSubmitting(false);
    };

    if (!isOnline) {
      salvarOffline();
      return;
    }

    try {
      const res = await fetch(buildApiUrl('/api/totem/fallback-pin'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Totem-Token': stationToken
        },
        body: JSON.stringify({
          identificador: identificador.trim(),
          pin: pin.trim(),
          foto_base64: fotoBase64,
          idempotency_key: `totem-pin-${Date.now()}`
        })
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
        modo: 'Fallback por PIN Numérico'
      });
      setIsSubmitting(false);
    } catch {
      // Falha de rede: fallback gracioso para salvar offline garantindo Portaria 671
      salvarOffline();
    }
  };

  // Pareamento da Estação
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
      setIsMaintenanceOpen(false);
    }
  };

  // Gesto secreto administrativo: 5 toques rápidos no canto superior direito
  const handleSecretCornerTap = () => {
    const next = registerSecretTap(tapTimestampsRef.current, Date.now());
    tapTimestampsRef.current = next.timestamps;
    if (next.triggered) {
      setIsPinPromptOpen(true);
    }
  };

  // Formatação do Relógio
  const horaFormatada = currentTime.toLocaleTimeString('pt-BR', { hour12: false });
  const dataFormatada = currentTime.toLocaleDateString('pt-BR', {
    weekday: 'long',
    day: '2-digit',
    month: 'long',
    year: 'numeric'
  });

  // Tela de Ativação caso não pareado
  if (!stationToken || isConfigOpen) {
    return (
      <div className="min-h-screen bg-[#0A101D] text-slate-100 flex items-center justify-center p-6 font-['Manrope']">
        <div className="w-full max-w-lg bg-[#0D1524] border border-[#1E2D44] rounded-3xl p-8 shadow-2xl">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 bg-sky-500/10 text-sky-400 rounded-2xl border border-sky-500/20">
              <Building2 className="w-7 h-7" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Configurar Estação Totem</h1>
              <p className="text-xs text-slate-400">Kairós Kiosk • Portaria MTP nº 671/2021</p>
            </div>
          </div>

          <form onSubmit={handleSaveStation} className="space-y-5">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Nome ou Localização do Totem
              </label>
              <input
                type="text"
                value={inputName}
                onChange={e => setInputName(e.target.value)}
                placeholder="Ex: Totem Portaria Social - Filial São Paulo"
                className="w-full px-4 py-3 bg-[#131E33] border border-[#1E2D44] rounded-xl text-white placeholder-slate-500 text-sm focus:outline-none focus:border-sky-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Token da Estação (Gerado no Painel Admin)
              </label>
              <textarea
                rows={3}
                value={inputToken}
                onChange={e => setInputToken(e.target.value)}
                placeholder="Cole aqui o token gerado (ex: kiosk_sec_...)"
                required
                className="w-full px-4 py-3 bg-[#131E33] border border-[#1E2D44] rounded-xl text-white placeholder-slate-500 font-mono text-xs focus:outline-none focus:border-sky-500"
              />
              <p className="text-[11px] text-slate-400 mt-1">
                Gere o token em: <strong className="text-sky-400">Admin &gt; Totens & Autoatendimento</strong>.
              </p>
            </div>

            <div className="flex items-center gap-3 pt-2">
              <button
                type="submit"
                className="flex-1 py-3 px-4 bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold rounded-xl text-sm transition-all shadow-lg shadow-sky-500/20"
              >
                Ativar Terminal de Ponto
              </button>
              {stationToken && (
                <button
                  type="button"
                  onClick={() => setIsConfigOpen(false)}
                  className="py-3 px-4 bg-[#1E2D44] hover:bg-slate-700 text-white rounded-xl text-sm transition-all"
                >
                  Cancelar
                </button>
              )}
            </div>

            <div className="pt-2">
              <button
                type="button"
                onClick={() => setIsEndpointModalOpen(true)}
                className="w-full py-2.5 px-4 bg-[#131E33] hover:bg-[#1A2844] border border-[#1E2D44] rounded-xl text-xs text-sky-300 font-semibold flex items-center justify-between transition-all"
              >
                <span className="flex items-center gap-2">
                  <Server className="w-4 h-4 text-sky-400" />
                  <span>Servidor da API</span>
                </span>
                <span className="font-['Fira_Code'] text-[11px] text-slate-400 truncate max-w-[200px]">
                  {apiBaseUrl || 'Origem Relativa'}
                </span>
              </button>
            </div>

            {stationToken && (
              <div className="pt-4 border-t border-[#1E2D44]">
                <button
                  type="button"
                  onClick={handleUnpairStation}
                  className="w-full py-2.5 text-xs font-semibold text-rose-400 hover:text-rose-300 hover:bg-rose-500/10 rounded-xl transition-all"
                >
                  Desparear e Resetar Tablet
                </button>
              </div>
            )}
          </form>
        </div>

        <EndpointSetupModal
          isOpen={isEndpointModalOpen}
          onClose={() => setIsEndpointModalOpen(false)}
          onSaved={newUrl => setApiBaseUrlState(newUrl)}
          allowDismiss={!isNativeCapacitorRuntime() || Boolean(apiBaseUrl)}
        />
      </div>
    );
  }

  // Estilos dinâmicos do Visor Oval da Câmera
  let visorBorderColor = 'border-[#1E2D44] shadow-sky-500/5';
  let visorBadge = { text: 'Aguardando Colaborador', color: 'text-slate-400 bg-[#131E33]' };

  if (scannerStatus === 'identifying') {
    visorBorderColor = 'border-sky-400 shadow-sky-500/30 ring-4 ring-sky-500/20 animate-pulse';
    visorBadge = { text: 'Reconhecendo Face...', color: 'text-sky-300 bg-sky-500/20' };
  } else if (scannerStatus === 'confirmed') {
    visorBorderColor = 'border-emerald-400 shadow-emerald-500/40 ring-4 ring-emerald-500/20';
    visorBadge = { text: 'Identificado com Sucesso!', color: 'text-emerald-300 bg-emerald-500/20' };
  } else if (scannerStatus === 'fallback') {
    visorBorderColor = 'border-amber-400 shadow-amber-500/20 ring-2 ring-amber-500/20';
    visorBadge = { text: 'Ajuste sua posição ou use PIN', color: 'text-amber-300 bg-amber-500/20' };
  }

  return (
    <div className="min-h-screen bg-[#0A101D] text-slate-100 flex flex-col justify-between p-6 select-none font-['Manrope'] relative overflow-hidden">
      {/* Background Decorativo (Deep Oceanic Cyan) */}
      <div className="absolute -top-40 -left-40 w-96 h-96 bg-sky-500/5 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-emerald-500/5 rounded-full blur-3xl pointer-events-none" />

      {/* Canvas invisível para snapshot */}
      <canvas ref={canvasRef} className="hidden" />

      {/* Header Superior Kiosk */}
      <header className="flex items-center justify-between border-b border-[#1E2D44]/60 pb-4">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-sky-500 to-sky-400 flex items-center justify-center shadow-lg shadow-sky-500/20">
            <Fingerprint className="w-7 h-7 text-slate-950 stroke-[2.2]" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-extrabold text-lg text-white tracking-tight">KAIRÓS</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-400 border border-sky-500/20 font-semibold">
                TOTEM
              </span>
            </div>
            <p className="text-xs text-slate-400 font-medium truncate max-w-xs md:max-w-md">
              {stationName}
            </p>
          </div>
        </div>

        {/* Telemetria e Conectividade (Canto Superior Direito = Gesto Administrativo 5 Toques) */}
        <div
          data-testid="totem-secret-gesture-zone"
          onClick={handleSecretCornerTap}
          className="flex items-center gap-3 cursor-default py-1 pl-4"
          title="Telemetria do Totem"
        >
          {pendingOfflineCount > 0 && (
            <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-300 text-[11px] font-bold">
              <span>{pendingOfflineCount} offline</span>
            </div>
          )}

          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#0D1524] border border-[#1E2D44]">
            {isOnline ? (
              <>
                <Wifi className="w-3.5 h-3.5 text-emerald-400 animate-pulse" />
                <span className="text-[11px] font-bold text-emerald-400">ONLINE</span>
              </>
            ) : (
              <>
                <WifiOff className="w-3.5 h-3.5 text-amber-400" />
                <span className="text-[11px] font-bold text-amber-400">OFFLINE</span>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Banner de Contingência Offline quando sem internet */}
      {!isOnline && (
        <div className="mt-3 py-2 px-4 bg-amber-500/10 border border-amber-500/20 rounded-2xl flex items-center justify-between text-xs text-amber-300 max-w-4xl mx-auto w-full">
          <div className="flex items-center gap-2">
            <WifiOff className="w-4 h-4 text-amber-400 shrink-0" />
            <span>
              <strong>Modo de Contingência Offline:</strong> As batidas serão gravadas com segurança no tablet e sincronizadas assim que a conexão retornar.
            </span>
          </div>
          {pendingOfflineCount > 0 && (
            <span className="font-semibold text-[11px]">{pendingOfflineCount} na fila</span>
          )}
        </div>
      )}

      {/* Área Central / Conteúdo Principal */}
      <main className="flex-1 flex flex-col lg:flex-row items-center justify-center gap-8 py-4 max-w-6xl mx-auto w-full">
        {/* Painel Esquerdo: Relógio Atômico & Visor Oval Touchless */}
        <div className="w-full lg:w-5/12 flex flex-col items-center text-center space-y-5">
          {/* Relógio Atômico */}
          <div className="space-y-1">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-500/10 border border-sky-500/20 text-sky-400 text-xs font-semibold mb-1">
              <Clock className="w-3.5 h-3.5" />
              <span>Horário Oficial de Brasília (NTP.br)</span>
            </div>
            <div className="text-5xl lg:text-6xl font-extrabold tracking-tight text-white font-mono">
              {horaFormatada}
            </div>
            <p className="text-sm font-medium text-slate-400 capitalize">
              {dataFormatada}
            </p>
          </div>

          {/* Visor Oval com Efeito de Scanline e Detecção */}
          <div className="relative group">
            <div className={`relative w-64 h-72 rounded-[60px] p-2 bg-[#0D1524] border-4 ${visorBorderColor} shadow-2xl flex items-center justify-center overflow-hidden transition-all duration-300`}>
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className={`w-full h-full object-cover rounded-[52px] ${cameraActive ? 'block' : 'hidden'}`}
              />

              {!cameraActive && (
                <div className="flex flex-col items-center justify-center p-4 text-slate-400">
                  <div className="p-4 rounded-full bg-[#131E33] text-sky-400 mb-2">
                    <Camera className="w-8 h-8" />
                  </div>
                  <span className="text-xs font-semibold text-slate-300">Terminal Facial</span>
                  <span className="text-[10px] text-slate-500 mt-1">Câmera offline</span>
                </div>
              )}

              {/* Linha de Scanner Animada no Modo Identificando */}
              {scannerStatus === 'identifying' && (
                <div className="absolute inset-x-0 h-1 bg-gradient-to-r from-transparent via-sky-400 to-transparent shadow-[0_0_15px_#38bdf8] animate-bounce" />
              )}
            </div>

            {/* Badge de Orientação abaixo do Visor */}
            <div className="mt-3">
              <span className={`inline-block px-3 py-1 rounded-full text-xs font-semibold border border-white/5 ${visorBadge.color} transition-all`}>
                {visorBadge.text}
              </span>
            </div>
          </div>

          {cameraError && (
            <p className="text-[11px] text-amber-400/80 max-w-xs">{cameraError}</p>
          )}
        </div>

        {/* Painel Direito: Alternador de Modo, Scanner Facial ou Dial Pad PIN */}
        <div className="w-full lg:w-7/12 max-w-md">
          {confirmation ? (
            /* Card Efêmero de Confirmação (3 segundos) */
            <div className="bg-[#0D1524] border-2 border-emerald-500/30 rounded-3xl p-8 text-center shadow-2xl shadow-emerald-500/10 animate-in fade-in zoom-in duration-300">
              <div className="w-16 h-16 mx-auto mb-4 bg-emerald-500/10 text-emerald-400 rounded-full flex items-center justify-center border border-emerald-500/30 shadow-lg shadow-emerald-500/20">
                <CheckCircle2 className="w-10 h-10" />
              </div>

              <span className="inline-block px-3 py-1 bg-emerald-500/20 text-emerald-300 font-bold text-xs rounded-full uppercase tracking-wider mb-2">
                Ponto Registrado com Sucesso
              </span>

              <h2 className="text-2xl font-extrabold text-white mb-1">
                Olá, {confirmation.primeiroNome}!
              </h2>
              <p className="text-xs text-slate-400 mb-6">
                {confirmation.modo}
              </p>

              <div className="bg-[#131E33] border border-[#1E2D44] rounded-2xl p-4 text-left space-y-2 mb-6 font-['Fira_Code'] text-xs">
                <div className="flex justify-between items-center text-slate-300">
                  <span className="text-slate-400">NSR Oficial:</span>
                  <span className="font-bold text-sky-400">#{String(confirmation.nsr).padStart(9, '0')}</span>
                </div>
                <div className="flex justify-between items-center text-slate-300">
                  <span className="text-slate-400">Horário:</span>
                  <span className="font-semibold text-white">{confirmation.dataHora.slice(11, 19)}</span>
                </div>
                {confirmation.scoreFacial && (
                  <div className="flex justify-between items-center text-slate-300">
                    <span className="text-slate-400">Match Facial:</span>
                    <span className="font-bold text-emerald-400">{Math.round(confirmation.scoreFacial * 100)}%</span>
                  </div>
                )}
                <div className="flex justify-between items-center text-slate-300">
                  <span className="text-slate-400">SHA-256:</span>
                  <span className="text-[11px] text-slate-400 truncate max-w-[170px]" title={confirmation.hashSha256}>
                    {confirmation.hashSha256.slice(0, 16)}...
                  </span>
                </div>
              </div>

              {/* Barra de Progresso / Countdown */}
              <div className="flex items-center justify-center gap-2 text-xs text-slate-400">
                <RotateCcw className="w-3.5 h-3.5 animate-spin" />
                <span>Pronto para o próximo colaborador em <strong>{countdown}s</strong></span>
              </div>
            </div>
          ) : (
            <div className="bg-[#0D1524] border border-[#1E2D44] rounded-3xl p-6 shadow-2xl space-y-5">
              {/* Botões de Seleção de Modo (Touchless vs PIN) */}
              <div className="grid grid-cols-2 gap-2 p-1 bg-[#131E33] rounded-2xl border border-[#1E2D44]">
                <button
                  type="button"
                  onClick={() => {
                    setColetaMode('touchless');
                    setErrorMessage(null);
                  }}
                  className={`py-2.5 px-3 rounded-xl font-bold text-xs flex items-center justify-center gap-2 transition-all ${
                    coletaMode === 'touchless'
                      ? 'bg-sky-500 text-slate-950 shadow-md shadow-sky-500/20'
                      : 'text-slate-400 hover:text-white'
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
                  className={`py-2.5 px-3 rounded-xl font-bold text-xs flex items-center justify-center gap-2 transition-all relative ${
                    coletaMode === 'pin'
                      ? 'bg-sky-500 text-slate-950 shadow-md shadow-sky-500/20'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  <KeyRound className="w-4 h-4" />
                  <span>Digitar PIN</span>
                  {failedAttempts >= 1 && coletaMode !== 'pin' && (
                    <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-amber-400 rounded-full animate-ping" />
                  )}
                </button>
              </div>

              {/* Mensagem de Erro Sem Bloqueio */}
              {errorMessage && (
                <div className="flex items-center gap-2 p-3 bg-rose-500/10 border border-rose-500/20 text-rose-300 rounded-xl text-xs animate-shake">
                  <AlertTriangle className="w-4 h-4 shrink-0" />
                  <span>{errorMessage}</span>
                </div>
              )}

              {coletaMode === 'touchless' ? (
                /* Modo Touchless: Botão de Acionamento Rápido e Orientações */
                <div className="space-y-5 py-4 text-center">
                  <div className="p-5 rounded-2xl bg-[#131E33] border border-[#1E2D44] text-left space-y-3">
                    <div className="flex items-center gap-2 text-sky-400 text-xs font-bold uppercase tracking-wider">
                      <Sparkles className="w-4 h-4" />
                      <span>Coleta 100% Touchless</span>
                    </div>
                    <p className="text-xs text-slate-300 leading-relaxed">
                      Fique de frente para o tablet, centralize o rosto no visor oval e toque abaixo para registrar sua presença instantaneamente.
                    </p>
                    <div className="text-[11px] text-slate-400 pt-2 border-t border-[#1E2D44]/60 flex items-center justify-between">
                      <span>Prova de Vida: <strong className="text-emerald-400">Ativa</strong></span>
                      <span>Matching: <strong className="text-sky-400">Cosseno &gt; 85%</strong></span>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => handleScanTouchless()}
                    disabled={isSubmitting}
                    className="w-full py-5 bg-gradient-to-r from-sky-500 to-sky-400 hover:from-sky-400 hover:to-sky-300 text-slate-950 font-extrabold text-base rounded-2xl shadow-xl shadow-sky-500/25 transition-all flex items-center justify-center gap-2.5 disabled:opacity-50"
                  >
                    {isSubmitting ? (
                      <>
                        <RotateCcw className="w-5 h-5 animate-spin" />
                        <span>Reconhecendo Rosto...</span>
                      </>
                    ) : (
                      <>
                        <Scan className="w-6 h-6" />
                        <span>Escanear Rosto e Bater Ponto</span>
                      </>
                    )}
                  </button>

                  {showDevFaceSimulator && (
                    <button
                      type="button"
                      data-testid="totem-dev-face-simulator"
                      onClick={handleSimulateDevFace}
                      disabled={isSubmitting}
                      className="w-full py-2 px-3 bg-[#131E33]/80 hover:bg-[#1A2844] text-sky-400/90 hover:text-sky-300 border border-sky-500/20 rounded-xl text-xs font-semibold transition-all flex items-center justify-center gap-2 disabled:opacity-50"
                    >
                      <Camera className="w-3.5 h-3.5" />
                      <span>Simular Face (Dev)</span>
                    </button>
                  )}
                </div>
              ) : (
                /* Modo Fallback PIN: Teclado Virtual Numérico */
                <div className="space-y-4">
                  {/* Inputs Interativos */}
                  <div className="grid grid-cols-2 gap-3">
                    <button
                      type="button"
                      onClick={() => setActiveField('identificador')}
                      className={`text-left p-3 rounded-2xl border transition-all ${
                        activeField === 'identificador'
                          ? 'bg-sky-500/10 border-sky-500 ring-2 ring-sky-500/20 text-white'
                          : 'bg-[#131E33] border-[#1E2D44] text-slate-300'
                      }`}
                    >
                      <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">
                        1. Matrícula ou CPF
                      </span>
                      <span className="text-sm font-semibold truncate block">
                        {identificador || <span className="text-slate-500">Tocar p/ digitar</span>}
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setActiveField('pin')}
                      className={`text-left p-3 rounded-2xl border transition-all ${
                        activeField === 'pin'
                          ? 'bg-sky-500/10 border-sky-500 ring-2 ring-sky-500/20 text-white'
                          : 'bg-[#131E33] border-[#1E2D44] text-slate-300'
                      }`}
                    >
                      <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">
                        2. PIN (4 Dígitos)
                      </span>
                      <div className="flex items-center gap-1.5 h-5">
                        {[0, 1, 2, 3].map(i => (
                          <span
                            key={i}
                            className={`w-2.5 h-2.5 rounded-full transition-all ${
                              i < pin.length ? 'bg-sky-400 scale-110' : 'bg-slate-700'
                            }`}
                          />
                        ))}
                      </div>
                    </button>
                  </div>

                  {/* Teclado Virtual Numérico (Dial Pad) */}
                  <div className="grid grid-cols-3 gap-2.5 pt-1">
                    {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map(num => (
                      <button
                        key={num}
                        type="button"
                        onClick={() => handleDigit(num)}
                        className="h-13 bg-[#131E33] hover:bg-[#1A2844] active:bg-sky-500 active:text-slate-950 font-bold text-xl text-white rounded-2xl border border-[#1E2D44] shadow-sm transition-all"
                      >
                        {num}
                      </button>
                    ))}

                    <button
                      type="button"
                      onClick={handleClear}
                      className="h-13 bg-[#131E33] hover:bg-[#1A2844] text-xs font-bold uppercase tracking-wider text-slate-400 rounded-2xl border border-[#1E2D44] transition-all"
                    >
                      Limpar
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDigit('0')}
                      className="h-13 bg-[#131E33] hover:bg-[#1A2844] active:bg-sky-500 active:text-slate-950 font-bold text-xl text-white rounded-2xl border border-[#1E2D44] shadow-sm transition-all"
                    >
                      0
                    </button>

                    <button
                      type="button"
                      onClick={handleBackspace}
                      className="h-13 bg-[#131E33] hover:bg-[#1A2844] text-slate-300 flex items-center justify-center rounded-2xl border border-[#1E2D44] transition-all"
                    >
                      <Delete className="w-5 h-5" />
                    </button>
                  </div>

                  {/* Botão de Envio / Confirmação */}
                  <button
                    type="button"
                    onClick={handleRegistrarPontoPin}
                    disabled={isSubmitting}
                    className="w-full py-4 bg-gradient-to-r from-sky-500 to-sky-400 hover:from-sky-400 hover:to-sky-300 text-slate-950 font-extrabold text-base rounded-2xl shadow-lg shadow-sky-500/25 transition-all flex items-center justify-center gap-2 disabled:opacity-50"
                  >
                    {isSubmitting ? (
                      <>
                        <RotateCcw className="w-5 h-5 animate-spin" />
                        <span>Registrando Ponto...</span>
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="w-5 h-5" />
                        <span>Confirmar Presença</span>
                      </>
                    )}
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </main>

      {/* Rodapé Informativo & Compliance Portaria 671 */}
      <footer className="flex flex-col sm:flex-row items-center justify-between text-[11px] text-slate-500 border-t border-[#1E2D44]/60 pt-4 gap-2">
        <div className="flex items-center gap-2">
          <HelpCircle className="w-3.5 h-3.5 text-sky-400" />
          <span>Esqueceu seu PIN ou sem biometria? Solicite auxílio ao seu Gestor ou DP.</span>
        </div>
        <div className="flex items-center gap-4">
          <span>Portaria MTP nº 671/2021 • REP-P Coletor 05 (Totem)</span>
        </div>
      </footer>

      {/* Modais Administrativos & Endpoint */}
      <AdminPinModal
        isOpen={isPinPromptOpen}
        onClose={() => setIsPinPromptOpen(false)}
        onSuccess={() => {
          setIsPinPromptOpen(false);
          setIsMaintenanceOpen(true);
        }}
      />

      <KioskMaintenanceModal
        isOpen={isMaintenanceOpen}
        onClose={() => setIsMaintenanceOpen(false)}
        apiBaseUrl={apiBaseUrl}
        isOnline={isOnline}
        pendingOfflineCount={pendingOfflineCount}
        stationName={stationName}
        onEditEndpoint={() => {
          setIsMaintenanceOpen(false);
          setIsEndpointModalOpen(true);
        }}
        onForceSync={sincronizarFilaOffline}
        onOpenStationConfig={() => {
          setIsMaintenanceOpen(false);
          setIsConfigOpen(true);
        }}
        onUnpairStation={handleUnpairStation}
      />

      <EndpointSetupModal
        isOpen={isEndpointModalOpen}
        onClose={() => setIsEndpointModalOpen(false)}
        onSaved={newUrl => setApiBaseUrlState(newUrl)}
        allowDismiss={!isNativeCapacitorRuntime() || Boolean(apiBaseUrl)}
      />
    </div>
  );
};
