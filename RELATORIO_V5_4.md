# CNBTV Campeonatos V5.4 — Mesa de jogo

## Alterações
- Clique direto no placar da classificação abre o editor.
- Elencos completos, com números editáveis, relação de atletas, seleção em lote, titularidade e ordenação.
- Botões por atleta para gol, cartão amarelo/vermelho, falta, substituição e gol contra; totais de ocorrências.
- Placar manual (gols sem autor), cronômetro com períodos, ajuste de minutos, iniciar/pausar e zerar.
- Substituições por equipe; histórico filtrável, remoção de gol/cartão/falta e identificação de autor de gol manual.
- PDF da súmula direto no editor; visualização, DOCX e XLSX no menu. Os modelos neutros da V5.3 são preservados, com os atletas efetivamente relacionados e as faltas registradas.
- Identidade visual autoral CNB TV (azul-marinho, vermelho, reflexos), interface adaptável e tela cheia.
- Partidas encerradas/não realizadas precisam ser reabertas para alterações. Relação inicial preserva a lista legada; desmarcar atleta com ocorrência/substituição é bloqueado para evitar inconsistência.
- Sem sorteio automático novo, planos comerciais ou intervenções na base de dados real. O critério regional permanece para definição futura.

## Verificação
- Validação sintática dos módulos Python e JavaScript.
- Testes automatizados locais com SQLite: suíte existente de V5/V5.1–5.3 e novo fluxo V5.4 com 12 atletas por equipe, relação, titularidade, cronômetro, gols/cartões/faltas, gol contra, substituição, reabertura, proteção contra alteração em jogo encerrado, PDF e integridade do placar.
- Teste em Chromium local: classificação → placar → mesa de jogo, 24 linhas, controles de titularidade, gol, falta, exclusão/relação, estado persistido e responsividade em 1366×900 e 390×844.

## Escopo e pendências
A referência externa (link fornecido) permitiu conferir a classificação e a partida públicas; os controles administrativos foram identificados no print fornecido. Não houve acesso autenticado à administração de terceiros nem validação dos menus não mostrados.
A versão utiliza código e identidade próprios, sem copiar a interface do concorrente.
O teste foi local; a conexão real com Render/Supabase e critérios regionais de sorteio, horários e mando de campo ainda devem ser validados/definidos. Substituições seguem o comportamento anterior (sem reentrada de atleta já substituído); regras específicas de modalidades poderão ser ajustadas.
Para executar: instalar dependências com INSTALAR_DEPENDENCIAS.bat e iniciar app.py no IDLE (F5) ou com python app.py.
