# -*- coding: utf-8 -*-
"""
Verificador de responsividade: percorre os controles de uma janela e acha os que ficaram
escondidos, espremidos ou cortados (botoes, campos, listas). Usado pelos testes e pela auditoria.

Um controle esta OK se, depois de a janela ser redimensionada:
  - esta visivel (mapeado);
  - tem pelo menos o tamanho que pediu (nao foi espremido pelo gerenciador de layout);
  - cabe dentro de todos os containers acima dele, ate a janela.
Controles dentro de uma area rolavel (Canvas com barra) contam como acessiveis: o usuario chega
neles pela rolagem.
"""

import tkinter as tk
from tkinter import ttk

INTERATIVOS = ("Button", "TButton", "Entry", "TEntry", "TCombobox", "Combobox", "Checkbutton",
               "TCheckbutton", "Radiobutton", "TRadiobutton", "Spinbox", "TSpinbox", "Listbox",
               "Treeview", "Text", "Scale", "TScale")


def _em_area_rolavel(w, topo):
    atual = w.master
    while atual is not None and atual is not topo:
        if isinstance(atual, tk.Canvas):
            return True
        atual = getattr(atual, "master", None)
    return False


def _percorrer(w):
    for f in w.winfo_children():
        yield f
        if isinstance(f, tk.Toplevel):
            continue                      # outra janela: nao faz parte desta
        for x in _percorrer(f):
            yield x


def controles_cortados(janela, tolerancia=2):
    """Lista de textos descrevendo cada controle escondido/cortado. [] = tudo acessivel."""
    janela.update_idletasks()
    janela.update()
    problemas = []
    jx, jy, jw, jh = janela.winfo_rootx(), janela.winfo_rooty(), janela.winfo_width(), janela.winfo_height()
    for w in _percorrer(janela):
        if w.winfo_class() not in INTERATIVOS:
            continue
        nome = "%s %s" % (w.winfo_class(), _rotulo(w))
        if _em_area_rolavel(w, janela):
            continue
        if not w.winfo_ismapped():
            # um controle que nao esta mapeado porque o layout o escondeu (nao porque o programa o ocultou)
            if _pai_visivel(w) and w.winfo_manager():
                problemas.append("%s: escondido" % nome)
            continue
        campo = w.winfo_class() in ("Entry", "TEntry", "TCombobox", "Combobox", "Spinbox", "TSpinbox")
        if w.winfo_width() + tolerancia < w.winfo_reqwidth() and w.winfo_class() not in ("Treeview", "Listbox", "Text"):
            # campo de texto pode encolher (continua usavel); botao nao pode (cortaria o texto)
            if not campo or w.winfo_width() < 70:
                problemas.append("%s: espremido na largura (%d de %d)" % (nome, w.winfo_width(), w.winfo_reqwidth()))
                continue
        if w.winfo_height() + tolerancia < w.winfo_reqheight() and w.winfo_class() not in ("Treeview", "Listbox", "Text"):
            problemas.append("%s: espremido na altura (%d de %d)" % (nome, w.winfo_height(), w.winfo_reqheight()))
            continue
        x, y, l, a = w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
        if x + l > jx + jw + tolerancia or y + a > jy + jh + tolerancia or x < jx - tolerancia or y < jy - tolerancia:
            problemas.append("%s: fora da janela" % nome)
            continue
        atual = w.master
        while atual is not None and atual is not janela:
            px, py, pl, pa = atual.winfo_rootx(), atual.winfo_rooty(), atual.winfo_width(), atual.winfo_height()
            if x + l > px + pl + tolerancia or y + a > py + pa + tolerancia:
                problemas.append("%s: cortado pelo container" % nome)
                break
            atual = getattr(atual, "master", None)
    return problemas


def _pai_visivel(w):
    atual = w.master
    while atual is not None:
        if not atual.winfo_ismapped():
            return False
        atual = getattr(atual, "master", None)
    return True


def _rotulo(w):
    for chave in ("text", "textvariable"):
        try:
            v = w.cget(chave)
            if v:
                return "'%s'" % (v if chave == "text" else w.getvar(str(v)))
        except (tk.TclError, AttributeError):
            pass
    return str(w)[-24:]


def barra_de_rolagem_necessaria(janela):
    """Tabelas (Treeview) com mais colunas que a largura: precisam de barra horizontal."""
    faltando = []
    for w in _percorrer(janela):
        if isinstance(w, ttk.Treeview) and w.winfo_ismapped():
            if not w.cget("xscrollcommand"):
                larguras = sum(int(w.column(c, "width")) for c in ("#0",) + tuple(w.cget("columns")) if
                               c == "#0" or True)
                if larguras > w.winfo_width() + 4:
                    faltando.append(str(w))
    return faltando
