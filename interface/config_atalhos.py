# -*- coding: utf-8 -*-
"""
Tela "Configurar atalhos de teclado" (menu Editar): o usuario escolhe a combinacao de teclas
de cada acao do sistema. Ao trocar, os textos que citam o atalho (menu, rotulos, painel lateral)
sao reescritos na hora (ver nucleo/atalhos.on_change) e a escolha fica gravada em atalhos.json.
"""

import sys
import tkinter as tk
from tkinter import messagebox, ttk

from interface import tema
from interface.responsivo import BarraFluida, quadro_tabela, tabela_com_barras
from nucleo import atalhos


class CapturaAtalho(tk.Toplevel):
    """Caixa modal: o usuario aperta a combinacao desejada. resultado = atalho (texto) ou None."""

    def __init__(self, janela, acao):
        tk.Toplevel.__init__(self, janela)
        self.acao = acao
        self.resultado = None
        self.title("Novo atalho")
        self.transient(janela)
        self.resizable(False, False)
        corpo = ttk.Frame(self, padding=18)
        corpo.pack(fill="both", expand=True)
        ttk.Label(corpo, text=acao.rotulo, font=("Segoe UI", 11, "bold"), wraplength=380).pack(anchor="w")
        ttk.Label(corpo, text="Atalho atual: %s" % (atalhos.texto(acao.id) or "(nenhum)"),
                  foreground=tema.PALETA["suave"]).pack(anchor="w", pady=(2, 12))
        ttk.Label(corpo, text="Aperte agora a combinação de teclas que você quer usar:").pack(anchor="w")
        self.var_previa = tk.StringVar(value="…")
        tk.Label(corpo, textvariable=self.var_previa, font=("Segoe UI", 16, "bold"), width=26, pady=10,
                 background=tema.PALETA["superficie"], foreground=tema.PALETA["texto"],
                 relief="solid", borderwidth=1).pack(pady=8)
        self.var_aviso = tk.StringVar()
        ttk.Label(corpo, textvariable=self.var_aviso, foreground=tema.PALETA["perigo"], wraplength=380,
                  justify="left").pack(anchor="w")
        ttk.Label(corpo, text="Esc cancela. Para tirar o atalho, use \"Sem atalho\" na tela anterior.",
                  foreground=tema.PALETA["suave"], wraplength=380).pack(anchor="w", pady=(8, 10))
        ttk.Button(corpo, text="Cancelar", command=self.destroy).pack(anchor="e")
        self.bind("<KeyPress>", self._tecla)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.update_idletasks()
        self.geometry("+%d+%d" % (janela.winfo_rootx() + 60, janela.winfo_rooty() + 80))
        self.grab_set()
        self.focus_force()
        self.wait_window(self)

    def _tecla(self, event):
        chave = atalhos.chave_do_evento(event.state, event.keysym)
        if chave is None:                    # so uma tecla modificadora: mostra o que ja foi apertado
            partes = []
            if event.state & 0x4:
                partes.append("Ctrl")
            if event.state & (0x20000 if sys.platform.startswith("win") else 0x8):
                partes.append("Alt")
            if event.state & 0x1:
                partes.append("Shift")
            self.var_previa.set("+".join(partes + [""]) if partes else "…")
            return "break"
        if chave == "Esc":
            self.destroy()
            return "break"
        self.var_previa.set(chave)
        ok, motivo = atalhos.validar(chave)
        if not ok:
            self.var_aviso.set(motivo)
            return "break"
        self.resultado = chave
        self.destroy()
        return "break"


