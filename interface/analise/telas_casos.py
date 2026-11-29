# -*- coding: utf-8 -*-
"""Telas: Causas e evidencias (casos), Acoes corretivas e Relatorios PDF."""

import os
import tkinter as tk
from tkinter import messagebox, ttk

from interface import tema
from interface.responsivo import BarraFluida
from interface.analise.comum import (Tabela, TelaBase, abrir_arquivo, abrir_pasta, num, pct,
                                     texto_suave, titulo_secao)
from nucleo import analise as an
from nucleo import analise_db as adb
from nucleo import relatorios_analise


def _imps_102():
    return adb.listar_importacoes("102", somente_ativas=True)


def _rotulo_102(i):
    return "%s - situação até %s (importado %s)" % (i["cliente_nome"], an.formatar_data(i["periodo_fim"]),
                                                     i["importado_em"][:16].replace("T", " "))


class TelaCasos(TelaBase):
    titulo = "Causas e evidências"

    def construir(self):
        imps = _imps_102()
        if not imps:
            self.aviso_sem_dados("Importe o relatório SSW 102 (Mercadorias não entregues) para consultar "
                                 "os casos, as causas e as evidências.")
            return
        self._imps = imps
        titulo_secao(self, "Causas e evidências").pack(anchor="w")
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(6, 4))
        ttk.Label(barra, text="Relatório:").pack(side="left")
        self.var_imp = tk.StringVar(value=_rotulo_102(imps[0]))
        cb = ttk.Combobox(barra, textvariable=self.var_imp, state="readonly", width=62,
                          values=[_rotulo_102(i) for i in imps])
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: self._carregar())
        barra2 = ttk.Frame(self)
        barra2.pack(fill="x", pady=(0, 6))
        self.var_atrasados = tk.BooleanVar(value=True)
        ttk.Checkbutton(barra2, text="Somente atrasados", variable=self.var_atrasados,
                        command=self._filtrar).pack(side="left")
        ttk.Label(barra2, text="Buscar (CT-e, nota, cidade, ocorrência):").pack(side="left", padx=(14, 4))
        self.var_busca = tk.StringVar()
        e = ttk.Entry(barra2, textvariable=self.var_busca, width=26)
        e.pack(side="left")
        e.bind("<KeyRelease>", lambda ev: self._filtrar())
        self.rotulo = texto_suave(self, "")
        self.rotulo.pack(anchor="w")
        self.tabela = Tabela(self, [
            ("ctrc", "CT-e", 95, "w"), ("nf", "Nota", 60, "w"), ("cid", "Cidade/UF", 130, "w"),
            ("sig", "Sigla", 42, "center"), ("prev", "Previsão", 78, "center"),
            ("oco", "Ocorrência", 190, "w"), ("dat", "Data", 78, "center"), ("atr", "Atraso", 48, "e"),
            ("cau", "Causa", 150, "w"), ("niv", "Confiança", 105, "w")],
            altura=15, duplo_clique=self._abrir_caso)
        self.tabela.pack(fill="both", expand=True)
        texto_suave(self, "Dê um clique duplo num caso para ver todas as evidências, corrigir a classificação "
                    "ou gerar o PDF.").pack(anchor="w", pady=(4, 0))
        self._carregar()

    def _imp_atual(self):
        return next(i for i in self._imps if _rotulo_102(i) == self.var_imp.get())

    def _carregar(self):
        imp = self._imp_atual()
        self._avals = [an.avaliar_cte(imp, c) for c in an.listar_ctes(imp["id"])]
        self._filtrar()

    def _filtrar(self):
        busca = self.var_busca.get().strip().upper()
        sel = []
        for a in self._avals:
            c = a["cte"]
            if self.var_atrasados.get() and not a["efetiva"]["atrasado"]:
                continue
            alvo = " ".join(str(x or "") for x in (c["ctrc"], c["nfs"], c["cidade_destino"], c["ocorrencia"])).upper()
            if busca and busca not in alvo:
                continue
            sel.append(a)
        self._exibidos = sel
        atrasados = sum(1 for a in self._avals if a["efetiva"]["atrasado"])
        self.rotulo.config(text="%d caso(s) exibido(s). %d CT-e(s) no relatório, %d com atraso." % (
            len(sel), len(self._avals), atrasados))
        linhas = []
        for a in sel:
            c, ef = a["cte"], a["efetiva"]
            linhas.append((c["ctrc"], c["nf_principal"], "%s/%s" % (c["cidade_destino"], c["uf_destino"]),
                           c["sigla_origem"], an.formatar_data(c["previsao_entrega"]), c["ocorrencia"],
                           an.formatar_data(c["data_ocorrencia"]), c["atraso_dias"] or 0,
                           ef["categoria"] + (" *" if ef["corrigida"] else ""), ef["nivel"]))
        self.tabela.preencher(linhas, ids=[a["cte"]["ctrc"] for a in sel])

    def _abrir_caso(self):
        ctrc = self.tabela.selecionado()
        if ctrc is None:
            return
        JanelaCaso(self, self._imp_atual(), ctrc, ao_salvar=self._carregar)


