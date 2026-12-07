# -*- coding: utf-8 -*-
"""
SSW 102: leitura do arquivo e gravacao das importacoes (Etapa 1: o que ficou depois de retirar a
analise de desempenho). Usa banco TEMPORARIO e arquivos SINTETICOS: nunca o banco real nem dados de cliente.
"""

import importlib
import os
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

from nucleo import database as db
from nucleo import ssw_db, ssw_leitor
from testes import ssw_amostras as amostras


class BaseDados(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="sac_ssw_")
        self._p = mock.patch.object(db, "get_db_path", lambda: os.path.join(self.pasta, "teste.db"))
        self._p.start()
        db.init_db()

    def tearDown(self):
        self._p.stop()
        shutil.rmtree(self.pasta, ignore_errors=True)

    def arquivo(self, nome, conteudo, enc="utf-8"):
        caminho = os.path.join(self.pasta, nome)
        with open(caminho, "w", encoding=enc, newline="") as f:
            f.write(conteudo)
        return caminho

    def importar_102(self, nome="m.sswweb", **kw):
        return ssw_db.importar(ssw_leitor.ler_102(self.arquivo(nome, amostras.sintetico_102(**kw))), nome)


class TestLeitor102(BaseDados):
    def test_sswweb_e_csv_iguais_e_nfs(self):
        a = ssw_leitor.ler_102(self.arquivo("m.sswweb", amostras.sintetico_102()))
        b = ssw_leitor.ler_102(self.arquivo("m.csv", amostras.sintetico_102(), "latin-1"))
        self.assertEqual(a["ctes"], b["ctes"])
        self.assertEqual(len(a["ctes"]), 3)
        c3 = next(c for c in a["ctes"] if c["ctrc"] == "AAA000003-3")
        self.assertEqual(c3["nfs"], ["1003", "1004", "1005"])
        self.assertEqual(c3["cod_ocorrencia"], "2")              # "02" == "2"
        self.assertEqual(a["meta"]["cliente_cnpj"], "11222333000181")

    def test_arquivos_invalidos(self):
        for conteudo in ("", "ola mundo\nsem formato\n", "0;ARL;x;y\n9;\n"):
            with self.assertRaises(ssw_leitor.ArquivoInvalido):
                ssw_leitor.identificar(self.arquivo("x.txt", conteudo))

    def test_relatorio_106_e_recusado_com_mensagem_clara(self):
        c = self.arquivo("p.txt", "ssw0124 PERFORMANCE DE ENTREGAS\nCLIENTE: x\n")
        with self.assertRaises(ssw_leitor.ArquivoInvalido) as erro:
            ssw_leitor.identificar(c)
        self.assertIn("106", str(erro.exception))
        self.assertIn("102", str(erro.exception))
        self.assertFalse(hasattr(ssw_leitor, "ler_106"))

    def test_identifica_o_102(self):
        self.assertEqual(ssw_leitor.identificar(self.arquivo("m.sswweb", amostras.sintetico_102())), "102")

    def test_sem_coluna_esperada(self):
        txt = amostras.sintetico_102().replace("CTRC/SUBCON", "OUTRO", 1)
        with self.assertRaises(ssw_leitor.ArquivoInvalido):
            ssw_leitor.ler_102(self.arquivo("x.sswweb", txt))

    def test_ctrc_repetido_e_rejeitado(self):
        ctes = [{"ctrc": "AAA1-1", "nf": "1", "cidade": "X", "uf": "SP", "previsao": "10/11/2026"}] * 2
        d = ssw_leitor.ler_102(self.arquivo("x.sswweb", amostras.sintetico_102(ctes=ctes)))
        self.assertEqual((len(d["ctes"]), len(d["rejeitadas"])), (1, 1))


