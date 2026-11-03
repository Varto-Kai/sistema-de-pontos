# Tangerino Core - Sistema de Ponto Eletrônico & Gestão (Portaria MTP 671)

MVP completo e funcional desenvolvido com base na engenharia reversa das regras de negócio do **Tangerino / Sólides Ponto**, atendendo rigorosamente à **Portaria MTP nº 671/2021** (REP-P e PTRP) e à **CLT**.

---

## 🚀 Como Executar

### Opção 1: Execução com 1 Clique (Windows)
Basta dar um duplo clique no arquivo:
```cmd
run.bat
```

### Opção 2: Linha de Comando
```bash
python run.py
```
O servidor inicializará em `http://localhost:8000` e abrirá automaticamente no seu navegador padrão.

---

## 🌟 O Que Foi Construído e Implementado

### 1. Pilar 1: O Registro (Coleta dos Dados)
- **Canais Multicanal:** Suporte para App Mobile (`01`), Navegador Web (`02`) e Relógio Físico/Totem (`04`).
- **Geolocalização (GPS & Geofencing):** Validação por raio de proximidade (ex: 200m da Sede na Av. Paulista) com fallback para Home Office / Ponto Externo.
- **Biometria & Antifraude:** Reconhecimento facial integrado (simulado e webcam real com validação de match facial).
- **Modo Offline & Sincronização:** Gravação de carimbo de tempo imutável (ISO-8601) mesmo sem conexão, sincronizando na primeira oportunidade.
- **Encadeamento Criptográfico SHA-256 (Portaria 671):**
  Cada registro calcula um hash único encadeado com o hash do registro anterior, garantindo imutabilidade e impossibilidade de fraude retroativa.
- **Comprovante do Trabalhador:** Emissão imediata com NSR (Número Sequencial de Registro) e chave pública de autenticidade.

### 2. Pilar 2: O Tratamento de Ponto (Cálculo e Gestão - PTRP)
- **Tolerância Legal da CLT (Art. 58 § 1º):** Variações de até 5 minutos por batida e limite máximo de 10 minutos diários são automaticamente ajustadas.
- **Horas Extras:** Diferenciação automática entre HE 50% (dias úteis) e HE 100% (domingos e feriados).
- **Adicional Noturno & Hora Ficta (Art. 73 CLT):** Jornada entre 22:00 e 05:00 calculada com fator de conversão de 52m30s por hora cheia + 20% de adicional.
- **Banco de Horas:** Compensação automática de saldos diários positivos e negativos.
- **Painel do Gestor de Ocorrências:**
  - Identificação de batidas ímpares (esquecimentos).
  - Inclusão manual de batidas com justificativa obrigatória.
  - Lançamento de atestados médicos (abono de faltas e atrasos com registro de CID).

### 3. Pilar 3: Fechamento, Relatórios e Integração
- **Espelho de Ponto Eletrônico:** Grade mensal completa para conferência com botão de **Assinatura Eletrônica do Colaborador**.
- **Integração com a Folha de Pagamento:** Exportação consolidada de rubricas e eventos (Horas Normais, HE 50%, HE 100%, Adicional Noturno, Atrasos, Banco de Horas) pronta para ERPs (TOTVS, Senior, SAP).
- **Arquivo Fonte de Dados (AFD) Oficial da Portaria 671:**
  Geração do arquivo `.txt` contendo Registro Tipo 1 (Cabeçalho do Empregador), Registros Tipo 7 (marcações de REP-P com hash encadeado) e Registro Tipo 9 (Trailer de auditoria).

---

## 📁 Estrutura do Projeto
- `backend/`:
  - `database.py`: Estrutura SQLite com tabelas de empresas, colaboradores, marcações brutas, ajustes e espelhos.
  - `portaria671.py`: Gerador posicional oficial do arquivo AFD e cálculo de hash SHA-256 encadeado.
  - `calculation_engine.py`: Motor de regras de apuração (CLT Art. 58, 71, 73, HE 50/100, Adic. Noturno, Banco de Horas).
  - `main.py`: API FastAPI com endpoints REST e serviço estático.
  - `seed_data.py`: Popula dados de demonstração com casos de testes reais.
- `frontend/`:
  - `index.html`: Interface moderna em TailwindCSS e FontAwesome dividida nas 3 abas operacionais.
  - `app.js`: Interatividade completa, webcam, GPS, emissão de comprovantes e chamadas de API.
- `docs/`:
  - `ARQUITETURA_REGRAS_NEGOCIO.md`: Mapeamento aprofundado da engenharia reversa e conformidade legal.
