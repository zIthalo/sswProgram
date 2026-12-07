# -*- coding: utf-8 -*-
"""Atalhos de teclado configuraveis: regras (sem tela) e comportamento na tela."""

import json
import os
import tempfile
import unittest
from unittest import mock

import tkinter as tk

from nucleo import atalhos
from nucleo import database as db
from testes.base import BaseTela


class TestRegrasAtalhos(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="sac_atalhos_")
        self._p = mock.patch.object(db, "get_db_path", lambda: os.path.join(self.pasta, "t.db"))
        self._p.start()
        atalhos.carregar()

    def tearDown(self):
        self._p.stop()

    def test_padroes_sem_conflito_e_nova_nota_agora_e_ctrl_a(self):
        self.assertEqual(atalhos.chave("nova_nota"), "Ctrl+A")
        for a in atalhos.ACOES:
            self.assertEqual(atalhos.conflitos(a.id, a.padrao), [], a.id)
            self.assertTrue(atalhos.validar(a.padrao)[0], a.id)

    def test_chave_do_evento(self):
        f = atalhos.chave_do_evento
        self.assertEqual(f(0x4, "a", False), "Ctrl+A")
        self.assertEqual(f(0x4, "A", False), "Ctrl+A")            # Caps Lock
        self.assertEqual(f(0x4 | 0x1, "Up", False), "Ctrl+Shift+Up")
        self.assertEqual(f(0x8, "c", False), "Alt+C")             # X11: Alt = Mod1
        self.assertEqual(f(0x20000, "c", True), "Alt+C")          # Windows
        self.assertEqual(f(0x8, "c", True), "C")                  # Windows: 0x8 e NumLock, nao Alt
        self.assertEqual(f(0, "Return", False), "Enter")
        self.assertEqual(f(0, "Escape", False), "Esc")
        self.assertEqual(f(0x4, "BackSpace", False), "Ctrl+Backspace")
        self.assertEqual(f(0, "F5", False), "F5")
        self.assertIsNone(f(0x4, "Control_L", False))             # so modificadora

    def test_validacao(self):
        for ruim in ("A", "5", "Shift+A", "Ctrl+V", "Alt+F4", "Space"):
            self.assertFalse(atalhos.validar(ruim)[0], ruim)
        for bom in ("Ctrl+B", "Alt+Shift+K", "F9", "Delete", "Ctrl+Up", "Esc", ""):
            self.assertTrue(atalhos.validar(bom)[0], bom)
        self.assertEqual(atalhos.normalizar("shift + ctrl + b"), "Ctrl+Shift+B")

    def test_conflitos_consideram_onde_cada_atalho_vale(self):
        # Ctrl+F: busca (principal) e Buscar NF (Clientes e CNPJ) nao se encontram: sem conflito
        self.assertEqual(atalhos.conflitos("buscar_nf", "Ctrl+F"), [])
        # Alt+C e global: qualquer outra acao com Alt+C conflita
        self.assertEqual(atalhos.conflitos("buscar", "Alt+C"), ["clientes_cnpj"])
        # mesma tecla em lugares que se sobrepoem (principal x lista)
        self.assertEqual(atalhos.conflitos("nova_nota", "Delete"), ["resolver_nota"])
        self.assertEqual(atalhos.conflitos("nova_nota", "Ctrl+Q"), [])

    def test_gravar_carregar_e_arquivo_ruim(self):
        atalhos.definir("nova_nota", "ctrl+b")
        atalhos.definir("atualizar", "")
        with open(atalhos.caminho_arquivo(), encoding="utf-8") as f:
            dados = json.load(f)["teclas"]
        self.assertEqual(dados, {"nova_nota": "Ctrl+B", "atualizar": ""})     # so o que difere do padrao
        atalhos.carregar()
        self.assertEqual((atalhos.chave("nova_nota"), atalhos.chave("atualizar")), ("Ctrl+B", ""))
        with open(atalhos.caminho_arquivo(), "w", encoding="utf-8") as f:
            json.dump({"teclas": {"nova_nota": "A", "inexistente": "Ctrl+X", "buscar": "Ctrl+G"}}, f)
        atalhos.carregar()
        self.assertEqual((atalhos.chave("nova_nota"), atalhos.chave("buscar")), ("Ctrl+A", "Ctrl+G"))
        with open(atalhos.caminho_arquivo(), "w") as f:
            f.write("{lixo")
        atalhos.carregar()
        self.assertEqual(atalhos.chave("nova_nota"), "Ctrl+A")

    def test_restaurar(self):
        atalhos.definir("buscar", "Ctrl+G")
        atalhos.restaurar("buscar")
        self.assertEqual(atalhos.chave("buscar"), "Ctrl+F")
        atalhos.definir("buscar", "Ctrl+G")
        atalhos.restaurar_todos()
        self.assertEqual(atalhos.chave("buscar"), "Ctrl+F")
        self.assertFalse(atalhos.acoes_da_chave("Ctrl+G"))


