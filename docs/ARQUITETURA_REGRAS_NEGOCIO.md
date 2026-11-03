# Engenharia Reversa de Regra de Negócio e Arquitetura do Sistema de Ponto (Tangerino / Sólides Ponto / Portaria 671)

Este documento detalha as regras de negócio, a arquitetura de backend e as normas regulamentares (CLT e Portaria MTP nº 671/2021) que regem o funcionamento de plataformas de controle de ponto eletrônico corporativo como o **Tangerino (Sólides DP)**.

---

## 1. Visão Geral da Arquitetura e Classificação Legal

A partir da **Portaria MTP nº 671/2021**, os sistemas de registro eletrônico de ponto foram unificados e classificados em três categorias:

| Categoria | Definição | Exemplo |
| :--- | :--- | :--- |
| **REP-C** | Registrador Convencional físico homologado pelo Inmetro com bobina de papel e certificado físico. | Relógios de ponto de parede com biometria/crachá. |
| **REP-A** | Registrador Alternativo autorizado por Acordo ou Convenção Coletiva de Trabalho (ACT/CCT). | Soluções customizadas acordadas com sindicato. |
| **REP-P** | Registrador por Programa (software executado em nuvem, apps mobile, web e totens) com certificado de registro no INPI. | **Tangerino**, Sólides, Pontomais. |
| **PTRP** | Programa de Tratamento de Registro de Ponto: software responsável pelos cálculos, ocorrências e espelho. | Motor de regras e apuração em nuvem do Tangerino. |

---

## 2. Os Três Pilares de Funcionamento

```mermaid
flowchart TD
    subgraph Pilar1["1. O Registro (Coleta Multicanal)"]
        A[Colaborador] -->|Mobile / Web / REP| B[Validações Antifraude: GPS + Facial]
        B -->|Online ou Offline Fila| C[Geração de NSR + Timestamp Imutável]
        C --> D[Cálculo Hash SHA-256 Encadeado Portaria 671]
        D --> E[Emissão Comprovante do Trabalhador]
    end

    subgraph Pilar2["2. O Tratamento de Ponto (PTRP)"]
        E --> F[Coleta de Batidas Brutas]
        F --> G{Motor de Apuração}
        G --> H[Aplicação CLT Art. 58 Tolerância 10 min]
        G --> I[Cálculo HE 50% e 100%]
        G --> J[Adicional Noturno + Hora Ficta 52m30s]
        G --> K[Atrasos, Faltas e Banco de Horas]
        L[Gestor / RH] -->|Justificativas / Atestados| G
    end

    subgraph Pilar3["3. Fechamento e Integração"]
        G --> M[Espelho de Ponto Mensal]
        M --> N[Assinatura Eletrônica do Colaborador]
        M --> O[Exportação para Folha de Pagamento]
        F --> P[Exportação AFD e AEJ Portaria 671]
    end
```

---

## 3. Pilar 1: O Registro (Coleta dos Dados)

### 3.1 Canais de Entrada
1. **Aplicativo Mobile (Android/iOS) - Código Coletor `01`**:
   - Ideal para home office e equipes externas.
   - Captura a posição exata por GPS com raio de acurácia em metros.
   - Reconhecimento facial e teste de vivacidade (*liveness detection*).
2. **Navegador Web / Desktop - Códigos `02` e `03`**:
   - Registrado via navegador corporativo autenticado por sessão segura (JWT/SSO).
3. **Relógio Físico / Totem Compartilhado - Códigos `04` e `05`**:
   - Dispositivos na sede da empresa para uso compartilhado via PIN, QR Code ou Biometria.

### 3.2 Geofencing (Cerca Eletrônica)
- A empresa cadastra as coordenadas de suas unidades (`lat_sede`, `lng_sede`) e um raio de tolerância (ex: 200m).
- Pela fórmula de **Haversine**, o backend calcula a distância exata da batida. Caso o colaborador esteja fora do raio, a marcação é permitida, mas sinalizada como "Ponto Externo/Home Office".

### 3.3 Encadeamento Criptográfico Imutável (Blockchain do AFD Portaria 671)
Para garantir que nenhuma marcação seja adulterada, apagada ou retroativa, a Portaria 671 exige que cada Registro do Tipo 7 contenha um **Hash SHA-256** calculado recursivamente:

