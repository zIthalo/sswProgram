# -*- coding: utf-8 -*-
"""
atalhos.py
Atalhos de teclado do sistema: lista de TODAS as acoes com atalho, o atalho padrao de cada uma,
as escolhas do usuario (arquivo "atalhos.json" ao lado do banco, nunca vai para o repositorio)
e as regras de validacao/conflito. Nao depende de Tkinter (a parte de tela esta em
interface/atalhos_teclado.py e interface/config_atalhos.py).

Um atalho e um texto como "Ctrl+A", "Alt+C", "F5", "Ctrl+Shift+Up", "Esc", "Enter".
Texto vazio = a acao esta sem atalho.
"""

import json
import os
import sys
from collections import namedtuple

from nucleo import database as db

NOME_ARQUIVO = "atalhos.json"

Acao = namedtuple("Acao", "id grupo rotulo padrao escopos")

# Onde cada atalho vale:
#   global           qualquer janela do sistema
#   principal        janela principal
#   lista            janela principal, com o foco na lista de notas
#   clientes         janela "Clientes e CNPJ"
#   clientes_tabela  janela "Clientes e CNPJ", com o foco na tabela
#   texto            dentro dos campos de texto (formulario, busca, caixas de atualizacao)
ROTULO_ESCOPO = {
    "global": "Qualquer janela", "principal": "Janela principal", "lista": "Lista de notas",
    "clientes": "Clientes e CNPJ", "clientes_tabela": "Tabela de Clientes",
    "texto": "Campos de texto",
}

G_GERAL, G_LISTA, G_CNPJ, G_TEXTO = "Geral", "Lista de notas", "Clientes e CNPJ", "Edição de texto"

ACOES = (
    Acao("nova_nota", G_GERAL, "Nova nota (limpa o formulário e vai ao campo NF)", "Ctrl+A", ("principal",)),
    Acao("buscar", G_GERAL, "Ir para a busca", "Ctrl+F", ("principal",)),
    Acao("atualizar", G_GERAL, "Atualizar lista", "F5", ("principal",)),
    Acao("desfazer", G_GERAL, "Desfazer última alteração", "Ctrl+Z", ("principal", "clientes_tabela")),
    Acao("clientes_cnpj", G_GERAL, "Abrir Clientes e CNPJ", "Alt+C", ("global",)),
    Acao("fechar_janela", G_GERAL, "Fechar a janela extra / recolher o formulário", "Esc", ("global",)),
    Acao("nota_anterior", G_LISTA, "Nota anterior", "Up", ("lista",)),
    Acao("nota_seguinte", G_LISTA, "Próxima nota", "Down", ("lista",)),
    Acao("nova_atualizacao", G_LISTA, "Nova atualização na nota selecionada", "Enter", ("lista",)),
    Acao("resolver_nota", G_LISTA, "Marcar a nota selecionada como resolvida", "Delete", ("lista",)),
    Acao("copiar_selecao", G_LISTA, "Copiar o texto selecionado na nota", "Ctrl+C", ("lista",)),
    Acao("buscar_nf", G_CNPJ, "Buscar NF", "Ctrl+F", ("clientes",)),
    Acao("editar_celula", G_CNPJ, "Editar a célula selecionada", "F2", ("clientes_tabela",)),
    Acao("excluir_linha", G_CNPJ, "Excluir a linha selecionada", "Delete", ("clientes_tabela",)),
    Acao("linha_acima", G_CNPJ, "Mover a linha para cima", "Ctrl+Up", ("clientes_tabela",)),
    Acao("linha_abaixo", G_CNPJ, "Mover a linha para baixo", "Ctrl+Down", ("clientes_tabela",)),
    Acao("desfazer_texto", G_TEXTO, "Desfazer (dentro do campo)", "Ctrl+Z", ("texto",)),
    Acao("refazer_texto", G_TEXTO, "Refazer (dentro do campo)", "Ctrl+Y", ("texto",)),
    Acao("apagar_palavra_anterior", G_TEXTO, "Apagar a palavra anterior", "Ctrl+Backspace", ("texto",)),
    Acao("apagar_palavra_seguinte", G_TEXTO, "Apagar a palavra seguinte", "Ctrl+Delete", ("texto",)),
)
POR_ID = {a.id: a for a in ACOES}
GRUPOS = (G_GERAL, G_LISTA, G_CNPJ, G_TEXTO)

