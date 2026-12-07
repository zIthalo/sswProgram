# -*- coding: utf-8 -*-
"""Sugestoes de ocorrencia (tela inicial e Clientes e CNPJ) e atalhos de edicao de texto."""

import tkinter as tk
from tkinter import ttk

from interface import sugestoes
from nucleo import database as db
from testes.base import BaseTela


class TestFuncoesPuras(BaseTela):
    def test_ordem_alfabetica_ignora_acento_e_caixa(self):
        itens = ["reentrega", "AGENDAMENTO", "Ágio", "devolução", "COMPROVANTE", "agendamento"]
        self.assertEqual(sugestoes.ordenar_alfabetico(itens),
                         ["AGENDAMENTO", "Ágio", "COMPROVANTE", "devolução", "reentrega"])

    def test_filtro_por_trecho_em_ordem_alfabetica(self):
        itens = ["REENTREGA", "ENTREGA PARCIAL", "AGENDAMENTO", "DEVOLUÇÃO"]
        self.assertEqual(sugestoes.filtrar_sugestoes("entre", itens), ["ENTREGA PARCIAL", "REENTREGA"])
        self.assertEqual(sugestoes.filtrar_sugestoes("devolucao", itens), ["DEVOLUÇÃO"])   # sem acento
        self.assertEqual(sugestoes.filtrar_sugestoes("", itens)[0], "AGENDAMENTO")

    def test_destaque_prefere_quem_comeca_pelo_texto(self):
        s = sugestoes.filtrar_sugestoes("entre", ["REENTREGA", "ENTREGA PARCIAL"])
        self.assertEqual(s[sugestoes.melhor_indice("entre", s)], "ENTREGA PARCIAL")


class TestFiltroDaTelaInicial(BaseTela):
    def setUp(self):
        super().setUp()
        for n, oc in enumerate(["REENTREGA", "AGENDAMENTO", "DEVOLUÇÃO", "REENTREGA", "ACOMPANHAR"]):
            db.inserir_nota(100 + n, "CLIENTE %d" % n, oc, "SPO", "20112026")
        self.app.recarregar_lista()
        self.app.update()
        self.c = self.app.combo_filtro
        self.campo = self.app.campo_filtro

    def digitar(self, texto):
        self.c.focus_force()
        self.app.update()
        self.c.delete(0, tk.END)
        for ch in texto:
            self.c.insert(tk.END, ch)
            self.c.event_generate("<KeyRelease>", keysym=ch if ch.isalpha() else "space")
            self.app.update()

    def tecla(self, keysym, **kw):
        self.c.event_generate("<KeyPress-%s>" % keysym, **kw)
        self.c.event_generate("<KeyRelease-%s>" % keysym, **kw)
        self.app.update()

    def test_seta_continua_com_lista_completa_em_ordem_alfabetica(self):
        self.digitar("agen")                                   # digitar NAO estreita a lista da seta
        valores = list(self.c["values"])
        self.assertEqual(valores[0], self.app.OPCAO_TODAS)
        self.assertEqual(valores[1:], ["ACOMPANHAR", "AGENDAMENTO", "DEVOLUÇÃO", "REENTREGA"])

    def test_digitar_mostra_sugestoes_filtradas_e_ordenadas(self):
        self.digitar("re")
        self.assertTrue(self.campo.aberta)
        self.assertEqual(self.campo._sugestoes, ["REENTREGA"])
        self.digitar("a")
        self.assertGreater(len(self.campo._sugestoes), 1)
        self.assertEqual(self.campo._sugestoes, sorted(self.campo._sugestoes, key=sugestoes.chave_alfabetica))

    def test_enter_aplica_a_sugestao_destacada(self):
        self.digitar("ag")
        self.assertEqual(self.campo.destacada, "AGENDAMENTO")
        self.tecla("Return")
        self.assertEqual(self.app.var_filtro.get(), "AGENDAMENTO")
        self.assertFalse(self.campo.aberta)
        self.assertEqual({b.nota_row["ocorrencia"] for b in self.app.blocos.values()}, {"AGENDAMENTO"})

    def test_setas_escolhem_na_lista_e_nao_pulam_de_campo(self):
        self.digitar("e")                      # REENTREGA, AGENDAMENTO? -> todas que contem "e"
        n = len(self.campo._sugestoes)
        self.assertGreater(n, 1)
        primeiro = self.campo.destacada
        self.tecla("Down")
        self.assertNotEqual(self.campo.destacada, primeiro)
        self.assertIs(self.app.focus_get(), self.c)           # o foco nao saiu do campo
        self.tecla("Return")
        self.assertIn(self.app.var_filtro.get(), db.listar_ocorrencias_em_uso())

    def test_esc_fecha_so_as_sugestoes(self):
        self.app._abrir_relatorio()
        self.app.update()
        self.digitar("re")
        self.assertTrue(self.campo.aberta)
        self.tecla("Escape")
        self.assertFalse(self.campo.aberta)
        self.assertTrue(self.app._janelas_unicas["relatorio"].winfo_exists())   # janela extra intacta

    def test_enter_sem_lista_mantem_o_comportamento_antigo(self):
        self.app.var_filtro.set("reentre")
        self.c.focus_force()
        self.app.update()
        self.assertFalse(self.campo.aberta)
        self.tecla("Return")
        self.assertEqual(self.app.var_filtro.get(), "REENTREGA")

    def test_clicar_no_campo_seleciona_o_conteudo(self):
        self.app.var_filtro.set("REENTREGA")
        self.app.entry_busca.focus_force()
        self.app.update()
        self.c.event_generate("<ButtonPress-1>", x=20, y=8)
        self.app.update()
        self.assertTrue(self.c.selection_present())
        self.assertEqual(self.c.selection_get(), "REENTREGA")
        self.c.delete(0, tk.END)
        self.c.insert(0, "x")                                  # digitar substitui de uma vez
        self.assertEqual(self.c.get(), "x")

    def test_segundo_clique_nao_re_seleciona(self):
        self.c.focus_force()
        self.app.update()
        self.c.select_clear()
        self.c.event_generate("<ButtonPress-1>", x=20, y=8)
        self.app.update()
        self.assertFalse(self.c.selection_present() and self.c.selection_get() == self.c.get() != "")

    def test_ctrl_a_dentro_do_campo_seleciona_tudo_e_nao_cria_nova_nota(self):
        self.app.var_filtro.set("DEVOLUÇÃO")
        self.c.focus_force()
        self.app.update()
        self.c.icursor(0)
        self.c.event_generate("<Control-a>")
        self.app.update()
        self.assertEqual(self.c.selection_get(), "DEVOLUÇÃO")
        self.assertEqual(self.erros_tk, [])

    def test_campos_de_texto_sem_bloqueio_dos_atalhos_de_edicao(self):
        c = self.c
        c.focus_force()
        self.app.update()
        c.delete(0, tk.END)
        c.insert(0, "UM DOIS TRES")
        c.event_generate("<KeyRelease-s>", keysym="s")
        c.icursor(tk.END)
        c.event_generate("<Control-BackSpace>")
        c.event_generate("<KeyRelease-BackSpace>")
        self.assertEqual(c.get(), "UM DOIS ")
        c.icursor(0)
        c.event_generate("<Control-Delete>")
        c.event_generate("<KeyRelease-Delete>")
        self.assertEqual(c.get(), " DOIS ")
        c.insert(tk.END, "X")
        c.event_generate("<KeyRelease-x>", keysym="x")
        c.event_generate("<Control-z>")
        self.assertEqual(c.get(), " DOIS ")
        c.event_generate("<Control-y>")
        self.assertEqual(c.get(), " DOIS X")
        c.icursor(0)
        c.event_generate("<Shift-Right>")
        c.event_generate("<Shift-Right>")
        self.assertEqual(c.selection_get(), " D")
        c.event_generate("<End>")
        self.assertEqual(c.index(tk.INSERT), len(" DOIS X"))


