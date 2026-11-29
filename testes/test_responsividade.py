# -*- coding: utf-8 -*-
"""Responsividade: nenhuma tela esconde botao/campo em janela reduzida; toda janela cabe na tela."""

import os

import tkinter as tk

from nucleo import analise_db as adb
from nucleo import ssw_leitor
from testes import ssw_amostras as amostras
from testes.auditoria_responsiva import controles_cortados
from testes.base import BaseTela

TAMANHOS = [(1100, 760), (760, 540), (560, 420), (420, 340), (340, 300)]


class TestResponsividade(BaseTela):
    def setUp(self):
        super().setUp()
        from nucleo import database as db
        for i in range(8):
            db.inserir_nota(1000 + i, "REMETENTE %d" % i, "ATRASO NA ENTREGA", "SPO", "20112026")
        self.app.recarregar_lista()
        for nome, conteudo, leitor in (("p.sswweb", amostras.sintetico_106(), ssw_leitor.ler_106),
                                       ("m.sswweb", amostras.sintetico_102(), ssw_leitor.ler_102)):
            caminho = os.path.join(self.pasta, nome)
            with open(caminho, "w", encoding="utf-8", newline="") as f:
                f.write(conteudo)
            adb.importar(leitor(caminho), nome)
        self.app.update()

    def verificar(self, janela, rotulo, tamanhos=TAMANHOS):
        for larg, alt in tamanhos:
            janela.geometry("%dx%d+0+0" % (larg, alt))
            for _ in range(4):
                janela.update()
                janela.after(40)
            problemas = controles_cortados(janela)
            self.assertEqual(problemas, [], "%s em %dx%d: %s" % (rotulo, janela.winfo_width(),
                                                                janela.winfo_height(), problemas))

    def abrir(self, funcao, chave):
        funcao()
        self.app.update()
        return self.app._janelas_unicas[chave]

    def test_janela_principal(self):
        self.verificar(self.app, "principal", [(1100, 760), (760, 540), (560, 420), (480, 400)])

    def test_clientes_cnpj(self):
        self.verificar(self.abrir(self.app._abrir_clientes_cnpj, "clientes_cnpj"), "Clientes e CNPJ")

    def test_relatorio_e_historico(self):
        self.verificar(self.abrir(self.app._abrir_relatorio, "relatorio"), "Relatório")
        self.verificar(self.abrir(self.app._abrir_historico, "historico"), "Histórico")

    def test_configuracao_de_atalhos(self):
        self.verificar(self.abrir(self.app._abrir_config_atalhos, "atalhos"), "Atalhos")

    def test_listas_editaveis(self):
        self.verificar(self.abrir(self.app._gerenciar_empresas_parceiras, "lista:empresas"), "Empresas")

    def test_todas_as_telas_da_analise(self):
        janela = self.abrir(self.app._abrir_analise, "analise")
        for nome in janela.telas:
            janela.mostrar(nome)
            self.verificar(janela, "Análise > " + nome, [(1100, 760), (760, 540), (640, 460)])

    def test_area_rolavel_aparece_so_quando_precisa(self):
        j = self.abrir(self.app._abrir_clientes_cnpj, "clientes_cnpj")
        j.geometry("1000x700+0+0")
        j.update()
        j.update()
        self.assertFalse(j._area._precisa_v or j._area._precisa_h)
        j.geometry("360x320+0+0")
        j.update()
        j.update()
        self.assertTrue(j._area._precisa_v)                      # conteudo maior: rolagem em vez de corte

    def test_barra_fluida_quebra_linha_e_volta(self):
        j = self.abrir(self.app._abrir_clientes_cnpj, "clientes_cnpj")
        from interface.responsivo import BarraFluida
        barra = None
        pilha = [j._area.interior]
        while pilha and barra is None:
            w = pilha.pop(0)
            if isinstance(w, BarraFluida):
                barra = w
            pilha.extend(w.winfo_children())
        self.assertIsNotNone(barra)
        j.geometry("1100x700+0+0")
        j.update()
        j.update()
        alt_larga = barra.winfo_height()
        j.geometry("420x700+0+0")
        for _ in range(4):
            j.update()
            j.after(40)
        self.assertGreater(barra.winfo_height(), alt_larga)      # quebrou em mais linhas
        j.geometry("1100x700+0+0")
        for _ in range(4):
            j.update()
            j.after(40)
        self.assertEqual(barra.winfo_height(), alt_larga)        # voltou para uma linha

    def test_toda_janela_nova_abre_inteira_na_tela(self):
        j = self.abrir(self.app._abrir_relatorio, "relatorio")
        j.geometry("3000x3000+5000+5000")
        j.update()
        j.withdraw()
        j.deiconify()
        for _ in range(5):
            self.app.update()
        x, y, l, a = j.winfo_rootx(), j.winfo_rooty(), j.winfo_width(), j.winfo_height()
        self.assertLessEqual(x + l, self.app.winfo_screenwidth())
        self.assertLessEqual(y + a, self.app.winfo_screenheight())
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)


if __name__ == "__main__":
    import unittest
    unittest.main()
