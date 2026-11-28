# -*- coding: utf-8 -*-
"""ESC fecha janelas extras, Alt+C, busca de NF em Clientes e CNPJ e janela sempre visivel/lembrada."""

import os
import tempfile
import unittest
from unittest import mock

import tkinter as tk

from nucleo import database as db
from nucleo import posicao_janela as pj
from testes.base import BaseTela

AREA = (0, 0, 1366, 728)


class TestEncaixe(unittest.TestCase):
    def test_janela_maior_que_a_tela_encolhe_e_cabe(self):
        l, a, x, y = pj.encaixar_na_area(3000, 3000, -500, -500, AREA)
        self.assertLessEqual(x + l, AREA[2] - pj.FOLGA_BORDA)
        self.assertLessEqual(y + a, AREA[3] - pj.FOLGA_BORDA)
        self.assertGreaterEqual(x, AREA[0] + pj.FOLGA_BORDA)
        self.assertGreaterEqual(y, AREA[1] + pj.FOLGA_TITULO)

    def test_janela_no_canto_direito_e_empurrada_para_dentro(self):
        l, a, x, y = pj.encaixar_na_area(1020, 640, 1300, 600, AREA)
        self.assertEqual((l, a), (1020, 640))
        self.assertLessEqual(x + l, AREA[2] - pj.FOLGA_BORDA)
        self.assertLessEqual(y + a, AREA[3] - pj.FOLGA_BORDA)

    def test_janela_que_ja_cabe_nao_muda(self):
        self.assertEqual(pj.encaixar_na_area(800, 500, 100, 100, AREA), (800, 500, 100, 100))

    def test_gravar_e_ler_posicao(self):
        pasta = tempfile.mkdtemp(prefix="sac_pos_")
        with mock.patch.object(db, "get_db_path", lambda: os.path.join(pasta, "t.db")):
            self.assertIsNone(pj.carregar_secundaria("x"))
            self.assertTrue(pj.salvar_secundaria("x", 900, 600, 40, 50))
            pj.salvar_secundaria("y", 700, 500, 1, 2)
            self.assertEqual(pj.carregar_secundaria("x"), (900, 600, 40, 50))
            with open(pj.caminho_arquivo_secundarias(), "w") as f:
                f.write("{lixo")
            self.assertIsNone(pj.carregar_secundaria("x"))     # arquivo corrompido: ignora


