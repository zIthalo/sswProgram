# -*- coding: utf-8 -*-
"""
Tema visual do sistema: paleta, fonte e estilos ttk.

Somente estilo (cores, espacos, fontes): nenhum efeito, animacao ou imagem, por isso o
custo de desempenho e praticamente zero. Usa o tema "clam" do ttk (desenhado pelo proprio
Tk), que fica igual em qualquer Windows (7, 10, 11) - o tema nativo muda de um Windows
para outro.
"""

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# ---------------------------------------------------------------------------------------------
# Paletas. TODA cor da interface vem daqui (nada de #hex espalhado pelas telas). PALETA, LATERAL e
# CHIPS sao dicionarios "vivos": trocar o tema atualiza o conteudo deles (ver definir_modo), entao
# quem le tema.PALETA["texto"] sempre recebe a cor do tema atual.
# ---------------------------------------------------------------------------------------------
PALETA_CLARA = {
    "fundo": "#EEF1F6", "superficie": "#FFFFFF", "borda": "#E2E8F0", "texto": "#0F172A", "suave": "#64748B",
    "suave_forte": "#475569", "acento": "#4F46E5", "acento_hover": "#4338CA", "selecao": "#EEF2FF",
    "botao": "#F1F5F9", "botao_hover": "#E2E8F0", "borda_botao": "#CBD5E1", "rolagem": "#CBD5E1",
    "busca": "#FEF3A8", "selecao_texto": "#C7D2FE",
    "campo": "#FFFFFF", "linha_par": "#FFFFFF", "linha_impar": "#F8FAFC",
    "perigo": "#B91C1C", "alerta": "#9A4A07", "sucesso": "#166534", "link": "#0645AD",
    "dica_fundo": "#333333", "dica_texto": "#FFFFFF",
}
PALETA_ESCURA = {
    "fundo": "#1A1D23", "superficie": "#242932", "borda": "#363D4A", "texto": "#E4E8EE", "suave": "#9AA5B4",
    "suave_forte": "#B7C0CC", "acento": "#6366F1", "acento_hover": "#4F52D9", "selecao": "#2C3552",
    "botao": "#2E3542", "botao_hover": "#3B4455", "borda_botao": "#4A566B", "rolagem": "#4A566B",
    "busca": "#6B5A12", "selecao_texto": "#3F4F86",
    "campo": "#1D2129", "linha_par": "#242932", "linha_impar": "#2A303B",
    "perigo": "#F87171", "alerta": "#FBBF24", "sucesso": "#4ADE80", "link": "#8AB8FF",
    "dica_fundo": "#E4E8EE", "dica_texto": "#1A1D23",
}
LATERAL_CLARA = {"fundo": "#0F1729", "texto": "#F8FAFC", "suave": "#94A3B8", "linha": "#1E293B"}
LATERAL_ESCURA = {"fundo": "#12151B", "texto": "#F1F5F9", "suave": "#94A3B8", "linha": "#252B36"}

# Cores dos "chips" de tipo de ocorrencia (fundo, texto). Tipos sem cor propria usam CHIP_PADRAO.
CHIPS_CLARO = {
    "AGENDAMENTO": ("#FEF3C7", "#92400E"),
    "REENTREGA": ("#DBEAFE", "#1E40AF"),
    "LOCALIZAÇÃO": ("#EDE9FE", "#5B21B6"),
    "PRIORIZAR ENTREGA": ("#FEE2E2", "#991B1B"),
    "COMPROVANTE": ("#CCFBF1", "#115E59"),
    "DEVOLUÇÃO": ("#FFEDD5", "#9A3412"),
    "MUDOU-SE": ("#E5E7EB", "#374151"),
    "ACOMPANHAR": ("#E0F2FE", "#075985"),
}
CHIPS_ESCURO = {
    "AGENDAMENTO": ("#4A3B12", "#FCD98A"),
    "REENTREGA": ("#1E3A5F", "#BFD9FF"),
    "LOCALIZAÇÃO": ("#3A2D63", "#D8CCFF"),
    "PRIORIZAR ENTREGA": ("#5A2326", "#FFC9C9"),
    "COMPROVANTE": ("#144843", "#A8EFE4"),
    "DEVOLUÇÃO": ("#563219", "#FFD3AE"),
    "MUDOU-SE": ("#3A404B", "#D5DAE2"),
    "ACOMPANHAR": ("#16405A", "#B5E3FA"),
}
CHIP_PADRAO_CLARO, CHIP_SIGLA_CLARO = ("#E5E7EB", "#374151"), ("#E2E8F0", "#334155")
CHIP_PADRAO_ESCURO, CHIP_SIGLA_ESCURO = ("#3A404B", "#D5DAE2"), ("#323A47", "#CBD3DE")
URGENCIA_CLARA = {"alta": "#DC2626", "media": "#D97706", "baixa": "#16A34A"}
URGENCIA_ESCURA = {"alta": "#F87171", "media": "#F59E0B", "baixa": "#4ADE80"}

