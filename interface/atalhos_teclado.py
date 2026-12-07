# -*- coding: utf-8 -*-
"""
Despacho dos atalhos de teclado (os atalhos em si estao em nucleo/atalhos.py).

Um UNICO manipulador de teclado (bind_all) descobre qual atalho foi digitado e executa a acao
correspondente, conforme onde o usuario esta (janela principal, lista de notas, Clientes e CNPJ,
campo de texto). Assim, trocar um atalho na tela de configuracao vale na hora, sem religar nada.

  * registrar(acao_id, funcao)   - a janela principal registra o que cada acao faz;
  * ligar_campo(widget, funcoes) - campos de texto: o mesmo despacho vale DENTRO do campo (antes dos
                                   atalhos padrao do Tk, como o Ctrl+F do Entry) e as acoes de
                                   edicao de texto ('texto') ficam disponiveis;
  * marcar_escopo(widget, "lista") - diz que o widget (e seus filhos) e a lista de notas / a tabela.

A funcao de uma acao recebe o evento e devolve "break" (ou qualquer valor que nao seja None) quando
tratou a tecla; devolver None deixa a tecla seguir seu caminho normal.
"""

import tkinter as tk

from nucleo import atalhos

_funcoes = {}   # acao_id -> funcao(event)

# letra da situacao em que cada escopo vale
_LETRA_ESCOPO = {"global": "G", "principal": "P", "lista": "L", "clientes": "C",
                 "clientes_tabela": "CT", "texto": "X"}


def registrar(acao_id, funcao):
    _funcoes[acao_id] = funcao


def instalar(raiz):
    """Liga o manipulador a todas as janelas da aplicacao `raiz`."""
    raiz.bind_all("<KeyPress>", despachar, add="+")


def marcar_escopo(widget, letra):
    """letra: 'L' (lista de notas) ou 'CT' (tabela de Clientes e CNPJ)."""
    widget._escopo_atalhos = letra


def ligar_campo(widget, funcoes_texto=None):
    """Campo de texto: despacha os atalhos dentro dele. funcoes_texto: {acao_id: funcao(event)}
    para as acoes de edicao (desfazer_texto, refazer_texto, apagar_palavra_*)."""
    widget._cb_texto = dict(funcoes_texto or {})
    widget.bind("<KeyPress>", despachar, add="+")


def _situacoes(widget):
    s = {"G"}
    try:
        topo = widget.winfo_toplevel()
    except (AttributeError, KeyError, tk.TclError):
        return s, None
    if isinstance(topo, tk.Tk):
        s.add("P")
    atual = widget
    while atual is not None and atual is not topo:
        letra = getattr(atual, "_escopo_atalhos", None)
        if letra:
            s.add(letra)
        atual = getattr(atual, "master", None)
    if getattr(topo, "escopo_atalhos", None) == "clientes":
        s.add("C")
    if hasattr(widget, "_cb_texto"):
        s.add("X")
    return s, topo


def _funcao_da_acao(acao_id, widget, topo):
    if "texto" in atalhos.POR_ID[acao_id].escopos:
        return getattr(widget, "_cb_texto", {}).get(acao_id)
    funcao = _funcoes.get(acao_id)
    if funcao is None and topo is not None:
        funcao = getattr(topo, "atalho_" + acao_id, None)   # acoes de uma janela (ex.: Clientes e CNPJ)
    return funcao


EDICAO_NATIVA = {"Ctrl+A", "Ctrl+C", "Ctrl+V", "Ctrl+X"}
_CLASSES_CAMPO = {"Entry", "TEntry", "TCombobox", "Spinbox", "TSpinbox"}


def _eh_campo_editavel(widget):
    classe = widget.winfo_class()
    if classe in _CLASSES_CAMPO:
        return True
    if classe == "Text":                       # caixas de texto editaveis (as notas sao so leitura)
        try:
            return str(widget.cget("state")) == "normal"
        except tk.TclError:
            return False
    return False


def despachar(event):
    widget = event.widget
    if not hasattr(widget, "winfo_toplevel"):
        return None
    chave = atalhos.chave_do_evento(event.state, event.keysym)
    if chave is None:
        return None
    ids = atalhos.acoes_da_chave(chave)
    if chave in EDICAO_NATIVA and _eh_campo_editavel(widget):
        # Dentro de um campo de texto, Ctrl+A/C/V/X sao de EDICAO (selecionar tudo, copiar, colar,
        # recortar): nenhuma acao do sistema (ex.: "Nova nota" em Ctrl+A) pode tomar essas teclas.
        ids = [i for i in ids if "texto" in atalhos.POR_ID[i].escopos]
        if not ids:
            if chave == "Ctrl+A":
                from interface.sugestoes import selecionar_tudo
                return selecionar_tudo(widget)
            return None                       # copiar/colar/recortar: o proprio Tk faz
    if not ids:
        return None
    situacoes, topo = _situacoes(widget)
    if "X" in situacoes:
        # dentro de um campo de texto, as acoes de EDICAO (desfazer o texto, apagar palavra...) vem antes
        # das acoes da janela (ex.: Ctrl+Z "Desfazer ultima alteracao" so vale se o campo nao tem o que desfazer)
        ids = sorted(ids, key=lambda i: "texto" not in atalhos.POR_ID[i].escopos)
    for acao_id in ids:
        escopos = atalhos.POR_ID[acao_id].escopos
        if not any(_LETRA_ESCOPO[e] in situacoes for e in escopos):
            continue
        funcao = _funcao_da_acao(acao_id, widget, topo)
        if funcao is None:
            continue
        resultado = funcao(event)
        if resultado is not None:
            return "break"
    return None
