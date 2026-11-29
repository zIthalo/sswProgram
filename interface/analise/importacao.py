# -*- coding: utf-8 -*-
"""Importacao guiada dos relatorios SSW: valida o arquivo, mostra um resumo e so grava depois
de a pessoa confirmar. Nada e importado se ela cancelar."""

import os
from tkinter import filedialog, messagebox

from nucleo import analise as an
from nucleo import analise_db as adb
from nucleo import ssw_leitor

TIPOS = [("Relatórios SSW (.sswweb, .csv)", "*.sswweb *.csv"), ("Todos os arquivos", "*.*")]


def previa(dados):
    """Texto do resumo mostrado antes de importar."""
    m = dados["meta"]
    per = "%s a %s" % (an.formatar_data(m["periodo_ini"]), an.formatar_data(m["periodo_fim"]))
    if dados["tipo"] == "106":
        cidades = sum(1 for l in dados["linhas"] if l["nivel"] == "cidade")
        total = next((l for l in dados["linhas"] if l["nivel"] == "total"), None)
        linhas = ["SSW 106 - Performance de entregas", "Cliente: %s" % m["cliente_nome"], "Período: %s" % per,
                  "Destinos encontrados: %d" % cidades]
        if total:
            linhas.append("CT-es expedidos: %d" % total["qctrc_exped"])
    else:
        atras = sum(1 for c in dados["ctes"] if (c["atraso_dias"] or 0) > 0)
        linhas = ["SSW 102 - Mercadorias não entregues", "Cliente: %s" % m["cliente_nome"],
                  "Situação até: %s" % an.formatar_data(m["periodo_fim"]),
                  "CT-es no arquivo: %d (%d com atraso)" % (len(dados["ctes"]), atras)]
    if dados["rejeitadas"]:
        linhas.append("Linhas que serão ignoradas: %d" % len(dados["rejeitadas"]))
    linhas += ["Atenção: " + a for a in dados.get("avisos", [])]
    return "\n".join(linhas)


def importar_arquivos(pai, caminhos=None):
    """Retorna a lista de linhas do resumo final (ou [] se a pessoa nao escolheu nada)."""
    if caminhos is None:
        caminhos = filedialog.askopenfilenames(parent=pai, title="Escolha os relatórios SSW 102 e/ou 106",
                                               filetypes=TIPOS)
    resultado = []
    for caminho in caminhos:
        nome = os.path.basename(caminho)
        try:
            tipo = ssw_leitor.identificar(caminho)
            dados = ssw_leitor.ler_106(caminho) if tipo == "106" else ssw_leitor.ler_102(caminho)
        except ssw_leitor.ArquivoInvalido as erro:
            resultado.append("NÃO IMPORTADO - %s: %s" % (nome, erro))
            continue
        except OSError as erro:
            resultado.append("NÃO IMPORTADO - %s: não foi possível abrir o arquivo (%s)." % (nome, erro))
            continue
        if not messagebox.askyesno("Importar relatório",
                                   "Arquivo: %s\n\n%s\n\nImportar este arquivo?" % (nome, previa(dados)), parent=pai):
            resultado.append("CANCELADO - %s" % nome)
            continue
        substituir = False
        analise = adb.verificar_importacao(dados)
        if analise["status"] == "conflito":
            ex = analise["existente"]
            substituir = messagebox.askyesno(
                "Período já importado",
                "Já existe uma importação deste cliente para o mesmo período (arquivo %s, importado em %s).\n\n"
                "Deseja SUBSTITUÍ-LA pela nova? A antiga continua guardada, mas deixa de contar nos indicadores.\n\n"
                "Responda Não para manter a antiga e não importar este arquivo." % (
                    ex["arquivo_nome"], ex["importado_em"][:16].replace("T", " ")), parent=pai)
            if not substituir:
                resultado.append("MANTIDO O ANTERIOR - %s" % nome)
                continue
        r = adb.importar(dados, nome, substituir=substituir)
        if r["status"] == "duplicado":
            resultado.append("JÁ IMPORTADO ANTES - %s (nada foi alterado)" % nome)
        else:
            linha = "IMPORTADO - %s: %d registro(s)" % (nome, r["importados"])
            if r["rejeitados"]:
                linha += ", %d ignorado(s)" % r["rejeitados"]
            if r["status"] == "substituido":
                linha += " (substituiu a importação anterior)"
            resultado.append(linha)
            resultado += ["   Atenção: " + a for a in r["avisos"]]
    if resultado:
        messagebox.showinfo("Resumo da importação", "\n".join(resultado), parent=pai)
    return resultado