MODOS = ("claro", "escuro")
MODO = "claro"
PALETA = dict(PALETA_CLARA)
LATERAL = dict(LATERAL_CLARA)
CHIPS = dict(CHIPS_CLARO)
CHIP_PADRAO = CHIP_PADRAO_CLARO
CHIP_SIGLA = CHIP_SIGLA_CLARO
_URGENCIA = dict(URGENCIA_CLARA)


def definir_modo(modo):
    """Troca o conteudo das paletas vivas para o modo ('claro' | 'escuro'). Devolve um retrato do
    que havia antes (para traduzir as cores dos widgets ja criados, ver reaplicar_cores)."""
    global MODO, CHIP_PADRAO, CHIP_SIGLA
    if modo not in MODOS:
        modo = "claro"
    antes = {"paleta": dict(PALETA), "lateral": dict(LATERAL), "chips": dict(CHIPS),
             "chip_padrao": CHIP_PADRAO, "chip_sigla": CHIP_SIGLA}
    escuro = modo == "escuro"
    PALETA.clear(); PALETA.update(PALETA_ESCURA if escuro else PALETA_CLARA)
    LATERAL.clear(); LATERAL.update(LATERAL_ESCURA if escuro else LATERAL_CLARA)
    CHIPS.clear(); CHIPS.update(CHIPS_ESCURO if escuro else CHIPS_CLARO)
    CHIP_PADRAO = CHIP_PADRAO_ESCURO if escuro else CHIP_PADRAO_CLARO
    CHIP_SIGLA = CHIP_SIGLA_ESCURO if escuro else CHIP_SIGLA_CLARO
    _URGENCIA.clear(); _URGENCIA.update(URGENCIA_ESCURA if escuro else URGENCIA_CLARA)
    MODO = modo
    return antes


def eh_escuro():
    return MODO == "escuro"


PREFERENCIA_FONTES = ("Segoe UI", "Inter", "Noto Sans", "Helvetica Neue", "DejaVu Sans", "Arial")
FONTE = "TkDefaultFont"   # definida por aplicar()


def cor_urgencia(dias):
    """Faixa lateral do cartao: verde (ate 2 dias), ambar (3 a 7), vermelho (mais de 7)."""
    if dias > 7:
        return _URGENCIA["alta"]
    if dias >= 3:
        return _URGENCIA["media"]
    return _URGENCIA["baixa"]


def escolher_fonte(raiz):
    """Primeira fonte disponivel da lista: Segoe UI no Windows (ja vem instalada)."""
    disponiveis = set(tkfont.families(raiz))
    for nome in PREFERENCIA_FONTES:
        if nome in disponiveis:
            return nome
    return "TkDefaultFont"