class JanelaCaso(tk.Toplevel):
    """Todas as informacoes de um CT-e + correcao manual da classificacao + PDF individual."""

    def __init__(self, tela, imp, ctrc, ao_salvar=None):
        super().__init__(tela)
        self.imp, self.ctrc, self.ao_salvar = imp, ctrc, ao_salvar
        self.title("Caso - CT-e %s" % ctrc)
        self.geometry("820x700")
        self.minsize(360, 300)
        self.transient(tela.winfo_toplevel())
        self._montar()

    def _montar(self):
        for w in self.winfo_children():
            w.destroy()
        cte = an.obter_cte(self.imp["id"], self.ctrc)
        av = an.avaliar_cte(self.imp, cte)
        ef = av["efetiva"]
        raiz = ttk.Frame(self, padding=14)
        raiz.pack(fill="both", expand=True)
        titulo_secao(raiz, "CT-e %s  -  %s/%s" % (self.ctrc, cte["cidade_destino"], cte["uf_destino"])).pack(anchor="w")
        # area rolavel
        quadro = ttk.Frame(raiz)
        quadro.pack(fill="both", expand=True, pady=(6, 6))
        canvas = tk.Canvas(quadro, highlightthickness=0, background=tema.PALETA["fundo"])
        rol = ttk.Scrollbar(quadro, orient="vertical", command=canvas.yview)
        interno = ttk.Frame(canvas)
        interno.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        id_interno = canvas.create_window((0, 0), window=interno, anchor="nw", width=760)
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(id_interno, width=max(300, e.width)))
        canvas.configure(yscrollcommand=rol.set)
        canvas.pack(side="left", fill="both", expand=True)
        rol.pack(side="right", fill="y")

        def bloco(titulo, pares):
            ttk.Label(interno, text=titulo, font=(tema.FONTE, 10, "bold")).pack(anchor="w", pady=(8, 2))
            for r, v in pares:
                lin = ttk.Frame(interno)
                lin.pack(fill="x")
                ttk.Label(lin, text=r + ":", width=24, foreground=tema.PALETA["suave_forte"]).pack(side="left", anchor="n")
                ttk.Label(lin, text=str(v if v not in (None, "") else "-"), wraplength=520, justify="left").pack(side="left")

        bloco("CT-e e nota fiscal", [
            ("Número do CT-e", cte["numero_cte"]), ("Notas fiscais", (cte["nfs"] or "").replace(",", ", ")),
            ("Cliente", self.imp["cliente_nome"]), ("Destinatário", cte["destinatario_nome"]),
            ("Cidade/UF", "%s/%s" % (cte["cidade_destino"], cte["uf_destino"])), ("Sigla da unidade", cte["sigla_origem"]),
            ("Emissão", an.formatar_data(cte["emissao"])), ("Volumes / peso", "%s / %s kg" % (cte["qtde_vol"], cte["peso"]))])
        bloco("Situação no SSW 102", [
            ("Previsão de entrega", an.formatar_data(cte["previsao_entrega"])), ("Atraso (dias)", cte["atraso_dias"]),
            ("Ocorrência", cte["ocorrencia"]), ("Data da ocorrência", an.formatar_data(cte["data_ocorrencia"])),
            ("Pendência", "%s %s" % (cte["cod_pendencia"] or "", cte["desc_pendencia"] or "nenhuma")),
            ("Responsável pela pendência", cte["tipo_pendencia"]), ("Localização atual", cte["localizacao"])])
        bloco("Classificação da causa", [
            ("Causa (vigente)", ef["categoria"] + ("  [corrigida manualmente]" if ef["corrigida"] else "")),
            ("Grau de confiança", ef["nivel"]), ("Responsabilidade", ef["responsabilidade"]),
            ("Classificação automática", "%s (%s)" % (av["auto"]["categoria"], av["auto"]["nivel"]))] +
            [("Evidência", m) for m in ef["motivos"]])
        ttk.Label(interno, text="Tratativas do SAC", font=(tema.FONTE, 10, "bold")).pack(anchor="w", pady=(10, 2))
        if not av["sac"]:
            texto_suave(interno, "Nenhuma nota do SAC com este número de nota fiscal.").pack(anchor="w")
        for n in av["sac"]:
            ttk.Label(interno, text="NF %s - ocorrência %s - %s" % (
                n["nf_numero"], n["ocorrencia"], "resolvida" if n["resolvido"] else "pendente")).pack(anchor="w")
            for t in n["tratativas"]:
                texto_suave(interno, "   %s  %s" % (t["timestamp"], t["texto"]), wraplength=700).pack(anchor="w")
        ttk.Label(interno, text="Histórico de correções", font=(tema.FONTE, 10, "bold")).pack(anchor="w", pady=(10, 2))
        if not av["historico_correcoes"]:
            texto_suave(interno, "Nenhuma correção registrada.").pack(anchor="w")
        for h in av["historico_correcoes"]:
            texto_suave(interno, "%s, %s: %s (%s) -> %s (%s). Justificativa: %s" % (
                h["criado_em"][:16].replace("T", " "), h["usuario"], h["categoria_original"], h["nivel_original"],
                h["categoria_nova"], h["nivel_novo"], h["justificativa"]), wraplength=720).pack(anchor="w")

        # --- correcao manual ---
        if ef["atrasado"]:
            caixa = ttk.LabelFrame(raiz, text="Corrigir a classificação", padding=8)
            caixa.pack(fill="x")
            self.var_cat = tk.StringVar(value=ef["categoria"])
            self.var_niv = tk.StringVar(value=ef["nivel"] if ef["nivel"] in adb.NIVEIS else adb.NIVEIS[1])
            ttk.Label(caixa, text="Causa:").grid(row=0, column=0, sticky="w")
            ttk.Combobox(caixa, textvariable=self.var_cat, values=adb.CATEGORIAS, state="readonly",
                         width=30).grid(row=0, column=1, padx=6)
            ttk.Label(caixa, text="Confiança:").grid(row=0, column=2, sticky="w", padx=(10, 0))
            ttk.Combobox(caixa, textvariable=self.var_niv, values=adb.NIVEIS, state="readonly",
                         width=24).grid(row=0, column=3, padx=6)
            ttk.Label(caixa, text="Justificativa (obrigatória):").grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
            self.var_just = tk.StringVar()
            self.ent_just = ttk.Entry(caixa, textvariable=self.var_just, width=80)
            self.ent_just.grid(row=2, column=0, columnspan=4, sticky="we", pady=(2, 4))
            ttk.Button(caixa, text="Salvar correção", command=lambda: self._salvar(av)).grid(row=3, column=0, sticky="w")
        botoes = ttk.Frame(raiz)
        botoes.pack(fill="x", pady=(8, 0))
        ttk.Button(botoes, text="Gerar PDF individual", style="Acento.TButton", command=self._pdf).pack(side="left")
        ttk.Button(botoes, text="Fechar", command=self.destroy).pack(side="right")

    def _salvar(self, av):
        just = self.var_just.get().strip()
        if not just:
            messagebox.showwarning("Correção", "Escreva a justificativa da correção.", parent=self)
            return
        try:
            adb.registrar_correcao(self.ctrc, self.imp["id"], av["auto"]["categoria"], av["auto"]["nivel"],
                                   self.var_cat.get(), self.var_niv.get(), just)
        except ValueError as erro:
            messagebox.showwarning("Correção", str(erro), parent=self)
            return
        messagebox.showinfo("Correção", "Correção registrada. A classificação original foi mantida no histórico.",
                            parent=self)
        if self.ao_salvar:
            self.ao_salvar()
        self._montar()

    def _pdf(self):
        try:
            caminho = relatorios_analise.gerar_individual(self.imp["id"], self.ctrc)
        except Exception as erro:  # noqa: BLE001 - mostra a mensagem em vez de travar
            messagebox.showerror("PDF", "Não foi possível gerar o PDF:\n%s" % erro, parent=self)
            return
        if messagebox.askyesno("PDF gerado", "PDF salvo em:\n%s\n\nAbrir agora?" % caminho, parent=self):
            abrir_arquivo(caminho)


