# -*- coding: utf-8 -*-
"""
Pecas para telas que se adaptam a qualquer tamanho de janela, sem esconder botoes ou campos:

  * BarraFluida   - botoes/campos que QUEBRAM DE LINHA quando a janela estreita (e voltam para uma
                    linha so quando ha espaco). Itens marcados direita=True ficam encostados na direita.
  * AreaRolavel   - rede de seguranca: se o conteudo da janela for maior que a janela, aparecem barras
                    de rolagem (vertical e/ou horizontal) em vez de cortar o conteudo.
  * quadro_tabela - moldura que deixa uma tabela/lista ocupar o espaco que sobrar sem "empurrar" o
                    tamanho minimo da janela (o Treeview pede a largura de todas as colunas).
"""

import tkinter as tk
from tkinter import ttk

ESPESSURA_BARRA = 17


class BarraFluida(ttk.Frame):
    def __init__(self, master, espaco=6, espaco_linhas=4, **kw):
        ttk.Frame.__init__(self, master, **kw)
        self._espaco = espaco
        self._espaco_linhas = espaco_linhas
        self._itens = []          # (widget, direita)
        self._ultimo = None
        self.bind("<Configure>", self._ao_mudar)

    def adicionar(self, widget, direita=False):
        self._itens.append((widget, direita))
        self._ultimo = None
        self.after_idle(self.reorganizar)
        return widget

    def reorganizar(self, forcar=False):
        """Calcula as linhas para a largura atual e posiciona cada item (place)."""
        try:
            self.update_idletasks()
            largura = self.winfo_width()
            if largura <= 1:
                largura = self.winfo_reqwidth()
            assinatura = (largura, tuple((id(w), w.winfo_reqwidth(), w.winfo_reqheight()) for w, _ in self._itens))
            if not forcar and assinatura == self._ultimo:
                return
            self._ultimo = assinatura
            linhas, atual, usado = [], [], 0
            for w, d in self._itens:
                ocupa = w.winfo_reqwidth() + self._espaco
                if atual and usado + ocupa - self._espaco > largura:
                    linhas.append(atual)
                    atual, usado = [], 0
                atual.append((w, d))
                usado += ocupa
            if atual:
                linhas.append(atual)
            y = 0
            for linha in linhas:
                altura = max(w.winfo_reqheight() for w, _ in linha)
                x = 0
                for w, d in linha:
                    if not d:
                        w.place(x=x, y=y, height=altura)
                        x += w.winfo_reqwidth() + self._espaco
                x = largura
                for w, d in reversed(linha):
                    if d:
                        x -= w.winfo_reqwidth()
                        w.place(x=x, y=y, height=altura)
                        x -= self._espaco
                y += altura + self._espaco_linhas
            self.configure(height=max(1, y - self._espaco_linhas))
        except tk.TclError:
            pass

    def _ao_mudar(self, event):
        self.reorganizar()