class TestImportacao102(BaseDados):
    def test_importacao_duplicada_pelo_conteudo_nao_duplica(self):
        r1 = self.importar_102()
        r2 = self.importar_102(nome="copia_com_outro_nome.sswweb")
        self.assertEqual((r1["status"], r2["status"]), ("importado", "duplicado"))
        self.assertEqual(len(ssw_db.listar_importacoes("102")), 1)
        conn = db.get_connection()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ssw_102_ctes").fetchone()[0], 3)
        conn.close()

    def test_rastreabilidade_da_importacao(self):
        self.importar_102()
        i = ssw_db.listar_importacoes("102")[0]
        self.assertEqual((i["arquivo_nome"], i["tipo"], i["registros_importados"], i["registros_rejeitados"]),
                         ("m.sswweb", "102", 3, 0))
        self.assertEqual(len(i["arquivo_sha256"]), 64)
        self.assertTrue(i["importado_em"] and i["usuario"])

    def test_cada_arquivo_102_e_uma_foto_preservada(self):
        self.importar_102()
        ctes = [{"ctrc": "AAA000001-1", "nf": "1001", "cidade": "SAO PAULO", "uf": "SP", "previsao": "10/11/2026",
                 "atraso": 5, "ocorrencia": "Entregue ao destinatario", "entrega": "14/11/2026"}]
        self.importar_102(nome="m2.sswweb", ctes=ctes, fim="14/11/26")
        conn = db.get_connection()
        ocorrencias = [r[0] for r in conn.execute(
            "SELECT ocorrencia FROM ssw_102_ctes WHERE ctrc='AAA000001-1' ORDER BY importacao_id")]
        conn.close()
        self.assertEqual(ocorrencias, ["Saida para entrega", "Entregue ao destinatario"])

    def test_banco_existente_preserva_notas_cria_so_o_necessario_e_faz_backup(self):
        conn = db.get_connection()
        conn.execute("INSERT INTO notas (nf_numero, cliente, ocorrencia, sigla, data_ocorrencia, criado_em)"
                     " VALUES (1001, 'CLI', 'REENTREGA', 'SAO', '01112026', '2026-11-01T10:00:00')")
        nid = conn.execute("SELECT id FROM notas").fetchone()[0]
        conn.execute("INSERT INTO tratativas (nota_id, timestamp, texto) VALUES (?, '01/11 10:00', 'LIGUEI')", (nid,))
        conn.commit()
        conn.close()
        backup = ssw_db.garantir_tabelas()
        self.assertTrue(backup and os.path.exists(backup))
        conn = db.get_connection()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM notas").fetchone()[0], 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM tratativas").fetchone()[0], 1)
        tabelas = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        conn.close()
        self.assertTrue({"ssw_importacoes", "ssw_102_ctes", "ssw_102_nfs"} <= tabelas)
        self.assertFalse({"ssw_106_linhas", "analise_classificacoes", "analise_acoes"} & tabelas)   # nao nascem mais
        self.assertIsNone(ssw_db.garantir_tabelas())

    def test_banco_antigo_com_tabelas_da_analise_fica_intacto(self):
        """Quem ja usou a analise de desempenho nao perde nenhum dado: as tabelas antigas ficam."""
        conn = db.get_connection()
        conn.executescript("""
            CREATE TABLE ssw_importacoes (id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT NOT NULL,
                arquivo_nome TEXT NOT NULL, arquivo_sha256 TEXT NOT NULL, formato TEXT, cliente_cnpj TEXT NOT NULL,
                cliente_nome TEXT NOT NULL, periodo_ini TEXT, periodo_fim TEXT, importado_em TEXT NOT NULL,
                usuario TEXT, registros_lidos INTEGER NOT NULL DEFAULT 0, registros_importados INTEGER NOT NULL DEFAULT 0,
                registros_rejeitados INTEGER NOT NULL DEFAULT 0, ativo INTEGER NOT NULL DEFAULT 1,
                substituida_por INTEGER, observacao TEXT);
            CREATE TABLE ssw_106_linhas (id INTEGER PRIMARY KEY, importacao_id INTEGER, cidade TEXT);
            CREATE TABLE analise_acoes (id INTEGER PRIMARY KEY, descricao TEXT NOT NULL);
            INSERT INTO ssw_importacoes (tipo, arquivo_nome, arquivo_sha256, cliente_cnpj, cliente_nome, importado_em)
                VALUES ('106', 'antigo.sswweb', 'abc', '11222333000181', 'CLI', '2026-11-20T10:00:00');
            INSERT INTO ssw_106_linhas (importacao_id, cidade) VALUES (1, 'SAO PAULO');
            INSERT INTO analise_acoes (descricao) VALUES ('acao antiga');
        """)
        conn.commit()
        conn.close()
        ssw_db.garantir_tabelas()                             # completa o que faltar (so o 102), sem tocar no resto
        self.importar_102()                                   # importar o 102 funciona em cima do banco antigo
        conn = db.get_connection()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ssw_106_linhas").fetchone()[0], 1)
        self.assertEqual(conn.execute("SELECT descricao FROM analise_acoes").fetchone()[0], "acao antiga")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ssw_importacoes").fetchone()[0], 2)
        conn.close()


class TestRemocaoDaAnalise(unittest.TestCase):
    def test_modulos_exclusivos_da_analise_sairam_do_projeto(self):
        for nome in ("nucleo.analise", "nucleo.analise_db", "nucleo.classificacao", "nucleo.relatorios_analise",
                     "nucleo.pdf_simples", "interface.analise", "interface.analise.janela"):
            with self.assertRaises(ImportError, msg=nome):
                importlib.import_module(nome)

    def test_nenhum_modulo_do_projeto_referencia_a_analise_removida(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        proibidos = ("analise_db", "relatorios_analise", "pdf_simples", "interface.analise", "classificacao",
                     "ler_106", "_abrir_analise")
        achados = []
        for pasta in ("nucleo", "interface"):
            for base, _, arqs in os.walk(os.path.join(raiz, pasta)):
                for a in arqs:
                    if a.endswith(".py"):
                        with open(os.path.join(base, a), encoding="utf-8") as f:
                            texto = f.read()
                        achados += ["%s: %s" % (a, p) for p in proibidos if p in texto]
        self.assertEqual(achados, [])

    def test_o_leitor_e_a_base_do_102_continuam_importaveis(self):
        self.assertTrue(callable(ssw_leitor.ler_102))
        self.assertTrue(callable(ssw_db.importar))


if __name__ == "__main__":
    unittest.main()