def aplicar(raiz, modo=None):
    """Configura o tema e os estilos ttk. Retorna o nome da fonte escolhida.
    modo=None mantem o modo atual; 'claro'/'escuro' troca as paletas antes de aplicar."""
    global FONTE
    if modo is not None:
        definir_modo(modo)
    p = PALETA
    FONTE = fonte = escolher_fonte(raiz)
    st = ttk.Style(raiz)
    st.theme_use("clam")
    raiz.configure(background=p["fundo"])
    _opcoes_padrao(raiz, fonte)

    st.configure(".", font=(fonte, 10), background=p["fundo"], foreground=p["texto"],
                 bordercolor=p["borda"], lightcolor=p["fundo"], darkcolor=p["fundo"],
                 troughcolor=p["fundo"], focuscolor=p["acento"], insertcolor=p["texto"],
                 selectbackground=p["selecao_texto"], selectforeground=p["texto"])
    st.map(".", foreground=[("disabled", p["suave"])])
    st.configure("TFrame", background=p["fundo"])
    st.configure("TLabel", background=p["fundo"], foreground=p["texto"])
    st.configure("TCheckbutton", background=p["fundo"], foreground=p["texto"], indicatorbackground=p["campo"],
                 indicatorforeground=p["texto"], focuscolor=p["acento"])
    st.map("TCheckbutton", background=[("active", p["fundo"])], indicatorbackground=[("selected", p["acento"])])
    st.configure("TRadiobutton", background=p["fundo"], foreground=p["texto"], indicatorbackground=p["campo"],
                 focuscolor=p["acento"])
    st.map("TRadiobutton", background=[("active", p["fundo"])], indicatorbackground=[("selected", p["acento"])])
    st.configure("TLabelframe", background=p["fundo"], bordercolor=p["borda"])
    st.configure("TLabelframe.Label", background=p["fundo"], foreground=p["suave_forte"])
    st.configure("TNotebook", background=p["fundo"], bordercolor=p["borda"])
    st.configure("TNotebook.Tab", background=p["botao"], foreground=p["texto"], padding=(10, 4))
    st.map("TNotebook.Tab", background=[("selected", p["superficie"])])
    st.configure("Cartao.TFrame", background=p["superficie"], bordercolor=p["borda"],
                 lightcolor=p["borda"], darkcolor=p["borda"], relief="solid", borderwidth=1)
    st.configure("CartaoSel.TFrame", background=p["selecao"], bordercolor=p["acento"],
                 lightcolor=p["acento"], darkcolor=p["acento"], relief="solid", borderwidth=1)
    st.configure("Lateral.TFrame", background=LATERAL["fundo"])
    st.configure("Lateral.TLabel", background=LATERAL["fundo"], foreground=LATERAL["texto"], font=(fonte, 8, "bold"))
    st.configure("Barra.TFrame", background=p["superficie"])
    st.configure("Barra.TLabel", background=p["superficie"], foreground=p["suave"], font=(fonte, 8))

    for nome in ("TEntry", "TCombobox", "TSpinbox"):
        st.configure(nome, fieldbackground=p["campo"], foreground=p["texto"], bordercolor=p["borda"],
                     lightcolor=p["campo"], darkcolor=p["campo"], padding=(8, 6), arrowcolor=p["suave"],
                     insertcolor=p["texto"], background=p["botao"])
        st.map(nome, bordercolor=[("focus", p["acento"])], lightcolor=[("focus", p["acento"])],
               darkcolor=[("focus", p["acento"])], foreground=[("disabled", p["suave"])],
               fieldbackground=[("disabled", p["fundo"])])
    st.map("TCombobox", fieldbackground=[("readonly", p["campo"]), ("disabled", p["fundo"])],
           selectbackground=[("readonly", p["campo"])], selectforeground=[("readonly", p["texto"])],
           background=[("active", p["botao_hover"])], arrowcolor=[("active", p["texto"])])

    st.configure("TButton", padding=(12, 6), background=p["botao"], foreground=p["texto"],
                 bordercolor=p["borda_botao"], lightcolor=p["botao"], darkcolor=p["botao"],
                 relief="flat", borderwidth=1, focusthickness=2, focuscolor=p["acento"])
    # foco por teclado bem visivel: contorno na cor de destaque (alem do realce do botao)
    st.map("TButton", background=[("focus", p["botao_hover"]), ("active", p["botao_hover"]),
                                   ("pressed", p["botao_hover"])],
           bordercolor=[("focus", p["acento"])], lightcolor=[("focus", p["acento"])],
           darkcolor=[("focus", p["acento"])], foreground=[("disabled", p["suave"])],
           borderwidth=[("focus", 2)])
    st.configure("Acento.TButton", background=p["acento"], foreground="#ffffff", bordercolor=p["acento"],
                 lightcolor=p["acento"], darkcolor=p["acento"], font=(fonte, 10, "bold"), padding=(14, 7))
    st.map("Acento.TButton", background=[("active", p["acento_hover"]), ("pressed", p["acento_hover"])],
           foreground=[("active", "#ffffff")], bordercolor=[("active", p["acento_hover"]), ("focus", p["texto"])],
           lightcolor=[("focus", p["texto"])], darkcolor=[("focus", p["texto"])])

    for orient in ("Vertical", "Horizontal"):
        st.configure(orient + ".TScrollbar", background=p["rolagem"], troughcolor=p["fundo"],
                     bordercolor=p["fundo"], lightcolor=p["rolagem"], darkcolor=p["rolagem"],
                     arrowsize=12, gripcount=0, relief="flat", arrowcolor=p["texto"])
        st.map(orient + ".TScrollbar", background=[("active", p["suave"])])
    st.configure("TSeparator", background=p["borda"])
    st.configure("TProgressbar", background=p["acento"], troughcolor=p["botao"], bordercolor=p["borda"],
                 lightcolor=p["acento"], darkcolor=p["acento"])
    st.configure("Treeview", background=p["campo"], fieldbackground=p["campo"], foreground=p["texto"],
                 rowheight=28, bordercolor=p["borda"], lightcolor=p["borda"], darkcolor=p["borda"])
    st.map("Treeview", background=[("selected", p["selecao_texto"])], foreground=[("selected", p["texto"])])
    st.configure("Treeview.Heading", background=p["botao"], foreground=p["suave_forte"], relief="flat",
                 font=(fonte, 9, "bold"), padding=(8, 6), bordercolor=p["borda"])
    st.map("Treeview.Heading", background=[("active", p["botao_hover"])])
    return fonte


