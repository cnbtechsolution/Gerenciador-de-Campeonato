# CNBTV CAMPEONATOS V5.1 — homologação local
Desenvolvimento em 25/12/2026. Base: `cnbtv-v5` (V5.0). Código próprio; a V4.2 (main) e a V5.0 não serão sobrescritas. A branch desta atualização será `cnbtv-v51`.

## Executar
1. Baixe o ZIP da branch, extraia todos os arquivos para uma pasta.
2. Abra `app.py` no Python IDLE e pressione F5. Painel: http://127.0.0.1:8765/admin; central: http://127.0.0.1:8765/central; portal: http://127.0.0.1:8765/publico.
3. Para PDF elaborado e PNG de resultado, execute `INSTALAR_DEPENDENCIAS.bat` uma vez (ou `python -m pip install -r requirements.txt`). Sem as bibliotecas opcionais, o programa e a impressão HTML continuam disponíveis. O Render instala as dependências durante o build.
4. Os dados SQLite existentes são mantidos no diretório do usuário CNBTV_Campeonatos/dados. A primeira abertura cria ANTES_DA_V5_1.db se houver banco anterior. Não utilize duas versões simultaneamente com o mesmo banco.
5. Acesse a Central CNB TV dentro de cada competição. Notas e placares são geridos no painel anterior integrado. O navegador local é aberto automaticamente.

## Referências públicas funcionais (não reproduzimos o design da Copa Fácil)
- https://play.google.com/store/apps/details?hl=pt_BR&id=com.copafacil — cadastros, formulários, fases, relatórios, rankings, mídia e divulgação.
- https://copafacil.com/sintraelecol — divulgação de súmulas, ranking, estatísticas, formulários e conteúdo.
- https://fmfutsal.org.br/wp-content/uploads/2021/03/Livro-Nacional-de-Regras-de-Futsal-2021.pdf#page=113 — campos operacionais de identificação, elenco, arbitragem, disciplina, horários e assinaturas. O modelo CNB é layout original, não formulário oficial da federação.

## Entrega e limites
| Área | Entrega / limite |
|---|---|
| Identidade CNB | Fundo marinho, vermelho, efeitos de vidro e luz, navegação compacta e responsiva no painel antigo e na Central. Logotipo oficial mantém upload já existente; não foi encontrado PNG original inequivocamente identificado para embutir. |
| Categorias | Campeonato principal com categorias vinculadas; cada uma possui cadastro, tabela, publicação e inscrições independentes. |
| Inscrições | Link revogável, prazo, equipes e atletas, consentimento, fila e aprovação/rejeição com criação de cadastro; contato não é público. |
| Chaveamento | Cadastro explícito de confronto (equipe ou vencedor de partida), avanço confirmado ou automático quando ativado pelo operador, desempate informado pela CNB, sem horários, mando ou sorteio automático. Alteração de resultado requer conferir confrontos seguintes. |
| Disciplina | Limites configuráveis, cálculo por cartões registrados em partidas encerradas, opção de gerar suspensão automaticamente e confirmação de cumprimento por partida; sem bloqueio de escalação automático, correções exigem revisão. |
| Arbitragem | Escala de árbitros, anotador, cronometrista e delegado, anexada aos dados da partida. |
| Súmula | PDF original A4 paisagem com dados, elencos, cartões, gols, arbitragem, ocorrência, horários, faltas, parcial, observações e assinaturas; contém campos para preenchimento, não assinatura digital certificada. HTML imprimível e exportadores PDF/XLSX/DOCX/CSV anteriores. |
| Credenciais | PDF no formato 85,6x54 mm, individual ou 8 por A4; foto cadastrada, nome, equipe, categoria, camisa, posição, identificação e validade. HTML imprimível. Não expõe documento civil ou nascimento e não é credencial federativa. |
| Portal | Categorias relacionadas, tabelas, jogos, ranking, resultados por prova de atletismo, conteúdo, patrocinadores e regulamento; dados pessoais de contato não publicados. |
| Conteúdo | Notícias, imagem/PDF enviado (até 3 MB), links de vídeo e mídia, publicar/ocultar, edição. Não hospedamos vídeos grandes. |
| Comunidade | Seguir/deixar de seguir, enquete com um voto por identificador de navegador, moderação de comentários. Identificação por navegador não é antifraude eleitoral nem conta autenticada; notificações push e chat privado não implementados. |
| Artes | PNG quadrado 1080×1080 de resultado final. |
| Acessos | Usuário principal configurado no Render; usuários individuais editor e consulta, senhas com hash PBKDF2 e salt, desativação, bloqueio de alterações ao perfil consulta. Local loopback sem senha. Não são permissões por campeonato. |
| Backup | ZIP SQLite e uploads por administrador; restauração manual com cópia de segurança e servidor desligado. Supabase exige política própria de backup e teste. |
| Broadcast Studio | Contrato JSON versionado de campeonato, jogos, placares, elencos e eventos, sem contatos/documentos; botão de exportar. App Broadcast Studio não foi modificado: receptor e sincronização online ainda precisam ser implementados/testados. |
| Comércio | Sem planos e cobranças. |
| Sorteio | Geração da rodada antiga fora da interface (API legada mantida para compatibilidade). Critério CNB, horários, distribuição de jogos e mandos serão definidos pelo Natan. |

## Validação
- `python -m unittest discover -s tests -v` — 3 testes de integração, com múltiplas operações: SQLite isolado, privacidade, geração anterior sem duplicações, categoria, link, aprovação, chaveamento e desempates, suspensão e baixa, upload/publicação/ocultação, moderação, enquete, exportadores PDF/XLSX/DOCX/CSV, novo PDF, PNG, snapshot, backup e autenticação online simulada com perfis.
- `python -m py_compile *.py`; `node --check assets/app.js`; `node --check assets/ops.js`.
- Chromium em ambiente Linux: criação do campeonato, navegação do painel e Central, abrir inscrições, envio de equipe, aprovação, responsividade de formulário em 390 px, sem erros JS no percurso verificado. PDFs de súmula e carteirinha renderizados e inspecionados visualmente; arte PNG testada.
- Ainda não homologado no IDLE/Windows real, em multiusuário real, PostgreSQL/Supabase real, nem Render em produção. Não confundir testes locais com publicação online.

## Integração
- Render: criar serviço separado usando branch cnbtv-v51; blueprint na raiz. Health /health. Configuração exige CNB_ONLINE=1, DATABASE_URL e credenciais de administrador principal (CNB_ADMIN_USER e CNB_ADMIN_PASSWORD, senha longa).
- Supabase: utilizar banco dedicado, não reutilizar automaticamente projeto cnbtech-solution anteriormente consultado como INACTIVE. Não guardar credenciais no GitHub. Schema cria tabelas adicionais com RLS; conferir permissões e segurança em banco real.
- Antes de publicar: testar dados migrados e cópia de segurança, consentimento de participantes (inclusive nomes/fotos de menores), regras específicas, validação visual com logo original, configurar domínio/HTTPS e validar receptor Broadcast. Nenhum URL público Render confirmado.