class TelaAcoes(TelaBase):
    titulo = "Ações corretivas"

    def construir(self):
        titulo_secao(self, "Ações corretivas").pack(anchor="w")
        texto_suave(self, "As ações ficam no histórico e podem receber o resultado observado depois.").pack(anchor="w", pady=(2, 8))
        caixa = ttk.LabelFrame(self, text="Nova ação", padding=8)
        caixa.pack(fill="x")
        clientes = [c["nome"] for c in an.clientes()]
        self.v = {k: tk.StringVar() for k in ("cliente", "cidade", "causa", "resp", "desc")}
        caixa.columnconfigure(1, weight=1)
        caixa.columnconfigure(3, weight=1)
        ttk.Label(caixa, text="Cliente:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(caixa, textvariable=self.v["cliente"], values=[""] + clientes, state="readonly",
                     width=20).grid(row=0, column=1, padx=6, pady=2, sticky="we")
        ttk.Label(caixa, text="Cidade:").grid(row=0, column=2, sticky="w", padx=(10, 0))
        ttk.Entry(caixa, textvariable=self.v["cidade"], width=14).grid(row=0, column=3, padx=6, sticky="we")
        ttk.Label(caixa, text="Causa:").grid(row=1, column=0, sticky="w")
        ttk.Combobox(caixa, textvariable=self.v["causa"], values=[""] + adb.CATEGORIAS, state="readonly",
                     width=20).grid(row=1, column=1, padx=6, pady=2, sticky="we")
        ttk.Label(caixa, text="Responsável:").grid(row=1, column=2, sticky="w", padx=(10, 0))
        ttk.Entry(caixa, textvariable=self.v["resp"], width=14).grid(row=1, column=3, padx=6, sticky="we")
        ttk.Label(caixa, text="Descrição da ação:").grid(row=2, column=0, sticky="w")
        ttk.Entry(caixa, textvariable=self.v["desc"], width=20).grid(row=2, column=1, columnspan=3, sticky="we", padx=6, pady=2)
        ttk.Button(caixa, text="Registrar ação", style="Acento.TButton", command=self._registrar).grid(
            row=3, column=0, sticky="w", pady=(6, 0))
        self.tabela = Tabela(self, [("dat", "Registrada", 85, "center"), ("cli", "Cliente", 190, "w"),
                                    ("cid", "Cidade", 110, "w"), ("cau", "Causa", 150, "w"),
                                    ("des", "Descrição", 260, "w"), ("res", "Responsável", 90, "w"),
                                    ("rst", "Resultado", 180, "w")], altura=10, duplo_clique=self._resultado)
        self.tabela.pack(fill="both", expand=True, pady=(10, 0))
        texto_suave(self, "Clique duplo numa ação para registrar o resultado observado.").pack(anchor="w", pady=(4, 0))
        self._preencher()

    def _preencher(self):
        acoes = adb.listar_acoes()
        self._acoes = {str(a["id"]): a for a in acoes}
        self.tabela.preencher([(a["registrado_em"][:10], a["cliente_nome"], a["cidade"], a["causa"], a["descricao"],
                                a["responsavel"], a["resultado"] or "") for a in acoes], ids=[a["id"] for a in acoes])

    def _registrar(self):
        nome = self.v["cliente"].get()
        cnpj = next((c["cnpj"] for c in an.clientes() if c["nome"] == nome), "")
        try:
            adb.registrar_acao(self.v["desc"].get(), cnpj, nome, self.v["cidade"].get().strip(),
                               self.v["causa"].get(), responsavel=self.v["resp"].get())
        except ValueError as erro:
            messagebox.showwarning("Ação corretiva", str(erro), parent=self.winfo_toplevel())
            return
        self.v["desc"].set("")
        self._preencher()

    def _resultado(self):
        sel = self.tabela.selecionado()
        if sel is None:
            return
        from tkinter import simpledialog
        txt = simpledialog.askstring("Resultado observado", "Descreva o resultado observado depois da ação:",
                                     parent=self.winfo_toplevel(),
                                     initialvalue=self._acoes[sel]["resultado"] or "")
        if txt is not None and txt.strip():
            adb.registrar_resultado_acao(int(sel), txt)
            self._preencher()


