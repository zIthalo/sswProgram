# -*- coding: utf-8 -*-
"""Pecas visuais compartilhadas pelas telas do modulo de analise."""

import os
import sys
import tkinter as tk
import webbrowser
from tkinter import ttk

from interface import tema
from interface.responsivo import tabela_com_barras


def pct(v, casas=1):
    return "sem dados" if v is None else ("%.*f%%" % (casas, v)).replace(".", ",")


def num(v):
    return "-" if v is None else "{:,}".format(int(v)).replace(",", ".")


def pp(v):
    return "-" if v is None else ("%+.1f" % v).replace(".", ",") + " p.p."


def cor_situacao(situacao):
    return {"Melhora": "#15803D", "Piora": "#B91C1C"}.get(situacao, "#475569")


def abrir_arquivo(caminho):
    """Abre o arquivo no programa padrao do computador (leitor de PDF)."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(caminho)            # noqa: pylint (so existe no Windows)
        else:
            webbrowser.open("file://" + caminho)
    except Exception:
        pass


def abrir_pasta(pasta):
    try:
        if sys.platform.startswith("win"):
            os.startfile(pasta)
        else:
            webbrowser.open("file://" + pasta)
    except Exception:
        pass


class Cartao(ttk.Frame):
    """Cartao de indicador: titulo pequeno, valor grande, detalhe opcional."""

    def __init__(self, master, titulo, valor="-", detalhe="", cor_valor=None):
        super().__init__(master, style="Cartao.TFrame", padding=(14, 10))
        p = tema.PALETA
        f = tema.FONTE
        ttk.Label(self, text=titulo, background=p["superficie"], foreground=p["suave"],
                  font=(f, 9)).pack(anchor="w")
        self.lbl_valor = ttk.Label(self, text=valor, background=p["superficie"],
                                   foreground=cor_valor or p["texto"], font=(f, 20, "bold"))
        self.lbl_valor.pack(anchor="w")
        self.lbl_detalhe = ttk.Label(self, text=detalhe, background=p["superficie"],
                                     foreground=p["suave_forte"], font=(f, 9), wraplength=200)
        self.lbl_detalhe.pack(anchor="w")

    def definir(self, valor, detalhe="", cor_valor=None):
        self.lbl_valor.config(text=valor)
        if cor_valor:
            self.lbl_valor.config(foreground=cor_valor)
        self.lbl_detalhe.config(text=detalhe)


class Tabela(ttk.Frame):
    """Treeview com barras de rolagem vertical e horizontal. colunas: [(id, titulo, largura, 'w'|'e'|'center')].
    O tamanho PEDIDO e pequeno (so a altura em linhas): a tabela ocupa o espaco que a janela der e rola
    quando as colunas nao cabem, sem forcar a janela a ser larga."""

    def __init__(self, master, colunas, altura=8, duplo_clique=None):
        super().__init__(master, width=200, height=altura * 24 + 28)
        self.grid_propagate(False)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.colunas = colunas
        self.arvore = ttk.Treeview(self, columns=[c[0] for c in colunas], show="headings",
                                   height=altura, selectmode="browse")
        for cid, titulo, larg, ancora in colunas:
            self.arvore.heading(cid, text=titulo)
            self.arvore.column(cid, width=larg, minwidth=min(larg, 90), anchor=ancora, stretch=True)
        tabela_com_barras(self, self.arvore)
        self.arvore.tag_configure("par", background="#FFFFFF")
        self.arvore.tag_configure("impar", background="#F8FAFC")
        if duplo_clique:
            self.arvore.bind("<Double-1>", lambda e: duplo_clique())
            self.arvore.bind("<Return>", lambda e: duplo_clique())

    def preencher(self, linhas, ids=None, tags=None):
        self.arvore.delete(*self.arvore.get_children())
        for n, lin in enumerate(linhas):
            iid = str(ids[n]) if ids else None
            t = (tags[n],) if tags and tags[n] else ("par" if n % 2 == 0 else "impar",)
            self.arvore.insert("", "end", iid=iid, values=lin, tags=t)

    def selecionado(self):
        sel = self.arvore.selection()
        return sel[0] if sel else None

    def valores_selecionado(self):
        sel = self.arvore.selection()
        return self.arvore.item(sel[0], "values") if sel else None


def titulo_secao(master, texto):
    p = tema.PALETA
    return ttk.Label(master, text=texto, font=(tema.FONTE, 11, "bold"), foreground=p["texto"])


def texto_suave(master, texto, **kw):
    return ttk.Label(master, text=texto, foreground=tema.PALETA["suave_forte"],
                     wraplength=kw.pop("wraplength", 760), justify="left", **kw)


class TelaBase(ttk.Frame):
    """Toda tela tem `atualizar()`: apaga o conteudo e o refaz a partir do banco (os volumes
    sao pequenos, entao refazer e mais simples e mais seguro que remendar widgets)."""
    titulo = ""

    def __init__(self, master, janela):
        super().__init__(master, padding=(18, 14))
        self.janela = janela

    def atualizar(self):
        for w in self.winfo_children():
            w.destroy()
        self.construir()

    def construir(self):
        pass

    def aviso_sem_dados(self, texto):
        titulo_secao(self, self.titulo).pack(anchor="w")
        texto_suave(self, texto).pack(anchor="w", pady=(10, 10))
        ttk.Button(self, text="Importar relatórios SSW...", style="Acento.TButton",
                   command=self.janela.importar).pack(anchor="w")