# Situacoes reais em que um atalho vale (para detectar conflitos entre acoes).
_SITUACOES = {
    "global": {"P", "L", "C", "CT", "X", "O"},
    "principal": {"P", "L"}, "lista": {"L"},
    "clientes": {"C", "CT"}, "clientes_tabela": {"CT"},
    "texto": {"X"},
}

_MODIFICADORES = ("Ctrl", "Alt", "Shift")
_SOZINHAS_OK = {"Esc", "Delete", "Up", "Down", "Enter", "Insert", "PageUp", "PageDown", "Home", "End"} | {
    "F%d" % n for n in range(1, 13)}
_RESERVADAS = {"Ctrl+V", "Ctrl+X", "Alt+F4"}

# Nomes de teclas (keysym do Tk) -> nome mostrado/gravado
_NOMES = {"Return": "Enter", "KP_Enter": "Enter", "Escape": "Esc", "BackSpace": "Backspace",
          "Prior": "PageUp", "Next": "PageDown", "space": "Space", "KP_Delete": "Delete",
          "KP_Up": "Up", "KP_Down": "Down", "KP_Home": "Home", "KP_End": "End",
          "KP_Insert": "Insert", "KP_Prior": "PageUp", "KP_Next": "PageDown"}
SO_MODIFICADORA = {"Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Meta_L", "Meta_R",
                   "Super_L", "Super_R", "Caps_Lock", "Num_Lock", "Scroll_Lock", "ISO_Level3_Shift",
                   "Mode_switch", "Win_L", "Win_R"}

_estado = {}          # id -> atalho atual
_observadores = []


# ----------------------------------------------------------------------
# Teclas
# ----------------------------------------------------------------------
def chave_do_evento(state, keysym, windows=None):
    """Atalho (texto) de um evento de teclado do Tk, ou None se for so uma tecla modificadora."""
    if keysym in SO_MODIFICADORA or not keysym:
        return None
    if windows is None:
        windows = sys.platform.startswith("win")
    alt = bool(state & (0x20000 if windows else 0x8))     # Alt: bit proprio no Windows, Mod1 no X11
    partes = []
    if state & 0x4:
        partes.append("Ctrl")
    if alt:
        partes.append("Alt")
    if state & 0x1:
        partes.append("Shift")
    tecla = _NOMES.get(keysym, keysym)
    if len(tecla) == 1:
        tecla = tecla.upper()
    elif tecla.startswith("F") and tecla[1:].isdigit():
        tecla = tecla.upper()
    partes.append(tecla)
    return "+".join(partes)


def normalizar(texto):
    """'ctrl + a' -> 'Ctrl+A'; ordem dos modificadores fixa. '' se vazio."""
    partes = [p.strip() for p in (texto or "").replace(" ", "").split("+") if p.strip()]
    if not partes:
        return ""
    tecla = partes[-1]
    mods = {p.lower() for p in partes[:-1]}
    tecla = _NOMES.get(tecla, tecla)
    if len(tecla) == 1:
        tecla = tecla.upper()
    else:
        tecla = tecla[:1].upper() + tecla[1:] if not tecla.upper().startswith("F") or not tecla[1:].isdigit() \
            else tecla.upper()
    ordem = [m for m in _MODIFICADORES if m.lower() in mods]
    return "+".join(ordem + [tecla])


