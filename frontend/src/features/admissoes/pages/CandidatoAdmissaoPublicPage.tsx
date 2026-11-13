import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Card } from '@/components/ui/card';
import { CheckCircle2, FileUp, ShieldCheck, AlertCircle } from 'lucide-react';

interface ConviteInfo {
  nome_candidato: string;
  email_candidato: string;
  cargo: string;
  departamento: string;
  tipo_contrato: string;
  escala_tipo: string;
  data_inicio_prevista: string;
  expira_em: string;
}

export const CandidatoAdmissaoPublicPage: React.FC = () => {
  const { token } = useParams<{ token: string }>();
  const [info, setInfo] = useState<ConviteInfo | null>(null);
  const [erroCarga, setErroCarga] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [cpf, setCpf] = useState('');
  const [dataNascimento, setDataNascimento] = useState('');
  const [telefone, setTelefone] = useState('');
  const [pis, setPis] = useState('');
  const [endereco, setEndereco] = useState('');
  const [dadosBancarios, setDadosBancarios] = useState('');
  const [docIdentidade, setDocIdentidade] = useState<File | null>(null);
  const [comprovanteResidencia, setComprovanteResidencia] = useState<File | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [erroEnvio, setErroEnvio] = useState<string | null>(null);
  const [concluido, setConcluido] = useState(false);

  useEffect(() => {
    if (!token) {
      setErroCarga('Token de admissão ausente.');
      setLoading(false);
      return;
    }
    fetch(`/api/admissoes/publico/${encodeURIComponent(token)}`)
      .then(async (resp) => {
        const body = await resp.json().catch(() => ({}));
        if (!resp.ok) throw new Error(body.detail || body.message || 'Link de admissão inválido ou expirado.');
        setInfo(body);
      })
      .catch((err: Error) => {
        setErroCarga(err.message);
      })
      .finally(() => setLoading(false));
  }, [token]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setErroEnvio(null);
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append('cpf', cpf);
      if (dataNascimento) fd.append('data_nascimento', dataNascimento);
      if (telefone) fd.append('telefone', telefone);
      if (pis) fd.append('pis', pis);
      if (endereco) fd.append('endereco', endereco);
      if (dadosBancarios) fd.append('dados_bancarios', dadosBancarios);
      if (docIdentidade) fd.append('documento_identidade', docIdentidade);
      if (comprovanteResidencia) fd.append('comprovante_residencia', comprovanteResidencia);

      const resp = await fetch(`/api/admissoes/publico/${encodeURIComponent(token)}/submeter`, {
        method: 'POST',
        body: fd,
      });
      const body = await resp.json().catch(() => ({}));
      if (!resp.ok) throw new Error(body.detail || body.message || 'Falha ao enviar dados pré-admissionais.');
      setConcluido(true);
    } catch (err) {
      setErroEnvio((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A101D] text-slate-100 flex items-center justify-center p-4 sm:p-8">
      <div className="w-full max-w-2xl space-y-5">
        <div className="text-center space-y-1">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#0284C7]/20 border border-[#38BDF8]/30 text-[#38BDF8] text-xs font-mono">
            <ShieldCheck className="w-3.5 h-3.5" /> Kairós · Admissão Digital Segura
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold font-display text-white">
            Pré-Cadastro Admissional
          </h1>
        </div>

        <Card className="p-6 sm:p-8 rounded-3xl border border-[#1E2D44] bg-[#0D1524] shadow-2xl">
          {loading ? (
            <div className="py-12 text-center text-xs text-slate-400">Validando convite criptográfico...</div>
          ) : erroCarga ? (
            <div className="py-10 text-center space-y-3">
              <AlertCircle className="w-10 h-10 text-rose-400 mx-auto" />
              <div className="text-sm font-bold text-rose-300">{erroCarga}</div>
            </div>
          ) : concluido ? (
            <div className="py-10 text-center space-y-3">
              <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto" />
              <h2 className="text-xl font-extrabold text-white">Documentos Recebidos com Sucesso!</h2>
              <p className="text-xs text-slate-400 max-w-md mx-auto">
                Suas informações foram enviadas ao Departamento Pessoal. Você receberá as credenciais de acesso por e-mail assim que sua contratação for efetivada.
              </p>
            </div>
          ) : info ? (
            <form onSubmit={handleSubmit} className="space-y-5 text-xs">
              <div className="p-4 rounded-2xl bg-[#131E33] border border-[#1E2D44] flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <div className="text-sm font-extrabold text-white">{info.nome_candidato}</div>
                  <div className="text-slate-400">
                    {info.cargo} · {info.departamento} · {info.tipo_contrato} ({info.escala_tipo})
                  </div>
                </div>
                <div className="font-mono text-[11px] text-[#38BDF8]">
                  Início previsto: {info.data_inicio_prevista}
                </div>
              </div>

              {erroEnvio && (
                <div className="p-3 rounded-xl bg-rose-950/50 border border-rose-800 text-rose-300 font-semibold">
                  {erroEnvio}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">CPF *</label>
                  <input
                    required
                    type="text"
                    value={cpf}
                    onChange={(e) => setCpf(e.target.value)}
                    placeholder="Somente números"
                    className="w-full rounded-xl border border-[#1E2D44] bg-[#131E33] px-3 py-2 font-mono text-white"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Data de Nascimento</label>
                  <input
                    type="date"
                    value={dataNascimento}
                    onChange={(e) => setDataNascimento(e.target.value)}
                    className="w-full rounded-xl border border-[#1E2D44] bg-[#131E33] px-3 py-2 font-mono text-white"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Telefone / WhatsApp</label>
                  <input
                    type="text"
                    value={telefone}
                    onChange={(e) => setTelefone(e.target.value)}
                    placeholder="(11) 99999-9999"
                    className="w-full rounded-xl border border-[#1E2D44] bg-[#131E33] px-3 py-2 font-mono text-white"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">PIS / PASEP (opcional)</label>
                  <input
                    type="text"
                    value={pis}
                    onChange={(e) => setPis(e.target.value)}
                    className="w-full rounded-xl border border-[#1E2D44] bg-[#131E33] px-3 py-2 font-mono text-white"
                  />
                </div>
              </div>

              <input
                type="text"
                placeholder="Endereço residencial completo"
                value={endereco}
                onChange={(e) => setEndereco(e.target.value)}
                className="w-full rounded-xl border border-[#1E2D44] bg-[#131E33] px-3 py-2 text-white"
              />

              <input
                type="text"
                placeholder="Dados bancários para folha (Banco, Agência e Conta)"
                value={dadosBancarios}
                onChange={(e) => setDadosBancarios(e.target.value)}
                className="w-full rounded-xl border border-[#1E2D44] bg-[#131E33] px-3 py-2 text-white"
              />

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                <div className="p-3 rounded-2xl border border-dashed border-[#1E2D44] bg-[#131E33]/50 space-y-1">
                  <div className="font-semibold text-slate-200 flex items-center gap-1.5">
                    <FileUp className="w-3.5 h-3.5 text-[#38BDF8]" /> RG ou CNH (PDF/JPG/PNG)
                  </div>
                  <input
                    type="file"
                    accept=".pdf,.png,.jpg,.jpeg"
                    onChange={(e) => setDocIdentidade(e.target.files?.[0] ?? null)}
                    className="text-[11px] text-slate-400 w-full"
                  />
                </div>
                <div className="p-3 rounded-2xl border border-dashed border-[#1E2D44] bg-[#131E33]/50 space-y-1">
                  <div className="font-semibold text-slate-200 flex items-center gap-1.5">
                    <FileUp className="w-3.5 h-3.5 text-[#38BDF8]" /> Comprovante de Residência
                  </div>
                  <input
                    type="file"
                    accept=".pdf,.png,.jpg,.jpeg"
                    onChange={(e) => setComprovanteResidencia(e.target.files?.[0] ?? null)}
                    className="text-[11px] text-slate-400 w-full"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting || !cpf.trim()}
                className="w-full py-3 rounded-xl bg-[#0284C7] hover:bg-[#0369A1] text-white font-extrabold text-xs cursor-pointer transition disabled:opacity-40"
              >
                {submitting ? 'Enviando Documentos...' : 'Concluir Envio Admissional'}
              </button>
            </form>
          ) : null}
        </Card>
      </div>
    </div>
  );
};