class AreaRolavel(ttk.Frame):
    """Coloque o conteudo em `.interior`. Quando ele couber, preenche toda a area (como se nao
    houvesse rolagem); quando nao couber, aparecem as barras necessarias."""

    def __init__(self, master, **kw):
        ttk.Frame.__init__(self, master, **kw)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        self.barra_v = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.barra_h = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.barra_v.set, xscrollcommand=self.barra_h.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.interior = ttk.Frame(self.canvas)
        self._id = self.canvas.create_window(0, 0, window=self.interior, anchor="nw")
        self._precisa_v = self._precisa_h = False
        self._tam_aplicado = (0, 0)
        self._reconferencias = 0
        self.interior.bind("<Configure>", self._ajustar)
        self.bind("<Configure>", self._ajustar)
        self.canvas.bind("<Enter>", self._ligar_roda)
        self.canvas.bind("<Leave>", self._desligar_roda)
        self.interior.bind("<Enter>", self._ligar_roda, add="+")

    def _ajustar(self, event=None):
        try:
            W, H = self.winfo_width(), self.winfo_height()
            if W <= 1 or H <= 1:
                return
            self.interior.update_idletasks()
            rw, rh = self.interior.winfo_reqwidth(), self.interior.winfo_reqheight()
            v, h = rh > H, rw > W
            if v:
                h = rw > W - ESPESSURA_BARRA
            if h:
                v = rh > H - ESPESSURA_BARRA
            visivel_w = W - (ESPESSURA_BARRA if v else 0)
            visivel_h = H - (ESPESSURA_BARRA if h else 0)
            largura, altura = max(visivel_w, rw), max(visivel_h, rh)
            self.canvas.itemconfigure(self._id, width=largura, height=altura)
            self.canvas.configure(scrollregion=(0, 0, largura, altura))
            if v != self._precisa_v:
                self._precisa_v = v
                self.barra_v.grid(row=0, column=1, sticky="ns") if v else self.barra_v.grid_remove()
            if h != self._precisa_h:
                self._precisa_h = h
                self.barra_h.grid(row=1, column=0, sticky="ew") if h else self.barra_h.grid_remove()
            if not v:
                self.canvas.yview_moveto(0)
            if not h:
                self.canvas.xview_moveto(0)
            # ao mudar o tamanho do interior, o conteudo (tabelas, barras fluidas) se reorganiza e o
            # tamanho que ele pede muda; confere de novo ate estabilizar
            if (largura, altura) != self._tam_aplicado and self._reconferencias < 6:
                self._reconferencias += 1
                self.after(30, self._ajustar)
            elif (largura, altura) == self._tam_aplicado:
                self._reconferencias = 0
            self._tam_aplicado = (largura, altura)
        except tk.TclError:
            pass

    # roda do mouse: so rola esta area quando o ponteiro nao esta sobre uma lista/tabela com rolagem propria
    def _ligar_roda(self, event=None):
        topo = self.winfo_toplevel()
        topo.bind("<MouseWheel>", self._roda, add="+")
        topo.bind("<Button-4>", self._roda, add="+")
        topo.bind("<Button-5>", self._roda, add="+")

    def _desligar_roda(self, event=None):
        pass

    def _roda(self, event):
        if not self._precisa_v or not self.winfo_exists():
            return
        try:
            sob = self.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return
        if sob is None or sob.winfo_class() in ("Treeview", "Listbox", "Text", "TCombobox"):
            return
        atual = sob
        while atual is not None:
            if atual is self:
                break
            if isinstance(atual, tk.Canvas) and atual is not self.canvas:
                return
            atual = getattr(atual, "master", None)
        else:
            return
        passo = -1 if (getattr(event, "num", 0) == 4 or getattr(event, "delta", 0) > 0) else 1
        self.canvas.yview_scroll(passo * 3, "units")


def quadro_tabela(master, altura_linhas=8, largura_min=200):
    """Moldura de tamanho PEDIDO pequeno (nao propaga o tamanho das colunas) para hospedar uma
    tabela/lista: ela cresce com a janela e tem rolagem propria."""
    q = ttk.Frame(master, width=largura_min, height=max(60, altura_linhas * 22 + 26))
    q.grid_propagate(False)
    q.pack_propagate(False)
    q.rowconfigure(0, weight=1)
    q.columnconfigure(0, weight=1)
    return q


def tabela_com_barras(quadro, arvore):
    """Posiciona `arvore` no quadro com barras vertical e horizontal."""
    sy = ttk.Scrollbar(quadro, orient="vertical", command=arvore.yview)
    sx = ttk.Scrollbar(quadro, orient="horizontal", command=arvore.xview)
    arvore.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
    arvore.grid(row=0, column=0, sticky="nsew")
    sy.grid(row=0, column=1, sticky="ns")
    sx.grid(row=1, column=0, sticky="ew")
    return sy, sx