def _opcoes_padrao(raiz, fonte):
    """Cores-padrao dos widgets tk (nao ttk) criados DEPOIS desta chamada: dialogos, caixas de texto,
    listas, menus... Os que ja existem sao tratados por reaplicar_cores()."""
    p = PALETA
    A = raiz.option_add
    A("*Toplevel.background", p["fundo"])
    for classe in ("Frame", "Label", "Canvas", "Message", "Labelframe"):
        A("*%s.background" % classe, p["fundo"])
    A("*Label.foreground", p["texto"])
    for classe in ("Text", "Entry", "Listbox", "Spinbox"):
        A("*%s.background" % classe, p["campo"])
        A("*%s.foreground" % classe, p["texto"])
        A("*%s.selectBackground" % classe, p["selecao_texto"])
        A("*%s.selectForeground" % classe, p["texto"])
    for classe in ("Text", "Entry", "Spinbox"):
        A("*%s.insertBackground" % classe, p["texto"])
    for classe in ("Button", "Checkbutton", "Radiobutton"):
        A("*%s.background" % classe, p["botao"])
        A("*%s.foreground" % classe, p["texto"])
        A("*%s.activeBackground" % classe, p["botao_hover"])
        A("*%s.activeForeground" % classe, p["texto"])
    for classe in ("Checkbutton", "Radiobutton"):
        A("*%s.selectColor" % classe, p["campo"])
    A("*Menu.background", p["superficie"])
    A("*Menu.foreground", p["texto"])
    A("*Menu.activeBackground", p["acento"])
    A("*Menu.activeForeground", "#ffffff")
    A("*Menu.disabledForeground", p["suave"])
    A("*Menu.font", (fonte, 10))
    A("*TCombobox*Listbox.font", (fonte, 10))
    A("*TCombobox*Listbox.background", p["campo"])
    A("*TCombobox*Listbox.foreground", p["texto"])
    A("*TCombobox*Listbox.selectBackground", p["acento"])
    A("*TCombobox*Listbox.selectForeground", "#ffffff")


