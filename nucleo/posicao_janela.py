# -*- coding: utf-8 -*-
"""
posicao_janela.py
Guarda onde (e com que tamanho) a janela principal estava ao ser fechada,
para o sistema abrir no mesmo lugar da proxima vez.

O arquivo "janela_principal.json" fica ao lado do banco de dados (nunca vai
para o repositorio). Se o arquivo nao existe, esta corrompido ou a posicao
gravada ficou fora das telas atuais (monitor desligado, resolucao menor), o
sistema abre no tamanho padrao, sem erro.
"""

import json
import os
import re

from nucleo import database as db

NOME_ARQUIVO = "janela_principal.json"
MARGEM_VISIVEL = 100  # pixels da janela que precisam estar dentro da tela para a posicao valer

_PADRAO_GEOMETRIA = re.compile(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$")


def caminho_arquivo():
    return os.path.join(os.path.dirname(db.get_db_path()), NOME_ARQUIVO)


def interpretar_geometria(texto):
    """'920x680+10+20' -> (920, 680, 10, 20); None se o texto nao tiver esse formato."""
    m = _PADRAO_GEOMETRIA.match((texto or "").strip())
    return tuple(int(g) for g in m.groups()) if m else None


def formatar_geometria(largura, altura, x, y):
    # "+-5" e o jeito do Tk de dizer posicao negativa (monitor a esquerda/acima).
    return "%dx%d+%d+%d" % (largura, altura, x, y)


def carregar():
    """Retorna {"largura","altura","x","y","maximizada"} ou None."""
    try:
        with open(caminho_arquivo(), encoding="utf-8") as arq:
            dados = json.load(arq)
        estado = {k: int(dados[k]) for k in ("largura", "altura", "x", "y")}
        estado["maximizada"] = bool(dados.get("maximizada", False))
        return estado
    except (OSError, ValueError, KeyError, TypeError):
        return None


def salvar(largura, altura, x, y, maximizada):
    """Grava o estado. Retorna True/False; nunca levanta excecao (fechar o
    sistema nao pode falhar por causa disso)."""
    try:
        with open(caminho_arquivo(), "w", encoding="utf-8") as arq:
            json.dump({"largura": int(largura), "altura": int(altura), "x": int(x), "y": int(y),
                       "maximizada": bool(maximizada)}, arq)
        return True
    except (OSError, ValueError, TypeError):
        return False


def ajustar_a_tela(estado, tela_x, tela_y, tela_larg, tela_alt, min_larg=480, min_alt=400):
    """Valida o estado salvo contra a area de tela atual (area virtual, que
    inclui todos os monitores). Retorna (largura, altura, x, y) ou None se a
    posicao nao for mais utilizavel (entao o sistema abre no padrao).
    O tamanho e limitado ao da tela; a posicao so vale se um pedaco da barra
    de titulo da janela continuar visivel (para o usuario conseguir arrastar)."""
    if not estado:
        return None
    larg = max(min_larg, min(estado["largura"], tela_larg))
    alt = max(min_alt, min(estado["altura"], tela_alt))
    x, y = estado["x"], estado["y"]
    horizontal_ok = x + larg >= tela_x + MARGEM_VISIVEL and x <= tela_x + tela_larg - MARGEM_VISIVEL
    vertical_ok = tela_y <= y <= tela_y + tela_alt - 50
    if not (horizontal_ok and vertical_ok):
        return None
    return larg, alt, x, y


# ----------------------------------------------------------------------
# Janelas secundarias (ex.: Clientes e CNPJ): lembram a ultima posicao/tamanho e sempre
# cabem inteiras na area visivel do monitor (nenhum botao fica escondido fora da tela).
# ----------------------------------------------------------------------
NOME_ARQUIVO_SECUNDARIAS = "janelas_secundarias.json"
FOLGA_TITULO = 32      # altura aproximada da barra de titulo (fica acima do y da janela)
FOLGA_BORDA = 10       # bordas laterais/inferior da moldura


def caminho_arquivo_secundarias():
    return os.path.join(os.path.dirname(db.get_db_path()), NOME_ARQUIVO_SECUNDARIAS)


def _ler_secundarias():
    try:
        with open(caminho_arquivo_secundarias(), encoding="utf-8") as arq:
            dados = json.load(arq)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def carregar_secundaria(nome):
    """(largura, altura, x, y) gravados para a janela `nome`, ou None."""
    try:
        d = _ler_secundarias()[nome]
        return tuple(int(d[k]) for k in ("largura", "altura", "x", "y"))
    except (KeyError, ValueError, TypeError):
        return None


def salvar_secundaria(nome, largura, altura, x, y):
    """Grava a posicao da janela `nome`; nunca levanta excecao."""
    try:
        dados = _ler_secundarias()
        dados[nome] = {"largura": int(largura), "altura": int(altura), "x": int(x), "y": int(y)}
        with open(caminho_arquivo_secundarias(), "w", encoding="utf-8") as arq:
            json.dump(dados, arq)
        return True
    except (OSError, ValueError, TypeError):
        return False


def encaixar_na_area(largura, altura, x, y, area, min_larg=300, min_alt=240):
    """Ajusta (largura, altura, x, y) para a janela, MOLDURA INCLUIDA, caber inteira em `area`
    = (esquerda, topo, direita, base) da area util do monitor (sem a barra de tarefas).
    Se for maior que a area, encolhe; se estiver para fora, empurra para dentro."""
    esq, topo, dir_, base = area
    max_larg = max(1, dir_ - esq - 2 * FOLGA_BORDA)
    max_alt = max(1, base - topo - FOLGA_TITULO - FOLGA_BORDA)
    largura = min(max(largura, min(min_larg, max_larg)), max_larg)
    altura = min(max(altura, min(min_alt, max_alt)), max_alt)
    x = max(esq + FOLGA_BORDA, min(x, dir_ - FOLGA_BORDA - largura))
    y = max(topo + FOLGA_TITULO, min(y, base - FOLGA_BORDA - altura))
    return largura, altura, x, y


def area_util_do_monitor(ponto_x, ponto_y, fallback):
    """Area util (esq, topo, dir, base) do monitor que contem o ponto, descontada a barra de
    tarefas. No Windows consulta o sistema (varios monitores); em qualquer falha ou outro
    sistema devolve `fallback` (area virtual da tela, ja com folga para a barra)."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class _Info(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                            ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

            usuario = ctypes.windll.user32
            usuario.MonitorFromPoint.restype = wintypes.HANDLE
            monitor = usuario.MonitorFromPoint(wintypes.POINT(int(ponto_x), int(ponto_y)), 2)  # NEAREST
            info = _Info()
            info.cbSize = ctypes.sizeof(_Info)
            if monitor and usuario.GetMonitorInfoW(monitor, ctypes.byref(info)):
                r = info.rcWork
                if r.right > r.left and r.bottom > r.top:
                    return (r.left, r.top, r.right, r.bottom)
        except Exception:  # nunca impede a janela de abrir
            pass
    return fallback