class TelaRelatorios(TelaBase):
    titulo = "Relatórios"

    def construir(self):
        imps = _imps_102()
        titulo_secao(self, "Relatórios em PDF").pack(anchor="w")
        texto_suave(self, "Cada relatório tem duas partes: relatório executivo e anexo técnico de evidências. "
                    "O PDF fica na pasta \"relatorios_pdf\", ao lado do banco de dados.").pack(anchor="w", pady=(2, 8))
        if not imps:
            texto_suave(self, "Importe o relatório SSW 102 para gerar relatórios de CT-es.").pack(anchor="w")
            ttk.Button(self, text="Importar relatórios SSW...", style="Acento.TButton",
                       command=self.janela.importar).pack(anchor="w", pady=8)
        else:
            self._imps = imps
            barra = BarraFluida(self)
            barra.pack(fill="x")
            self.var_imp = tk.StringVar(value=_rotulo_102(imps[0]))
            q = ttk.Frame(barra)
            ttk.Label(q, text="Relatório SSW 102:").pack(side="left", padx=(0, 6))
            cb = ttk.Combobox(q, textvariable=self.var_imp, state="readonly", width=48,
                              values=[_rotulo_102(i) for i in imps])
            cb.pack(side="left")
            barra.adicionar(q)
            cb.bind("<<ComboboxSelected>>", lambda e: self._carregar())
            self.var_atras = tk.BooleanVar(value=True)
            ttk.Checkbutton(self, text="Mostrar somente CT-es atrasados", variable=self.var_atras,
                            command=self._carregar).pack(anchor="w", pady=4)
            self.tabela = Tabela(self, [("ctrc", "CT-e", 110, "w"), ("nf", "Nota", 80, "w"),
                                        ("cid", "Cidade/UF", 170, "w"), ("atr", "Atraso", 55, "e"),
                                        ("cau", "Causa", 180, "w"), ("niv", "Confiança", 140, "w")], altura=9)
            self.tabela.arvore.configure(selectmode="extended")
            self.tabela.pack(fill="x")
            botoes = BarraFluida(self, espaco=8)
            botoes.pack(fill="x", pady=8)
            botoes.adicionar(ttk.Button(botoes, text="Gerar individual (CT-e selecionado)", style="Acento.TButton",
                                        command=self._individual))
            botoes.adicionar(ttk.Button(botoes, text="Gerar consolidado (selecionados; sem seleção = todos)",
                                        command=self._consolidado))
            self._carregar()
        titulo_secao(self, "Relatórios já gerados").pack(anchor="w", pady=(10, 2))
        self.hist = Tabela(self, [("dat", "Gerado em", 120, "w"), ("tip", "Tipo", 90, "w"),
                                  ("ref", "CT-e / período", 220, "w"), ("mod", "Modelo", 80, "w"),
                                  ("arq", "Arquivo", 300, "w")], altura=5, duplo_clique=self._abrir)
        self.hist.pack(fill="x")
        self._gerados = adb_listar_gerados()
        self.hist.preencher([(g["gerado_em"][:16].replace("T", " "), g["tipo"],
                              g["ctrc"] or "%s a %s" % (an.formatar_data(g["periodo_ini"]), an.formatar_data(g["periodo_fim"])),
                              "%s v%s" % (g["modelo_nome"], g["modelo_versao"]), g["arquivo"]) for g in self._gerados],
                             ids=list(range(len(self._gerados))))
        ttk.Button(self, text="Abrir pasta dos PDFs", command=lambda: abrir_pasta(
            relatorios_analise._pasta_saida())).pack(anchor="w", pady=6)

    def _carregar(self):
        imp = next(i for i in self._imps if _rotulo_102(i) == self.var_imp.get())
        self._imp = imp
        avs = [an.avaliar_cte(imp, c) for c in an.listar_ctes(imp["id"])]
        if self.var_atras.get():
            avs = [a for a in avs if a["efetiva"]["atrasado"]]
        self._avs = avs
        self.tabela.preencher([(a["cte"]["ctrc"], a["cte"]["nf_principal"],
                                "%s/%s" % (a["cte"]["cidade_destino"], a["cte"]["uf_destino"]),
                                a["cte"]["atraso_dias"] or 0, a["efetiva"]["categoria"], a["efetiva"]["nivel"])
                               for a in avs], ids=[a["cte"]["ctrc"] for a in avs])

    def _finalizar(self, caminho):
        if messagebox.askyesno("PDF gerado", "PDF salvo em:\n%s\n\nAbrir agora?" % caminho,
                               parent=self.winfo_toplevel()):
            abrir_arquivo(caminho)
        self.atualizar()

    def _individual(self):
        ctrc = self.tabela.selecionado()
        if ctrc is None:
            messagebox.showinfo("Relatório individual", "Selecione um CT-e na lista.", parent=self.winfo_toplevel())
            return
        try:
            self._finalizar(relatorios_analise.gerar_individual(self._imp["id"], ctrc))
        except Exception as erro:  # noqa: BLE001
            messagebox.showerror("PDF", "Não foi possível gerar o PDF:\n%s" % erro, parent=self.winfo_toplevel())

    def _consolidado(self):
        sel = list(self.tabela.arvore.selection())
        ctrcs = sel or [a["cte"]["ctrc"] for a in self._avs]
        try:
            self._finalizar(relatorios_analise.gerar_consolidado(self._imp["id"], ctrcs))
        except Exception as erro:  # noqa: BLE001
            messagebox.showerror("PDF", "Não foi possível gerar o PDF:\n%s" % erro, parent=self.winfo_toplevel())

    def _abrir(self):
        sel = self.hist.selecionado()
        if sel is not None and os.path.exists(self._gerados[int(sel)]["arquivo"]):
            abrir_arquivo(self._gerados[int(sel)]["arquivo"])


def adb_listar_gerados():
    from nucleo import database as db
    adb.garantir_tabelas()
    conn = db.get_connection()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM analise_relatorios_gerados ORDER BY id DESC LIMIT 30")]
    finally:
        conn.close()