# ---------------------------------------------------------------------------------------------
# Troca ao vivo: traduz as cores dos widgets tk que ja existem (sem reiniciar o sistema)
# ---------------------------------------------------------------------------------------------
_OPCOES_COR = ("background", "foreground", "activebackground", "activeforeground", "highlightbackground",
               "highlightcolor", "selectbackground", "selectforeground", "inactiveselectbackground",
               "insertbackground", "disabledforeground", "selectcolor", "troughcolor")
_CLASSES_TK = {"Frame", "Label", "Canvas", "Text", "Listbox", "Button", "Menu", "Entry", "Checkbutton",
               "Radiobutton", "Spinbox", "Toplevel", "Message", "Labelframe", "Scale", "Menubutton", "Tk"}
_CLASSES_CAMPO = {"Text", "Entry", "Listbox", "Spinbox"}
_CLASSES_BOTAO = {"Button", "Checkbutton", "Radiobutton", "Menubutton"}


def _mapa_traducao(raiz, antes):
    """rgb(cor antiga) -> cor nova, a partir das paletas antiga e atual."""
    novo = {}

    def par(velha, nova):
        try:
            novo[raiz.winfo_rgb(velha)] = nova
        except Exception:
            pass

    # cores que coincidem no tema claro (ex.: branco = superficie = campo) ficam com a ultima: a
    # "superficie" vence, porque cartoes e paineis sao o uso mais comum do branco
    for chave in sorted(PALETA, key=lambda c: c == "superficie"):
        if chave in antes["paleta"] and not chave.startswith("dica_"):   # dica_*: so em balao de vida curta
            par(antes["paleta"][chave], PALETA[chave])
    for chave, nova in LATERAL.items():
        par(antes["lateral"][chave], nova)
    for nome, (f, t) in CHIPS.items():
        if nome in antes["chips"]:
            par(antes["chips"][nome][0], f)
            par(antes["chips"][nome][1], t)
    for velha, nova in ((antes["chip_padrao"], CHIP_PADRAO), (antes["chip_sigla"], CHIP_SIGLA)):
        par(velha[0], nova[0])
        par(velha[1], nova[1])
    claro, escuro = (URGENCIA_CLARA, URGENCIA_ESCURA)
    ant, atu = (claro, escuro) if eh_escuro() else (escuro, claro)
    for k in ant:
        par(ant[k], atu[k])
    return novo


def _padroes_do_tk(raiz, classe):
    """Cores que um widget da classe recebe quando ninguem escolheu nenhuma (cinza do Tk)."""
    try:
        sonda = getattr(tk, classe)(raiz) if classe not in ("Tk", "Toplevel") else tk.Frame(raiz)
    except Exception:
        return {}
    try:
        return {o: sonda.cget(o) for o in _OPCOES_COR if o in sonda.keys()}
    finally:
        sonda.destroy()


