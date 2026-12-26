# CNBTV CAMPEONATOS V5.0 — entrega de desenvolvimento
Data: 25/12/2026 · Ramificação `cnbtv-v5`, baseada na V4.2 com grupos manuais. A ramificação principal permanece intacta.

## Executar no Windows / IDLE
1. Baixe o ZIP da ramificação, extraia todos os arquivos na mesma pasta.
2. Abra `app.py` no IDLE (Python 3.10+ recomendado) e pressione F5.
3. O painel abre em http://127.0.0.1:8765/admin. O portal está em http://127.0.0.1:8765/publico.
4. Banco SQLite local permanece na pasta CNBTV_Campeonatos/dados do usuário. A primeira execução com banco existente faz cópia ANTES_DA_V5_0.db. Não rode duas versões ao mesmo tempo sobre o mesmo banco.
5. Novo campeonato começa privado. Para publicar, desmarque Campeonato Privado e salve. No modo IDLE o servidor só aceita conexão no próprio computador.

## Inventário funcional
Referências públicas consultadas (não foram utilizados código ou identidade visual do concorrente):
- https://play.google.com/store/apps/details?hl=pt_BR&id=com.copafacil
- https://www.copafacil.com/resumendenoticias/about
- https://copafacil.com/privacy/terms_copafacil.html

| Área | situação |
|---|---|
| Campeonatos, equipes, atletas, comissão, árbitros, locais | cadastros da V4.2 preservados; associação nominal atleta-equipe validada |
| Modalidades, pontos corridos, grupos, fases, placares | motor anterior reaproveitado; grupos escolhidos manualmente, geração de rodada circular independente |
| Mata-mata | jogos manuais com fases nomeadas; não há avanço automático/árvore vinculada |
| Categoria | campo por competição; múltiplas categorias no mesmo campeonato ainda pendentes |
| Calendário | novos campos data, hora, local, arbitragem e rodada no formulário de partida |
| Ranking, escalação, gols e cartões | editor e cálculos anteriores reaproveitados; portal lê apenas campos selecionados |
| Suspensão | registro manual vinculado ao ID do atleta; não bloqueia escalação automaticamente |
| Portal público | lista de campeonatos publicados, fases, grupos, classificação, jogos, equipes, ranking, apoios e regulamento; campeonatos privados retornam 404 |
| Relatórios | exportação PDF paginado, XLSX, DOCX e CSV de equipes, atletas, jogos, classificação, ranking e súmula; súmula contém plantéis, eventos e assinaturas. Modelo final de súmula e carteirinhas pendentes |
| Marca | portal marinho/vermelho com reflexos; configuração anterior de marca preservada. Logotipo oficial deve ser inserido via painel de identidade |
| Comércio | nenhum plano/assinatura/pagamento implementado; menus de planos removidos |
| Sorteio | nenhuma distribuição aleatória; aguarda regra CNB TV |
| Inscrições por link, formulários públicos, mídia pública, anexos, notícias, artes sociais, interações de torcedores, moderadores e permissões individuais | pendentes; alguns cadastros existentes não são equivalentes a fluxos completos |
| API pública/HTML embutido, notificações, pesquisa regional e app nativo | pendentes |
| Atletismo | motor anterior preservado; classificação de provas ainda não integrada ao portal/exportador |

## Testes realizados
`HOME=$(mktemp -d) python -m unittest discover -s tests -v` — 2 testes de integração com SQLite temporário; incluem criação, privacidade, retorno 404, cadastro, geração sem duplicação, classificação, publicação, escape HTML, ausência de documento/telefone no portal, exportação e leitura PDF/XLSX/DOCX e CSV, autenticação simulada e bloqueio de configuração incompleta.
`python -m py_compile *.py` e `node --check assets/app.js` — compilação e sintaxe.
O teste visual via Chromium não pôde ser executado: binário do navegador indisponível. Windows/IDLE real e PostgreSQL/Supabase real ainda não testados.

## Render / Supabase: integração pendente
- Criar serviço separado a partir da branch cnbtv-v5 (blueprint render.yaml preparado; não sobrescreve serviço existente).
- Criar ou selecionar banco Supabase dedicado. Não apontar para banco de outro aplicativo. Consultar migração/backup dos dados anteriores antes de publicar.
- Definir DATABASE_URL (connection string PostgreSQL com SSL, via segredo no Render); CNB_ADMIN_USER e CNB_ADMIN_PASSWORD (mín. 12 caracteres, senha forte), CNB_ONLINE=1.
- Nunca adicionar credenciais ao GitHub ou ao JavaScript. O servidor recusa execução online sem banco e credenciais. A inicialização online usa RLS nas tabelas; validar permissões e backups reais.
- Usar health /health; validar logs, portal privado/público e acesso administrativo no domínio efetivamente retornado pelo Render. Não há URL pública confirmada nesta entrega.
- Revisar política de publicação dos nomes de atletas (especialmente menores) e consentimentos antes da estreia.
- Testar com uma competição de homologação real e revisar regras específicas CNB TV (desempate, W.O., suspensões, definição de sorteio).

### Ambiente conectado verificado
- Render: workspace My Workspace consultado. Não há serviço com o nome CNBTV Campeonatos ou CNBTV Campeonatos V5 na lista atual; os demais serviços não foram modificados.
- Supabase: único projeto listado, `cnbtech-solution`, está INACTIVE. Não foi reativado nem reutilizado, pois pertence a outro contexto. Escolher banco dedicado antes do deploy.
- YAML analisado localmente sem erro de sintaxe; CLI Render ausente, portanto validação oficial do Blueprint pendente.
