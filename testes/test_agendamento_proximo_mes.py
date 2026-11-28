# -*- coding: utf-8 -*-
"""Agendamento: dia ja passado no mes vai para o proximo mes (virando o ano em dezembro)."""

import os
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nucleo import dateutils


def agendar(texto, hoje):
    return dateutils.parse_data_agendamento(texto, datetime(*hoje))


class TestAgendamentoProximoMes(unittest.TestCase):
    def test_exemplos_do_pedido(self):
        self.assertEqual(agendar("11", (2026, 11, 26)), "11122026")     # 11/12/2026
        self.assertEqual(agendar("1", (2026, 12, 26)), "01012027")      # 01/01/2027

    def test_dia_maior_ou_igual_a_hoje_fica_no_mes_atual(self):
        self.assertEqual(agendar("27", (2026, 11, 26)), "27112026")
        self.assertEqual(agendar("26", (2026, 11, 26)), "26112026")     # igual a hoje: a tela recusa depois
        self.assertEqual(agendar("0", (2026, 11, 26)), "26112026")

    def test_dois_digitos_e_zero_a_esquerda(self):
        self.assertEqual(agendar("05", (2026, 3, 20)), "05042026")

    def test_data_completa_nao_e_alterada(self):
        self.assertEqual(agendar("05102026", (2026, 11, 26)), "05102026")    # completa: respeita o que foi digitado

    def test_dia_inexistente_no_proximo_mes(self):
        with self.assertRaises(ValueError) as e:
            agendar("30", (2027, 1, 31))                                  # fevereiro/2027 nao tem dia 30
        self.assertIn("não existe", str(e.exception))
        self.assertEqual(agendar("29", (2028, 1, 31)), "29022028")        # 2028 e bissexto

    def test_entradas_invalidas_continuam_invalidas(self):
        for txt in ("", "abc", "32", "123", "1234567"):
            with self.assertRaises(ValueError):
                agendar(txt, (2026, 11, 26))

    def test_data_da_ocorrencia_nao_muda(self):
        # a regra e so do agendamento: parse_data_usuario continua usando o mes atual
        self.assertEqual(dateutils.parse_data_usuario("11", datetime(2026, 11, 26)), "11112026")


if __name__ == "__main__":
    unittest.main()
