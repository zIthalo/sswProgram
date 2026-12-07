# -*- coding: utf-8 -*-
"""
Janela principal. A logica esta dividida em mixins (ver pasta interface/).
"""

import tkinter as tk
from tkinter import ttk, messagebox

from nucleo import aparencia
from nucleo import atalhos
from nucleo import backup
from nucleo import database as db
from nucleo.desfazer import PilhaDesfazer
from nucleo import versao
from interface import atalhos_teclado
from interface import navegacao
from interface import tema
from interface.icone import aplicar_icone
from interface.dialogs import JanelaAparencia
from interface.layout import LayoutMixin
from interface.janelas import JanelasMixin
from interface.manutencao import ManutencaoMixin
from interface.relatorios import RelatoriosMixin
from interface.formulario import FormularioMixin
from interface.busca_filtro import BuscaFiltroMixin
from interface.lista_notas import ListaNotasMixin
from interface.edicao_notas import EdicaoNotasMixin


class App(LayoutMixin, JanelasMixin, ManutencaoMixin, RelatoriosMixin, FormularioMixin, BuscaFiltroMixin,
          ListaNotasMixin, EdicaoNotasMixin, tk.Tk):
    """Janela principal. Cada mixin agrupa um assunto (ver docstring de cada modulo)."""


    def __init__(self):
        super().__init__()
        self.title("Auxiliador de Processos Logísticos - SAC")
        self.minsize(480, 400)
        aplicar_icone(self)
        self._janelas_unicas = {}  # chave da janela -> Toplevel aberto (ver interface/janelas.py)
        self._restaurar_posicao_janela("1100x720")  # abre onde o usuario fechou da ultima vez

        self.pilha_desfazer = PilhaDesfazer()
        db.init_db()
        aparencia.carregar()
        tema.definir_modo(aparencia.modo_tema())      # ultimo tema escolhido (claro por padrao)
        self._aplicar_estilos_aparencia()

        self._canvas_rolagem = {}  # janela secundaria -> canvas rolavel dela (ver _registrar_rolagem)
        self.blocos = {}  # nota_id -> NotaBlock
        self.nota_selecionada_id = None
        self.filtro_busca_texto = ""  # filtro ativo de busca por cliente/sigla (minusculo, ou vazio)
        self.filtro_busca_ids = None  # ids de notas encontradas por numero/texto nas tratativas (ou None)
        self._largura_lista_atual = 720
        self._suggestion_var = tk.StringVar(value="")

        atalhos.carregar()            # atalhos de teclado: padrao + escolhas do usuario (atalhos.json)
        self._montar_menu()
        self._montar_formulario()
        self._montar_busca()
        self._montar_filtro()
        self._montar_lista()

        self.recarregar_lista()

        self._configurar_navegacao_setas()
        self._configurar_atalhos_edicao()
        self._registrar_atalhos()
        self._configurar_encaixe_geral()
        navegacao.instalar(self)

        # Verificacao de atualizacao em segundo plano: nao deve atrasar a
        # abertura do sistema nem travar a interface, por isso roda numa
        # thread separada e so volta a mexer na tela (via self.after) se
        # encontrar uma versao nova.
        self.after(1500, self._verificar_atualizacoes_automatico)

        # Fechar a janela (X ou menu Sair) gera um backup datado do banco.
        self.protocol("WM_DELETE_WINDOW", self._ao_fechar)

    # ------------------------------------------------------------------
    # Atalhos de teclado (configuraveis em Editar > Configurar atalhos de teclado)
    # ------------------------------------------------------------------
    def _registrar_atalhos(self):
        """Diz ao despachante o que cada atalho faz e mantem na tela os textos que citam o atalho."""
        def quebrar(funcao):
            def executar(event=None):
                funcao()
                return "break"
            return executar

        reg = atalhos_teclado.registrar
        reg("nova_nota", self.atalho_nova_nota)
        reg("buscar", self._focar_busca)
        reg("atualizar", self.atalho_atualizar_lista)
        reg("desfazer", self.desfazer_ultima_alteracao)
        reg("clientes_cnpj", self._atalho_clientes_cnpj)
        reg("fechar_janela", self._esc_fecha_janela)
        reg("nota_anterior", quebrar(lambda: self._mover_selecao(-1)))
        reg("nota_seguinte", quebrar(lambda: self._mover_selecao(1)))
        reg("nova_atualizacao", quebrar(self._adicionar_tratativa_via_teclado))
        reg("resolver_nota", quebrar(self._resolver_via_teclado))
        reg("copiar_selecao", self._copiar_selecao_da_nota)
        atalhos_teclado.instalar(self)
        atalhos.on_change(self._atualizar_textos_atalhos)
        self._atualizar_textos_atalhos()

    def _atualizar_textos_atalhos(self):
        """Reescreve, onde aparecem, os textos que mostram um atalho (menu Editar/Relatorio,
        rotulo da NF, painel lateral, busca, botao Atualizar)."""
        try:
            for acao_id, (menu, indice) in self._itens_menu_atalho.items():
                menu.entryconfigure(indice, accelerator=atalhos.texto(acao_id))
            self._atualizar_rotulos_atalhos()
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Menu superior
    # ------------------------------------------------------------------
    def _abrir_sobre(self):
        """Aba "Sobre": informacoes do desenvolvedor."""
        if self._reapresentar_janela("sobre"):
            return
        janela = tk.Toplevel(self)
        self._registrar_janela("sobre", janela)
        janela.title("Sobre")
        janela.resizable(False, False)
        quadro = ttk.Frame(janela, padding=24)
        quadro.pack(fill="both", expand=True)
        ttk.Label(quadro, text="Auxiliador de Processos Logísticos - SAC",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(quadro, text="Versão %s" % versao.VERSAO).pack(anchor="w", pady=(0, 14))
        ttk.Label(quadro, text="Desenvolvido por Ithalo Willian").pack(anchor="w")
        ttk.Label(quadro, text="Contato: ithalowillian@hotmail.com").pack(anchor="w", pady=(2, 14))

        def copiar_contato():
            self.clipboard_clear()
            self.clipboard_append("ithalowillian@hotmail.com")
            self.mostrar_mensagem_flutuante("E-mail copiado!")

        botoes = ttk.Frame(quadro)
        botoes.pack(fill="x")
        ttk.Button(botoes, text="Copiar e-mail", command=copiar_contato).pack(side="left")
        ttk.Button(botoes, text="Fechar", command=janela.destroy).pack(side="right")
        janela.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - janela.winfo_reqwidth()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - janela.winfo_reqheight()) // 2
        janela.geometry("+%d+%d" % (max(x, 0), max(y, 0)))

    def _montar_menu(self):
        barra = tk.Menu(self)

        m_arquivo = tk.Menu(barra, tearoff=0)
        m_arquivo.add_command(label="Criar backup agora", command=self._criar_backup_manual)
        m_arquivo.add_command(label="Exportar tudo (salvaguarda)...", command=self._exportar_tudo)
        m_arquivo.add_separator()
        m_arquivo.add_command(label="Verificar atualizações...", command=self._verificar_atualizacoes_manual)
        m_arquivo.add_separator()
        m_arquivo.add_command(label="Sair", command=self._ao_fechar)
        barra.add_cascade(label="Arquivo", menu=m_arquivo)

        # Os atalhos mostrados no menu vem de nucleo/atalhos.py e sao reescritos quando o usuario os
        # troca (ver _atualizar_textos_atalhos). Quem executa a tecla e interface/atalhos_teclado.py.
        self._itens_menu_atalho = {}     # acao_id -> (menu, indice do item)

        def item(menu, acao_id, rotulo, comando):
            menu.add_command(label=rotulo, command=comando)
            self._itens_menu_atalho[acao_id] = (menu, menu.index("end"))

        m_editar = tk.Menu(barra, tearoff=0)
        item(m_editar, "desfazer", "Desfazer última alteração", self.desfazer_ultima_alteracao)
        m_editar.add_separator()
        item(m_editar, "nova_nota", "Nova nota", self.atalho_nova_nota)
        item(m_editar, "buscar", "Ir para a busca", self._focar_busca)
        item(m_editar, "atualizar", "Atualizar lista", self.atalho_atualizar_lista)
        m_editar.add_separator()
        m_editar.add_command(label="Configurar atalhos de teclado...", command=self._abrir_config_atalhos)
        m_aparencia = tk.Menu(m_editar, tearoff=0)
        m_aparencia.add_command(label="Cores e negrito das notas...", command=self._abrir_aparencia)
        m_aparencia.add_separator()
        self.var_tema = tk.StringVar(value=tema.MODO)
        m_aparencia.add_radiobutton(label="Tema claro", variable=self.var_tema, value="claro",
                                    command=lambda: self.trocar_tema("claro"))
        m_aparencia.add_radiobutton(label="Tema escuro", variable=self.var_tema, value="escuro",
                                    command=lambda: self.trocar_tema("escuro"))
        m_editar.add_cascade(label="Aparência", menu=m_aparencia)
        barra.add_cascade(label="Editar", menu=m_editar)

        m_cadastros = tk.Menu(barra, tearoff=0)
        m_cadastros.add_command(label="Empresas parceiras",
                                 command=self._gerenciar_empresas_parceiras)
        m_cadastros.add_command(label="Tipos de ocorrência",
                                 command=self._gerenciar_tipos_ocorrencia)
        m_cadastros.add_command(label="Remetentes",
                                 command=self._gerenciar_clientes)
        barra.add_cascade(label="Cadastros", menu=m_cadastros)

        m_relatorio = tk.Menu(barra, tearoff=0)
        m_relatorio.add_command(label="Relatório de morosidade", command=self._abrir_relatorio)
        item(m_relatorio, "clientes_cnpj", "Clientes e CNPJ", self._abrir_clientes_cnpj)
        barra.add_cascade(label="Relatório", menu=m_relatorio)
        barra.add_command(label="Histórico", command=self._abrir_historico)
        barra.add_command(label="Sobre", command=self._abrir_sobre)

        self.config(menu=barra)

    # ------------------------------------------------------------------
    # Aparência (cores e negrito)
    # ------------------------------------------------------------------
    def _aplicar_estilos_aparencia(self):
        """Tema visual (cores, fonte e estilos ttk). As cores/negrito escolhidos em "Aparência"
        sao aplicados pelos proprios cartoes de nota (ver NotaBlock)."""
        tema.aplicar(self)

    def trocar_tema(self, modo):
        """Troca o tema (claro/escuro) na hora, em todas as janelas abertas, e guarda a escolha."""
        if modo == tema.MODO:
            return
        antes = tema.definir_modo(modo)
        tema.aplicar(self)
        tema.reaplicar_cores(self, antes)
        self.var_tema.set(modo)
        if not aparencia.salvar_modo_tema(modo):
            messagebox.showwarning("Aparência", "Não foi possível gravar a escolha do tema; ela vale só "
                                   "até fechar o sistema.", parent=self)
        self.recarregar_lista()

    def _abrir_aparencia(self):
        if getattr(self, "_aparencia_aberta", False):  # janela modal: so uma por vez
            return
        self._aparencia_aberta = True
        try:
            janela = JanelaAparencia(self, aparencia.obter())
        finally:
            self._aparencia_aberta = False
        if janela.acao == "salvar":
            if not aparencia.salvar(janela.config_resultado):
                messagebox.showwarning(
                    "Aparência", "Não foi possível gravar o arquivo de preferências; "
                    "as mudanças valem só até fechar o sistema.", parent=self)
        elif janela.acao == "restaurar":
            aparencia.restaurar_padrao()
        else:
            return
        self._aplicar_estilos_aparencia()
        self.recarregar_lista()

    # ------------------------------------------------------------------
    # Backup e exportação
    # ------------------------------------------------------------------
    def _ao_fechar(self):
        """Cria um backup automático datado do banco antes de fechar. Falha
        no backup nunca impede o fechamento (criar_backup trata os erros)."""
        try:
            self._salvar_posicao_janela()
            backup.criar_backup("automatico")
        finally:
            self.destroy()

