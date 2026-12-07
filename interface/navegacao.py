# -*- coding: utf-8 -*-
"""
navegacao.py
Navegacao por teclado dos botoes, valendo para o sistema inteiro (nenhuma tela precisa repetir isto):

  * Tab / Shift+Tab percorrem os botoes na ordem em que aparecem (o Tk ja faz; aqui so garantimos
    que todos aceitam foco e que o foco aparece);
  * Enter e Espaco acionam o botao que esta com o foco (o ttk so aciona com Espaco);
  * Esquerda/Direita (e Cima/Baixo, quando os botoes quebraram de linha) andam entre os botoes do
    MESMO grupo (a mesma barra de botoes), sem nunca capturar as setas de campos de texto, listas,
    tabelas ou caixas de sugestoes: so vale quando o foco ja esta num botao.
"""

import tkinter as tk

CLASSES_BOTAO = ("TButton", "Button")


def _eh_botao(w):
    try:
        return w.winfo_class() in CLASSES_BOTAO and w.winfo_ismapped() and str(w.cget("state")) != "disabled"
    except tk.TclError:
        return False


def _botoes_do_grupo(botao):
    """Botoes visiveis que ficam na mesma barra que `botao`: sobe ate 3 niveis, ate achar um
    contenedor com mais de um botao (barras fluidas guardam cada botao num quadro proprio)."""
    nivel = botao.master
    for _ in range(3):
        if nivel is None or nivel is nivel.winfo_toplevel():
            break
        achados = _botoes_em(nivel)
        if len(achados) > 1:
            return achados
        nivel = nivel.master
    return [botao]


def _botoes_em(contenedor):
    achados = []
    pilha = list(contenedor.winfo_children())
    while pilha:
        w = pilha.pop(0)
        if _eh_botao(w):
            achados.append(w)
        elif w.winfo_class() in ("TFrame", "Frame"):
            pilha[0:0] = w.winfo_children()
    return achados


def _ordem_de_leitura(botoes):
    """Esquerda->direita, de cima para baixo; botoes na mesma linha (diferenca pequena de y) juntos."""
    return sorted(botoes, key=lambda b: (round(b.winfo_rooty() / 12), b.winfo_rootx()))


def _mover(evento, passo_h=0, passo_v=0):
    botao = evento.widget
    grupo = _ordem_de_leitura(_botoes_do_grupo(botao))
    if len(grupo) < 2 or botao not in grupo:
        return None
    n = grupo.index(botao)
    if passo_h:
        destino = grupo[(n + passo_h) % len(grupo)]
    else:
        linha = round(botao.winfo_rooty() / 12)
        outras = [b for b in grupo if round(b.winfo_rooty() / 12) != linha and
                  (round(b.winfo_rooty() / 12) - linha) * passo_v > 0]
        if not outras:
            return None
        proxima = min((round(b.winfo_rooty() / 12) - linha) * passo_v for b in outras)
        candidatos = [b for b in outras if (round(b.winfo_rooty() / 12) - linha) * passo_v == proxima]
        destino = min(candidatos, key=lambda b: abs(b.winfo_rootx() - botao.winfo_rootx()))
    destino.focus_set()
    return "break"


def _acionar(evento):
    botao = evento.widget
    try:
        if str(botao.cget("state")) == "disabled":
            return "break"
        botao.invoke()
    except tk.TclError:
        pass
    return "break"


def instalar(raiz):
    """Liga o comportamento a TODOS os botoes (existentes e futuros) por bindtag de classe."""
    for classe in CLASSES_BOTAO:
        raiz.bind_class(classe, "<Return>", _acionar)
        raiz.bind_class(classe, "<KP_Enter>", _acionar)
        raiz.bind_class(classe, "<Left>", lambda e: _mover(e, passo_h=-1))
        raiz.bind_class(classe, "<Right>", lambda e: _mover(e, passo_h=1))
        raiz.bind_class(classe, "<Up>", lambda e: _mover(e, passo_v=-1))
        raiz.bind_class(classe, "<Down>", lambda e: _mover(e, passo_v=1))
    # tk.Button nao desenha foco por padrao no Windows: contorno visivel e aceita Tab
    raiz.option_add("*Button.highlightThickness", 2)
    raiz.option_add("*Button.takeFocus", 1)
