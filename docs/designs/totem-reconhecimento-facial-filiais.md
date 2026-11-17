# Especificação Técnica & Design: Frota de Totens com Reconhecimento Facial e Gestão Multi-Filiais

**Status:** APROVADO EM DESIGN / PRONTO PARA IMPLEMENTAÇÃO  
**Data:** 2026-11-17  
**Autores:** Victor Lacerda (@Varto-Kai) & Antigravity  
**Referência Normativa:** Portaria MTP nº 671/2021 (Art. 74 a 85), CLT e LGPD (Lei nº 13.709/2018, Art. 11)  
**ADR Vinculado:** [ADR-007: Totem de Autoatendimento com Biometria Facial Server-Side e Fallback](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema de Pontos/docs/adr/ADR-007-totem-biometria-facial-server-side.md)  
**Glossário:** [GLOSSARY.md](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema de Pontos/GLOSSARY.md)

---

## 1. Visão Geral do Produto & Contexto do DP

Para eliminar filas nas portarias e desobrigar os colaboradores de realizarem logins individuais no início de cada jornada, o sistema Kairós incorpora o modo **Totem de Autoatendimento (REP-P coletivo)** operando em tablets instalados nas entradas de matriz e filiais.

### Fluxo Operacional Primário (*Touchless Flow*):
```mermaid
sequenceDiagram
    autonumber
    actor C as Colaborador
    participant T as Tablet (/totem)
    participant B as Backend API
    participant M as BiometriaFacialPort
    participant DB as Event Store & Read Models

    C->>T: Posiciona-se em frente ao visor
    T->>T: Detecta face centralizada e valida Liveness
    T->>B: POST /api/totem/reconhecer-e-registrar (Frame + X-Totem-Token)
    B->>M: Extrai vetor facial (128D/512D)
    M->>DB: Busca por distância cosseno contra base ativa global
    DB-->>M: Match encontrado: Lucas Silva (Score: 97.4%)
    B->>DB: Grava Marcação REP-P (NSR sequencial + SHA-256 + Coletor '05')
    B-->>T: 200 OK (Nome: Lucas Silva, Horário: 08:02, NSR: 1042)
    T->>T: Exibe feedback visual por 3s com áudio discreto
    T->>T: Aplica cooldown de 60s para Lucas e reseta visor para o próximo
```

---

## 2. Pilares Arquiteturais e Decisões de Engenharia

### 2.1. Gestão da Frota de Totens e Multi-Filiais
- **Identidade de Estação:** Cada tablet possui uma credencial de dispositivo persistente (`X-Totem-Token`), dispensando login de usuário no tablet.
- **Herança de Localidade:** O ponto registrado no totem herda compulsoriamente o CNPJ e coordenadas (`lat_sede`, `lng_sede`) da filial física onde o totem está instalado.
- **Mobilidade Interfiliais:** Um colaborador alocado originalmente na Filial Campinas pode bater ponto em um totem da Matriz São Paulo ou Filial Joinville sem qualquer intervenção administrativa prévia.
- **Telemetria / Heartbeat:** Cada totem emite um ping leve a cada 60s informando status, carga de bateria e conectividade. O painel do DP (`/admin/totens`) sinaliza em vermelho totens sem comunicação há mais de 5 minutos.

### 2.2. Reconhecimento Facial Server-Side & Privacidade LGPD
- **Minimização (Privacy by Design):** Nenhum vetor ou foto de colaboradores é armazenado no navegador/storage local do tablet. O tablet apenas enquadra o rosto e envia o frame para processamento seguro no backend.
- **Armazenamento Seguro de Vetores:** O banco de dados armazena os vetores numéricos de embeddings em tabela isolada (`colaboradores_biometria_facial`), protegida por controle de acesso e auditoria LGPD.
- **Detecção de Prova de Vida (*Liveness*):** Análise de micro-movimento/textura de pele para impedir tentativas de fraude com fotos impressas ou telas de smartphones (*anti-spoofing*).
- **Isolamento de Face Principal:** Em filas com pessoas atrás, o algoritmo isola a face de maior área e proximidade no centro do visor oval, ignorando pessoas ao fundo.

### 2.3. Cláusula Pétrea da Portaria MTP nº 671/2021 (Coleta Livre sem Bloqueio)
- **Fallback Incondicional por PIN:** Se a biometria falhar em 2 tentativas ou o colaborador preferir digitar, a interface oferece imediatamente o teclado numérico virtual:
  - Entrada: Matrícula ou CPF + **PIN de Ponto** (4 a 6 dígitos numéricos).
  - Foto capturada no ato é anexada ao registro com a flag de auditoria `BIOMETRIA_FALLBACK_PIN`.
  - **Sempre HTTP 200:** O trabalhador nunca é impedido ou barrado de registrar sua jornada.
- **Comprovante de Registro de Ponto:** Para não expor dados de colaboradores anteriores na fila pública da portaria, a tela do totem exibe apenas o primeiro nome e horário oficial por 3 segundos. O comprovante fiscal digital completo com NSR e hash SHA-256 é entregue na conta individual do colaborador.

