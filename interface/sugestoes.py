# -*- coding: utf-8 -*-
"""
sugestoes.py
Ferramentas de digitacao dos campos de texto do sistema:

  * ordenar_alfabetico / filtrar_sugestoes - ordem alfabetica sem diferenciar maiusculas nem
    acentos (A, Á, B...), usada em todas as listas de ocorrencias;
  * CampoSugestoes - sugestoes enquanto o usuario digita, em uma lista suspensa que NAO rouba o
    foco do campo (a seta do combobox continua abrindo a lista completa, como sempre);
  * instalar_edicao - desfazer/refazer, apagar palavra, selecionar tudo e demais atalhos de
    edicao dentro de um campo de uma linha (ttk.Entry / ttk.Combobox);
  * selecionar_tudo.

Nenhuma tecla de edicao e bloqueada: a lista de sugestoes so toma Cima/Baixo/Enter/Esc enquanto
estiver aberta, e fecha ao sair do campo.
"""

import tkinter as tk
import unicodedata

from interface import atalhos_teclado
from interface import tema


def sem_acento(texto):
    base = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in base if unicodedata.category(c) != "Mn")


def chave_alfabetica(texto):
    return (sem_acento(texto).casefold(), texto.casefold(), texto)


def ordenar_alfabetico(itens):
    """Sem repeticoes (ignorando maiusculas) e em ordem alfabetica (sem diferenciar acentos)."""
    vistos, saida = set(), []
    for item in itens:
        item = (item or "").strip()
        if item and item.casefold() not in vistos:
            vistos.add(item.casefold())
            saida.append(item)
    return sorted(saida, key=chave_alfabetica)


def filtrar_sugestoes(texto, itens):
    """Itens que contem o texto (sem diferenciar maiusculas/acentos), em ordem alfabetica."""
    alvo = sem_acento((texto or "").strip()).casefold()
    todos = ordenar_alfabetico(itens)
    if not alvo:
        return todos
    return [i for i in todos if alvo in sem_acento(i).casefold()]


def melhor_indice(texto, sugestoes):
    """Qual sugestao fica destacada: a primeira que COMECA pelo texto; senao, a primeira da lista."""
    alvo = sem_acento((texto or "").strip()).casefold()
    for n, s in enumerate(sugestoes):
        if alvo and sem_acento(s).casefold().startswith(alvo):
            return n
    return 0


# ---------------------------------------------------------------------------------------------
def selecionar_tudo(widget):
    try:
        if isinstance(widget, tk.Text):
            widget.tag_add("sel", "1.0", "end-1c")
            widget.mark_set("insert", "end-1c")
        else:
            widget.select_range(0, tk.END)
            widget.icursor(tk.END)
    except tk.TclError:
        pass
    return "break"


def instalar_edicao(widget):
    """Campo de uma linha com desfazer/refazer proprios (o Entry do Tk nao tem), apagar palavra
    anterior/seguinte e os atalhos globais valendo dentro do campo. Teclas configuraveis em
    Editar > Configurar atalhos de teclado."""
    if getattr(widget, "_edicao_instalada", False):
        return
    widget._edicao_instalada = True
    widget._undo_stack = []
    widget._redo_stack = []
    widget._ultimo_valor_undo = widget.get()

    def registrar_mudanca(event=None):
        atual = widget.get()
        if atual != widget._ultimo_valor_undo:
            widget._undo_stack.append(widget._ultimo_valor_undo)
            if len(widget._undo_stack) > 100:
                widget._undo_stack.pop(0)
            widget._redo_stack.clear()
            widget._ultimo_valor_undo = atual

    def trocar_texto(novo):
        widget.delete(0, tk.END)
        widget.insert(0, novo)
        widget._ultimo_valor_undo = novo

    def desfazer(event=None):
        if not widget._undo_stack:
            return None                      # nada a desfazer no campo: deixa a acao da janela agir
        widget._redo_stack.append(widget.get())
        trocar_texto(widget._undo_stack.pop())
        return "break"

    def refazer(event=None):
        if widget._redo_stack:
            widget._undo_stack.append(widget.get())
            trocar_texto(widget._redo_stack.pop())
        return "break"

    widget.bind("<KeyRelease>", registrar_mudanca, add="+")
    atalhos_teclado.ligar_campo(widget, {
        "desfazer_texto": desfazer, "refazer_texto": refazer,
        "apagar_palavra_anterior": excluir_palavra_anterior,
        "apagar_palavra_seguinte": excluir_palavra_seguinte})


