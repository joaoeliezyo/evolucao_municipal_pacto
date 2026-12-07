-- Esquema equivalente a app/models.py para SQLite.
-- Defaults de ativo=True e importado_em=UTC são aplicados pelo ORM,
-- não por DEFAULT no banco. IDs inteiros usam o rowid do SQLite.
-- Este arquivo cria tabelas ausentes; não migra tabelas existentes.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS importacoes_pendentes (
	token VARCHAR NOT NULL,
	arquivo_nome VARCHAR NOT NULL,
	ano INTEGER NOT NULL,
	mes INTEGER NOT NULL,
	conteudo BLOB NOT NULL,
	expira_em INTEGER NOT NULL,
	PRIMARY KEY (token)
);

CREATE TABLE IF NOT EXISTS municipios (
	id INTEGER NOT NULL,
	nome_original VARCHAR NOT NULL,
	nome_exibicao VARCHAR NOT NULL,
	ativo BOOLEAN NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (nome_exibicao)
);

CREATE TABLE IF NOT EXISTS periodos (
	id INTEGER NOT NULL,
	ano INTEGER NOT NULL,
	mes INTEGER NOT NULL,
	importado_em DATETIME NOT NULL,
	arquivo_nome VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (ano, mes),
	CHECK (mes BETWEEN 1 AND 12)
);

CREATE TABLE IF NOT EXISTS posicoes (
	id INTEGER NOT NULL,
	municipio_id INTEGER NOT NULL,
	periodo_id INTEGER NOT NULL,
	posicao INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (municipio_id, periodo_id),
	CHECK (posicao > 0),
	FOREIGN KEY(municipio_id) REFERENCES municipios (id),
	FOREIGN KEY(periodo_id) REFERENCES periodos (id)
);

CREATE INDEX IF NOT EXISTS ix_posicoes_municipio_id ON posicoes (municipio_id);

CREATE INDEX IF NOT EXISTS ix_posicoes_periodo_id ON posicoes (periodo_id);
