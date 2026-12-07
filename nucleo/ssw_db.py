# -*- coding: utf-8 -*-
"""
ssw_db.py
Banco de dados das importacoes do relatorio SSW 102 (mercadorias nao entregues).

Regras deste modulo:
  * So cria tabelas NOVAS (prefixo ssw_). Nenhuma tabela do SAC (notas,
    tratativas, historico, ...) e alterada ou apagada.
  * Antes de criar as tabelas num banco que ja existe, e feito um backup (ver backup.py).
  * Nada do que foi importado e apagado. Cada arquivo 102 e uma "foto" da situacao do dia;
    o MESMO arquivo (pelo conteudo, nao pelo nome) nao e gravado duas vezes.
"""

import getpass
import json
import sqlite3
from datetime import datetime

from nucleo import backup
from nucleo import database as db


_TABELAS = """
CREATE TABLE IF NOT EXISTS ssw_importacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,                  -- '102' (linhas antigas '106' continuam guardadas, sem uso)
    arquivo_nome TEXT NOT NULL,
    arquivo_sha256 TEXT NOT NULL,
    formato TEXT,                        -- 'texto', 'csv', 'registros'
    cliente_cnpj TEXT NOT NULL,
    cliente_nome TEXT NOT NULL,
    periodo_ini TEXT,                    -- aaaa-mm-dd
    periodo_fim TEXT,
    importado_em TEXT NOT NULL,
    usuario TEXT,
    registros_lidos INTEGER NOT NULL DEFAULT 0,
    registros_importados INTEGER NOT NULL DEFAULT 0,
    registros_rejeitados INTEGER NOT NULL DEFAULT 0,
    ativo INTEGER NOT NULL DEFAULT 1,    -- 0 = substituida por uma importacao mais nova
    substituida_por INTEGER,
    observacao TEXT
);
CREATE TABLE IF NOT EXISTS ssw_102_ctes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    importacao_id INTEGER NOT NULL REFERENCES ssw_importacoes(id),
    ctrc TEXT NOT NULL, sigla_origem TEXT, numero_cte TEXT, situacao TEXT,
    emissao TEXT, hora_emissao TEXT,
    remetente_nome TEXT, remetente_cnpj TEXT, destinatario_nome TEXT, praca TEXT,
    cidade_destino TEXT, uf_destino TEXT, nf_principal TEXT, nfs TEXT,
    qtde_vol INTEGER, peso REAL, valor_mercadoria REAL,
    cod_pendencia TEXT, data_pendencia TEXT, desc_pendencia TEXT, tipo_pendencia TEXT,
    cod_ocorrencia TEXT, data_ocorrencia TEXT, ocorrencia TEXT,
    previsao_entrega TEXT, entrega_agendada TEXT, entrega_realizada TEXT, atraso_dias INTEGER,
    localizacao TEXT, origem_operacao TEXT, destino_operacao TEXT, liquidacao TEXT,
    UNIQUE (importacao_id, ctrc)
);
CREATE INDEX IF NOT EXISTS ix_ssw102_ctrc ON ssw_102_ctes(ctrc);
CREATE INDEX IF NOT EXISTS ix_ssw102_nf ON ssw_102_ctes(nf_principal);
CREATE TABLE IF NOT EXISTS ssw_102_nfs (
    importacao_id INTEGER NOT NULL REFERENCES ssw_importacoes(id),
    ctrc TEXT NOT NULL, nf TEXT NOT NULL,
    PRIMARY KEY (importacao_id, ctrc, nf)
);
CREATE INDEX IF NOT EXISTS ix_ssw102nfs_nf ON ssw_102_nfs(nf);
"""


def usuario_atual():
    try:
        return getpass.getuser() or "desconhecido"
    except Exception:
        return "desconhecido"


def agora():
    return datetime.now().isoformat(timespec="seconds")


def garantir_tabelas():
    """Cria as tabelas do modulo se ainda nao existirem. Devolve o caminho do backup feito
    antes da criacao (None se nao foi preciso: tabelas ja existiam, ou banco ainda vazio)."""
    conn = db.get_connection()
    try:
        existentes = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if {"ssw_importacoes", "ssw_102_ctes", "ssw_102_nfs"} <= existentes:
            return None
    finally:
        conn.close()
    caminho = None
    if "notas" in existentes:        # banco ja em uso: backup antes de mexer na estrutura
        caminho = backup.criar_backup("antes_modulo_ssw")
    conn = db.get_connection()
    try:
        conn.executescript(_TABELAS)
        conn.commit()
    finally:
        conn.close()
    return caminho