def excluir_palavra_anterior(event):
    widget = event.widget
    texto = widget.get()
    pos = widget.index(tk.INSERT)
    i = pos
    while i > 0 and texto[i - 1] == " ":
        i -= 1
    while i > 0 and texto[i - 1] != " ":
        i -= 1
    widget.delete(i, pos)
    return "break"


def excluir_palavra_seguinte(event):
    widget = event.widget
    texto = widget.get()
    pos = widget.index(tk.INSERT)
    n = len(texto)
    i = pos
    while i < n and texto[i] == " ":
        i += 1
    while i < n and texto[i] != " ":
        i += 1
    widget.delete(pos, i)
    return "break"


# ---------------------------------------------------------------------------------------------
_TECLAS_QUE_NAO_DIGITAM = {
    "Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next", "Return", "KP_Enter", "Escape", "Tab",
    "ISO_Left_Tab", "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Caps_Lock",
    "Num_Lock", "Insert", "Menu", "Win_L", "Win_R", "Meta_L", "Meta_R",
}
MAXIMO_LINHAS = 8


class CampoSugestoes:
    """Liga sugestoes de digitacao a um ttk.Combobox editavel.

    obter_itens(): devolve os itens disponiveis (qualquer ordem; aqui ficam em ordem alfabetica).
    ao_confirmar(texto): chamada quando o usuario escolhe uma sugestao (Enter ou clique).
    primeiro_fixo: item que fica sempre no topo da lista da seta (ex.: "Todas as ocorrências").
    selecionar_ao_clicar: o primeiro clique no campo seleciona o texto inteiro.

    Digitar mostra as sugestoes; Cima/Baixo escolhem; Enter confirma; Esc fecha so a lista;
    a seta do combobox continua abrindo a lista COMPLETA.
    """

    def __init__(self, combo, obter_itens, ao_confirmar=None, primeiro_fixo=None, selecionar_ao_clicar=True):
        self.combo = combo
        self.obter_itens = obter_itens
        self.ao_confirmar = ao_confirmar
        self.primeiro_fixo = primeiro_fixo
        self._popup = None
        self._lista = None
        self._sugestoes = []
        self.atualizar_valores()
        # bindtag proprio ANTES das demais: so ele decide se Cima/Baixo/Enter/Esc sao seus
        # (lista aberta) ou seguem para quem ja estava ligado ao campo (navegacao entre campos etc.)
        self._tag = "CampoSugestoes%s" % id(self)
        combo.bindtags((self._tag,) + tuple(combo.bindtags()))
        combo.bind_class(self._tag, "<KeyPress-Up>", lambda e: self._mover(-1))
        combo.bind_class(self._tag, "<KeyPress-Down>", lambda e: self._mover(1))
        combo.bind_class(self._tag, "<KeyPress-Return>", self._enter)
        combo.bind_class(self._tag, "<KeyPress-KP_Enter>", self._enter)
        combo.bind_class(self._tag, "<KeyPress-Escape>", self._esc)
        combo.bind_class(self._tag, "<KeyPress-Tab>", lambda e: self.fechar() and None)
        combo.bind("<KeyRelease>", self._ao_digitar, add="+")
        combo.bind("<FocusOut>", lambda e: combo.after(150, self._fechar_se_perdeu_foco), add="+")
        combo.bind("<<ComboboxSelected>>", lambda e: self.fechar(), add="+")
        combo.bind("<Destroy>", lambda e: self.fechar(), add="+")
        if selecionar_ao_clicar:
            combo.bind("<ButtonPress-1>", self._ao_clicar, add="+")

    # -- lista completa (seta) ---------------------------------------------------------------
    def atualizar_valores(self):
        itens = ordenar_alfabetico(self.obter_itens())
        if self.primeiro_fixo:
            itens = [self.primeiro_fixo] + [i for i in itens if i.casefold() != self.primeiro_fixo.casefold()]
        self.combo["values"] = itens

    # -- digitacao ---------------------------------------------------------------------------
    def _ao_digitar(self, event):
        if event.keysym in _TECLAS_QUE_NAO_DIGITAM or (event.state & 0x4 and event.keysym.lower() in "acvxyz"):
            return
        self.mostrar()

    def sugestoes_para(self, texto):
        itens = list(self.obter_itens())
        # "Todas as ocorrências" nao e uma ocorrencia: so sugere se o texto COMECA como ela
        if self.primeiro_fixo and sem_acento(self.primeiro_fixo).casefold().startswith(
                sem_acento((texto or "").strip()).casefold()):
            itens.append(self.primeiro_fixo)
        return filtrar_sugestoes(texto, itens)

    def mostrar(self):
        texto = self.combo.get()
        sugestoes = self.sugestoes_para(texto) if texto.strip() else []
        if not sugestoes or (len(sugestoes) == 1 and sugestoes[0].casefold() == texto.strip().casefold()):
            self.fechar()
            return
        self._sugestoes = sugestoes
        if self._popup is None:
            self._criar_popup()
        self._lista.delete(0, tk.END)
        for s in sugestoes:
            self._lista.insert(tk.END, s)
        self._lista.configure(height=min(len(sugestoes), MAXIMO_LINHAS))
        self._destacar(melhor_indice(texto, sugestoes))
        self._posicionar()

    def _criar_popup(self):
        p = tema.PALETA
        self._popup = tk.Toplevel(self.combo)
        self._popup.overrideredirect(True)
        self._popup.configure(background=p["borda"])
        self._lista = tk.Listbox(self._popup, exportselection=False, activestyle="none", borderwidth=0,
                                 highlightthickness=0, background=p["campo"], foreground=p["texto"],
                                 selectbackground=p["acento"], selectforeground="#ffffff",
                                 font=(tema.FONTE, 10))
        self._lista.pack(padx=1, pady=1, fill="both", expand=True)
        self._lista.bind("<ButtonRelease-1>", self._clique)
        self._lista.bind("<Motion>", lambda e: self._destacar(self._lista.nearest(e.y)))

    def _posicionar(self):
        self.combo.update_idletasks()
        x = self.combo.winfo_rootx()
        y = self.combo.winfo_rooty() + self.combo.winfo_height()
        largura = max(self.combo.winfo_width(), 160)
        self._popup.update_idletasks()
        altura = self._popup.winfo_reqheight()
        tela_a = self.combo.winfo_screenheight()
        if y + altura > tela_a:                                  # sem espaco embaixo: abre em cima
            y = max(0, self.combo.winfo_rooty() - altura)
        self._popup.geometry("%dx%d+%d+%d" % (largura, altura, x, y))
        self._popup.lift()

    def _destacar(self, indice):
        if not self._lista or not self._sugestoes:
            return
        indice = max(0, min(indice, len(self._sugestoes) - 1))
        self._lista.selection_clear(0, tk.END)
        self._lista.selection_set(indice)
        self._lista.activate(indice)
        self._lista.see(indice)

    @property
    def aberta(self):
        return self._popup is not None and self._popup.winfo_exists() and bool(self._sugestoes)

    @property
    def destacada(self):
        if not self.aberta:
            return None
        selecao = self._lista.curselection()
        return self._sugestoes[selecao[0]] if selecao else None

    def _mover(self, passo):
        if not self.aberta:
            return None
        selecao = self._lista.curselection()
        atual = selecao[0] if selecao else -1
        self._destacar((atual + passo) % len(self._sugestoes))
        return "break"

    def _enter(self, event):
        if not self.aberta:
            return None
        self.escolher(self.destacada)
        return "break"

    def _esc(self, event):
        if not self.aberta:
            return None
        self.fechar()
        return "break"           # Esc fecha so a lista; a janela continua aberta

    def _clique(self, event):
        indice = self._lista.nearest(event.y)
        if 0 <= indice < len(self._sugestoes):
            self.escolher(self._sugestoes[indice])

    def escolher(self, texto):
        if texto is None:
            return
        self.combo.set(texto)
        self.combo.icursor(tk.END)
        self.fechar()
        self.combo.focus_set()
        if self.ao_confirmar:
            self.ao_confirmar(texto)

    def fechar(self):
        if self._popup is not None:
            try:
                self._popup.destroy()
            except tk.TclError:
                pass
        self._popup = self._lista = None
        self._sugestoes = []
        return True

    def _fechar_se_perdeu_foco(self):
        try:
            if self.combo.focus_get() is not self.combo:
                self.fechar()
        except (tk.TclError, KeyError):
            self.fechar()

    # -- clique no campo ---------------------------------------------------------------------
    def _ao_clicar(self, event):
        """Primeiro clique (campo sem foco): seleciona o texto todo para digitar por cima. O clique
        na seta continua abrindo a lista completa."""
        if self.combo.focus_get() is self.combo:
            return
        self.combo.after_idle(lambda: selecionar_tudo(self.combo))
