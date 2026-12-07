# -*- coding: utf-8 -*-
"""Navegacao por teclado: foco, Enter/Espaco, setas entre botoes, e setas livres nos campos de texto."""

import tkinter as tk
from tkinter import ttk
from unittest import mock

from nucleo import database as db
from testes.base import BaseTela


def botoes(raiz):
    pilha, achados = [raiz], []
    while pilha:
        w = pilha.pop()
        if w.winfo_class() in ("TButton", "Button"):
            achados.append(w)
        pilha.extend(w.winfo_children())
    return achados


class TestNavegacaoTeclado(BaseTela):
    def setUp(self):
        super().setUp()
        db.inserir_nota(10, "CLIENTE A", "REENTREGA", "SPO", "20112026")
        db.inserir_nota(11, "CLIENTE B", "AGENDAMENTO", "BLU", "20112026")
        self.app.recarregar_lista()
        self.app.update()

    def tecla(self, widget, tecla):
        widget.event_generate("<KeyPress-%s>" % tecla)
        widget.event_generate("<KeyRelease-%s>" % tecla)
        self.app.update()

    def foco(self, widget):
        widget.focus_force()
        self.app.update()
        self.assertIs(self.app.focus_get(), widget)

    def test_atualizar_recebe_foco_pelas_setas_e_executa_com_enter_e_espaco(self):
        self.foco(self.app.combo_filtro)
        self.tecla(self.app.combo_filtro, "Down")                 # combo -> Atualizar
        self.assertIs(self.app.focus_get(), self.app.btn_atualizar)
        with mock.patch.object(self.app, "recarregar_lista") as recarregar:
            self.tecla(self.app.btn_atualizar, "Return")
            self.assertEqual(recarregar.call_count, 1)
            self.tecla(self.app.btn_atualizar, "space")
            self.assertEqual(recarregar.call_count, 2)

    def test_f5_continua_funcionando(self):
        self.foco(self.app.entry_busca)
        with mock.patch.object(self.app, "recarregar_lista") as recarregar:
            self.app.entry_busca.event_generate("<KeyPress-F5>")
            self.app.update()
            self.assertGreaterEqual(recarregar.call_count, 1)

    def test_copiar_notas_filtradas_recebe_foco_e_executa(self):
        self.foco(self.app.btn_atualizar)
        self.tecla(self.app.btn_atualizar, "Right")               # Atualizar -> Limpar
        self.assertIs(self.app.focus_get(), self.app.btn_limpar_filtro)
        self.tecla(self.app.btn_limpar_filtro, "Right")           # Limpar -> Copiar
        self.assertIs(self.app.focus_get(), self.app.btn_copiar_filtradas)
        self.app.clipboard_clear()
        self.tecla(self.app.btn_copiar_filtradas, "Return")
        copiado = self.app.clipboard_get()
        self.assertIn("10", copiado)
        self.assertIn("CLIENTE A", copiado)

    def test_setas_dao_a_volta_no_grupo_e_andam_para_tras(self):
        self.foco(self.app.btn_copiar_filtradas)
        self.tecla(self.app.btn_copiar_filtradas, "Right")
        self.assertIs(self.app.focus_get(), self.app.btn_atualizar)    # volta ao primeiro
        self.tecla(self.app.btn_atualizar, "Left")
        self.assertIs(self.app.focus_get(), self.app.btn_copiar_filtradas)

    def test_tab_percorre_os_botoes_de_filtro_na_ordem(self):
        self.foco(self.app.combo_filtro)
        visitados = []
        for _ in range(3):
            self.app.tk.call("tk::TabToWindow", self.app.tk.call("tk_focusNext", self.app.focus_get()))
            self.app.update()
            visitados.append(self.app.focus_get())
        self.assertEqual(visitados, [self.app.btn_atualizar, self.app.btn_limpar_filtro,
                                     self.app.btn_copiar_filtradas])

    def test_todo_botao_visivel_aceita_foco(self):
        self.app._abrir_clientes_cnpj()
        self.app._abrir_relatorio()
        self.app.update()
        for b in botoes(self.app):
            if not b.winfo_ismapped():
                continue
            self.assertNotEqual(str(b.cget("takefocus")), "0", "botao fora do Tab: %s" % b)
            b.focus_force()
            self.app.update()
            self.assertIs(self.app.focus_get(), b, "botao nao recebeu foco: %s (%s)" % (b, b.cget("text")))

    def test_enter_em_qualquer_botao_aciona_o_comando(self):
        chamado = []
        topo = tk.Toplevel(self.app)
        tb = ttk.Button(topo, text="x", command=lambda: chamado.append("ttk"))
        tkb = tk.Button(topo, text="y", command=lambda: chamado.append("tk"))
        tb.pack()
        tkb.pack()
        topo.update()
        for b in (tb, tkb):
            self.foco(b)
            self.tecla(b, "Return")
        self.assertEqual(chamado, ["ttk", "tk"])
        topo.destroy()

    def test_botao_desabilitado_nao_aciona(self):
        chamado = []
        topo = tk.Toplevel(self.app)
        b = ttk.Button(topo, text="x", command=lambda: chamado.append(1), state="disabled")
        b.pack()
        b.focus_force()
        self.app.update()
        b.event_generate("<KeyPress-Return>")
        self.assertEqual(chamado, [])
        topo.destroy()

    def test_setas_nao_sao_capturadas_em_campos_de_texto(self):
        e = self.app.entry_busca
        self.foco(e)
        e.delete(0, tk.END)
        e.insert(0, "ABCDEF")
        e.icursor(3)
        self.tecla(e, "Left")
        self.assertEqual(e.index(tk.INSERT), 2)
        self.tecla(e, "Right")
        self.assertEqual(e.index(tk.INSERT), 3)
        self.assertIs(self.app.focus_get(), e)

    def test_setas_na_barra_de_botoes_do_clientes_cnpj(self):
        self.app._abrir_clientes_cnpj()
        self.app.update()
        j = self.app._janelas_unicas["clientes_cnpj"]
        for _ in range(3):
            j.update()
        grupo = [b for b in botoes(j) if b.winfo_ismapped() and b.cget("text") in
                 ("+ Linha", "Excluir linha", "+ Coluna")]
        self.assertEqual(len(grupo), 3)
        self.foco(grupo[0])
        percorridos = [grupo[0]]
        for _ in range(8):
            self.tecla(self.app.focus_get(), "Right")
            percorridos.append(self.app.focus_get())
        self.assertTrue(all(b in botoes(j) for b in percorridos))
        self.assertTrue(set(grupo) <= set(percorridos))       # as setas alcancam todos os botoes
        self.assertEqual(self.erros_tk, [])

    def test_foco_visivel_no_botao(self):
        st = ttk.Style(self.app)
        self.assertEqual(st.lookup("TButton", "bordercolor", ["focus"]), st.lookup("TButton", "focuscolor") or
                         st.lookup("TButton", "bordercolor", ["focus"]))
        self.assertNotEqual(st.lookup("TButton", "bordercolor", ["focus"]),
                            st.lookup("TButton", "bordercolor", []))


if __name__ == "__main__":
    import unittest
    unittest.main()
