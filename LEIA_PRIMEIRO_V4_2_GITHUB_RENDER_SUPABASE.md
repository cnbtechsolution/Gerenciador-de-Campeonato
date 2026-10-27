# CNBTV Campeonatos V4.2 — GitHub, Render e Supabase

Esta versão adapta a V4.1 mantendo o painel de resultados, classificação, ranking automático, navegação e layout responsivo.

## Escolha do banco

- **PC / Python IDLE (F5):** sem `DATABASE_URL`, usa o SQLite local já existente em `C:\Users\SEU_USUARIO\CNBTV_Campeonatos\dados\cnb_campeonatos.db`, com backups locais diários. O ZIP não inclui seu banco de dados nem suas credenciais.
- **Render:** com `DATABASE_URL` do Supabase, usa **PostgreSQL**. Os registros e imagens são guardados no Supabase; não usa o disco efêmero do Render para essas informações.
- As duas instalações **não sincronizam automaticamente**. O script de migração copia os dados do PC para o Supabase UMA VEZ, sem apagar o SQLite.

## 1. Criar banco no Supabase

1. Entre em <https://supabase.com/dashboard> e crie um projeto.
2. Na página do projeto, escolha **Connect** e selecione **Session pooler** (porta **5432**, IPv4). A string começa com `postgresql://` e contém usuário `postgres.ID_DO_PROJETO` e o host fornecido no painel. **Copie o valor exatamente como exibido**. Substitua `[YOUR-PASSWORD]` pela senha do banco. Se a senha tiver símbolos reservados, codifique-os na URL.
3. **Não** coloque URL, senha, chaves de serviço nem token em repositório GitHub. Não é necessário criar tabelas manualmente: o aplicativo cria as tabelas ao iniciar.

## 2. Preparar repositório GitHub

1. Descompacte o ZIP. Abra a pasta `CNB_Campeonatos_V4_2_Supabase`.
2. Envie **o conteúdo dessa pasta** para a raiz de um novo repositório. Na raiz devem aparecer `app.py`, `render.yaml`, `db_backend.py`, `requirements.txt`, `assets/`, etc.
3. Evite colocar dados reais, bancos `.db`, fotos privadas, senhas e arquivos `.env` no GitHub. O `.gitignore` já exclui esses arquivos comuns.

## 3. Publicar no Render

1. No Render, escolha **New → Blueprint** e conecte o repositório GitHub com `render.yaml` na raiz. Como alternativa, escolha **New → Web Service**, `Build Command`: `pip install -r requirements.txt` e `Start Command`: `python app.py`.
2. Defina os segredos de ambiente no Render (Environment):
   - `DATABASE_URL`: URL Session pooler do projeto Supabase.
   - `CNB_ADMIN_USER`: usuário de acesso, escolhido por você.
   - `CNB_ADMIN_PASSWORD`: senha forte, **mínimo de 12 caracteres**.
   - `CNB_ONLINE`: `1`.
3. Escolha a modalidade gratuita se estiver disponível; confirme os limites e custos atuais nas plataformas antes de ativar serviços pagos.
4. Aguarde o deploy do serviço e acesse o endereço `https://...onrender.com`. O navegador pedirá nome de usuário e senha. **Use HTTPS**; a autenticação é HTTP Basic para testes restritos a uma equipe.
5. Ao abrir `https://...onrender.com/health`, receberá `{"ok":true,...}` sem divulgar dados do campeonato. Se aparecer um erro, confira os logs do Render e os segredos. O servidor falha de propósito se não tiver banco ou senha definidos.

> **ATENÇÃO:** este é um projeto inicial com **um usuário/senha compartilhados** para todo o sistema, não contas individuais. Não libere acesso público para torcedores nem armazene dados pessoais sensíveis de atletas sem implantar autenticação por usuário, autorização, política de privacidade e controles adicionais. Os links exigem senha porque dados e edição estão juntos no mesmo painel.

## 4. Opcional: importar seus campeonatos locais

**Faça backup** do banco SQLite e da pasta `uploads` do computador antes de migrar.

O script `migrar_sqlite_supabase.py` lê o banco local sem modificá-lo e importa campeonatos, equipes, jogadores, partidas, eventos de gols/cartões, visual, imagens etc. Por segurança **recusa importar** se já houver dados reais no Supabase. Se o Supabase contiver somente o campeonato exemplo vazio criado pela aplicação, o script substitui esse exemplo pelos dados locais.

No **mesmo computador** em que o SQLite está salvo:

```powershell
python migrar_sqlite_supabase.py
# primeiro apenas mostra quantos registros serão copiados
python -m pip install -r requirements.txt
$env:DATABASE_URL='COLE_AQUI_A_URL_COMPLETA_DO_SESSION_POOLER'
python migrar_sqlite_supabase.py --aplicar
```

No Prompt de Comando (CMD), use `set DATABASE_URL=...` no lugar de `$env:DATABASE_URL=...`. Se o SQLite estiver em outro local, acrescente `--banco "CAMINHO\cnb_campeonatos.db"`. Não cole suas senhas neste chat.

## 5. Continuar pelo IDLE

Abra `app.py` no IDLE e pressione **F5**. Sem as variáveis `DATABASE_URL` / `CNB_ONLINE` do Render, continua usando SQLite, com a porta 8765 e os backups da V4.1. Para usar SQLite no PC, execute uma sessão **sem** `DATABASE_URL` definida no sistema.

## Limitações importantes

- No plano gratuito do Supabase, há limites de armazenamento e conexões. Aqui as imagens são persistidas em uma tabela PostgreSQL `BYTEA`; para grande volume de fotos, uma evolução futura é Supabase Storage.
- O PostgreSQL na nuvem não é o mesmo arquivo SQLite do seu PC. O script de migração é uma cópia inicial, **não** uma sincronização bidirecional.
- Faça backups periódicos do banco no Supabase, de acordo com os recursos disponíveis no seu plano. A pasta local de backups não é usada na nuvem.
- Não há conta separada para cada usuário, controle de acesso por campeonato ou auditoria avançada; recomenda-se acrescentar antes de disponibilizar o sistema amplamente.
- Não foram testadas credenciais reais ou o deploy em sua conta. Testes locais e de lógica não substituem validação online no seu Render e Supabase.

Documentação: <https://render.com/docs/deploy-flask> (configuração de apps Python, embora este projeto use servidor HTTP próprio), <https://render.com/articles/how-to-connect-a-render-service-to-supabase-postgres>, <https://supabase.com/docs/guides/database/connecting-to-postgres>.
