import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Download,
  FolderLock,
  Search,
  Upload,
  X,
  Folder,
  FolderPlus,
  Trash2,
  MoveRight,
  FileText,
  Eye,
  EyeOff,
  PenTool,
  Send,
  Users,
  Building2,
  Layers,
} from 'lucide-react';
import { apiClient, downloadBlob } from '@/core/api/client';
import { useAuthStore } from '@/core/auth/auth-store';

interface DocumentoItem {
  id: number;
  colaborador_id: number;
  colaborador_nome: string | null;
  colaborador_matricula: string | null;
  colaborador_departamento: string | null;
  categoria: string;
  titulo: string;
  arquivo_nome: string;
  arquivo_mime: string;
  arquivo_bytes: number;
  hash_sha256: string;
  visivel_colaborador: number;
  criado_em: string;
}

interface PastaConfig {
  id: number;
  slug: string;
  nome: string;
  descricao: string;
  sigilo_nivel: string;
  retencao_anos: number;
  criptografar_em_repouso: number;
  total_documentos: number;
}

interface ColaboradorOpt {
  id: number;
  nome: string;
  matricula: string;
}

interface ArvoreCanonicaColaborador {
  id: number;
  nome: string;
  matricula: string | null;
  cargo: string | null;
  subpastas: string[];
  pastas_detalhes?: { nome: string; total_documentos: number }[];
  total_documentos: number;
}

interface ArvoreCanonicaSetor {
  id: number;
  nome: string;
  codigo: string | null;
  colaboradores: ArvoreCanonicaColaborador[];
}

interface ArvoreCanonicaUnidade {
  id: number;
  nome: string;
  codigo: string | null;
  cidade: string | null;
  estado: string | null;
  setores: ArvoreCanonicaSetor[];
}