class JanelaConfigAtalhos(tk.Toplevel):
    def __init__(self, app):
        tk.Toplevel.__init__(self, app)
        self.app = app
        self.title("Configurar atalhos de teclado")
        app.lembrar_geometria(self, "config_atalhos", padrao=(900, 620), minimo=(340, 340))
        self._montar()
        self._preencher()
        atalhos.on_change(self._preencher)
        self.bind("<Destroy>", lambda e: atalhos.off_change(self._preencher) if e.widget is self else None,
                  add="+")
        self.widget_foco = self.arvore

    def _montar(self):
        corpo = ttk.Frame(self, padding=(14, 12, 14, 12))
        corpo.pack(fill="both", expand=True)
        corpo.rowconfigure(1, weight=1)
        corpo.columnconfigure(0, weight=1)
        self._lbl_ajuda = ttk.Label(
            corpo, text="Escolha uma ação e clique em \"Alterar atalho\" (ou dê dois cliques / Enter) "
            "e aperte as teclas que preferir. A mudança vale na hora.", justify="left")
        self._lbl_ajuda.grid(row=0, column=0, sticky="w", pady=(0, 8))
        quadro = quadro_tabela(corpo, altura_linhas=8, largura_min=260)
        quadro.grid(row=1, column=0, sticky="nsew")
        self.arvore = ttk.Treeview(quadro, columns=("atalho", "onde"), selectmode="browse")
        self.arvore.heading("#0", text="Ação")
        self.arvore.heading("atalho", text="Atalho")
        self.arvore.heading("onde", text="Onde vale")
        self.arvore.column("#0", width=360, minwidth=200, stretch=True)
        self.arvore.column("atalho", width=130, minwidth=90, stretch=False)
        self.arvore.column("onde", width=300, minwidth=140, stretch=False)
        tabela_com_barras(quadro, self.arvore)
        self.arvore.tag_configure("grupo", font=("Segoe UI", 9, "bold"))
        self.arvore.bind("<Double-Button-1>", lambda e: self._alterar())
        self.arvore.bind("<Return>", lambda e: self._alterar() or "break")

        botoes = BarraFluida(corpo)
        botoes.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        self.btn_alterar = ttk.Button(botoes, text="Alterar atalho...", style="Acento.TButton",
                                      command=self._alterar)
        botoes.adicionar(self.btn_alterar)
        botoes.adicionar(ttk.Button(botoes, text="Sem atalho", command=self._remover))
        botoes.adicionar(ttk.Button(botoes, text="Restaurar padrão", command=self._restaurar))
        botoes.adicionar(ttk.Button(botoes, text="Restaurar todos os padrões", command=self._restaurar_todos),
                         direita=True)
        botoes.adicionar(ttk.Button(botoes, text="Fechar", command=self.destroy), direita=True)
        self._lbl_nota = ttk.Label(
            corpo, text="Dentro de campos de texto, as teclas de edição de texto têm prioridade sobre as demais. "
            "Setas entre campos do formulário, Tab e Enter dos campos continuam fixos.",
            foreground=tema.PALETA["suave"], justify="left")
        self._lbl_nota.grid(row=3, column=0, sticky="w", pady=(10, 0))
        corpo.bind("<Configure>", lambda e: [l.configure(wraplength=max(160, e.width - 30))
                                             for l in (self._lbl_ajuda, self._lbl_nota)])

    def _preencher(self):
        try:
            selecionada = self.arvore.selection()
            self.arvore.delete(*self.arvore.get_children())
            for grupo in atalhos.GRUPOS:
                pai = self.arvore.insert("", "end", iid="g:" + grupo, text=grupo, open=True, tags=("grupo",))
                for a in atalhos.ACOES:
                    if a.grupo != grupo:
                        continue
                    onde = ", ".join(atalhos.ROTULO_ESCOPO[e] for e in a.escopos)
                    atual = atalhos.texto(a.id)
                    marca = "" if atual == a.padrao else "  *"
                    self.arvore.insert(pai, "end", iid=a.id, text=a.rotulo,
                                       values=((atual or "(nenhum)") + marca, onde))
            if selecionada and self.arvore.exists(selecionada[0]):
                self.arvore.selection_set(selecionada[0])
        except tk.TclError:
            pass

    def _acao_selecionada(self):
        sel = self.arvore.selection()
        if not sel or sel[0] not in atalhos.POR_ID:
            messagebox.showinfo("Atalhos", "Escolha uma ação da lista.", parent=self)
            return None
        return atalhos.POR_ID[sel[0]]

    def _alterar(self):
        acao = self._acao_selecionada()
        if acao is None:
            return
        nova = CapturaAtalho(self, acao).resultado
        if nova:
            self.aplicar(acao.id, nova)

    def aplicar(self, acao_id, nova):
        """Troca o atalho de uma acao, perguntando antes se ele ja for de outra. Retorna True se trocou."""
        ok, motivo = atalhos.validar(nova)
        if not ok:
            messagebox.showwarning("Atalhos", motivo, parent=self)
            return False
        nova = atalhos.normalizar(nova)
        em_uso = atalhos.conflitos(acao_id, nova)
        if em_uso:
            nomes = "\n".join("• " + atalhos.POR_ID[i].rotulo for i in em_uso)
            if not messagebox.askyesno(
                    "Atalho já em uso",
                    "%s já é usado por:\n%s\n\nUsar para \"%s\" mesmo assim? "
                    "A outra ação ficará sem atalho." % (nova, nomes, atalhos.POR_ID[acao_id].rotulo),
                    parent=self):
                return False
            for outro in em_uso:
                atalhos.definir(outro, "")
        if not atalhos.definir(acao_id, nova):
            messagebox.showwarning("Atalhos", "Não foi possível gravar o arquivo de atalhos; a mudança "
                                   "vale só até fechar o sistema.", parent=self)
        return True

    def _remover(self):
        acao = self._acao_selecionada()
        if acao is not None:
            atalhos.definir(acao.id, "")

    def _restaurar(self):
        acao = self._acao_selecionada()
        if acao is None:
            return
        em_uso = atalhos.conflitos(acao.id, acao.padrao)
        if em_uso:
            self.aplicar(acao.id, acao.padrao)
        else:
            atalhos.restaurar(acao.id)

    def _restaurar_todos(self):
        if messagebox.askyesno("Atalhos", "Voltar TODOS os atalhos ao padrão do sistema?", parent=self):
            atalhos.restaurar_todos()