class TestClientesCnpj(BaseTela):
    def setUp(self):
        super().setUp()
        for oc in ["REENTREGA", "AGENDAMENTO", "DEVOLUÇÃO", "ACOMPANHAR"]:
            db.adicionar_tipo_ocorrencia(oc)
        self.app._abrir_clientes_cnpj()
        self.app.update()
        self.j = self.app._janelas_unicas["clientes_cnpj"]
        self.c = self.j.combo_oc
        self.j._atualizar_listas_nota()

    def digitar(self, texto):
        self.c.focus_force()
        self.j.update()
        self.c.delete(0, tk.END)
        for ch in texto:
            self.c.insert(tk.END, ch)
            self.c.event_generate("<KeyRelease>", keysym=ch)
            self.j.update()

    def test_lista_da_seta_em_ordem_alfabetica(self):
        valores = list(self.c["values"])
        self.assertEqual(valores, sorted(valores, key=sugestoes.chave_alfabetica))
        self.assertIn("ACOMPANHAR", valores)

    def test_sugestoes_ao_digitar_e_enter_escolhe(self):
        self.digitar("reen")
        self.assertTrue(self.j.campo_oc.aberta)
        self.assertEqual(self.j.campo_oc._sugestoes, sorted(self.j.campo_oc._sugestoes, key=sugestoes.chave_alfabetica))
        self.c.event_generate("<KeyPress-Return>")
        self.j.update()
        self.assertEqual(self.c.get(), "REENTREGA")

    def test_atalhos_de_edicao_funcionam_no_campo(self):
        self.c.focus_force()
        self.j.update()
        self.c.delete(0, tk.END)
        self.c.insert(0, "UMA DUAS")
        self.c.event_generate("<KeyRelease-s>", keysym="s")
        self.c.icursor(tk.END)
        self.c.event_generate("<Control-BackSpace>")
        self.c.event_generate("<KeyRelease-BackSpace>")
        self.assertEqual(self.c.get(), "UMA ")
        self.c.event_generate("<Control-a>")
        self.assertEqual(self.c.selection_get(), "UMA ")
        self.c.event_generate("<Control-z>")
        self.assertEqual(self.c.get(), "UMA DUAS")
        self.assertEqual(self.erros_tk, [])


if __name__ == "__main__":
    import unittest
    unittest.main()
