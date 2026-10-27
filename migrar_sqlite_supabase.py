"""Migrar cópia dos dados locais ao Supabase SEM alterar o banco SQLite.

Use --aplicar após revisar o resumo da simulação. Exige DATABASE_URL no ambiente.
Rode no seu computador, onde fica ~/CNBTV_Campeonatos/dados/cnb_campeonatos.db.
"""
import argparse
import json
import mimetypes
import os
import re
import sqlite3
from pathlib import Path

from db_backend import PgConnection, init_postgres

DEFAULT_DB = Path.home() / 'CNBTV_Campeonatos' / 'dados' / 'cnb_campeonatos.db'
TABLES = ('campeonatos', 'site_config', 'registros', 'partida_editor_v38')


def exists(c, name):
    return c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def run():
    ap = argparse.ArgumentParser(description='Copia os dados locais para o Supabase.')
    ap.add_argument('--banco', type=Path, default=DEFAULT_DB, help='Localização de cnb_campeonatos.db')
    ap.add_argument('--aplicar', action='store_true', help='Gravar no Supabase após validar')
    args = ap.parse_args()
    if not args.banco.is_file():
        raise SystemExit('Banco SQLite não encontrado: ' + str(args.banco))
    source = sqlite3.connect(f'file:{args.banco.resolve().as_posix()}?mode=ro', uri=True)
    source.row_factory = sqlite3.Row
    tables = {name: [dict(r) for r in source.execute('SELECT * FROM '+name)] if exists(source,name) else []
              for name in TABLES}
    uploads = args.banco.parent / 'uploads'
    images = [p for p in uploads.iterdir() if p.is_file() and re.fullmatch(r'[a-f0-9]{32}\.(?:png|jpg|webp)',p.name)] if uploads.is_dir() else []
    print('ORIGEM:', args.banco)
    for table, records in tables.items():
        print(' ', table, ':', len(records), 'registro(s)')
    print('  imagens:', len(images))
    if not args.aplicar:
        print('\nSIMULAÇÃO: nenhum dado foi gravado. Para migrar, repita usando --aplicar.')
        return
    url = os.environ.get('DATABASE_URL','').strip()
    if not url:
        raise SystemExit('Defina DATABASE_URL do Supabase no ambiente (não salve no GitHub).')
    # Única transação: ou importa todos os dados, ou desfaz a migração inteira.
    with PgConnection(url) as pg:
        init_postgres(pg)
        n = {t:pg.execute('SELECT COUNT(*) FROM ' + t).fetchone()[0] for t in TABLES}
        n['arquivos_upload']=pg.execute('SELECT COUNT(*) FROM arquivos_upload').fetchone()[0]
        if any(n[t] for t in ('registros', 'site_config', 'partida_editor_v38','arquivos_upload')):
            raise RuntimeError('Destino já possui dados: migração cancelada para evitar sobrescrever campeonatos.')
        if n['campeonatos']:
            saved = [r['dados'] for r in pg.execute('SELECT dados FROM campeonatos').fetchall()]
            from app import DEFAULT
            if len(saved) == 1 and json.loads(saved[0]) == DEFAULT:
                pg.execute('DELETE FROM campeonatos')  # Remove APENAS o exemplo criado automaticamente.
            else:
                raise RuntimeError('Destino já tem campeonatos: migração cancelada para não sobrescrever dados.')
        cols = {
            'campeonatos': ('id','dados'),
            'site_config': ('chave','valor'),
            'registros': ('id','campeonato_id','modulo','nome','detalhes','extra'),
            'partida_editor_v38': ('campeonato_id','partida_id','dados'),
        }
        for table in TABLES:
            columns=cols[table]
            sql = 'INSERT INTO '+table+'('+','.join(columns)+') VALUES ('+','.join('?' for _ in columns)+')'
            for row in tables[table]:
                pg.execute(sql, tuple(row[column] for column in columns))
        for image in images:
            mime = mimetypes.guess_type(image.name)[0] or 'application/octet-stream'
            pg.execute('INSERT INTO arquivos_upload(nome,mime,conteudo) VALUES (?,?,?)',
                       (image.name,mime,image.read_bytes()))
        for table in ('campeonatos','registros'):
            pg.execute(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                       f"COALESCE((SELECT MAX(id) FROM {table}),1), "
                       f"(SELECT COUNT(*) FROM {table}) > 0)")
    print('\nMIGRAÇÃO CONCLUÍDA. Banco SQLite original permanece inalterado.')
    source.close()


if __name__ == '__main__':
    run()