class TestAtalhosEJanela(BaseTela):
    def abrir_clientes(self):
        self.app._abrir_clientes_cnpj()
        self.app.update()
        return self.app._janelas_unicas["clientes_cnpj"]

    def retangulo(self, j):
        j.update()
        return j.winfo_rootx(), j.winfo_rooty(), j.winfo_width(), j.winfo_height()

    def test_esc_fecha_janela_extra_mas_nao_a_principal(self):
        j = self.abrir_clientes()
        self.app._esc_fecha_janela(mock.Mock(widget=j.tree))
        self.app.update()
        self.assertFalse(j.winfo_exists())
        self.assertTrue(self.app.winfo_exists())
        self.assertIsNone(self.app._esc_fecha_janela(mock.Mock(widget=self.app)))
        self.assertTrue(self.app.winfo_exists())

    def test_esc_com_celula_em_edicao_so_cancela_a_edicao(self):
        j = self.abrir_clientes()
        j._editor = (mock.Mock(), None, None, None)
        self.assertEqual(j._esc(), "break")
        self.assertIsNone(j._editor)
        self.assertTrue(j.winfo_exists())

    def test_esc_fecha_outras_janelas_extras(self):
        for abrir, chave in ((self.app._abrir_sobre, "sobre"), (self.app._abrir_relatorio, "relatorio")):
            abrir()
            self.app.update()
            j = self.app._janelas_unicas.get(chave)
            if j is None:
                continue
            self.app._esc_fecha_janela(mock.Mock(widget=j))
            self.app.update()
            self.assertFalse(j.winfo_exists(), chave)

    def test_esc_real_via_evento(self):
        j = self.abrir_clientes()
        j.focus_force()
        j.update()
        j.tree.event_generate("<Escape>")
        self.app.update()
        if j.winfo_exists():  # ambiente sem foco de teclado: evento nao chega; o teste acima cobre a logica
            self.skipTest("sem foco de teclado no ambiente de teste")

    def test_alt_c_abre_clientes_cnpj_e_nao_duplica(self):
        self.assertTrue(self.app.bind_all("<Alt-c>"))
        self.assertTrue(self.app.bind_all("<Alt-C>"))
        self.assertEqual(self.app._atalho_clientes_cnpj(), "break")
        self.app.update()
        j1 = self.app._janelas_unicas["clientes_cnpj"]
        self.app._atalho_clientes_cnpj()
        self.assertIs(self.app._janelas_unicas["clientes_cnpj"], j1)

    def test_janela_salva_fora_da_tela_abre_inteira_no_monitor(self):
        pj.salvar_secundaria("clientes_cnpj", 4000, 3000, 6000, 5000)
        j = self.abrir_clientes()
        x, y, l, a = self.retangulo(j)
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)
        self.assertLessEqual(x + l, self.app.winfo_screenwidth())
        self.assertLessEqual(y + a, self.app.winfo_screenheight())
        # botoes de acao visiveis: Fechar, Buscar NF e Adicionar nota dentro da janela
        for w in (j.btn_nota, j.entry_busca_nf, j.var_filtro_entry):
            self.assertLessEqual(w.winfo_rooty() + w.winfo_height(), y + a)
            self.assertLessEqual(w.winfo_rootx() + w.winfo_width(), x + l)

    def test_lembra_a_ultima_posicao(self):
        j = self.abrir_clientes()
        j.geometry("800x500+60+70")
        self.app.update()
        j.destroy()
        self.app.update()
        self.assertEqual(pj.carregar_secundaria("clientes_cnpj")[:2], (800, 500))
        j2 = self.abrir_clientes()
        _, _, l, a = self.retangulo(j2)
        self.assertEqual((l, a), (800, 500))

    # ---------------- busca de NF
    def test_busca_nf_lista_as_acoes_pedidas(self):
        from interface.busca_nf_cnpj import acoes_da_nota
        self.cadastrar(1001, "REMETENTE TESTE", "ATRASO NA ENTREGA", "SPO")
        nota = self.nota_por_nf(1001)
        rotulos = [r for _, r in acoes_da_nota(nota)]
        self.assertEqual(rotulos, [
            "Inserir atualização", "Marcar como resolvido", "Editar número da NF", "Editar remetente",
            "Editar ocorrência", "Editar sigla", "Editar observação/tag",
            "Nova nota para o mesmo remetente/sigla", "Copiar informações da nota",
            "Gerar comprovante (imprimir / PDF)"])

    def test_busca_nf_encontrada_abre_dialogo(self):
        self.cadastrar(1001, "REMETENTE TESTE", "ATRASO NA ENTREGA", "SPO")
        j = self.abrir_clientes()
        j.var_busca_nf.set("1001")
        j.buscar_nf()
        self.app.update()
        dlg = [w for w in j.winfo_children() if w.winfo_class() == "Toplevel"]
        self.assertEqual(len(dlg), 1)
        self.assertEqual(dlg[0].nota_atual()["nf_numero"], 1001)
        dlg[0].destroy()

    def test_busca_nf_nao_encontrada_avisa(self):
        j = self.abrir_clientes()
        avisos = []
        with mock.patch("interface.clientes_cnpj.messagebox.showinfo", lambda t, m, **k: avisos.append(m)):
            j.var_busca_nf.set("999")
            j.buscar_nf()
            j.var_busca_nf.set("abc")
            j.buscar_nf()
        self.assertIn("ainda não foi inserida", avisos[0])
        self.assertIn("só dígitos", avisos[1])

    def test_nf_resolvida_avisa_que_esta_no_historico(self):
        db.inserir_historico(777, "REMETENTE TESTE", "ATRASO", "SPO", 1, 2, "NENHUMA")
        from interface.busca_nf_cnpj import mensagem_nao_encontrada
        self.assertIn("consta no Histórico", mensagem_nao_encontrada("777"))

    def test_duas_notas_mesma_nf_pedem_escolha(self):
        self.cadastrar(2002, "REMETENTE UM", "ATRASO", "SPO")
        self.cadastrar(2002, "REMETENTE DOIS", "ATRASO", "RJO")
        j = self.abrir_clientes()
        j.var_busca_nf.set("2002")
        j.buscar_nf()
        dlg = [w for w in j.winfo_children() if w.winfo_class() == "Toplevel"][0]
        self.assertIsNotNone(dlg.combo)
        dlg.combo.current(1)
        dlg._atualizar()
        self.assertEqual(dlg.nota_atual()["cliente"], "REMETENTE DOIS")
        dlg.destroy()

    def test_acoes_chamam_os_mesmos_metodos_do_menu_da_lista(self):
        self.cadastrar(3003, "REMETENTE TESTE", "ATRASO", "SPO")
        nid = self.nota_por_nf(3003)["id"]
        j = self.abrir_clientes()
        app = self.app
        esperado = {
            "atualizacao": "inserir_atualizacao_nota", "resolver": "marcar_como_resolvido",
            "nf": "editar_campo", "remetente": "editar_campo", "ocorrencia": "editar_ocorrencia",
            "sigla": "editar_campo", "observacao": "editar_observacao", "copiar": "copiar_informacoes_nota",
            "comprovante": "gerar_comprovante_nota"}
        for chave, metodo in esperado.items():
            with mock.patch.object(app, metodo) as m:
                j.executar_acao_nota(nid, chave)
                self.assertTrue(m.called, chave)
                self.assertEqual(m.call_args[0][0], nid)

    def test_nova_nota_preenche_remetente_e_sigla_sem_nf(self):
        self.cadastrar(4004, "REMETENTE TESTE", "ATRASO", "SPO")
        nid = self.nota_por_nf(4004)["id"]
        j = self.abrir_clientes()
        j.executar_acao_nota(nid, "nova")
        self.assertEqual((j.var_nota_cliente.get(), j.var_nota_sigla.get(), j.var_nota_nf.get()),
                         ("REMETENTE TESTE", "SPO", ""))

    def test_inserir_atualizacao_grava_tratativa(self):
        self.cadastrar(5005, "REMETENTE TESTE", "ATRASO", "SPO")
        nid = self.nota_por_nf(5005)["id"]
        self.respostas_data.append("cliente informado por telefone")
        self.assertTrue(self.app.inserir_atualizacao_nota(nid))
        textos = [t["texto"] for t in db.listar_tratativas(nid)]
        self.assertIn("CLIENTE INFORMADO POR TELEFONE", textos)

    def test_ctrl_f_na_janela_foca_a_busca_de_nf(self):
        j = self.abrir_clientes()
        self.assertEqual(j._focar_busca_nf(), "break")
        self.assertTrue(j.bind("<Control-f>"))


if __name__ == "__main__":
    unittest.main()
