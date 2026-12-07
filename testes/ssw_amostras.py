# -*- coding: utf-8 -*-
"""
Gera arquivos SSW 102 SINTETICOS (dados inventados) com a mesma estrutura dos arquivos
reais, para os testes. Nenhum dado de cliente verdadeiro entra aqui.
"""

COLUNAS_102 = ['TIPO FRETE', 'CTRC/SUBCON', 'NUMERO CT-e', 'CODIGO DE BARRAS DO DACTE', 'No PROTOCOLO DO CT-e', 'DATA DE AUTORIZACAO', 'SITUACAO ATUAL ', 'TIPO DOCUMENTO', 'NRO CONTROLE', 'PLACA COLETA', 'EMISSAO', 'HORA', 'LOGIN', 'CNPJ REMETENTE', 'SEGM', 'NOME REMETENTE', 'CIDADE REMETENTE', 'UF REMETENTE', 'CNPJ DESTINATARIO', 'SEGM', 'NOME DESTINATARIO', 'PRACA', 'ENTREGA DIF(S/N)', 'CIDADE DESTINO', 'UF', 'LOCAL ENTREGA', 'ENDERECO ENTREGA', 'CIDADE ENTREGA', 'UF', 'CEP ENTREGA', 'DISTANCIA KM', 'CNPJ PAGADOR', 'SEGM', 'NOME PAGADOR', 'TIPO DE MERCADORIA', 'ESPECIE DE MERCADORIA', 'NFISCAL', 'QTDE VOL', 'QTDE PARES', 'PESO REAL', 'M3', 'PESO CUBADO', 'PESO CALC', 'FRETE PESO', 'FRETE VALOR', 'DESPACHO', 'CAT', 'ITR', 'GRIS', 'COLETA', 'TDE', 'PEDAGIO', 'SUFRAMA', 'OUTROS', 'IMPOSTOS', 'TAS', 'REEMBOLSO', 'IMP CLIENTE', 'DEV CANH NF', 'TRT', 'ADIC FRETE', 'TDA', 'TAR', 'POS', 'RDC', 'SEGURO FLUVIAL', 'REDESP FLUVIAL', 'TDC', 'AGENDAMENTO', 'VAL CALCULADO', 'VAL FRETE/COMIS', 'TIPO DE CALCULO', 'TABELA DE CALCULO', 'OBS TABELA', 'RESULTADO COMERCIAL', 'VAL.BAIXA', 'NUMERO DA FATURA', 'EMISSAO FATURA', 'VENCIMENTO FATURA', 'ICMS TRANSP', 'ICMS SUBST', 'VAL.MERCADORIA', 'COD ULT PENDENCIA', 'DATA ULT PENDENCIA', 'DESCRICAO ULT PEND', 'TIPO ULT PEND', 'COD ULT OCORRENC', 'DATA INCLUS ULT OCOR', 'DATA ULT OCOR', 'ULTIMA OCORRENC', 'DATA PREV ENTREGA', 'DATA ENTREGA AGENDADA', 'DATA ENTREGA REALIZADA', 'ATRASO', 'RECEBIDO POR', 'NRO DO DOCUMENTO DO RECEBEDOR', 'SERIE CTRC ORIGEM', 'NUMERO CTRC ORIGEM', 'EMISSAO CTRC ORIGEM', 'VLR FRETE CTRC ORIGEM', 'TDC CTRC ORIGEM', 'TDE CTRC ORIGEM', 'TAR CTRC ORIGEM', 'TRT CTRC ORIGEM', 'TDA CTRC ORIGEM', 'FRETE FOB DO CTRC ORIGEM', 'TIPO FRETE ORIGEM', 'VALOR ICMS ORIGEM', 'DEMAIS NOTAS FISCAIS', 'OBSERVACAO 1', 'OBSERVACAO 2', 'OBSERVACAO 3', 'PACOTE ARQ', 'CAPA DE REMESSA', 'LOCALIZACAO ATUAL', 'ULTIMO ROMANEIO', 'EMISSAO ULT ROMANEIO', 'PLACA', 'PESO N FISCAL', 'PESO BALANCA', 'M3 N FISCAL', 'M3 CUBADORA', 'M3 CONFERENTE', 'USA CUBADORA', 'NUMERO PEDIDO', 'CFOP', 'ALIQUOTA ICMS', 'CNPJ EXPEDIDOR', 'NOME EXPEDIDOR', 'CNPJ RECEBEDOR', 'NOME RECEBEDOR', 'ORIGEM OPERACAO', 'DESTINO OPERACAO', 'SITUACAO LIQUIDACAO', 'DATA LIQUIDACAO', 'IBS MUNICIPAL', 'IBS ESTADUAL', 'CBS']