export const ProntuarioDigitalPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const canManage = user?.role === 'admin' || user?.role === 'gestor';
  const queryClient = useQueryClient();

  const [abaVisualizacao, setAbaVisualizacao] = useState<'LISTA' | 'ARVORE'>('LISTA');
  const [pastaAtiva, setPastaAtiva] = useState<string>('TODOS');
  const [busca, setBusca] = useState('');
  const [colabFiltro, setColabFiltro] = useState('');

  // Modais
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [isNovaPastaOpen, setIsNovaPastaOpen] = useState(false);
  const [docParaMover, setDocParaMover] = useState<DocumentoItem | null>(null);
  const [docParaAssinatura, setDocParaAssinatura] = useState<DocumentoItem | null>(null);

  // Form Enviar Assinatura
  const [assinaturaTitulo, setAssinaturaTitulo] = useState('');
  const [assinaturaPrazoDias, setAssinaturaPrazoDias] = useState(5);
  const [signatarioColabId, setSignatarioColabId] = useState('');
  const [incluirGestor, setIncluirGestor] = useState(true);

  // Form Upload
  const [uploadColabId, setUploadColabId] = useState('');
  const [uploadCategoria, setUploadCategoria] = useState('contratos');
  const [uploadTitulo, setUploadTitulo] = useState('');
  const [uploadVisivel, setUploadVisivel] = useState(true);
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  // Form Nova Pasta
  const [novaPastaSlug, setNovaPastaSlug] = useState('');
  const [novaPastaNome, setNovaPastaNome] = useState('');
  const [novaPastaDesc, setNovaPastaDesc] = useState('');
  const [novaPastaSigilo, setNovaPastaSigilo] = useState('GERAL');
  const [novaPastaRetencao, setNovaPastaRetencao] = useState(5);

  // Form Mover/Editar Documento
  const [destinoPasta, setDestinoPasta] = useState('');
  const [novoTituloDoc, setNovoTituloDoc] = useState('');

  const [feedback, setFeedback] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null);

  // Queries
  const { data: pastas = [] } = useQuery<PastaConfig[]>({
    queryKey: ['ged-pastas'],
    queryFn: () => apiClient<PastaConfig[]>('/api/documentos/pastas'),
  });

  const queryParams = new URLSearchParams();
  if (pastaAtiva !== 'TODOS') queryParams.set('categoria', pastaAtiva);
  if (busca.trim()) queryParams.set('busca', busca.trim());
  if (colabFiltro) queryParams.set('colaborador_id', colabFiltro);

  const { data: docs = [], isLoading } = useQuery<DocumentoItem[]>({
    queryKey: ['ged-documentos', pastaAtiva, busca, colabFiltro],
    queryFn: () => apiClient<DocumentoItem[]>(`/api/documentos?${queryParams.toString()}`),
  });

  const { data: colaboradores = [] } = useQuery<ColaboradorOpt[]>({
    queryKey: ['ged-colaboradores'],
    queryFn: () => apiClient<ColaboradorOpt[]>('/api/colaboradores'),
  });

  const { data: dadosArvore, isLoading: isLoadingArvore } = useQuery<{ arvore: ArvoreCanonicaUnidade[] }>({
    queryKey: ['ged-arvore-canonica'],
    queryFn: () => apiClient<{ arvore: ArvoreCanonicaUnidade[] }>('/api/documentos/arvore'),
    enabled: abaVisualizacao === 'ARVORE',
  });

  // Mutações
  const uploadMutation = useMutation({
    mutationFn: () => {
      const fd = new FormData();
      fd.append('colaborador_id', uploadColabId);
      fd.append('categoria', uploadCategoria);
      fd.append('titulo', uploadTitulo);
      fd.append('visivel_colaborador', String(uploadVisivel));
      if (uploadFile) fd.append('arquivo', uploadFile);
      return apiClient<DocumentoItem>('/api/documentos/upload', {
        method: 'POST',
        body: fd,
      });
    },
    onSuccess: () => {
      setIsUploadOpen(false);
      setUploadTitulo('');
      setUploadFile(null);
      setFeedback({ tipo: 'ok', texto: 'Documento armazenado com SHA-256 no Prontuário Digital.' });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const criarPastaMutation = useMutation({
    mutationFn: () => {
      return apiClient<PastaConfig>('/api/documentos/pastas', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug: novaPastaSlug,
          nome: novaPastaNome,
          descricao: novaPastaDesc,
          sigilo_nivel: novaPastaSigilo,
          retencao_anos: Number(novaPastaRetencao),
        }),
      });
    },
    onSuccess: () => {
      setIsNovaPastaOpen(false);
      setNovaPastaSlug('');
      setNovaPastaNome('');
      setNovaPastaDesc('');
      setFeedback({ tipo: 'ok', texto: 'Nova pasta criada com sucesso!' });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const moverDocMutation = useMutation({
    mutationFn: () => {
      if (!docParaMover) return Promise.reject(new Error('Nenhum documento selecionado.'));
      return apiClient<DocumentoItem>(`/api/documentos/${docParaMover.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          categoria: destinoPasta,
          titulo: novoTituloDoc.trim() || undefined,
        }),
      });
    },
    onSuccess: () => {
      setDocParaMover(null);
      setFeedback({ tipo: 'ok', texto: 'Documento movido/atualizado com sucesso!' });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const excluirDocMutation = useMutation({
    mutationFn: (docId: number) => {
      return apiClient<{ sucesso: boolean; mensagem: string }>(`/api/documentos/${docId}`, {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      setFeedback({ tipo: 'ok', texto: 'Documento excluído com sucesso.' });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const excluirPastaMutation = useMutation({
    mutationFn: (pastaId: number) => {
      return apiClient<{ sucesso: boolean; mensagem: string }>(`/api/documentos/pastas/${pastaId}`, {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      setFeedback({ tipo: 'ok', texto: 'Pasta excluída com sucesso.' });
      queryClient.invalidateQueries({ queryKey: ['ged-pastas'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const enviarAssinaturaMutation = useMutation({
    mutationFn: () => {
      if (!docParaAssinatura) return Promise.reject(new Error('Nenhum documento selecionado.'));
      const colabAlvo = colaboradores.find((c) => String(c.id) === String(signatarioColabId));
      if (!colabAlvo) return Promise.reject(new Error('Selecione o colaborador que irá assinar o documento.'));

      const signatarios: Array<{
        ordem: number;
        papel: string;
        colaborador_id: number;
        nome: string;
        email: string;
        cpf: string;
      }> = [
        {
          ordem: 1,
          papel: 'ASSINANTE_PRINCIPAL',
          colaborador_id: colabAlvo.id,
          nome: colabAlvo.nome,
          email: `${colabAlvo.nome.toLowerCase().replace(/\s+/g, '.')}@tangerino.com.br`,
          cpf: '12345678901',
        },
      ];

      if (incluirGestor && user) {
        signatarios.push({
          ordem: 2,
          papel: 'EMITENTE',
          colaborador_id: user.colaborador_id || 2,
          nome: user.colaborador_nome || 'Gestor Responsável',
          email: user.email,
          cpf: '23456789012',
        });
      }

      const prazo = new Date();
      prazo.setDate(prazo.getDate() + Number(assinaturaPrazoDias));

      return apiClient(`/api/documentos/${docParaAssinatura.id}/enviar-assinatura`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          titulo: assinaturaTitulo.trim() || docParaAssinatura.titulo,
          signatarios,
          prazo_limite: prazo.toISOString(),
        }),
      });
    },
    onSuccess: () => {
      setDocParaAssinatura(null);
      setFeedback({
        tipo: 'ok',
        texto: 'Envelope de assinatura criado e disparado com sucesso! Acompanhe em Assinatura de Folha / GED.',
      });
      queryClient.invalidateQueries({ queryKey: ['ged-documentos'] });
    },
    onError: (err: Error) => {
      setFeedback({ tipo: 'erro', texto: err.message });
    },
  });

  const baixarDocumento = async (doc: DocumentoItem) => {
    try {
      await downloadBlob(`/api/documentos/${doc.id}/download`, doc.arquivo_nome);
    } catch {
      setFeedback({ tipo: 'erro', texto: 'Permissão insuficiente ou arquivo indisponível para download.' });
    }
  };

  const abrirMoverDoc = (doc: DocumentoItem) => {
    setDocParaMover(doc);
    setDestinoPasta(doc.categoria);
    setNovoTituloDoc(doc.titulo);
  };

  const abrirEnviarAssinatura = (doc: DocumentoItem) => {
    setDocParaAssinatura(doc);
    setAssinaturaTitulo(`Assinatura de Ciência: ${doc.titulo}`);
    if (doc.colaborador_id) {
      setSignatarioColabId(String(doc.colaborador_id));
    } else if (colaboradores.length > 0) {
      setSignatarioColabId(String(colaboradores[0].id));
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-2xl bg-sky-500/10 dark:bg-sky-500/20 text-[#0284C7] dark:text-[#38BDF8] flex items-center justify-center">
              <FolderLock className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-900 dark:text-white font-['Manrope']">
                Prontuário Digital (GED)
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Custódia centralizada, pastas de governança LGPD e trilha de auditoria SHA-256.
              </p>
            </div>
          </div>
        </div>

        {canManage && (
          <div className="flex items-center gap-2">
            <button
              onClick={() => setIsNovaPastaOpen(true)}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-[#131E33] transition-colors cursor-pointer"
            >
              <FolderPlus className="w-4 h-4 text-sky-500" />
              Nova Pasta
            </button>
            <button
              onClick={() => {
                if (colaboradores.length > 0 && !uploadColabId) setUploadColabId(String(colaboradores[0].id));
                setIsUploadOpen(true);
              }}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold shadow-sm transition-colors cursor-pointer"
            >
              <Upload className="w-4 h-4" />
              Inserir Documento
            </button>
          </div>
        )}
      </div>

      {/* Banner de Feedback */}
      {feedback && (
        <div
          className={`p-3.5 rounded-2xl text-xs flex items-center justify-between border ${
            feedback.tipo === 'ok'
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-800 dark:text-emerald-300'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-800 dark:text-rose-300'
          }`}
        >
          <div className="font-medium">{feedback.texto}</div>
          <button onClick={() => setFeedback(null)} className="cursor-pointer text-slate-400 hover:text-slate-600">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Switcher de Modos: Lista / Árvore Canônica */}
      <div className="flex items-center gap-2 border-b border-slate-200 dark:border-[#1E2D44] pb-2">
        <button
          type="button"
          onClick={() => setAbaVisualizacao('LISTA')}
          className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold inline-flex items-center gap-2 transition-all cursor-pointer ${
            abaVisualizacao === 'LISTA'
              ? 'bg-[#0284C7] text-white shadow-sm'
              : 'bg-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Folder className="w-3.5 h-3.5" /> Pastas & Arquivos
        </button>
        <button
          type="button"
          onClick={() => setAbaVisualizacao('ARVORE')}
          className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold inline-flex items-center gap-2 transition-all cursor-pointer ${
            abaVisualizacao === 'ARVORE'
              ? 'bg-[#0284C7] text-white shadow-sm'
              : 'bg-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Building2 className="w-3.5 h-3.5" /> Árvore Canônica (Filial &gt; Setor &gt; Colab)
        </button>
      </div>

      {abaVisualizacao === 'ARVORE' ? (
        <div className="space-y-4">
          {isLoadingArvore ? (
            <Card className="p-8 text-center text-xs text-slate-400 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
              Carregando árvore estrutural do GED...
            </Card>
          ) : !dadosArvore?.arvore || dadosArvore.arvore.length === 0 ? (
            <Card className="p-8 text-center text-xs text-slate-400 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524]">
              Nenhuma estrutura organizacional cadastrada.
            </Card>
          ) : (
            dadosArvore.arvore.map((unidade) => (
              <Card
                key={unidade.id}
                className="p-5 rounded-3xl border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-4 shadow-sm"
              >
                <div className="flex items-center justify-between border-b border-slate-100 dark:border-[#1E2D44] pb-3">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-2xl bg-sky-500/10 text-sky-500 flex items-center justify-center">
                      <Building2 className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="font-bold text-sm text-slate-900 dark:text-white flex items-center gap-2">
                        {unidade.nome}
                        {unidade.codigo && (
                          <Badge variant="outline" className="font-mono text-[10px]">
                            {unidade.codigo}
                          </Badge>
                        )}
                      </div>
                      <div className="text-xs text-slate-400">
                        {unidade.cidade ? `${unidade.cidade} - ${unidade.estado}` : 'Sede Corporativa'} · {unidade.setores.length} setores
                      </div>
                    </div>
                  </div>
                </div>

                <div className="space-y-3 pl-1 sm:pl-3">
                  {unidade.setores.map((setor) => (
                    <div
                      key={setor.id}
                      className="rounded-2xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50/50 dark:bg-[#131E33]/30 p-4 space-y-3"
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <Layers className="w-4 h-4 text-sky-500" />
                          <span className="font-bold text-xs text-slate-800 dark:text-slate-200">
                            Setor: {setor.nome}
                          </span>
                          <span className="text-[11px] text-slate-400">
                            ({setor.colaboradores.length} colaboradores)
                          </span>
                        </div>
                      </div>

                      {setor.colaboradores.length === 0 ? (
                        <div className="text-[11px] text-slate-400 italic pl-6">
                          Nenhum colaborador alocado neste setor.
                        </div>
                      ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pl-1 sm:pl-3">
                          {setor.colaboradores.map((colab) => (
                            <div
                              key={colab.id}
                              className="p-3 rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-white dark:bg-[#0D1524] space-y-2 hover:border-sky-500/40 transition-colors"
                            >
                              <div className="flex items-center justify-between">
                                <div>
                                  <div className="font-semibold text-xs text-slate-900 dark:text-white">
                                    {colab.nome}
                                  </div>
                                  <div className="text-[10px] text-slate-400 font-mono">
                                    {colab.matricula} · {colab.cargo || 'Colaborador'}
                                  </div>
                                </div>
                                <Badge
                                  variant="outline"
                                  className="text-[10px] font-mono bg-sky-500/10 text-sky-600 dark:text-sky-400 border-sky-500/20"
                                >
                                  {colab.total_documentos} docs
                                </Badge>
                              </div>

                              {/* Subpastas Canônicas */}
                              <div className="flex flex-wrap gap-1.5 pt-1">
                                {colab.pastas_detalhes?.map((sub) => (
                                  <button
                                    key={sub.nome}
                                    type="button"
                                    onClick={() => {
                                      setColabFiltro(String(colab.id));
                                      setPastaAtiva(sub.nome);
                                      setAbaVisualizacao('LISTA');
                                    }}
                                    className="px-2 py-0.5 rounded-lg bg-slate-100 dark:bg-[#1E2D44] hover:bg-sky-500/10 hover:text-sky-600 dark:hover:text-sky-300 text-[10px] font-mono text-slate-600 dark:text-slate-400 transition-colors cursor-pointer flex items-center gap-1"
                                    title={`Filtrar ${sub.nome} de ${colab.nome}`}
                                  >
                                    <span>{sub.nome}</span>
                                    {sub.total_documentos > 0 && (
                                      <span className="font-bold text-sky-600 dark:text-sky-400">
                                        ({sub.total_documentos})
                                      </span>
                                    )}
                                  </button>
                                ))}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </Card>
            ))
          )}
        </div>
      ) : (
        <>
          {/* Grid de Pastas / Categorias */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Pastas de Governança ({pastas.length})
              </span>
              <button
                onClick={() => setPastaAtiva('TODOS')}
                className={`text-xs font-medium cursor-pointer ${
                  pastaAtiva === 'TODOS' ? 'text-[#0284C7] underline font-bold' : 'text-slate-500 hover:text-slate-700'
                }`}
              >
                Ver Todas ({docs.length})
              </button>
            </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3">
          {pastas.map((p) => {
            const isSelected = pastaAtiva.toUpperCase() === p.slug.toUpperCase();
            return (
              <div
                key={p.id}
                onClick={() => setPastaAtiva(isSelected ? 'TODOS' : p.slug)}
                className={`relative group p-3 rounded-2xl border transition-all cursor-pointer ${
                  isSelected
                    ? 'bg-sky-50 dark:bg-sky-950/30 border-sky-500/40 shadow-sm'
                    : 'bg-white dark:bg-[#0D1524] border-slate-200 dark:border-[#1E2D44] hover:border-slate-300 dark:hover:border-slate-700'
                }`}
              >
                <div className="flex items-start justify-between mb-2">
                  <div
                    className={`h-8 w-8 rounded-xl flex items-center justify-center ${
                      isSelected
                        ? 'bg-[#0284C7] text-white'
                        : 'bg-slate-100 dark:bg-[#131E33] text-slate-600 dark:text-slate-400'
                    }`}
                  >
                    <Folder className="w-4 h-4" />
                  </div>
                  {p.sigilo_nivel === 'MEDICO_SENSIVEL' && (
                    <Badge variant="outline" className="text-[9px] px-1.5 py-0 bg-rose-50 text-rose-600 border-rose-200">
                      Médico
                    </Badge>
                  )}
                  {p.sigilo_nivel === 'CONFIDENCIAL_RH' && (
                    <Badge variant="outline" className="text-[9px] px-1.5 py-0 bg-amber-50 text-amber-600 border-amber-200">
                      Sigilo
                    </Badge>
                  )}
                </div>
                <div className="font-semibold text-xs text-slate-900 dark:text-white truncate" title={p.nome}>
                  {p.nome}
                </div>
                <div className="flex items-center justify-between mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                  <span>{p.total_documentos || 0} docs</span>
                  <span>{p.retencao_anos}a</span>
                </div>

                {canManage && p.total_documentos === 0 && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      if (confirm(`Deseja excluir a pasta vazia '${p.nome}'?`)) {
                        excluirPastaMutation.mutate(p.id);
                      }
                    }}
                    className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-rose-500 rounded bg-white dark:bg-[#131E33] shadow"
                    title="Excluir Pasta Vazia"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Filtros e Busca de Arquivos */}
      <Card className="p-4 rounded-3xl bg-white dark:bg-[#0D1524] border-slate-200 dark:border-[#1E2D44]">
        <div className="grid grid-cols-1 sm:grid-cols-12 gap-3 items-center">
          <div className="sm:col-span-6 relative">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar por título, nome do arquivo ou colaborador..."
              className="w-full pl-9 pr-3.5 py-2 text-xs rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-sky-500"
            />
          </div>

          <div className="sm:col-span-3">
            <select
              value={colabFiltro}
              onChange={(e) => setColabFiltro(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] text-slate-900 dark:text-white focus:outline-none focus:ring-1 focus:ring-sky-500"
            >
              <option value="">Todos os Colaboradores</option>
              {colaboradores.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nome} ({c.matricula})
                </option>
              ))}
            </select>
          </div>

          <div className="sm:col-span-3 flex items-center justify-end">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {docs.length} arquivo(s) encontrado(s)
            </span>
          </div>
        </div>
      </Card>

      {/* Tabela de Arquivos */}
      <Card className="rounded-3xl border-slate-200 dark:border-[#1E2D44] overflow-hidden bg-white dark:bg-[#0D1524]">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-[#131E33] text-slate-600 dark:text-slate-300 font-semibold border-b border-slate-200 dark:border-[#1E2D44]">
              <tr>
                <th className="py-3 px-4">Documento / Título</th>
                <th className="py-3 px-4">Colaborador</th>
                <th className="py-3 px-4">Pasta / Categoria</th>
                <th className="py-3 px-4">Tamanho & Hash SHA-256</th>
                <th className="py-3 px-4">Acesso</th>
                <th className="py-3 px-4">Data Inclusão</th>
                <th className="py-3 px-4 text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-[#1E2D44]">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500">
                    Carregando prontuário...
                  </td>
                </tr>
              ) : docs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-slate-500">
                    <div className="flex flex-col items-center justify-center gap-2">
                      <Folder className="w-8 h-8 text-slate-400 stroke-[1.5]" />
                      <p className="font-medium text-slate-600 dark:text-slate-300">Nenhum documento encontrado na pasta selecionada.</p>
                      {canManage && (
                        <div className="flex items-center gap-2 mt-2">
                          <button
                            onClick={() => {
                              if (colaboradores.length > 0 && !uploadColabId) setUploadColabId(String(colaboradores[0].id));
                              if (pastaAtiva !== 'TODOS') setUploadCategoria(pastaAtiva.toLowerCase());
                              setIsUploadOpen(true);
                            }}
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-sky-500/10 text-sky-600 dark:text-sky-400 font-semibold hover:bg-sky-500/20 transition-colors cursor-pointer"
                          >
                            <Upload className="w-3.5 h-3.5" />
                            Inserir Documento Nesta Pasta
                          </button>
                        </div>
                      )}
                    </div>
                  </td>
                </tr>
              ) : (
                docs.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50/60 dark:hover:bg-[#131E33]/40 transition-colors">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                        <FileText className="w-4 h-4 text-sky-500 flex-shrink-0" />
                        <span className="truncate max-w-[200px] sm:max-w-[260px]" title={d.titulo}>
                          {d.titulo}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400 font-mono mt-0.5">
                        {d.arquivo_nome}
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      {d.colaborador_nome ? (
                        <div>
                          <div className="font-medium text-slate-900 dark:text-slate-200">{d.colaborador_nome}</div>
                          <div className="text-[11px] text-slate-400">
                            Mat: {d.colaborador_matricula || '—'} · {d.colaborador_departamento || ''}
                          </div>
                        </div>
                      ) : (
                        <span className="text-slate-400 italic">Corporativo / Geral</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <Badge variant="outline" className="font-mono text-[10px] tracking-wide">
                        {d.categoria}
                      </Badge>
                    </td>
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-500 dark:text-slate-400">
                      <div>{(d.arquivo_bytes / 1024).toFixed(1)} KB</div>
                      <div className="text-[10px] text-slate-400 truncate max-w-[130px]" title={d.hash_sha256}>
                        {d.hash_sha256 ? `${d.hash_sha256.slice(0, 12)}...` : '—'}
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      {d.visivel_colaborador ? (
                        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-600 dark:text-emerald-400">
                          <Eye className="w-3 h-3" /> Colaborador
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] text-amber-600 dark:text-amber-400">
                          <EyeOff className="w-3 h-3" /> Apenas RH
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-500 dark:text-slate-400 text-[11px]">
                      {d.criado_em ? d.criado_em.split(' ')[0] : '—'}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end gap-1">
                        <button
                          onClick={() => baixarDocumento(d)}
                          className="p-1.5 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#1E2D44] cursor-pointer"
                          title="Baixar Arquivo Auditado"
                        >
                          <Download className="w-4 h-4" />
                        </button>
                        {canManage && (
                          <>
                            <button
                              onClick={() => abrirEnviarAssinatura(d)}
                              className="p-1.5 rounded-lg text-slate-600 dark:text-slate-300 hover:text-[#0284C7] hover:bg-sky-50 dark:hover:bg-sky-950/30 cursor-pointer"
                              title="Enviar para Assinatura Eletrônica"
                            >
                              <PenTool className="w-4 h-4 text-[#0284C7]" />
                            </button>
                            <button
                              onClick={() => abrirMoverDoc(d)}
                              className="p-1.5 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#1E2D44] cursor-pointer"
                              title="Mover Pasta ou Renomear"
                            >
                              <MoveRight className="w-4 h-4 text-sky-500" />
                            </button>
                            <button
                              onClick={() => {
                                if (confirm(`Deseja realmente excluir o documento '${d.titulo}'?`)) {
                                  excluirDocMutation.mutate(d.id);
                                }
                              }}
                              className="p-1.5 rounded-lg text-slate-600 dark:text-slate-300 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/30 cursor-pointer"
                              title="Excluir Documento"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
      </>
      )}

      {/* Modal: Inserir/Upload de Documento */}
      {isUploadOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200 dark:border-[#1E2D44] p-6 shadow-2xl space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 dark:border-[#1E2D44] pb-3">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">Inserir Documento no GED</h2>
              <button onClick={() => setIsUploadOpen(false)} className="text-slate-400 hover:text-slate-600 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Colaborador Vinculado</label>
                <select
                  value={uploadColabId}
                  onChange={(e) => setUploadColabId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                >
                  {colaboradores.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nome} ({c.matricula})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Pasta de Destino</label>
                <select
                  value={uploadCategoria}
                  onChange={(e) => setUploadCategoria(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                >
                  {pastas.map((p) => (
                    <option key={p.id} value={p.slug}>
                      {p.nome} ({p.sigilo_nivel})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Título do Documento</label>
                <input
                  type="text"
                  value={uploadTitulo}
                  onChange={(e) => setUploadTitulo(e.target.value)}
                  placeholder="Ex.: Contrato de Trabalho Assinado"
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                  Arquivo (PDF, PNG ou JPEG até 10 MB)
                </label>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg"
                  onChange={(e) => setUploadFile(e.target.files?.[0] ?? null)}
                  className="w-full text-xs text-slate-500"
                />
              </div>

              <label className="inline-flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-300 cursor-pointer pt-1">
                <input
                  type="checkbox"
                  checked={uploadVisivel}
                  onChange={(e) => setUploadVisivel(e.target.checked)}
                  className="rounded border-slate-300"
                />
                Disponibilizar no portal &ldquo;Meus Documentos&rdquo; do colaborador
              </label>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-[#1E2D44]">
              <button
                type="button"
                onClick={() => setIsUploadOpen(false)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={!uploadColabId || !uploadTitulo.trim() || !uploadFile || uploadMutation.isPending}
                onClick={() => uploadMutation.mutate()}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                {uploadMutation.isPending ? 'Enviando...' : 'Salvar no GED'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal: Criar Nova Pasta */}
      {isNovaPastaOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200 dark:border-[#1E2D44] p-6 shadow-2xl space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 dark:border-[#1E2D44] pb-3">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <FolderPlus className="w-4 h-4 text-sky-500" />
                Criar Nova Pasta de Documentos
              </h2>
              <button onClick={() => setIsNovaPastaOpen(false)} className="text-slate-400 hover:text-slate-600 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Nome da Pasta</label>
                <input
                  type="text"
                  value={novaPastaNome}
                  onChange={(e) => {
                    setNovaPastaNome(e.target.value);
                    if (!novaPastaSlug) {
                      setNovaPastaSlug(
                        e.target.value
                          .toLowerCase()
                          .normalize('NFD')
                          .replace(/[\u0300-\u036f]/g, '')
                          .replace(/[^a-z0-9]/g, '_')
                      );
                    }
                  }}
                  placeholder="Ex.: Treinamentos & Certificados"
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                  Identificador Único (Slug)
                </label>
                <input
                  type="text"
                  value={novaPastaSlug}
                  onChange={(e) => setNovaPastaSlug(e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, ''))}
                  placeholder="Ex.: treinamentos_certificados"
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white font-mono"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Nível de Sigilo (LGPD)</label>
                <select
                  value={novaPastaSigilo}
                  onChange={(e) => setNovaPastaSigilo(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                >
                  <option value="GERAL">Geral (Visível a Gestores e RH)</option>
                  <option value="RESTRITO_GESTOR">Restrito ao Gestor Imediato</option>
                  <option value="CONFIDENCIAL_RH">Confidencial (Apenas RH / Admin)</option>
                  <option value="MEDICO_SENSIVEL">Sigilo Médico Art. 11 LGPD (Estritamente RH)</option>
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                  Prazo de Retenção Trabalhista (Anos)
                </label>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={novaPastaRetencao}
                  onChange={(e) => setNovaPastaRetencao(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Descrição</label>
                <textarea
                  value={novaPastaDesc}
                  onChange={(e) => setNovaPastaDesc(e.target.value)}
                  placeholder="Finalidade desta categoria de documentos..."
                  rows={2}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-[#1E2D44]">
              <button
                type="button"
                onClick={() => setIsNovaPastaOpen(false)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={!novaPastaNome.trim() || !novaPastaSlug.trim() || criarPastaMutation.isPending}
                onClick={() => criarPastaMutation.mutate()}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                {criarPastaMutation.isPending ? 'Criando...' : 'Criar Pasta'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal: Mover Documento / Alterar Pasta */}
      {docParaMover && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200 dark:border-[#1E2D44] p-6 shadow-2xl space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 dark:border-[#1E2D44] pb-3">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <MoveRight className="w-4 h-4 text-sky-500" />
                Mover ou Editar Documento
              </h2>
              <button onClick={() => setDocParaMover(null)} className="text-slate-400 hover:text-slate-600 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Título</label>
                <input
                  type="text"
                  value={novoTituloDoc}
                  onChange={(e) => setNovoTituloDoc(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Mover para Pasta</label>
                <select
                  value={destinoPasta}
                  onChange={(e) => setDestinoPasta(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white font-mono"
                >
                  {pastas.map((p) => (
                    <option key={p.id} value={p.slug}>
                      {p.nome} ({p.slug})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-[#1E2D44]">
              <button
                type="button"
                onClick={() => setDocParaMover(null)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={moverDocMutation.isPending}
                onClick={() => moverDocMutation.mutate()}
                className="px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                {moverDocMutation.isPending ? 'Salvando...' : 'Confirmar Mudança'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal: Enviar Documento para Assinatura Eletrônica */}
      {docParaAssinatura && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg bg-white dark:bg-[#0D1524] rounded-3xl border border-slate-200 dark:border-[#1E2D44] p-6 shadow-2xl space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 dark:border-[#1E2D44] pb-3">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <PenTool className="w-4 h-4 text-[#0284C7]" />
                Enviar Documento para Assinatura Eletrônica
              </h2>
              <button onClick={() => setDocParaAssinatura(null)} className="text-slate-400 hover:text-slate-600 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-xl bg-sky-50 dark:bg-sky-950/30 border border-sky-500/20 text-slate-700 dark:text-slate-300">
                <div className="font-semibold text-slate-900 dark:text-white mb-0.5">Documento Vinculado:</div>
                <div className="font-mono text-[11px] text-[#0284C7] truncate">{docParaAssinatura.arquivo_nome}</div>
                <div className="text-[10px] text-slate-400 mt-1">Hash SHA-256: {docParaAssinatura.hash_sha256}</div>
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Título do Envelope / Termo</label>
                <input
                  type="text"
                  value={assinaturaTitulo}
                  onChange={(e) => setAssinaturaTitulo(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Colaborador Signatário Principal</label>
                <select
                  value={signatarioColabId}
                  onChange={(e) => setSignatarioColabId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                >
                  {colaboradores.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.nome} ({c.matricula})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                  Prazo Limite para Assinatura (Dias Corridos)
                </label>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={assinaturaPrazoDias}
                  onChange={(e) => setAssinaturaPrazoDias(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-200 dark:border-[#1E2D44] bg-slate-50 dark:bg-[#131E33] px-3 py-2 text-slate-900 dark:text-white"
                />
              </div>

              <div className="pt-1">
                <label className="inline-flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={incluirGestor}
                    onChange={(e) => setIncluirGestor(e.target.checked)}
                    className="rounded border-slate-300"
                  />
                  Incluir Gestor Responsável / Emitente no fluxo de assinatura
                </label>
              </div>

              <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#131E33] text-[11px] text-slate-500 space-y-1">
                <div className="font-semibold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                  <Users className="w-3.5 h-3.5 text-sky-500" />
                  Mecanismo de Assinatura Eletrônica (MP 2.200-2/2001 & Lei 14.063/2020)
                </div>
                <p>O signatário receberá convocação para validação via CPF + OTP temporário de 6 dígitos com carimbo probatório.</p>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-[#1E2D44]">
              <button
                type="button"
                onClick={() => setDocParaAssinatura(null)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-[#1E2D44] text-xs font-semibold cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={enviarAssinaturaMutation.isPending || !signatarioColabId}
                onClick={() => enviarAssinaturaMutation.mutate()}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white text-xs font-bold cursor-pointer disabled:opacity-40"
              >
                <Send className="w-3.5 h-3.5" />
                {enviarAssinaturaMutation.isPending ? 'Disparando...' : 'Disparar Envelope'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
