# -*- coding: utf-8 -*-
"""Telas de painel: Visao geral, Clientes e Cidades."""

import tkinter as tk
from tkinter import ttk

from interface import tema
from interface.responsivo import AreaRolavel, BarraFluida
from interface.analise.comum import (Cartao, Tabela, TelaBase, cor_situacao, num, pct, pp,
                                     texto_suave, titulo_secao)
from nucleo import analise as an
from nucleo import analise_db as adb
from nucleo import classificacao


class TelaVisaoGeral(TelaBase):
    titulo = "Visão geral"

    def construir(self):
        dados = an.visao_geral()
        if dados is None:
            self.aviso_sem_dados(
                "Ainda não há dados. Importe o relatório SSW 106 (Performance de entregas) de um ou mais "
                "clientes para ver os indicadores. Nenhum número é mostrado antes disso.")
            return
        g = dados["geral"]
        titulo_secao(self, "Visão geral").pack(anchor="w")
        texto_suave(self, "Calculada só com os relatórios importados. Para cada cliente vale o período "
                    "mais recente importado.").pack(anchor="w", pady=(2, 8))
        for aviso in dados["avisos"]:
            texto_suave(self, "Atenção: " + aviso).pack(anchor="w")

        linha = ttk.Frame(self)
        linha.pack(fill="x", pady=(6, 4))
        comp = dados["comparativo"]
        detalhe_perf = "sem período anterior para comparar"
        cor_perf = None
        if comp and comp.get("diferenca_pp") is not None:
            d = comp["diferenca_pp"]
            sit = "Estabilidade" if abs(d) < an.TOLERANCIA_ESTABILIDADE_PP else ("Melhora" if d > 0 else "Piora")
            detalhe_perf = "%s vs. período anterior (%s, %d cliente(s))" % (sit, pp(d), comp["clientes"])
            cor_perf = cor_situacao(sit)
        cartoes = [
            Cartao(linha, "Clientes acompanhados", num(dados["clientes"])),
            Cartao(linha, "Performance", pct(g["performance"]), detalhe_perf, cor_perf),
            Cartao(linha, "CT-es expedidos", num(g["qctrc_exped"]), "%s entregues" % num(g["entregues"])),
            Cartao(linha, "Entregas no prazo", pct(g["no_prazo_pct"]), "%s CT-es" % num(g["no_prazo"])),
            Cartao(linha, "Atrasos da transportadora", num(g["atraso_transp"]), pct(g["atraso_transp_pct"]) + " dos CT-es"),
            Cartao(linha, "Atrasos do cliente", num(g["atraso_cliente"]), pct(g["atraso_cliente_pct"]) + " dos CT-es"),
        ]
        for n, c in enumerate(cartoes):
            c.grid(row=n // 3, column=n % 3, sticky="nsew", padx=4, pady=4)
        for n in range(3):
            linha.columnconfigure(n, weight=1, uniform="c")

        colunas = ttk.Frame(self)
        colunas.pack(fill="both", expand=True, pady=(8, 0))
        colunas.columnconfigure(0, weight=1, uniform="t")
        colunas.columnconfigure(1, weight=1, uniform="t")
        for col, (rotulo, itens) in enumerate((("Melhor desempenho", dados["melhores"]),
                                               ("Pior desempenho", dados["piores"]))):
            quadro = ttk.Frame(colunas)
            quadro.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0))
            titulo_secao(quadro, rotulo).pack(anchor="w", pady=(0, 4))
            t = Tabela(quadro, [("cli", "Cliente", 190, "w"), ("exp", "CT-es", 55, "e"),
                                ("perf", "Performance", 90, "e")], altura=5)
            t.pack(fill="x")
            t.preencher([(p["cliente"], num(p["qctrc_exped"]), pct(p["performance"])) for p in itens])
        quadro = ttk.Frame(self)
        quadro.pack(fill="x", pady=(10, 0))
        titulo_secao(quadro, "Cidades com maiores dificuldades").pack(anchor="w", pady=(0, 2))
        texto_suave(quadro, "Menor performance entre as cidades com pelo menos %d CT-es." %
                    an.MIN_CTES_CIDADE).pack(anchor="w", pady=(0, 4))
        t = Tabela(quadro, [("cid", "Cidade", 230, "w"), ("uf", "UF", 40, "center"), ("exp", "CT-es", 60, "e"),
                            ("ntr", "Atrasos transp.", 100, "e"), ("perf", "Performance", 100, "e")], altura=5)
        t.pack(fill="x")
        t.preencher([(c["cidade"], c["uf"], num(c["qctrc_exped"]), num(c["atraso_transp"]),
                      pct(c["performance"])) for c in dados["cidades_dificeis"]])