def sintetico_102(cliente="CLIENTE TESTE LTDA", cnpj="11222333000181", ini="01/01/26", fim="13/11/26", ctes=None,
                  separador=";"):
    """ctes: lista de dict (campos opcionais): ctrc, nf, cidade, uf, previsao, atraso, pendencia, tipo_pend,
    ocorrencia, localizacao, entrega, demais_nfs, volumes."""
    if ctes is None:
        ctes = [
            {"ctrc": "AAA000001-1", "nf": "1001", "cidade": "SAO PAULO", "uf": "SP", "previsao": "10/11/2026",
             "atraso": 3, "pendencia": "DESTINATARIO AUSENTE/FECHADO", "tipo_pend": "CLIENTE",
             "ocorrencia": "Saida para entrega"},
            {"ctrc": "AAA000002-2", "nf": "1002", "cidade": "BETIM", "uf": "MG", "previsao": "12/11/2026",
             "atraso": 1, "ocorrencia": "Chegada na unidade BETIM em 11/11/26", "volumes": 3},
            {"ctrc": "AAA000003-3", "nf": "1003", "cidade": "JUNDIAI", "uf": "SP", "previsao": "20/11/2026",
             "atraso": 0, "ocorrencia": "Chegada na unidade", "demais_nfs": "1004 1005"},
        ]
    cab = ["1"] + COLUNAS_102[:] + [""]
    nomes = COLUNAS_102
    linhas = ["0;ARL;ARLETE TRANSPORTES LTDA       ;CLIENTE: %s;%s;CNPJ REMETENTE;PERIODO: %s A %s" % (
        cliente, "%s.%s.%s/%s-%s" % (cnpj[:2], cnpj[2:5], cnpj[5:8], cnpj[8:12], cnpj[12:]), ini, fim),
        ";".join(cab), "2;CTRC/SUBCON;NFISCAL;NPEDIDO;CODIGO DE BARRAS DO NF-E;NVOLUME;QTDE VOL;PESO REAL;M3;"
        "VAL. MERCADORIA;DATA DE EMISSAO DA NFE;NR;VOLUME;NR PESO(KG);NR M3;NR ALTURA(M);NR LARGURA(M);"
        "NR COMPRIMENTO(M);"]
    for c in ctes:
        campos = {n: "" for n in range(len(nomes))}
        def poe(nome, valor, ocorrencia=0):
            idx = [i for i, x in enumerate(nomes) if x == nome][ocorrencia]
            campos[idx] = valor
        poe("CTRC/SUBCON", c["ctrc"]); poe("NUMERO CT-e", "001 0000%s" % c["ctrc"][3:6])
        poe("SITUACAO ATUAL ", "Autorizado          "); poe("EMISSAO", "03/11/26"); poe("HORA", "10:00")
        poe("NOME REMETENTE", cliente); poe("CNPJ REMETENTE", cnpj); poe("NOME DESTINATARIO", "DESTINATARIO FICTICIO")
        poe("PRACA", "PRC1"); poe("CIDADE DESTINO", c["cidade"].ljust(30)); poe("UF", c["uf"], 1)
        poe("NFISCAL", "   " + c["nf"]); poe("QTDE VOL", str(c.get("volumes", 2)).rjust(7))
        poe("PESO REAL", "10,5"); poe("VAL.MERCADORIA", "1.234,56")
        if c.get("pendencia"):
            poe("COD ULT PENDENCIA", "11"); poe("DATA ULT PENDENCIA", "10/11/26")
            poe("DESCRICAO ULT PEND", c["pendencia"]); poe("TIPO ULT PEND", c.get("tipo_pend", ""))
        poe("COD ULT OCORRENC", "02"); poe("DATA ULT OCOR", "10/11/26")
        poe("ULTIMA OCORRENC", c.get("ocorrencia", "")); poe("DATA PREV ENTREGA", c["previsao"])
        poe("DATA ENTREGA REALIZADA", c.get("entrega", "")); poe("ATRASO", str(c.get("atraso", 0)).rjust(4))
        poe("DEMAIS NOTAS FISCAIS", c.get("demais_nfs", "")); poe("LOCALIZACAO ATUAL", c.get("localizacao", ""))
        poe("ORIGEM OPERACAO", "ITAJAI/SC"); poe("DESTINO OPERACAO", "%s/%s" % (c["cidade"], c["uf"]))
        poe("SITUACAO LIQUIDACAO", "NAO LIQUIDADO")
        linhas.append("3;" + ";".join(campos[i] for i in range(len(nomes))) + ";")
    for c in ctes:
        for n in range(c.get("volumes", 2)):
            linhas.append("4;%s;   %s;;CHAVE-FICTICIA;;  000%d;   10,000;  0,0000;      100,00;20/10/2026;"
                          "BARRA%d;%04d/%04d;0;0;0;0;0" % (c["ctrc"], c["nf"], 2 if n == 0 else 0, n, n + 1,
                                                          c.get("volumes", 2)))
    linhas.append("9;")
    return "\r\n".join(linhas) + "\r\n"
