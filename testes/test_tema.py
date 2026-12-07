# -*- coding: utf-8 -*-
"""Tema claro/escuro: troca ao vivo em todas as janelas, persistencia, contraste e menus."""

import json
import os
import tkinter as tk

from interface import tema
from nucleo import aparencia
from testes.base import BaseTela


def luminancia(hexcor):
    def canal(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexcor[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def contraste(a, b):
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def todos(raiz):
    pilha = [raiz]
    while pilha:
        w = pilha.pop()
        yield w
        pilha.extend(w.winfo_children())


class TestTema(BaseTela):
    def tearDown(self):
        tema.definir_modo("claro")
        super().tearDown()

    def test_padrao_e_claro_e_menu_aparencia_dentro_de_editar(self):
        self.assertEqual(tema.MODO, "claro")
        barra = self.app.nametowidget(self.app.cget("menu"))
        rotulos = [barra.entrycget(i, "label") for i in range(barra.index("end") + 1)
                   if barra.type(i) in ("cascade", "command")]
        self.assertNotIn("Aparência", rotulos)             # nao fica mais solto na barra
        self.assertNotIn("Análise de desempenho", rotulos)
        editar = self.menu(barra, "Editar")
        self.assertIn("Aparência", self.rotulos(editar))
        sub = self.menu(editar, "Aparência")
        self.assertEqual(self.rotulos(sub), ["Cores e negrito das notas...", "Tema claro", "Tema escuro"])
        relatorio = self.menu(barra, "Relatório")
        self.assertNotIn("Análise de desempenho", self.rotulos(relatorio))   # suspensa
        self.assertIn("Clientes e CNPJ", self.rotulos(relatorio))            # o resto do menu fica

    def menu(self, pai, rotulo):
        for i in range(pai.index("end") + 1):
            if pai.type(i) == "cascade" and pai.entrycget(i, "label") == rotulo:
                return self.app.nametowidget(pai.entrycget(i, "menu"))
        self.fail("menu %s nao encontrado" % rotulo)

    def rotulos(self, menu):
        return [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)
                if menu.type(i) in ("command", "cascade", "radiobutton")]

    def test_troca_ao_vivo_atualiza_janela_principal_e_secundarias(self):
        self.app._abrir_relatorio()
        self.app._abrir_clientes_cnpj()
        self.app.update()
        self.app.trocar_tema("escuro")
        self.app.update()
        P = tema.PALETA
        self.assertEqual(tema.MODO, "escuro")
        self.assertEqual(self.app.cget("background"), P["fundo"])
        # nenhum widget tk com cor "clara demais" deve sobrar: fundo claro com texto escuro no tema escuro
        for w in todos(self.app):
            if w.winfo_class() in ("Frame", "Label", "Canvas", "Text", "Listbox", "Toplevel"):
                bg = self.app.winfo_rgb(w.cget("background"))
                clara = sum(c / 257 for c in bg) / 3 > 170
                self.assertFalse(clara, "%s ficou com fundo claro no tema escuro: %s" % (w, w.cget("background")))
        # estilos ttk
        st = tk.ttk.Style(self.app) if hasattr(tk, "ttk") else None
        from tkinter import ttk
        st = ttk.Style(self.app)
        self.assertEqual(st.lookup("TFrame", "background"), P["fundo"])
        self.assertEqual(st.lookup("TEntry", "fieldbackground"), P["campo"])
        self.assertEqual(st.lookup("Treeview", "background"), P["campo"])
        self.assertEqual(self.erros_tk, [])

    def test_volta_para_o_claro_restaura_as_cores(self):
        antes = {str(w): w.cget("background") for w in todos(self.app)
                 if w.winfo_class() in ("Frame", "Canvas")}
        self.app.trocar_tema("escuro")
        self.app.trocar_tema("claro")
        self.app.update()
        for w in todos(self.app):
            if str(w) in antes and w.winfo_exists():
                self.assertEqual(self.app.winfo_rgb(w.cget("background")),
                                 self.app.winfo_rgb(antes[str(w)]), str(w))

    def test_cartoes_seguem_o_tema(self):
        from nucleo import database as db
        db.inserir_nota(10, "CLIENTE A", "ATRASO", "SPO", "20112026")
        self.app.recarregar_lista()
        self.app.trocar_tema("escuro")
        self.app.update()
        bloco = next(iter(self.app.blocos.values()))
        self.assertEqual(bloco.txt_cabecalho.cget("background"), tema.PALETA["superficie"])
        self.assertEqual(bloco.txt_cabecalho.cget("foreground"), tema.PALETA["texto"])

    def test_tema_fica_salvo_e_e_carregado_na_proxima_abertura(self):
        self.assertEqual(aparencia.modo_tema(), "claro")
        self.app.trocar_tema("escuro")
        self.assertEqual(aparencia.modo_tema(), "escuro")
        with open(aparencia.caminho_arquivo_tema(), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"modo": "escuro"})
        self.app.destroy()
        tema.definir_modo("claro")
        from interface.app import App
        self.app = App()                                   # "reiniciar" o sistema
        self.app.report_callback_exception = lambda *a: self.erros_tk.append(a)
        self.assertEqual(tema.MODO, "escuro")
        self.assertEqual(self.app.var_tema.get(), "escuro")
        self.assertEqual(self.app.cget("background"), tema.PALETA["fundo"])

    def test_arquivo_de_tema_invalido_cai_no_claro(self):
        with open(aparencia.caminho_arquivo_tema(), "w") as f:
            f.write("{lixo")
        self.assertEqual(aparencia.modo_tema(), "claro")
        with open(aparencia.caminho_arquivo_tema(), "w") as f:
            json.dump({"modo": "azul"}, f)
        self.assertEqual(aparencia.modo_tema(), "claro")

    def test_restaurar_cores_das_notas_nao_muda_o_tema(self):
        self.app.trocar_tema("escuro")
        aparencia.restaurar_padrao()
        self.assertEqual(aparencia.modo_tema(), "escuro")

    def test_contraste_minimo_nos_dois_temas(self):
        for nome, pal, lat in (("claro", tema.PALETA_CLARA, tema.LATERAL_CLARA),
                               ("escuro", tema.PALETA_ESCURA, tema.LATERAL_ESCURA)):
            for fundo in ("fundo", "superficie", "campo"):
                for texto, minimo in (("texto", 7), ("suave_forte", 4.5), ("suave", 3.5),
                                      ("perigo", 4.5), ("alerta", 4.5), ("sucesso", 4.5), ("link", 4.5)):
                    c = contraste(pal[texto], pal[fundo])
                    self.assertGreaterEqual(c, minimo, "%s: %s sobre %s = %.2f" % (nome, texto, fundo, c))
            self.assertGreaterEqual(contraste("#FFFFFF", pal["acento"]), 4.4, nome + ": botao de acento")
            self.assertGreaterEqual(contraste(lat["texto"], lat["fundo"]), 7, nome + ": lateral")
        for nome, chips, padrao, sigla in (("claro", tema.CHIPS_CLARO, tema.CHIP_PADRAO_CLARO, tema.CHIP_SIGLA_CLARO),
                                           ("escuro", tema.CHIPS_ESCURO, tema.CHIP_PADRAO_ESCURO, tema.CHIP_SIGLA_ESCURO)):
            for chave, (f, t) in list(chips.items()) + [("padrao", padrao), ("sigla", sigla)]:
                self.assertGreaterEqual(contraste(t, f), 4.5, "%s: chip %s" % (nome, chave))
        for nome, urg, fundo in (("claro", tema.URGENCIA_CLARA, tema.PALETA_CLARA["superficie"]),
                                 ("escuro", tema.URGENCIA_ESCURA, tema.PALETA_ESCURA["superficie"])):
            for k, cor in urg.items():
                self.assertGreaterEqual(contraste(cor, fundo), 3, "%s: urgencia %s" % (nome, k))

    def test_tema_escuro_nao_corta_controles_em_janela_reduzida(self):
        from testes.auditoria_responsiva import controles_cortados
        self.app.trocar_tema("escuro")
        self.app._abrir_clientes_cnpj()
        self.app._abrir_relatorio()
        for chave, larg, alt in (("clientes_cnpj", 560, 420), ("relatorio", 420, 340)):
            j = self.app._janelas_unicas[chave]
            j.geometry("%dx%d+0+0" % (larg, alt))
            for _ in range(4):
                j.update()
                j.after(40)
            self.assertEqual(controles_cortados(j), [], chave)

    def test_campos_de_texto_e_listas_de_janelas_novas_nascem_escuros(self):
        self.app.trocar_tema("escuro")
        topo = tk.Toplevel(self.app)
        txt = tk.Text(topo)
        lst = tk.Listbox(topo)
        ent = tk.Entry(topo)
        self.assertEqual(txt.cget("background"), tema.PALETA["campo"])
        self.assertEqual(txt.cget("foreground"), tema.PALETA["texto"])
        self.assertEqual(lst.cget("background"), tema.PALETA["campo"])
        self.assertEqual(ent.cget("foreground"), tema.PALETA["texto"])
        self.assertEqual(topo.cget("background"), tema.PALETA["fundo"])
        topo.destroy()


if __name__ == "__main__":
    import unittest
    unittest.main()
