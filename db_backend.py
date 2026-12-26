"""Compatibilidade de consultas da V4.1 entre SQLite e PostgreSQL (Supabase).

Somente o servidor conhece DATABASE_URL. Nunca incluir credenciais no JavaScript.
"""
import os
import re
import sqlite3


def is_postgres():
    return bool(os.environ.get('DATABASE_URL', '').strip())


class PgRow:
    """Comportamento semelhante ao sqlite3.Row: row[0], row['nome'], dict(row)."""
    __slots__ = ('_names', '_values', '_map')

    def __init__(self, columns, values):
        self._names = tuple(columns)
        self._values = tuple(values)
        self._map = dict(zip(self._names, self._values))

    def __getitem__(self, item):
        if isinstance(item, (int, slice)):
            return self._values[item]
        return self._map[item]

    def keys(self):
        return self._names

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)


class PgCursor:
    def __init__(self, psy_cursor, lastrowid=None):
        self._cursor = psy_cursor
        self.lastrowid = lastrowid
        self.rowcount = psy_cursor.rowcount

    def _convert(self, row):
        if row is None:
            return None
        names = [entry.name for entry in self._cursor.description]
        return PgRow(names, row)

    def fetchone(self):
        return self._convert(self._cursor.fetchone())

    def fetchall(self):
        return [self._convert(r) for r in self._cursor.fetchall()]

    def __iter__(self):
        for row in self._cursor:
            yield self._convert(row)


class PgConnection:
    def __init__(self, url):
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError('Para usar Supabase, instale: pip install -r requirements.txt') from exc
        # Sem prepared statements: compatível também com o pooler transaction (6543).
        self._conn = psycopg.connect(url, sslmode='require', connect_timeout=12,
                                     prepare_threshold=None)

    def execute(self, statement, params=()):
        sql = statement.replace('?', '%s')
        auto_id = bool(re.match(r'^\s*INSERT\s+INTO\s+(?:campeonatos|registros)\s*\(', sql, re.I))
        if auto_id and 'RETURNING' not in sql.upper():
            sql = sql.rstrip().rstrip(';') + ' RETURNING id'
        cur = self._conn.cursor()
        cur.execute(sql, params)
        last_id = int(cur.fetchone()[0]) if auto_id else None
        return PgCursor(cur, last_id)

    def commit(self):
        self._conn.commit()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type is None:
                self._conn.commit()
            else:
                self._conn.rollback()
        finally:
            self._conn.close()
        return False


def connect(sqlite_file=None):
    if is_postgres():
        return PgConnection(os.environ['DATABASE_URL'])
    c = sqlite3.connect(sqlite_file, timeout=15)
    c.row_factory = sqlite3.Row
    return c


def init_postgres(c):
    # JSON fica em TEXT para preservar o formato da V4.1 e cálculos em Python.
    c.execute('CREATE TABLE IF NOT EXISTS campeonatos (id BIGSERIAL PRIMARY KEY, dados TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS site_config (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)')
    c.execute("""CREATE TABLE IF NOT EXISTS registros (
        id BIGSERIAL PRIMARY KEY, campeonato_id BIGINT NOT NULL, modulo TEXT NOT NULL,
        nome TEXT NOT NULL, detalhes TEXT DEFAULT '', extra TEXT DEFAULT '{}')""")
    c.execute("""CREATE TABLE IF NOT EXISTS partida_editor_v38 (
        campeonato_id BIGINT NOT NULL, partida_id BIGINT NOT NULL,
        dados TEXT NOT NULL DEFAULT '{}', PRIMARY KEY(campeonato_id, partida_id))""")
    c.execute('''CREATE TABLE IF NOT EXISTS arquivos_upload (
        nome TEXT PRIMARY KEY, mime TEXT NOT NULL, conteudo BYTEA NOT NULL)''')
    c.execute('CREATE INDEX IF NOT EXISTS idx_registros_campeonato_modulo ON registros(campeonato_id,modulo)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_registros_campeonato_nome ON registros(campeonato_id,nome)')


    # Bloqueia acesso direto via roles anônimas do Supabase; backend usa o proprietário.
    for name in ("campeonatos","site_config","registros","partida_editor_v38","arquivos_upload"):
        c.execute("ALTER TABLE "+name+" ENABLE ROW LEVEL SECURITY")
