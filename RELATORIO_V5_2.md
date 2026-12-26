# CNBTV Campeonatos V5.2 — revisão de documentos (teste)
Base preservada: cnbtv-v51. Não altera as regras de sorteio, chaves, horários, mando, cadastro ou portal.
- Central > Documentos: súmula por partida e carteirinhas por atleta ou coletivas. Visualização/impressão pelo navegador e exportação PDF, DOCX, XLSX, CSV.
- DOCX editável (tabelas e texto nativos); súmula em A4 paisagem, páginas de elenco e arbitragem/ocorrências, com campos adicionais e assinaturas. Carteirinhas ~85,6 × 54 mm, foto e logo cadastradas quando disponíveis.
- Excel separado em planilhas de partida, elenco, ocorrências e arbitragem; credenciais como tabela de dados. CSV de campos e seções. Não confundir Excel com um layout de impressão de cartões.
- Dados obtidos do banco em cada exportação; dados de contato privados não são incluídos.
- Versão de teste: execute INSTALAR_DEPENDENCIAS.bat, depois abra app.py no IDLE e pressione F5. Use http://127.0.0.1:8765 se for a porta informada no terminal (a porta pode variar).
- Exportações testadas com SQLite e dados fictícios, leitura PDF/DOCX/XLSX/CSV e regressões da V5.1.
- Pendentes: aprovação visual; teste no Windows/Word e homologação de Render/Supabase com configuração real; integração do consumidor Broadcast Studio/OBS; definição do critério regional de sorteio. Sem deploy e sem planos comerciais.
