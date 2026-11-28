# -*- coding: utf-8 -*-
"""
Busca de NF dentro da tela "Clientes e CNPJ" (Ctrl+F): confere se uma nota ja foi inserida
no sistema e, se foi, oferece as mesmas acoes do menu de contexto da lista principal.
"""

import tkinter as tk
from tkinter import ttk

from interface import tema
from interface.nota_block import dias_em_tratativas
from nucleo import database as db
from nucleo import occorrencias as occ

# (chave, rotulo) na ordem em que aparecem; "agendamento" so entra para notas de agendamento.
ACOES = (
    ("atualizacao", "Inserir atualização"),
    ("resolver", "Marcar como resolvido"),
    ("nf", "Editar número da NF"),
    ("remetente", "Editar remetente"),
    ("ocorrencia", "Editar ocorrência"),
    ("agendamento", "Alterar data do agendamento"),
    ("sigla", "Editar sigla"),
    ("observacao", "Editar observação/tag"),
    ("nova", "Nova nota para o mesmo remetente/sigla"),
    ("copiar", "Copiar informações da nota"),
    ("comprovante", "Gerar comprovante (imprimir / PDF)"),
)


def acoes_da_nota(nota):
    agendamento = occ.eh_ocorrencia_agendamento(nota["ocorrencia"])
    return [(c, r) for c, r in ACOES if c != "agendamento" or agendamento]


def localizar_notas(texto):
    """Ids das notas ATIVAS para o que foi digitado: numero de NF (igual a busca da tela
    inicial); se nao houver, o numero dentro das atualizacoes de tratativa. Texto que nao e
    numero nao localiza nada (aqui a busca e por NF)."""
    texto = (texto or "").strip()
    if not texto.isdigit():
        return []
    ids = db.listar_ids_notas_ativas_por_nf(int(texto))
    return ids or list(db.buscar_notas_ativas_por_texto_tratativa(texto))


def consulta_historico(nf):
    """Linhas do Historico (notas ja resolvidas) com esse numero de NF, da mais recente."""
    conn = db.get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT cliente, sigla, resolvido_em FROM historico WHERE nf_numero=? ORDER BY id DESC", (nf,))
        return cur.fetchall()
    finally:
        conn.close()


def mensagem_nao_encontrada(texto):
    if not texto.strip().isdigit():
        return "Digite o número da NF (só dígitos) para buscar."
    msg = "A NF %s ainda não foi inserida (não há nota ativa com esse número)." % int(texto)
    hist = consulta_historico(int(texto))
    if hist:
        h = hist[0]
        data = (h["resolvido_em"] or "")[:10]
        if len(data) == 10 and data[4] == "-":
            data = "%s/%s/%s" % (data[8:10], data[5:7], data[0:4])
        msg += "\n\nAtenção: ela consta no Histórico como já resolvida (%s - %s, em %s)." % (
            h["cliente"], h["sigla"], data)
    return msg


class DialogoAcoesNota(tk.Toplevel):
    """Mostra a nota encontrada e a lista de acoes. Enter ou duplo clique executa a acao
    escolhida na janela `janela` (JanelaClientesCnpj.executar_acao_nota); Esc fecha."""

    def __init__(self, janela, notas):
        tk.Toplevel.__init__(self, janela)
        self.janela = janela
        self.notas = list(notas)
        self.transient(janela)
        self.title("NF já inserida")
        corpo = ttk.Frame(self, padding=14)
        corpo.pack(fill="both", expand=True)

        self.lbl_titulo = ttk.Label(corpo, font=("Segoe UI", 11, "bold"))
        self.lbl_titulo.pack(anchor="w")
        self.combo = None
        if len(self.notas) > 1:
            ttk.Label(corpo, text="Há %d notas com esse número. Escolha:" % len(self.notas)).pack(
                anchor="w", pady=(6, 2))
            self.combo = ttk.Combobox(corpo, state="readonly", width=52, values=[
                "%s  •  %s  •  %s" % (n["cliente"], n["sigla"], n["ocorrencia"]) for n in self.notas])
            self.combo.current(0)
            self.combo.pack(anchor="w", fill="x")
            self.combo.bind("<<ComboboxSelected>>", lambda e: self._atualizar())
        self.lbl_detalhe = ttk.Label(corpo, foreground=tema.PALETA["suave"], justify="left")
        self.lbl_detalhe.pack(anchor="w", pady=(6, 8))
        self.lista = tk.Listbox(corpo, activestyle="dotbox", exportselection=False, width=46)
        self.lista.pack(fill="both", expand=True)
        self.lista.bind("<Return>", self._executar)
        self.lista.bind("<KP_Enter>", self._executar)
        self.lista.bind("<Double-Button-1>", self._executar)
        rodape = ttk.Frame(corpo)
        rodape.pack(fill="x", pady=(10, 0))
        ttk.Label(rodape, text="Enter executa • Esc fecha", foreground=tema.PALETA["suave"]).pack(side="left")
        ttk.Button(rodape, text="Fechar", command=self.destroy).pack(side="right")
        self._atualizar()
        self.widget_foco = self.lista
        self._posicionar(janela)
        self.after(30, self._focar)

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
            self.lista.focus_set()
        except tk.TclError:
            pass

    def _posicionar(self, janela):
        try:
            self.update_idletasks()
            x = janela.winfo_rootx() + max(0, (janela.winfo_width() - self.winfo_reqwidth()) // 2)
            y = janela.winfo_rooty() + max(0, (janela.winfo_height() - self.winfo_reqheight()) // 3)
            self.geometry("+%d+%d" % (x, y))
            janela.app._garantir_visivel(self)
        except tk.TclError:
            pass

    def nota_atual(self):
        indice = self.combo.current() if self.combo is not None else 0
        return self.notas[max(0, indice)]

    def _atualizar(self):
        nota = self.nota_atual()
        self.lbl_titulo.configure(text="NF %s já foi inserida" % nota["nf_numero"])
        dias = dias_em_tratativas(nota["criado_em"])
        self.lbl_detalhe.configure(text="Remetente: %s   •   Sigla: %s\nOcorrência: %s   •   %s em tratativas" % (
            nota["cliente"], nota["sigla"], nota["ocorrencia"], "%s dia(s)" % dias))
        self.lista.delete(0, "end")
        self._chaves = []
        for chave, rotulo in acoes_da_nota(nota):
            self.lista.insert("end", "  " + rotulo)
            self._chaves.append(chave)
        self.lista.configure(height=len(self._chaves))
        self.lista.selection_set(0)
        self.lista.activate(0)

    def _executar(self, event=None):
        selecao = self.lista.curselection()
        if not selecao:
            return "break"
        chave = self._chaves[selecao[0]]
        nota_id = self.nota_atual()["id"]
        janela = self.janela
        self.destroy()
        janela.executar_acao_nota(nota_id, chave)
        return "break"