class TelaClientes(TelaBase):
    titulo = "Clientes"

    def construir(self):
        lista = an.clientes()
        if not lista:
            self.aviso_sem_dados("Nenhum cliente com relatório SSW 106 importado ainda.")
            return
        self._clientes = lista
        titulo_secao(self, "Clientes").pack(anchor="w")
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(6, 6))
        ttk.Label(barra, text="Cliente:").pack(side="left")
        self.var_cliente = tk.StringVar(value=getattr(self.janela, "_cliente_sel", None) or lista[0]["nome"])
        if self.var_cliente.get() not in [c["nome"] for c in lista]:
            self.var_cliente.set(lista[0]["nome"])
        self.combo = ttk.Combobox(barra, textvariable=self.var_cliente, state="readonly", width=48,
                                  values=[c["nome"] for c in lista])
        self.combo.pack(side="left", padx=8)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self._carregar())
        self.corpo = ttk.Frame(self)
        self.corpo.pack(fill="both", expand=True)
        self._carregar()

    def _cnpj_atual(self):
        for c in self._clientes:
            if c["nome"] == self.var_cliente.get():
                return c["cnpj"]

    def _carregar(self):
        for w in self.corpo.winfo_children():
            w.destroy()
        self.janela._cliente_sel = self.var_cliente.get()
        cnpj = self._cnpj_atual()
        periodos = an.periodos_cliente(cnpj)
        titulo_secao(self.corpo, "Histórico de desempenho (evolução por período)").pack(anchor="w")
        t = Tabela(self.corpo, [("per", "Período", 185, "w"), ("exp", "Expedidos", 75, "e"),
                                ("ent", "Entregues", 75, "e"), ("pra", "% no prazo", 75, "e"),
                                ("atc", "Atraso cliente", 100, "e"), ("att", "Atraso transp.", 105, "e"),
                                ("perf", "Performance", 90, "e"), ("var", "vs. anterior", 170, "w")],
                   altura=min(max(len(periodos), 2), 7), duplo_clique=None)
        t.pack(fill="x", pady=(2, 8))
        linhas, ids = [], []
        for i in periodos:
            ind = an.total_importacao(i["id"])
            ant = an.periodo_anterior(i)
            var = "-"
            if ant:
                c = an.comparar(ant, i)
                var = "%s (%s)" % (c["situacao"], pp(c["diferenca_pp"])) if c["diferenca_pp"] is not None else c["situacao"]
            linhas.append((an.formatar_periodo(i), num(ind["qctrc_exped"]), num(ind["entregues"]),
                           pct(ind["no_prazo_pct"]), num(ind["atraso_cliente"]), num(ind["atraso_transp"]),
                           pct(ind["performance"]), var))
            ids.append(i["id"])
        t.preencher(linhas, ids)
        self.tab_periodos = t
        t.arvore.bind("<<TreeviewSelect>>", lambda e: self._detalhe(periodos))
        self.detalhe = ttk.Frame(self.corpo)
        self.detalhe.pack(fill="both", expand=True)
        if ids:
            t.arvore.selection_set(ids[-1])
            self._detalhe(periodos)

    def _detalhe(self, periodos):
        sel = self.tab_periodos.selecionado()
        if not sel:
            return
        imp = next(i for i in periodos if str(i["id"]) == sel)
        for w in self.detalhe.winfo_children():
            w.destroy()
        ant = an.periodo_anterior(imp)
        cab = ttk.Frame(self.detalhe)
        cab.pack(fill="x")
        titulo_secao(cab, "Período selecionado: " + an.formatar_periodo(imp)).pack(anchor="w")
        if ant:
            c = an.comparar(ant, imp)
            txt = "Comparação com %s: %s" % (an.formatar_periodo(ant), c["situacao"])
            if c["diferenca_pp"] is not None:
                txt += " (%s; de %s para %s; volume %s -> %s CT-es)" % (
                    pp(c["diferenca_pp"]), pct(c["anterior"]["performance"]), pct(c["atual"]["performance"]),
                    num(c["anterior"]["qctrc_exped"]), num(c["atual"]["qctrc_exped"]))
            ttk.Label(cab, text=txt, foreground=cor_situacao(c["situacao"])).pack(anchor="w")
            for a in c["avisos"]:
                texto_suave(cab, "Atenção: " + a).pack(anchor="w")
        else:
            texto_suave(cab, "Não há período anterior importado para comparar.").pack(anchor="w")
        meio = ttk.Frame(self.detalhe)
        meio.pack(fill="both", expand=True, pady=(8, 0))
        meio.columnconfigure(0, weight=3, uniform="m")
        meio.columnconfigure(1, weight=2, uniform="m")
        esq = ttk.Frame(meio)
        esq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        titulo_secao(esq, "Análise por cidade").pack(anchor="w", pady=(0, 2))
        tc = Tabela(esq, [("cid", "Cidade", 170, "w"), ("uf", "UF", 35, "center"), ("exp", "CT-es", 50, "e"),
                          ("att", "Atr. transp.", 75, "e"), ("perf", "Performance", 85, "e")], altura=8)
        tc.pack(fill="both", expand=True)
        cids = sorted(an.cidades([imp["id"]]), key=lambda c: (c["performance"] if c["performance"] is not None else 101))
        tc.preencher([(c["cidade"], c["uf"], num(c["qctrc_exped"]), num(c["atraso_transp"]),
                       pct(c["performance"])) for c in cids])
        dir_ = ttk.Frame(meio)
        dir_.grid(row=0, column=1, sticky="nsew")
        titulo_secao(dir_, "Causas identificadas").pack(anchor="w", pady=(0, 2))
        self._causas(dir_, imp["cliente_cnpj"])
        titulo_secao(dir_, "Ações corretivas relacionadas").pack(anchor="w", pady=(8, 2))
        acoes = adb.listar_acoes(imp["cliente_cnpj"])
        if acoes:
            for a in acoes[:4]:
                texto_suave(dir_, "%s - %s" % (a["registrado_em"][:10], a["descricao"]), wraplength=330).pack(anchor="w")
        else:
            texto_suave(dir_, "Nenhuma ação registrada.").pack(anchor="w")

    def _causas(self, quadro, cnpj):
        imp102 = an.ultima_importacao_102(cnpj)
        if imp102 is None:
            texto_suave(quadro, "Importe o SSW 102 deste cliente para ver as causas dos atrasos.",
                        wraplength=330).pack(anchor="w")
            return
        cont = {}
        for c in an.listar_ctes(imp102["id"]):
            av = an.avaliar_cte(imp102, c)
            if av["efetiva"]["atrasado"]:
                k = (av["efetiva"]["categoria"], av["efetiva"]["nivel"])
                cont[k] = cont.get(k, 0) + 1
        texto_suave(quadro, "Situação do SSW 102 até %s." % an.formatar_data(imp102["periodo_fim"]),
                    wraplength=330).pack(anchor="w")
        if not cont:
            texto_suave(quadro, "Nenhum CT-e atrasado nesse relatório.", wraplength=330).pack(anchor="w")
            return
        t = Tabela(quadro, [("cat", "Causa", 170, "w"), ("niv", "Confiança", 105, "w"), ("q", "CT-es", 45, "e")],
                   altura=min(len(cont), 6))
        t.pack(fill="x")
        t.preencher([(c, n, str(q)) for (c, n), q in sorted(cont.items(), key=lambda kv: -kv[1])])


