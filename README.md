# Kairós — Sistema de Ponto Eletrônico e Gestão de RH

O **Kairós** é um sistema completo para **registro de ponto dos colaboradores** e **fechamento de horas pelo RH**. Ele calcula automaticamente horas trabalhadas, atrasos, horas extras, banco de horas e adicional noturno, além de emitir comprovantes digitais com validade legal (Portaria 671 do Ministério do Trabalho e LGPD).

---

## 1. Como iniciar o sistema (Em 2 passos)

1. Certifique-se de ter o **Python 3** instalado no seu computador.
2. Dê **dois cliques** no arquivo **`run.bat`** (na pasta principal do projeto).
   - *Na primeira vez, ele instalará os pacotes necessários automaticamente e abrirá o sistema no seu navegador no endereço:* **`http://localhost:8000`**

> **Alternativa pelo terminal (caso prefira):**
> ```bash
> pip install fastapi uvicorn pydantic pyjwt
> python run.py
> ```

---

## 2. Contas prontas para você testar

Na tela inicial de login, você pode digitar qualquer um dos acessos abaixo (ou usar os **botões de preenchimento rápido** na própria tela de login):

| Perfil | E-mail | Senha | O que este perfil faz? |
| :--- | :--- | :--- | :--- |
| **Colaborador (Horário Comercial)** | `colaborador@tangerino.com.br` | `colab123` | Bate ponto (Entrada, Almoço, Volta, Saída), vê seu saldo de horas, assina o espelho do mês e pede ajustes se esquecer de bater. |
| **Colaborador (Plantonista Noturno)** | `carlos@tangerino.com.br` | `carlos123` | Ideal para testar o aceite inicial do termo LGPD e turnos que atravessam a madrugada (19h às 07h). |
| **Gestora de RH** | `gestor@tangerino.com.br` | `gestor123` | Acompanha o painel da equipe, aprova ou recusa pedidos de ajuste/atestados dos colaboradores e fecha o mês. |
| **Administrador / Auditor** | `admin@tangerino.com.br` | `admin123` | Acesso total a todos os colaboradores, reabertura de meses fechados, auditoria de segurança e exportação de arquivos fiscais e folha. |

---

## 3. Roteiro prático: O que testar? (5 minutos)

O banco de dados foi entregue **100% limpo (zerado)** para que você mesmo crie os registros:

1. **Alterne entre Modo Claro e Modo Escuro:**
   - No canto superior direito da tela (ícone de **Sol / Lua**), clique para alternar entre o visual Claro e o Escuro.
2. **Bata o 1º Ponto do Sistema (Como Colaborador):**
   - Entre como **Colaborador** (`colaborador@tangerino.com.br` / `colab123`).
   - Vá no menu lateral **Bater Ponto**, escolha o canal (Web, App Mobile ou Totem), digite sua senha (`colab123`) e clique em **Confirmar Registro de Ponto**.
   - Veja o **Comprovante Oficial** aparecer na tela com o número do registro (**NSR #1**) e o código de segurança.
3. **Teste a Batida sem Internet (Modo Offline):**
   - Ainda em **Bater Ponto**, ative a chave **"Simular Offline"** e registre mais um ponto.
   - Repare que ele fica guardado na **Fila Offline** do aparelho. Depois, clique em **"Sincronizar Lote Offline"** para enviá-lo ao servidor.
4. **Peça a Correção de um Ponto Esquecido:**
   - Vá na aba **Apuração (PTRP)** e preencha o formulário **Solicitar Ajuste / Inclusão Manual** (por exemplo, informando que esqueceu de registrar a saída ou anexando um atestado médico).
5. **Aprove o Pedido como Gestora de RH:**
   - Clique em **Sair** (no rodapé do menu esquerdo) e entre como **Gestora** (`gestor@tangerino.com.br` / `gestor123`).
   - No painel **Visão do Gestor**, veja o pedido pendente na tabela e clique em **Aprovar** ou **Recusar**.
6. **Feche o Mês e Baixe os Relatórios (Espelho & Folha):**
   - Vá na aba **Espelho & Fiscal**:
     - Clique em **Executar Auditoria Criptográfica** para o sistema checar se nenhum ponto foi adulterado.
     - Clique em **Fechar Competência** para travar o mês.
     - Teste os botões de download do **AFD**, **AEJ** (arquivos para fiscalização do Ministério do Trabalho) e **Exportar Folha (JSON)**.

---

## 4. Quer apagar tudo e começar os testes do zero?

Se quiser limpar todas as batidas e testes que você fez e voltar o sistema ao estado original de fábrica, basta abrir o terminal na pasta do projeto e rodar:

```bash
python reset_ambiente.py
```

Todos os pontos, ajustes e fechamentos serão apagados instantaneamente, mantendo apenas os usuários de login prontos para um novo teste.
