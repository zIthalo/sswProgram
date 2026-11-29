# -*- coding: utf-8 -*-
"""Janela do modulo Analise de Desempenho Logistico: menu lateral + area de conteudo."""

import tkinter as tk
from tkinter import ttk

from interface import tema
from interface.responsivo import AreaRolavel
from interface.analise import importacao
from interface.analise.telas_casos import TelaAcoes, TelaCasos, TelaRelatorios
from interface.analise.telas_painel import TelaCidades, TelaClientes, TelaVisaoGeral
from nucleo import analise_db as adb

TELAS = [("Visão geral", TelaVisaoGeral), ("Clientes", TelaClientes), ("Cidades", TelaCidades),
         ("Causas e evidências", TelaCasos), ("Ações corretivas", TelaAcoes), ("Relatórios", TelaRelatorios)]


class JanelaAnalise(tk.Toplevel):
    def __init__(self, pai):
        super().__init__(pai)
        self.title("Análise de Desempenho Logístico")
        self.geometry("1240x740")
        self.minsize(640, 460)
        self._cliente_sel = None
        try:
            self.backup_feito = adb.garantir_tabelas()    # cria as tabelas novas (com backup antes)
        except Exception as erro:  # noqa: BLE001 - o modulo nao pode derrubar o sistema
            self.destroy()
            from tkinter import messagebox
            messagebox.showerror("Análise de desempenho",
                                 "Não foi possível preparar o módulo:\n%s\n\nNada foi alterado nas suas notas." % erro,
                                 parent=pai)
            raise
        L, P = tema.LATERAL, tema.PALETA
        lateral = tk.Frame(self, background=L["fundo"], width=232)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        tk.Label(lateral, text="ANÁLISE DE\nDESEMPENHO", background=L["fundo"], foreground=L["texto"],
                 font=(tema.FONTE, 12, "bold"), justify="left").pack(anchor="w", padx=16, pady=(18, 14))
        self._botoes = {}
        for nome, _ in TELAS:
            b = tk.Button(lateral, text=nome, anchor="w", relief="flat", borderwidth=0, cursor="hand2",
                          background=L["fundo"], foreground=L["texto"], activebackground=L["linha"],
                          activeforeground=L["texto"], font=(tema.FONTE, 10), padx=16, pady=8,
                          command=lambda n=nome: self.mostrar(n))
            b.pack(fill="x")
            self._botoes[nome] = b
        tk.Frame(lateral, background=L["fundo"]).pack(fill="both", expand=True)
        ttk.Button(lateral, text="Importar relatórios SSW", style="Acento.TButton",
                   command=self.importar).pack(fill="x", padx=12, pady=(0, 6))
        tk.Button(lateral, text="Fechar", relief="flat", background=L["linha"], foreground=L["texto"],
                  activebackground=L["linha"], activeforeground=L["texto"], command=self.destroy,
                  pady=6).pack(fill="x", padx=12, pady=(0, 14))
        # conteudo numa area rolavel: janela pequena rola em vez de cortar botoes e campos
        self._rolavel = AreaRolavel(self)
        self._rolavel.pack(side="left", fill="both", expand=True)
        self.area = self._rolavel.interior
        self.telas = {}
        for nome, classe in TELAS:
            self.telas[nome] = classe(self.area, self)
        self.atual = None
        self.mostrar("Visão geral")

    def mostrar(self, nome):
        L = tema.LATERAL
        for n, b in self._botoes.items():
            b.config(background=tema.PALETA["acento"] if n == nome else L["fundo"],
                     activebackground=tema.PALETA["acento"] if n == nome else L["linha"])
        if self.atual is not None:
            self.telas[self.atual].pack_forget()
        self.atual = nome
        tela = self.telas[nome]
        tela.atualizar()
        tela.pack(fill="both", expand=True)

    def importar(self, caminhos=None):
        resultado = importacao.importar_arquivos(self, caminhos)
        if resultado:
            self.mostrar(self.atual or "Visão geral")
        return resultado