class TelaCidades(TelaBase):
    titulo = "Cidades"

    def construir(self):
        imps = an.importacoes_106()
        if not imps:
            self.aviso_sem_dados("Nenhum relatório SSW 106 importado ainda.")
            return
        titulo_secao(self, "Análise por cidade").pack(anchor="w")
        barra = BarraFluida(self, espaco=10)
        barra.pack(fill="x", pady=(6, 6))
        nomes = ["(todos)"] + [c["nome"] for c in an.clientes()]
        self.var_cli = tk.StringVar(value=nomes[0])
        self.var_uf = tk.StringVar(value="(todas)")
        self.var_busca = tk.StringVar()

        def campo(rotulo, criar):
            q = ttk.Frame(barra)
            ttk.Label(q, text=rotulo).pack(side="left", padx=(0, 6))
            w = criar(q)
            w.pack(side="left")
            barra.adicionar(q)
            return w
        cb = campo("Cliente:", lambda m: ttk.Combobox(m, textvariable=self.var_cli, values=nomes,
                                                      state="readonly", width=30))
        cb.bind("<<ComboboxSelected>>", lambda e: self._carregar())
        self.cb_uf = campo("UF:", lambda m: ttk.Combobox(m, textvariable=self.var_uf, state="readonly", width=8))
        self.cb_uf.bind("<<ComboboxSelected>>", lambda e: self._carregar(False))
        e = campo("Buscar cidade:", lambda m: ttk.Entry(m, textvariable=self.var_busca, width=18))
        e.bind("<KeyRelease>", lambda ev: self._carregar(False))
        self.rotulo = texto_suave(self, "")
        self.rotulo.pack(anchor="w")
        self.tabela = Tabela(self, [("cid", "Cidade", 220, "w"), ("uf", "UF", 40, "center"),
                                    ("exp", "CT-es", 60, "e"), ("pra", "% no prazo", 80, "e"),
                                    ("atc", "Atr. cliente", 80, "e"), ("att", "Atr. transp.", 80, "e"),
                                    ("perf", "Performance", 90, "e")], altura=14, duplo_clique=self._abrir_evolucao)
        self.tabela.pack(fill="both", expand=True)
        texto_suave(self, "Dê um clique duplo numa cidade para ver a evolução e as principais ocorrências.").pack(anchor="w", pady=(4, 0))
        self._carregar()

    def _carregar(self, refazer_ufs=True):
        nome = self.var_cli.get()
        cnpj = next((c["cnpj"] for c in an.clientes() if c["nome"] == nome), None)
        ids = [i["id"] for i in an.importacoes_106() if (cnpj is None or i["cliente_cnpj"] == cnpj)]
        # varios periodos do mesmo cliente: soma quantidades e recalcula (nunca soma percentuais)
        todas = an.cidades(ids)
        if refazer_ufs:
            self.cb_uf.config(values=["(todas)"] + sorted({c["uf"] for c in todas if c["uf"]}))
            self.var_uf.set("(todas)")
        uf = self.var_uf.get()
        busca = self.var_busca.get().strip().upper()
        sel = [c for c in todas if (uf == "(todas)" or c["uf"] == uf) and busca in (c["cidade"] or "").upper()]
        sel.sort(key=lambda c: (c["performance"] if c["performance"] is not None else 101, -c["qctrc_exped"]))
        self._exibidas = sel
        per = {i["id"]: i for i in an.importacoes_106() if i["id"] in ids}
        periodos = sorted({(i["periodo_ini"], i["periodo_fim"]) for i in per.values()})
        self.rotulo.config(text="%d cidade(s). Períodos reunidos: %s%s" % (
            len(sel), "; ".join("%s a %s" % (an.formatar_data(a), an.formatar_data(b)) for a, b in periodos[:4]),
            "..." if len(periodos) > 4 else ""))
        self.tabela.preencher([(c["cidade"], c["uf"], num(c["qctrc_exped"]), pct(c["no_prazo_pct"]),
                                num(c["atraso_cliente"]), num(c["atraso_transp"]), pct(c["performance"]))
                               for c in sel], ids=list(range(len(sel))))

    def _abrir_evolucao(self):
        sel = self.tabela.selecionado()
        if sel is None:
            return
        c = self._exibidas[int(sel)]
        nome = self.var_cli.get()
        cnpj = next((x["cnpj"] for x in an.clientes() if x["nome"] == nome), None)
        top = tk.Toplevel(self)
        top.title("Evolução - %s/%s" % (c["cidade"], c["uf"]))
        top.geometry("640x420")
        top.minsize(320, 300)
        top.transient(self.winfo_toplevel())
        rolavel = AreaRolavel(top)
        rolavel.pack(fill="both", expand=True)
        corpo = ttk.Frame(rolavel.interior, padding=14)
        corpo.pack(fill="both", expand=True)
        titulo_secao(corpo, "%s/%s" % (c["cidade"], c["uf"])).pack(anchor="w")
        t = Tabela(corpo, [("cli", "Cliente", 200, "w"), ("per", "Período", 150, "w"), ("exp", "CT-es", 55, "e"),
                           ("perf", "Performance", 90, "e")], altura=6)
        t.pack(fill="x", pady=(6, 8))
        t.preencher([(i["cliente_nome"], an.formatar_periodo(i), num(ind["qctrc_exped"]), pct(ind["performance"]))
                     for i, ind in an.evolucao_cidade(c["cidade"], c["uf"], cnpj)])
        titulo_secao(corpo, "Principais ocorrências (SSW 102 mais recente)").pack(anchor="w")
        imp102 = an.ultima_importacao_102(cnpj)
        cont = {}
        if imp102:
            for x in an.listar_ctes(imp102["id"]):
                if (x["cidade_destino"] or "").upper() == (c["cidade"] or "").upper() and not x["entrega_realizada"]:
                    k = x["ocorrencia"] or "sem ocorrência"
                    cont[k] = cont.get(k, 0) + 1
        if not cont:
            texto_suave(corpo, "Nenhum CT-e não entregue desta cidade no SSW 102 importado "
                        "(ou o nome da cidade está escrito de forma diferente nos dois relatórios).").pack(anchor="w")
        else:
            t2 = Tabela(corpo, [("o", "Ocorrência", 500, "w"), ("q", "CT-es", 60, "e")], altura=5)
            t2.pack(fill="x")
            t2.preencher([(o, str(q)) for o, q in sorted(cont.items(), key=lambda kv: -kv[1])[:8]])
        ttk.Button(corpo, text="Fechar", command=top.destroy).pack(anchor="e", pady=(10, 0))
