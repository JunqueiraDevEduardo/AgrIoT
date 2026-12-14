# AgrIoT v2 (app Android + servidor Flask)

Novidades face à v1 (segundo o relatório R2):
- **Simulações Térmicas e Controlo PWM em Tempo Real (PwmSim, PidSim, HistSim)**:
  - Nova simulação gráfica interativa da ventoinha por **PWM** (`PwmSim`) no ecrã PWM: gráfico em tempo real (`LineChartView`) com curva de temperatura, alvo térmico e saída PWM, métricas de RPM, temperatura de equilíbrio e taxa de variação térmica (°C/min), botões PAUSAR e REPOR.
  - Ajuste suave e sem congelamento: `PidSim`, `HistSim` e `PwmSim` agora utilizam janela deslizante contínua, permitindo que as simulações corram sem parar abruptamente aos 300 pontos.
- **Suporte Bilingue e Ecrã de Definições (Português / English)**:
  - Novo botão de definições na barra superior (Início, Login e Admin) que abre o diálogo de **Definições / Settings**.
  - Permite alternar com um toque entre **Português (🇵🇹)** e **English (🇬🇧)**, aplicando o idioma e atualizando imediatamente toda a interface, navegação e relatórios.
  - Atalho integrado para configuração do endereço do servidor Flask / Tailscale.
- **Controlo PWM Manual da Ventoinha**:
  - Nova aba **PWM** na barra inferior (banner em baixo) e atalho no Início, com monitorização em tempo real de Duty Cycle (%) e Tacómetro (RPM, GPIO13).
  - Regulação manual contínua por slider (0 a 100%) e botões de atalho (0%, 25%, 50%, 75%, 100%), permitindo regular as rotações sem ficar limitado a 100%.
  - Em **Atuadores**: interruptor **PWM on/off** e barra de regulação para ajuste imediato da velocidade da ventoinha.
  - Bloqueio automático com aviso quando o controlo PID estiver ativo.
- **Gerador de Relatórios das Estufas (Exclusivo Administrador)**:
  - Disponível na aba **Admin** para gerar relatórios detalhados sobre a **Estufa #1**, **Estufa #2**, **Estufa #3** ou **Todas as Estufas (Consolidado)**.
  - Abrange: Condições ambientais e sensores (temperatura atual/mín/máx/média, humidade ar, solo capacitivo, pressão), estado de todos os atuadores e PWM, parâmetros das malhas de controlo PID e Histerese, lista de utilizadores atribuídos, diagnóstico de hardware e alertas de desvios.
  - Suporte a pré-visualização, cópia para a área de transferência e exportação/partilha direta via Android Sharesheet.
- Nova aba **Histerese** na barra inferior, ao lado do PID, com simulação do aquecimento por histerese
  (relé liga em T < Tset − h, desliga em T ≥ Tset; sliders de Setpoint e h; PAUSAR/REPOR).
- **Atuadores**: novo cartão Histerese (on/off). Com o PID ligado a ventoinha passa a automática (e mostra duty % e RPM);
  com a histerese ligada o aquecedor passa a automático.
- **PID corrigido**: e = T − Tset, a ventoinha só atua quando T > Tset (só arrefece), fórmula do relatório (Kp, Ki·Ts·Σe, Kd·Δe/Ts).
  O setpoint é partilhado entre PID e histerese.
- Sensores: legenda BME280 (temperatura, humidade, pressão) e ADS1115 (solo capacitivo).
- Servidor: rotas /api/histerese, estado safe no arranque, parâmetros guardados na BD, relé e ventoinha nunca em simultâneo.
  Mapa de hardware (BME280 0x76, ADS1115 0x48, OLED 0x3C, PWM GPIO12, tacómetro GPIO13, relé, LED) na classe Hardware.

Abrir a app: pasta em ~/AndroidStudioProjects/AgrIoT > Android Studio > Open > jbr-21 > Sync > Run.
Contas iniciais configuradas em `raspberry/basedados.py`: `AGRIOT-SYSADMIN` (`Estufa #1, Estufa #2`), `PEDRO_PINTO` (`Estufa #1`) e `EDUARDO_JUNQUEIRA` (`Estufa #2`). Servidor: pressão longa no logótipo do login.
Servidor: cd server && pip3 install -r requirements.txt && python3 app.py