def validar(chave):
    """(True, "") se o atalho pode ser usado; senao (False, motivo em portugues)."""
    chave = normalizar(chave)
    if not chave:
        return True, ""
    partes = chave.split("+")
    tecla, mods = partes[-1], partes[:-1]
    if chave in _RESERVADAS:
        return False, "%s é reservado pelo Windows/edição de texto." % chave
    if not mods and tecla not in _SOZINHAS_OK:
        return False, ("Letras, números e símbolos sozinhos não podem ser atalho (atrapalhariam a digitação). "
                       "Use Ctrl ou Alt junto, ou uma tecla como F5, Delete, Esc.")
    if mods == ["Shift"] and len(tecla) == 1:
        return False, "Shift + letra é digitação normal. Use Ctrl ou Alt junto."
    return True, ""


def _situacoes(acao):
    s = set()
    for e in acao.escopos:
        s |= _SITUACOES[e]
    return s


def conflitos(acao_id, chave):
    """Ids de OUTRAS acoes que usam o mesmo atalho em situacoes que se sobrepoem."""
    chave = normalizar(chave)
    if not chave:
        return []
    minha = _situacoes(POR_ID[acao_id])
    return [a.id for a in ACOES
            if a.id != acao_id and _estado.get(a.id) == chave and _situacoes(a) & minha]


def acoes_da_chave(chave):
    """Ids das acoes cujo atalho atual e `chave`."""
    return [a.id for a in ACOES if _estado.get(a.id) == chave]


# ----------------------------------------------------------------------
# Estado e arquivo
# ----------------------------------------------------------------------
def caminho_arquivo():
    return os.path.join(os.path.dirname(db.get_db_path()), NOME_ARQUIVO)


def carregar():
    """Le o arquivo do usuario (se houver e estiver valido) por cima dos padroes. Nunca falha."""
    _estado.clear()
    del _observadores[:]
    for a in ACOES:
        _estado[a.id] = a.padrao
    try:
        with open(caminho_arquivo(), encoding="utf-8") as arq:
            dados = json.load(arq).get("teclas", {})
        for aid, chave in dados.items():
            if aid in POR_ID and isinstance(chave, str) and validar(chave)[0]:
                _estado[aid] = normalizar(chave)
    except (OSError, ValueError, AttributeError, TypeError):
        pass


def salvar():
    """Grava so o que difere do padrao. Retorna True/False; nunca levanta excecao."""
    try:
        teclas = {a.id: _estado.get(a.id, "") for a in ACOES if _estado.get(a.id, "") != a.padrao}
        with open(caminho_arquivo(), "w", encoding="utf-8") as arq:
            json.dump({"versao": 1, "teclas": teclas}, arq, ensure_ascii=False, indent=1)
        return True
    except (OSError, ValueError, TypeError):
        return False


def on_change(funcao):
    _observadores.append(funcao)


def off_change(funcao):
    if funcao in _observadores:
        _observadores.remove(funcao)


def _avisar():
    for f in list(_observadores):
        try:
            f()
        except Exception:      # um observador quebrado (janela fechada) nao pode travar os outros
            pass


def chave(acao_id):
    return _estado.get(acao_id, POR_ID[acao_id].padrao)


def texto(acao_id):
    """Atalho para mostrar na tela ('Ctrl+A'); '' se a acao esta sem atalho."""
    return chave(acao_id)


def texto_maiusculo(acao_id):
    """Para rotulos no estilo 'NF (CTRL + A):'."""
    return chave(acao_id).upper().replace("+", " + ")


def definir(acao_id, nova):
    """Define o atalho (ja validado) e grava. Retorna True se gravou no arquivo."""
    _estado[acao_id] = normalizar(nova)
    ok = salvar()
    _avisar()
    return ok


def restaurar(acao_id):
    return definir(acao_id, POR_ID[acao_id].padrao)


def restaurar_todos():
    for a in ACOES:
        _estado[a.id] = a.padrao
    ok = salvar()
    _avisar()
    return ok
