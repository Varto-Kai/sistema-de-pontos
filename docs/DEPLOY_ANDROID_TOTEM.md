# Deploy do Totem Kairós no Android (Capacitor Kiosk)

Guia operacional para gerar o build do aplicativo Android do Totem Kairós, instalar via ADB no tablet dedicado e realizar o provisionamento inicial de endpoint e manutenção.

## Pré-requisitos

- **Node.js** 20+ e **npm** instalados.
- **Java JDK 17** (ou 21 compatível com o Gradle Wrapper do projeto Android).
- **Android SDK** com `platform-tools` (`adb`) disponível no `PATH`.
- Tablet Android com **Depuração USB (USB Debugging)** habilitada nas Opções do Desenvolvedor.

## 1. Sincronizar o bundle Web com o projeto Android

A partir da pasta `frontend/`, execute o build da aplicação React/Vite e sincronize os assets e plugins com o Capacitor Android:

```powershell
cd frontend
npm.cmd run android:sync
```

> Este comando executa `npm run build && npx cap sync android`, atualizando `frontend/android/app/src/main/assets/public`.

## 2. Gerar o APK de Debug

Ainda dentro de `frontend/`, gere o APK de debug usando o Gradle Wrapper do Android:

```powershell
npm.cmd run android:apk
```

Ou diretamente pelo wrapper:

```powershell
frontend\android\gradlew.bat assembleDebug
```

O APK gerado estará em:

```text
frontend/android/app/build/outputs/apk/debug/app-debug.apk
```

## 3. Instalar no Tablet via ADB

Conecte o tablet via USB (ou ADB sobre TCP/IP), verifique se o dispositivo está autorizado e instale o APK:

```powershell
adb devices
adb install -r frontend/android/app/build/outputs/apk/debug/app-debug.apk
```

## 4. Configuração Inicial do Endpoint (`apiUrl`)

Na primeira execução em runtime nativo Capacitor (`isNativeCapacitorRuntime()`), caso não exista nenhuma URL configurada em `localStorage` (`kairos_totem_api_url`) nem `VITE_API_BASE_URL` definido no build:

1. O modal **Configurar Servidor da API** será exibido automaticamente.
2. Informe a **URL Base da API (`apiUrl`)** do servidor Kairós na rede local ou corporativa (ex.: `http://192.168.1.100:8000`).
3. Clique em **Testar Conexão** para validar o `/api/health` e verificar a latência.
4. Clique em **Salvar Endpoint**. A URL ficará persistida no dispositivo.

## 5. Modo de Manutenção (Gesto de 5 Toques e PIN Padrão)

Para acessar o painel administrativo de manutenção do Totem sem expor controles aos colaboradores:

1. Realize **5 toques rápidos** (dentro de uma janela de 3 segundos) na **área discreta do cabeçalho/relógio** do Totem.
2. Será aberto o modal **Acesso Administrativo**.
3. Informe o **PIN de manutenção**:
   - **PIN padrão:** `6710` (Portaria MTP nº 671).
   - O PIN pode ser sobrescrito via variável de ambiente `VITE_TOTEM_ADMIN_PIN` ou pela chave `kairos_totem_admin_pin` no `localStorage`.
4. No painel **Manutenção do Kiosk**, é possível:
   - Visualizar telemetria do terminal (Endpoint da API, Status de Rede, Fila Offline Pendente e Nível de Bateria).
   - **Testar Conexão** com o servidor.
   - **Editar Endpoint** (`apiUrl`).
   - **Forçar Sync Offline** da fila local pendente.
   - Acessar **Pareamento da Estação** ou **Desparear / Resetar Totem**.