class TestAtalhosNaTela(BaseTela):
    def tecla(self, widget, sequencia):
        widget.focus_force()
        self.app.update()
        widget.event_generate(sequencia)
        self.app.update()

    def menu_editar(self):
        barra = self.app.nametowidget(self.app.cget("menu"))
        i = [i for i in range(barra.index("end") + 1)
             if barra.type(i) == "cascade" and barra.entrycget(i, "label") == "Editar"][0]
        return self.app.nametowidget(barra.entrycget(i, "menu"))

    def test_ctrl_n_nao_faz_mais_nada_e_ctrl_a_faz(self):
        self.app.var_nf.set("123")
        self.tecla(self.app.entry_busca, "<Control-n>")
        self.assertEqual(self.app.var_nf.get(), "123")
        self.tecla(self.app.canvas, "<Control-a>")          # fora de campo de texto: Nova nota
        self.assertEqual(self.app.var_nf.get(), "")

    def test_trocar_atalho_vale_na_hora_e_reescreve_os_textos(self):
        atalhos.definir("nova_nota", "Ctrl+B")
        atalhos.definir("buscar", "Ctrl+G")
        atalhos.definir("atualizar", "F6")
        self.app.update()
        self.app.var_nf.set("123")
        self.tecla(self.app.entry_busca, "<Control-a>")
        self.assertEqual(self.app.var_nf.get(), "123")                 # o antigo deixou de valer
        self.tecla(self.app.entry_busca, "<Control-b>")
        self.assertEqual(self.app.var_nf.get(), "")
        self.tecla(self.app.entry_nf, "<Control-g>")
        self.assertIs(self.app.focus_get(), self.app.entry_busca)
        # textos que citavam o atalho
        rotulos = [w.cget("text") for w in self.app.entry_nf.master.winfo_children() if w.winfo_class() == "TLabel"]
        self.assertIn("NF (CTRL + B):", rotulos)
        self.assertEqual(self.app._lbl_busca.cget("text"), "Buscar NF / Cliente / Sigla (Ctrl+G)")
        self.assertEqual(self.app.btn_atualizar.cget("text"), "Atualizar (F6)")
        self.assertIn("Ctrl+B  nova nota", self.app._lbl_atalhos_painel.cget("text"))
        menu = self.menu_editar()
        acel = {menu.entrycget(i, "label"): menu.entrycget(i, "accelerator")
                for i in range(menu.index("end") + 1) if menu.type(i) == "command"}
        self.assertEqual((acel["Nova nota"], acel["Ir para a busca"], acel["Atualizar lista"]),
                         ("Ctrl+B", "Ctrl+G", "F6"))

    def test_acao_sem_atalho_some_dos_textos(self):
        atalhos.definir("atualizar", "")
        self.app.update()
        self.assertEqual(self.app.btn_atualizar.cget("text"), "Atualizar")
        self.assertNotIn("atualizar", self.app._lbl_atalhos_painel.cget("text"))
        self.assertEqual(self.menu_editar().entrycget(
            [i for i in range(self.menu_editar().index("end") + 1)
             if self.menu_editar().type(i) == "command"
             and self.menu_editar().entrycget(i, "label") == "Atualizar lista"][0], "accelerator"), "")

    def test_atalhos_do_menu_estao_na_tela_de_configuracao(self):
        menu = self.menu_editar()
        rotulos = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1) if menu.type(i) == "command"]
        self.assertIn("Configurar atalhos de teclado...", rotulos)

    def test_tecla_de_edicao_de_texto_configuravel(self):
        atalhos.definir("desfazer_texto", "Ctrl+J")
        campo = self.app.entry_cliente
        campo.focus_force()
        self.app.update()
        campo.insert(0, "ABC")
        campo.event_generate("<KeyRelease>")
        self.app.update()
        self.tecla(campo, "<Control-j>")
        self.assertEqual(campo.get(), "")

    def test_fechar_janela_com_outra_tecla(self):
        atalhos.definir("fechar_janela", "F9")
        self.app._abrir_sobre()
        self.app.update()
        j = self.app._janelas_unicas["sobre"]
        self.tecla(j, "<Escape>")
        self.assertTrue(j.winfo_exists())
        self.tecla(j, "<F9>")
        self.assertFalse(j.winfo_exists())

    def test_teclas_da_lista_e_de_clientes_cnpj_configuraveis(self):
        atalhos.definir("buscar_nf", "Ctrl+G")
        self.app._abrir_clientes_cnpj()
        self.app.update()
        j = self.app._janelas_unicas["clientes_cnpj"]
        self.tecla(j.tree, "<Control-f>")
        self.assertIsNot(j.focus_get(), j.entry_busca_nf)
        self.tecla(j.tree, "<Control-g>")
        self.assertIs(j.focus_get(), j.entry_busca_nf)
        self.assertEqual(j.lbl_busca_nf.cget("text"), "Buscar NF (Ctrl+G):")

    def test_janela_de_configuracao_lista_todas_as_acoes(self):
        self.app._abrir_config_atalhos()
        self.app.update()
        j = self.app._janelas_unicas["atalhos"]
        for a in atalhos.ACOES:
            self.assertTrue(j.arvore.exists(a.id), a.id)
        self.assertEqual(j.arvore.item("nova_nota", "values")[0], "Ctrl+A")

    def test_trocar_pela_tela_com_conflito_deixa_a_outra_sem_atalho(self):
        self.app._abrir_config_atalhos()
        self.app.update()
        j = self.app._janelas_unicas["atalhos"]
        self.assertTrue(j.aplicar("nova_nota", "Ctrl+F"))        # askyesno do teste responde "sim"
        self.assertEqual(atalhos.chave("nova_nota"), "Ctrl+F")
        self.assertEqual(atalhos.chave("buscar"), "")
        self.assertEqual(j.arvore.item("buscar", "values")[0], "(nenhum)  *")
        j._restaurar_todos()
        self.assertEqual((atalhos.chave("nova_nota"), atalhos.chave("buscar")), ("Ctrl+A", "Ctrl+F"))

    def test_captura_do_atalho_aceita_combinacao_e_recusa_tecla_solta(self):
        from interface.config_atalhos import CapturaAtalho
        self.app._abrir_config_atalhos()
        self.app.update()
        j = self.app._janelas_unicas["atalhos"]
        j.arvore.selection_set("buscar")

        def digitar(*sequencias):
            def agir():
                topo = [w for w in j.winfo_children() if isinstance(w, CapturaAtalho)][0]
                for s in sequencias:
                    topo.focus_force()
                    topo.update()
                    topo.event_generate(s)
                    topo.update()
            self.app.after(250, agir)

        digitar("<a>", "<Escape>")           # tecla solta e recusada; Esc cancela
        j._alterar()
        self.assertEqual(atalhos.chave("buscar"), "Ctrl+F")
        digitar("<Control-Shift-K>")
        j._alterar()
        self.assertEqual(atalhos.chave("buscar"), "Ctrl+Shift+K")

    def test_nova_nota_para_mesmo_remetente_abre_o_formulario_em_janela_pequena(self):
        self.cadastrar(7001, "REMETENTE TESTE", "ATRASO", "SPO")
        self.app.geometry("700x640")
        self.app.update()
        self.assertTrue(self.app._modo_compacto)
        self.app._mostrar_painel(False)
        self.app.update()
        self.assertFalse(self.app.entry_nf.winfo_viewable())      # formulario recolhido
        self.app.duplicar_nota(self.nota_por_nf(7001)["id"])
        self.app.update()
        self.assertTrue(self.app.entry_nf.winfo_viewable())       # agora aparece
        self.assertEqual((self.app.var_cliente.get(), self.app.var_sigla.get(), self.app.var_nf.get()),
                         ("REMETENTE TESTE", "SPO", ""))
        self.assertIs(self.app.focus_get(), self.app.entry_nf)


if __name__ == "__main__":
    unittest.main()