$$\text{Hash}_i = \text{SHA-256}(\text{NSR}_i + \text{"7"} + \text{DH\_Marcacao} + \text{CPF} + \text{DH\_Gravacao} + \text{Coletor} + \text{Conexao} + \text{Hash}_{i-1})$$

- O primeiro registro do sistema utiliza um hash de gênese de 64 zeros (`000...000`).
- Qualquer tentativa de alterar um registro pretérito quebra a cadeia de validação de todos os registros subsequentes.

---

## 4. Pilar 2: O Tratamento de Ponto (Cálculo e Gestão - PTRP)

### 4.1 Tolerância Legal (CLT Art. 58, § 1º)
- Variações de até **5 minutos** em cada batida individual, observado o limite máximo diário de **10 minutos** no somatório do dia, **não são descontadas nem pagas como horas extras**.
- **Regra de Borda:** Se o colaborador acumular 11 minutos de atraso ou 12 minutos de extra, o sistema computa o **tempo integral** (11 ou 12 minutos), e não apenas o excedente a 10.

### 4.2 Horas Extras
- **HE 50%:** Realizadas em dias úteis que excedam a jornada diária cadastrada (ex: 8 horas diárias).
- **HE 100%:** Horas executadas em dias de descanso semanal remunerado (domingos) ou feriados nacionais/municipais.

### 4.3 Adicional Noturno e Hora Ficta Noturna (CLT Art. 73)
- **Horário Noturno Urbano:** Trabalho realizado entre **22:00 e 05:00**.
- **Hora Ficta Noturna (§ 1º):** Cada hora de trabalho noturno é computada como sendo de **52 minutos e 30 segundos** (ou 52,5 minutos decimais).
- **Fator Multiplicador:** 
  $$\text{Fator} = \frac{60}{52.5} \approx 1.142857$$
  Assim, trabalhar 7 horas reais de relógio entre 22h e 05h equivale a cumprir **8 horas contratuais**.
- **Acréscimo Financeiro:** No mínimo **20%** sobre o valor da hora diurna normal.

### 4.4 Banco de Horas
- Saldo positivo diário alimenta o crédito do banco.
- Saldo negativo diário (atrasos ou saídas antecipadas) debita do banco de horas.
- Caso o banco não esteja ativado no contrato, as horas positivas geram eventos de Horas Extras e as negativas geram descontos na folha.

### 4.5 Gestão de Inconsistências pelo Gestor
- **Marcação Ímpar:** Ocorre quando o colaborador bateu a entrada matutina e o retorno do almoço, mas esqueceu a saída. O sistema sinaliza a inconsistência e bloqueia o cálculo até o gestor ou colaborador inserir a batida esquecida.
- **Atestados Médicos (CLT Art. 473):** Permite anexar o atestado, selecionar o CID e abonar a ausência integral ou parcial do colaborador.

---

## 5. Pilar 3: Fechamento, Relatórios e Integração

### 5.1 Espelho de Ponto Eletrônico
- Relatório mensal consolidado (conforme Anexo VI da Portaria 671).
- Contém a totalidade das marcações originais brutas, as marcações tratadas, as ocorrências, o saldo do banco de horas e o campo para **Assinatura Eletrônica do Colaborador**.

### 5.2 Arquivo Fonte de Dados (AFD)
- Formato posicional padronizado pelo MTE:
  - **Registro 1:** Cabeçalho do Empregador (CNPJ, Razão Social, Período, Código REP-P).
  - **Registro 7:** Linhas de marcação com NSR, Data/Hora ISO-8601, CPF, Coletor e Hash SHA-256.
  - **Registro 9:** Trailer de integridade com total de marcações e último hash.

### 5.3 Integração com a Folha de Pagamento
- Exportação de eventos/rubricas no formato JSON/CSV para os principais ERPs (TOTVS Protheus/RM, Senior Rubi, SAP SuccessFactors, ADP):
  - Rubrica 001: Horas Normais
  - Rubrica 050: Horas Extras 50%
  - Rubrica 100: Horas Extras 100%
  - Rubrica 200: Adicional Noturno
  - Rubrica 301: Desconto de Atrasos / Saídas
  - Rubrica 302: Desconto de Falta Integral
  - Rubrica 400: Saldo de Banco de Horas
