# -*- coding: utf-8 -*-
"""
ssw_leitor.py
Leitura (parsing) dos relatorios exportados pelo SSW. Nao grava nada no banco:
so le o arquivo e devolve dados estruturados, mais a lista de linhas ignoradas.

SSW 102 - Mercadorias nao entregues (.sswweb ou .csv, mesma estrutura):
    registros numerados, separados por ";":
      0 = metadados (transportadora, cliente, CNPJ, periodo)
      1 = cabecalho das colunas do CT-e        2 = cabecalho das colunas da NF
      3 = um CT-e (140 colunas)                4 = NF/volume do CT-e (18 colunas)
      9 = fim do arquivo (trailer)
    Os tipos 3 e 4 se relacionam pelo campo "CTRC/SUBCON". As colunas sao localizadas
    PELO NOME no cabecalho (registro 1/2), e nao por posicao fixa, para continuar
    funcionando se o SSW incluir ou mover colunas.

(A leitura do SSW 106 - Performance de entregas - foi retirada: a analise de desempenho esta
suspensa. O codigo antigo ficou fora do projeto; o 106 e reconhecido apenas para avisar o usuario.)
"""

import hashlib
import re
from datetime import datetime


class ArquivoInvalido(Exception):
    """Arquivo que nao tem o formato esperado do relatorio SSW."""


# ----------------------------------------------------------------------------
# utilitarios
# ----------------------------------------------------------------------------
def ler_texto(caminho):
    """Le o arquivo como texto. Tenta UTF-8 e, se falhar, Windows-1252 (o .csv do SSW
    vem em ISO-8859). Devolve (texto, hash_sha256_do_arquivo)."""
    with open(caminho, "rb") as f:
        bruto = f.read()
    sha = hashlib.sha256(bruto).hexdigest()
    for cod in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            texto = bruto.decode(cod)
            break
        except UnicodeDecodeError:
            continue
    return texto.replace("\r\n", "\n").replace("\r", "\n"), sha


def numero(txt):
    """'1.234,5' -> 1234.5 ; vazio/invalido -> None."""
    t = (txt or "").strip().replace(".", "").replace(",", ".")
    if not t:
        return None
    try:
        return float(t)
    except ValueError:
        return None


def inteiro(txt):
    n = numero(txt)
    return None if n is None else int(round(n))