# ----------------------------------------------------------------------------
# Importacao
# ----------------------------------------------------------------------------
_CAMPOS_102 = ("ctrc", "sigla_origem", "numero_cte", "situacao", "emissao", "hora_emissao",
               "remetente_nome", "remetente_cnpj", "destinatario_nome", "praca", "cidade_destino",
               "uf_destino", "nf_principal", "nfs", "qtde_vol", "peso", "valor_mercadoria",
               "cod_pendencia", "data_pendencia", "desc_pendencia", "tipo_pendencia",
               "cod_ocorrencia", "data_ocorrencia", "ocorrencia", "previsao_entrega",
               "entrega_agendada", "entrega_realizada", "atraso_dias", "localizacao",
               "origem_operacao", "destino_operacao", "liquidacao")


def verificar_importacao(dados):
    """Diz o que aconteceria ao importar, SEM gravar nada.
    status: 'novo' | 'duplicado' (mesmo arquivo, pelo conteudo, ja importado)."""
    garantir_tabelas()
    conn = db.get_connection()
    try:
        igual = conn.execute(
            "SELECT * FROM ssw_importacoes WHERE tipo=? AND arquivo_sha256=? AND ativo=1",
            (dados["tipo"], dados["sha256"])).fetchone()
        if igual:
            return {"status": "duplicado", "existente": dict(igual), "sobreposicoes": []}
    finally:
        conn.close()
    # cada arquivo 102 e uma "foto" da situacao: nunca conflita com outro; so o MESMO arquivo e duplicado
    return {"status": "novo", "existente": None, "sobreposicoes": []}


def importar(dados, arquivo_nome):
    """Grava o resultado de ssw_leitor.ler_102. Devolve dict com o resumo.
    Nunca grava duas vezes o mesmo arquivo (mesmo conteudo, mesmo com outro nome)."""
    prev = verificar_importacao(dados)
    if prev["status"] == "duplicado":
        return {"status": "duplicado", "importacao_id": prev["existente"]["id"],
                "avisos": ["Este arquivo já foi importado em %s." %
                           prev["existente"]["importado_em"][:16].replace("T", " ")]}
    m = dados["meta"]
    avisos = list(dados.get("avisos", []))
    itens = dados["ctes"]
    lidos = dados["total_linhas"]
    conn = db.get_connection()
    try:
        conn.execute("BEGIN")
        cur = conn.execute(
            "INSERT INTO ssw_importacoes (tipo, arquivo_nome, arquivo_sha256, formato, cliente_cnpj,"
            " cliente_nome, periodo_ini, periodo_fim, importado_em, usuario, registros_lidos,"
            " registros_importados, registros_rejeitados, observacao)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (dados["tipo"], arquivo_nome, dados["sha256"], m.get("formato", "registros"),
             m["cliente_cnpj"], m["cliente_nome"], m["periodo_ini"], m["periodo_fim"], agora(),
             usuario_atual(), lidos, len(itens), len(dados["rejeitadas"]),
             "; ".join(avisos) if avisos else None))
        novo = cur.lastrowid
        conn.executemany(
            "INSERT INTO ssw_102_ctes (importacao_id, %s) VALUES (?, %s)" % (
                ", ".join(_CAMPOS_102), ", ".join("?" * len(_CAMPOS_102))),
            [(novo,) + tuple(",".join(i["nfs"]) if c == "nfs" else i.get(c)
                             for c in _CAMPOS_102) for i in itens])
        conn.executemany(
            "INSERT OR IGNORE INTO ssw_102_nfs (importacao_id, ctrc, nf) VALUES (?,?,?)",
            [(novo, i["ctrc"], nf) for i in itens for nf in i["nfs"]])
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return {"status": "importado",
            "importacao_id": novo, "importados": len(itens),
            "rejeitados": len(dados["rejeitadas"]), "avisos": avisos}


def listar_importacoes(tipo=None, somente_ativas=False):
    garantir_tabelas()
    sql = "SELECT * FROM ssw_importacoes WHERE 1=1"
    args = []
    if tipo:
        sql += " AND tipo=?"
        args.append(tipo)
    if somente_ativas:
        sql += " AND ativo=1"
    conn = db.get_connection()
    try:
        return [dict(r) for r in conn.execute(sql + " ORDER BY importado_em DESC, id DESC", args)]
    finally:
        conn.close()