def reaplicar_cores(raiz, antes):
    """Depois de trocar o modo (aplicar(raiz, modo)), refaz as cores dos widgets tk ja criados:
    cada cor que vinha da paleta antiga vira a cor equivalente da nova; widgets que usavam o cinza
    padrao do Tk passam a usar as cores do tema. Textos, listas de combobox e tabelas incluidos."""
    traducao = _mapa_traducao(raiz, antes)
    cache_padrao = {}
    p = PALETA

    def alvo_padrao(classe, opcao):
        if opcao in ("background", "highlightbackground"):
            if classe in _CLASSES_CAMPO:
                return p["campo"]
            return p["botao"] if classe in _CLASSES_BOTAO else p["fundo"]
        if opcao in ("foreground", "insertbackground"):
            return p["texto"]
        if opcao == "activebackground":
            return p["botao_hover"]
        if opcao == "activeforeground":
            return p["texto"]
        if opcao == "selectbackground":
            return p["selecao_texto"]
        if opcao == "selectforeground":
            return p["texto"]
        if opcao == "disabledforeground":
            return p["suave"]
        return None

    def traduzir(valor):
        try:
            return traducao.get(raiz.winfo_rgb(valor))
        except Exception:
            return None

    def eh_padrao_tk(classe, opcao, valor):
        if classe not in cache_padrao:
            cache_padrao[classe] = _padroes_do_tk(raiz, classe)
        padrao = cache_padrao[classe].get(opcao)
        if padrao is None:
            return False
        try:
            return raiz.winfo_rgb(padrao) == raiz.winfo_rgb(valor)
        except Exception:
            return False

    def tratar(w):
        classe = w.winfo_class()
        if classe not in _CLASSES_TK:
            if classe == "TCombobox":
                _recolorir_lista_combobox(w)
            elif classe == "TLabel":            # rotulos ttk com cor propria (ex.: aviso em vermelho)
                for opcao in ("foreground", "background"):
                    valor = str(w.cget(opcao) or "")
                    nova = traduzir(valor) if valor else None
                    if nova:
                        w.configure(**{opcao: nova})
            return
        for opcao in _OPCOES_COR:
            try:
                valor = str(w.cget(opcao))
            except tk.TclError:
                continue
            if not valor:
                continue
            nova = traduzir(valor)
            if nova is None and eh_padrao_tk(classe, opcao, valor):
                nova = alvo_padrao(classe, opcao)
            if nova:
                try:
                    w.configure(**{opcao: nova})
                except tk.TclError:
                    pass
        if classe == "Text":
            for tag in w.tag_names():
                for opcao in ("foreground", "background", "selectforeground", "selectbackground"):
                    try:
                        valor = str(w.tag_cget(tag, opcao))
                    except tk.TclError:
                        continue
                    nova = traduzir(valor) if valor else None
                    if nova:
                        w.tag_configure(tag, **{opcao: nova})
        elif classe == "Menu":
            _recolorir_menu(w)

    def _recolorir_menu(menu):
        try:
            fim = menu.index("end")
        except tk.TclError:
            return
        if fim is None:
            return
        for i in range(fim + 1):
            for opcao in ("background", "foreground", "activebackground", "activeforeground"):
                try:
                    valor = str(menu.entrycget(i, opcao))
                except tk.TclError:
                    continue
                nova = traduzir(valor) if valor else None
                if nova:
                    menu.entryconfigure(i, **{opcao: nova})

    def percorrer(w):
        tratar(w)
        try:
            w.event_generate("<<TemaMudou>>")
        except tk.TclError:
            pass
        for filho in w.winfo_children():
            percorrer(filho)

    percorrer(raiz)
    for janela in [raiz] + [w for w in raiz.winfo_children() if isinstance(w, tk.Toplevel)]:
        barra_de_titulo(janela)


def _recolorir_lista_combobox(combo):
    """A lista que abre pela seta e uma janela criada so no primeiro uso: cria e pinta."""
    p = PALETA
    try:
        pop = str(combo.tk.call("ttk::combobox::PopdownWindow", str(combo)))
        lista = pop + ".f.l"
        combo.tk.call(lista, "configure", "-background", p["campo"], "-foreground", p["texto"],
                      "-selectbackground", p["acento"], "-selectforeground", "#ffffff")
        combo.tk.call(pop, "configure", "-background", p["borda"])
    except tk.TclError:
        pass


def barra_de_titulo(janela):
    """Windows 10/11: pede a barra de titulo escura (ou clara) conforme o tema. Em outros sistemas,
    ou se o Windows nao suportar, nao faz nada (so a moldura nativa fica como esta)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        janela.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(janela.winfo_id()) or janela.winfo_id()
        valor = ctypes.c_int(1 if eh_escuro() else 0)
        for atributo in (20, 19):          # 20 = Windows 10 2004+/11; 19 = versoes anteriores do 10
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, atributo, ctypes.byref(valor), 4) == 0:
                break
    except Exception:
        pass