### 2.4. Modo de Contingência Offline do Totem
- Se a rede Wi-Fi da filial cair durante o pico de entrada:
  1. O tablet detecta queda de conectividade e altera visualmente o estado para **Modo Contingência Offline**.
  2. O totem solicita Matrícula/CPF + PIN numérico, captura a foto da presença e assina localmente o registro com o par de chaves da estação Totem.
  3. A marcação fica enfileirada no IndexedDB seguro do tablet.
  4. Assim que a internet restabelece, a fila é descarregada no backend via `POST /api/totem/sincronizar`.

---

## 3. Modelo de Dados

### 3.1. Tabela `totens` (Estações de Autoatendimento)
```sql
CREATE TABLE IF NOT EXISTS totens (
    id SERIAL PRIMARY KEY,
    empresa_id INTEGER NOT NULL REFERENCES empresas(id),
    identificador_dispositivo VARCHAR(64) NOT NULL UNIQUE, -- UUID persistente no tablet
    token_hash VARCHAR(128) NOT NULL,                      -- Hash SHA-256 do token de acesso
    nome VARCHAR(100) NOT NULL,                            -- Ex: "Totem Recepção Principal"
    local_instalacao VARCHAR(150),                         -- Ex: "Térreo - Entrada de Funcionários"
    ativo BOOLEAN DEFAULT TRUE,
    ultimo_ping_at TIMESTAMP WITH TIME ZONE,
    ip_origem VARCHAR(45),
    bateria_nivel INTEGER,
    versao_app VARCHAR(20),
    criado_em TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    criado_por_usuario_id INTEGER REFERENCES usuarios(id)
);
```

### 3.2. Tabela `colaboradores_biometria_facial` (Embeddings & Consentimento)
```sql
CREATE TABLE IF NOT EXISTS colaboradores_biometria_facial (
    id SERIAL PRIMARY KEY,
    colaborador_id INTEGER NOT NULL UNIQUE REFERENCES colaboradores(id),
    embedding_vetor JSONB NOT NULL,                        -- Array de floats (128 ou 512 dimensões)
    foto_referencia_base64 TEXT,                           -- Foto oficial aprovada pelo DP/Colaborador
    score_qualidade_cadastro FLOAT DEFAULT 1.0,
    termo_consentimento_lgpd_id INTEGER REFERENCES termos_consentimento_lgpd(id),
    atualizado_em TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    atualizado_por_usuario_id INTEGER REFERENCES usuarios(id)
);
```

### 3.3. Adições na Tabela `colaboradores`
- `pin_ponto_hash VARCHAR(128)`: Hash bcrypt do PIN numérico de contingência (4 a 6 dígitos).

---

## 4. Endpoints da API

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| `POST` | `/api/totem/parear` | JWT Admin/DP | Gera o token da estação e pareia o tablet à filial |
| `POST` | `/api/totem/heartbeat` | `X-Totem-Token` | Ping a cada 60s atualizando status e telemetria |
| `POST` | `/api/totem/reconhecer-e-registrar` | `X-Totem-Token` | Recebe frame, faz matching, valida liveness e registra ponto |
| `POST` | `/api/totem/fallback-pin` | `X-Totem-Token` | Registro contingencial por Matrícula/CPF + PIN com foto |
| `POST` | `/api/totem/sincronizar` | `X-Totem-Token` | Sincroniza batidas offline acumuladas durante queda de Wi-Fi |
| `GET`  | `/api/admin/totens` | JWT Admin/DP | Lista a frota de totens com status online/offline |
| `POST` | `/api/colaboradores/{id}/biometria` | JWT Admin/DP ou Próprio Colaborador | Cadastra a foto de referência e gera os embeddings |
| `POST` | `/api/colaboradores/{id}/pin` | JWT Admin/DP ou Próprio Colaborador | Define ou altera o PIN de ponto |

---

## 5. Arquitetura de Portas & Adapters (Clean Architecture)

```python
# backend/core/ports.py

class BiometriaFacialPort(ABC):
    @abstractmethod
    def extrair_embedding(self, foto_base64: str) -> List[float]:
        """Extrai vetor numérico normalizado da face a partir da imagem."""
        pass

    @abstractmethod
    def calcular_similaridade(self, vetor_a: List[float], vetor_b: List[float]) -> float:
        """Calcula similaridade cosseno entre 0.0 e 1.0."""
        pass

    @abstractmethod
    def validar_liveness(self, foto_base64: str) -> Tuple[bool, float, str]:
        """Verifica se a captura corresponde a pessoa viva (anti-spoofing)."""
        pass
```

Implementações:
- `LocalOnnxBiometriaAdapter`: Implementação de alta velocidade para ambiente de produção usando modelos leves de extração facial.
- `MockBiometriaAdapter`: Adapter determinístico com rostos sintéticos para execução instantânea da suíte de testes em CI/CD sem requisitos de GPU.

---

## 6. Frontend: Interface Kiosk (`/totem`)

- **Paleta Visual:** Deep Oceanic Cyan (`#0A101D`, `#0D1524`, Nordic Cyan `#0EA5E9`).
- **Relógio Atômico:** Sincronizado via NTP.br, com segundos contínuos e data completa em destaque.
- **Visor Oval da Câmera:**
  - Borda animada: Cinza (Aguardando colaborador) → Ciano pulsante (Identificando) → Verde esmeralda (Confirmado) → Vermelho suave (Fallback).
- **Sem Menus ou Navegações:** Tela cheia imersiva; saída protegida por senha master do DP.
- **Teclado Numérico (*Dial Pad*):** Teclas amplas e responsivas para digitação rápida do PIN no tablet touch.