def data_iso(txt):
    """'13/11/26' ou '13/11/2026' -> '2026-11-13'; vazio/invalido -> None."""
    t = (txt or "").strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(t, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def codigo(txt):
    """'02' e '2' sao o mesmo codigo de ocorrencia."""
    t = (txt or "").strip()
    return str(int(t)) if t.isdigit() else t


def so_digitos(txt):
    return re.sub(r"\D", "", txt or "")


# ----------------------------------------------------------------------------
# SSW 102
# ----------------------------------------------------------------------------
def ler_102(caminho):
    """Devolve dict: meta, ctes (lista de dict), rejeitadas (lista de (linha, motivo)),
    total_linhas, sha256."""
    texto, sha = ler_texto(caminho)
    linhas = [l for l in texto.split("\n") if l.strip()]
    if not linhas or not linhas[0].startswith("0;"):
        raise ArquivoInvalido("O arquivo não parece ser um relatório SSW 102 "
                              "(não começa com o registro de identificação).")
    meta_c = linhas[0].split(";")
    meta = {"transportadora": meta_c[2].strip() if len(meta_c) > 2 else "",
            "cliente_nome": "", "cliente_cnpj": "", "periodo_ini": None, "periodo_fim": None}
    for c in meta_c:
        c = c.strip()
        if c.upper().startswith("CLIENTE:"):
            meta["cliente_nome"] = c[8:].strip()
        elif re.fullmatch(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}", c):
            meta["cliente_cnpj"] = so_digitos(c)
        else:
            m = re.match(r"PERIODO:\s*(\S+)\s+A\s+(\S+)", c, re.I)
            if m:
                meta["periodo_ini"], meta["periodo_fim"] = data_iso(m.group(1)), data_iso(m.group(2))

    cab_cte = cab_nf = None
    for l in linhas:
        if l.startswith("1;") and cab_cte is None:
            cab_cte = [c.strip() for c in l.split(";")]
        elif l.startswith("2;") and cab_nf is None:
            cab_nf = [c.strip() for c in l.split(";")]
    if not cab_cte or "CTRC/SUBCON" not in cab_cte:
        raise ArquivoInvalido("Não encontrei o cabeçalho das colunas de CT-e (registro 1) "
                              "neste arquivo SSW 102.")

    def col(cab, nome, ocorrencia=0):
        achados = [i for i, c in enumerate(cab) if c == nome]
        return achados[ocorrencia] if len(achados) > ocorrencia else None

    idx = {
        "ctrc": col(cab_cte, "CTRC/SUBCON"), "numero_cte": col(cab_cte, "NUMERO CT-e"),
        "situacao": col(cab_cte, "SITUACAO ATUAL"), "emissao": col(cab_cte, "EMISSAO"),
        "hora": col(cab_cte, "HORA"),
        "rem_nome": col(cab_cte, "NOME REMETENTE"), "rem_cnpj": col(cab_cte, "CNPJ REMETENTE"),
        "rem_cidade": col(cab_cte, "CIDADE REMETENTE"),
        "dest_nome": col(cab_cte, "NOME DESTINATARIO"), "praca": col(cab_cte, "PRACA"),
        "cidade_destino": col(cab_cte, "CIDADE DESTINO"), "uf_destino": col(cab_cte, "UF", 1),
        "nf": col(cab_cte, "NFISCAL"), "qtde_vol": col(cab_cte, "QTDE VOL"),
        "peso": col(cab_cte, "PESO REAL"), "valor_mercadoria": col(cab_cte, "VAL.MERCADORIA"),
        "agendamento": col(cab_cte, "AGENDAMENTO"),
        "cod_pend": col(cab_cte, "COD ULT PENDENCIA"), "data_pend": col(cab_cte, "DATA ULT PENDENCIA"),
        "desc_pend": col(cab_cte, "DESCRICAO ULT PEND"), "tipo_pend": col(cab_cte, "TIPO ULT PEND"),
        "cod_ocor": col(cab_cte, "COD ULT OCORRENC"), "data_ocor": col(cab_cte, "DATA ULT OCOR"),
        "ocorrencia": col(cab_cte, "ULTIMA OCORRENC"),
        "prev_entrega": col(cab_cte, "DATA PREV ENTREGA"),
        "entrega_agendada": col(cab_cte, "DATA ENTREGA AGENDADA"),
        "entrega_realizada": col(cab_cte, "DATA ENTREGA REALIZADA"),
        "atraso": col(cab_cte, "ATRASO"), "demais_nfs": col(cab_cte, "DEMAIS NOTAS FISCAIS"),
        "localizacao": col(cab_cte, "LOCALIZACAO ATUAL"),
        "origem_op": col(cab_cte, "ORIGEM OPERACAO"), "destino_op": col(cab_cte, "DESTINO OPERACAO"),
        "liquidacao": col(cab_cte, "SITUACAO LIQUIDACAO"),
    }
    obrig = ("ctrc", "emissao", "cidade_destino", "prev_entrega", "ocorrencia")
    faltando = [n for n in obrig if idx[n] is None]
    if faltando:
        raise ArquivoInvalido("Faltam colunas esperadas no arquivo SSW 102: %s." % ", ".join(faltando))

    def pega(campos, nome):
        i = idx.get(nome)
        return campos[i].strip() if i is not None and i < len(campos) else ""

    ctes, rejeitadas, vistos = [], [], set()
    nfs_por_ctrc = {}
    i_nf_ctrc = col(cab_nf, "CTRC/SUBCON") if cab_nf else None
    i_nf_num = col(cab_nf, "NFISCAL") if cab_nf else None
    i_nf_val = col(cab_nf, "VAL. MERCADORIA") if cab_nf else None
    i_nf_vol = col(cab_nf, "QTDE VOL") if cab_nf else None
    for l in linhas:
        if l.startswith("4;") and i_nf_ctrc is not None:
            c = l.split(";")
            if len(c) <= max(i_nf_ctrc, i_nf_num or 0):
                continue
            ctrc, nf = c[i_nf_ctrc].strip(), c[i_nf_num].strip() if i_nf_num is not None else ""
            lista = nfs_por_ctrc.setdefault(ctrc, {})
            vol = inteiro(c[i_nf_vol]) if i_nf_vol is not None and i_nf_vol < len(c) else None
            val = numero(c[i_nf_val]) if i_nf_val is not None and i_nf_val < len(c) else None
            # cada NF aparece uma vez por volume; a linha do 1o volume traz os totais
            atual = lista.get(nf)
            if atual is None or (vol or 0) > (atual["qtde_vol"] or 0):
                lista[nf] = {"nf": nf, "qtde_vol": vol, "valor": val}

    n_linha = 0
    for l in linhas:
        n_linha += 1
        if not l.startswith("3;"):
            continue
        c = l.split(";")
        ctrc = pega(c, "ctrc")
        if not ctrc:
            rejeitadas.append((l[:80], "CT-e sem número de CTRC"))
            continue
        if ctrc in vistos:
            rejeitadas.append((ctrc, "CTRC repetido no mesmo arquivo"))
            continue
        vistos.add(ctrc)
        nfs = [v["nf"] for v in nfs_por_ctrc.get(ctrc, {}).values()]
        nf_princ = pega(c, "nf")
        demais = pega(c, "demais_nfs")
        todas = []
        for n in [nf_princ] + [x for x in re.split(r"[\s,/]+", demais) if x] + nfs:
            n = so_digitos(n)
            if n and n not in todas:
                todas.append(n)
        ctes.append({
            "ctrc": ctrc,
            "sigla_origem": re.match(r"[A-Za-z]+", ctrc).group(0).upper() if re.match(r"[A-Za-z]+", ctrc) else "",
            "numero_cte": pega(c, "numero_cte"), "situacao": pega(c, "situacao"),
            "emissao": data_iso(pega(c, "emissao")), "hora_emissao": pega(c, "hora"),
            "remetente_nome": pega(c, "rem_nome"), "remetente_cnpj": so_digitos(pega(c, "rem_cnpj")),
            "destinatario_nome": pega(c, "dest_nome"), "praca": pega(c, "praca"),
            "cidade_destino": pega(c, "cidade_destino"), "uf_destino": pega(c, "uf_destino"),
            "nf_principal": so_digitos(nf_princ), "nfs": todas,
            "qtde_vol": inteiro(pega(c, "qtde_vol")), "peso": numero(pega(c, "peso")),
            "valor_mercadoria": numero(pega(c, "valor_mercadoria")),
            "cod_pendencia": codigo(pega(c, "cod_pend")), "data_pendencia": data_iso(pega(c, "data_pend")),
            "desc_pendencia": pega(c, "desc_pend"), "tipo_pendencia": pega(c, "tipo_pend"),
            "cod_ocorrencia": codigo(pega(c, "cod_ocor")), "data_ocorrencia": data_iso(pega(c, "data_ocor")),
            "ocorrencia": pega(c, "ocorrencia"),
            "previsao_entrega": data_iso(pega(c, "prev_entrega")),
            "entrega_agendada": data_iso(pega(c, "entrega_agendada")),
            "entrega_realizada": data_iso(pega(c, "entrega_realizada")),
            "atraso_dias": inteiro(pega(c, "atraso")),
            "localizacao": pega(c, "localizacao"),
            "origem_operacao": pega(c, "origem_op"), "destino_operacao": pega(c, "destino_op"),
            "liquidacao": pega(c, "liquidacao"),
        })
    if not ctes and not rejeitadas:
        raise ArquivoInvalido("O arquivo SSW 102 não contém nenhum CT-e.")
    return {"tipo": "102", "meta": meta, "ctes": ctes, "rejeitadas": rejeitadas,
            "total_linhas": len([l for l in linhas if l.startswith("3;")]), "sha256": sha}


def identificar(caminho):
    """'102' se o arquivo e um relatorio SSW 102; levanta ArquivoInvalido nos demais casos
    (com mensagem propria para o SSW 106, que nao e mais usado)."""
    texto, _ = ler_texto(caminho)
    inicio = texto[:600].replace(";", "")
    if "PERFORMANCE DE ENTREGAS" in inicio:
        raise ArquivoInvalido("Este é o relatório SSW 106 (performance de entregas), que não é usado "
                              "no momento. Importe o relatório SSW 102 (mercadorias não entregues).")
    if texto.lstrip().startswith("0;") and "\n1;" in texto[:6000]:
        return "102"
    raise ArquivoInvalido("Não reconheci este arquivo. Use o relatório SSW 102 (mercadorias não "
                          "entregues), em .sswweb ou .csv.")
