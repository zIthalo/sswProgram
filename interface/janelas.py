# -*- coding: utf-8 -*-
"""
Regras de janelas secundarias da aplicacao:
  * abrem SEMPRE na frente da janela que as abriu (e da janela principal);
  * cada tipo de janela so pode estar aberto uma vez - pedir de novo apenas
    traz a janela existente para a frente;
  * a janela principal lembra posicao/tamanho ao fechar (ver nucleo/posicao_janela.py);
  * a tecla de fechar (Esc por padrao) fecha qualquer janela extra (ver _esc_fecha_janela);
  * janelas com posicao propria (ex.: Clientes e CNPJ) lembram onde o usuario as deixou e
    sempre cabem inteiras na area visivel do monitor (ver lembrar_geometria).
"""

import tkinter as tk

from interface import tema

from nucleo import posicao_janela


class JanelasMixin:
    # ------------------------------------------------------------------
    # Janelas secundarias: sempre na frente, sem duplicar
    # ------------------------------------------------------------------
    def _janela_ativa(self):
        """Janela (toplevel) em uso agora; usada como 'pai' das novas janelas para
        que apareçam na frente de quem as abriu (ex.: detalhes aberto a partir do Relatório)."""
        try:
            foco = self.focus_get()
            topo = foco.winfo_toplevel() if foco is not None else self
            return topo if topo.winfo_exists() else self
        except (KeyError, tk.TclError):
            return self

    def _trazer_para_frente(self, janela):
        """Coloca a janela na frente e COM FOCO. O foco so pega depois que a janela
        esta visivel na tela; por isso tenta de novo a cada 20 ms (ate ~1 s) e
        mais uma vez ao final, caso o gerenciador de janelas tenha roubado o foco."""
        try:
            if janela.state() in ("iconic", "withdrawn"):
                janela.deiconify()
            janela.lift()
        except tk.TclError:
            return
        self._focar_quando_visivel(janela, 50)

    def _focar_quando_visivel(self, janela, tentativas):
        try:
            if not janela.winfo_exists():
                return
            if janela.winfo_viewable():
                janela.lift()
                janela.focus_force()
                alvo = getattr(janela, "widget_foco", None)  # campo que deve receber o cursor
                if alvo is not None:
                    alvo.focus_set()
                if tentativas > 10:  # reforco unico apos a janela estabilizar
                    janela.after(150, lambda: self._focar_quando_visivel(janela, 0))
                return
            if tentativas > 0:
                janela.after(20, lambda: self._focar_quando_visivel(janela, tentativas - 1))
        except tk.TclError:
            pass

    def _posicionar_sobre(self, janela, pai):
        """Centraliza a janela sobre a janela `pai` (a principal, ou a secundaria de onde
        foi aberta), mantendo-a inteira dentro da tela."""
        try:
            janela.update_idletasks()
            if pai.state() == "iconic":
                pai = self
            largura, altura = janela.winfo_width(), janela.winfo_height()
            if largura <= 1 or altura <= 1:
                largura, altura = janela.winfo_reqwidth(), janela.winfo_reqheight()
            x = pai.winfo_rootx() + (pai.winfo_width() - largura) // 2
            y = pai.winfo_rooty() + (pai.winfo_height() - altura) // 2
            vx, vy = self.winfo_vrootx(), self.winfo_vrooty()
            vw, vh = self.winfo_vrootwidth(), self.winfo_vrootheight()
            x = max(vx, min(x, vx + vw - largura))
            y = max(vy, min(y, vy + vh - altura - 40))  # 40 px: folga para a barra de tarefas
            janela.geometry("+%d+%d" % (x, y))
        except tk.TclError:
            pass

    def _reapresentar_janela(self, chave):
        """Se ja existe uma janela aberta com esta chave, a traz para a frente e
        retorna True (quem chamou NAO deve criar outra). Senao retorna False."""
        atual = self._janelas_unicas.get(chave)
        try:
            existe = atual is not None and atual.winfo_exists()
        except tk.TclError:
            existe = False
        if existe:
            if getattr(atual, "posicao_propria", False):
                self._garantir_visivel(atual)
            self._trazer_para_frente(atual)
            return True
        self._janelas_unicas.pop(chave, None)
        return False

    def _registrar_janela(self, chave, janela, pai=None):
        """Registra a janela recem-criada (para impedir duplicatas), amarra-a ao pai
        (fica sempre na frente dele) e a coloca em primeiro plano."""
        self._janelas_unicas[chave] = janela
        try:
            janela.transient(pai or self)
        except tk.TclError:
            pass

        def ao_destruir(event, chave=chave, janela=janela):
            if event.widget is janela and self._janelas_unicas.get(chave) is janela:
                del self._janelas_unicas[chave]
        janela.bind("<Destroy>", ao_destruir, add="+")
        alvo = pai or self

        def mostrar():
            if getattr(janela, "posicao_propria", False):
                self._garantir_visivel(janela)      # ja tem posicao propria: so confere se cabe na tela
            else:
                self._posicionar_sobre(janela, alvo)
            self._trazer_para_frente(janela)
        janela.after_idle(mostrar)
        return janela

    def _abrir_janela_unica(self, chave, criar):
        """Atalho: reapresenta a janela da chave ou cria uma com criar() (que devolve o Toplevel)."""
        if self._reapresentar_janela(chave):
            return self._janelas_unicas[chave]
        return self._registrar_janela(chave, criar())

    # ------------------------------------------------------------------
    # ESC fecha as janelas extras
    # ------------------------------------------------------------------
    def _configurar_encaixe_geral(self):
        """TODA janela extra (inclusive dialogos) e encaixada na area visivel do monitor quando aparece:
        nada abre com botoes para fora da tela, qualquer que seja o tamanho do monitor."""
        self.bind_class("Toplevel", "<Map>", self._ao_aparecer_janela, add="+")

    def _ao_aparecer_janela(self, event):
        topo = event.widget
        try:
            if topo is self or not isinstance(topo, tk.Toplevel) or topo.overrideredirect():
                return
            topo.after_idle(self._garantir_visivel, topo)
            if tema.eh_escuro():
                topo.after_idle(tema.barra_de_titulo, topo)
        except tk.TclError:
            pass

    def _esc_fecha_janela(self, event=None):
        """Acao "Fechar a janela extra" (Esc por padrao, configuravel). Fecha a janela extra onde
        o usuario esta; na principal, recolhe o formulario (modo compacto) e nunca fecha o
        sistema. Campos que usam a tecla para outra coisa (editar celula, lista suspensa)
        tratam o evento antes. Uma janela pode desligar isto com esc_fecha = False ou tratar
        a tecla por conta propria com um metodo ao_esc() (devolve "break" se tratou)."""
        try:
            topo = event.widget.winfo_toplevel() if event is not None else self
            if topo is self:
                return self._fechar_gaveta()
            if topo.winfo_class() != "Toplevel" or str(topo).endswith("popdown"):
                return None
            if getattr(topo, "esc_fecha", True) is False:
                return None
            tratar = getattr(topo, "ao_esc", None)
            if tratar is not None and tratar() is not None:
                return "break"
            comando = topo.protocol("WM_DELETE_WINDOW")   # respeita o fechamento proprio da janela
            if comando:
                topo.tk.call(comando)
            else:
                topo.destroy()
        except (AttributeError, KeyError, tk.TclError):
            return None
        return "break"

    # ------------------------------------------------------------------
    # Janelas com posicao propria (lembrada) e sempre inteiras na tela
    # ------------------------------------------------------------------
    def _area_visivel(self, x, y):
        vx, vy = self.winfo_vrootx(), self.winfo_vrooty()
        vw, vh = self.winfo_vrootwidth(), self.winfo_vrootheight()
        return posicao_janela.area_util_do_monitor(x, y, (vx, vy, vx + vw, vy + vh - 40))

    def lembrar_geometria(self, janela, nome, padrao=(1020, 640), minimo=(640, 460)):
        """Define tamanho/posicao da janela: a ultima usada pelo usuario (arquivo
        janelas_secundarias.json) ou, na primeira vez, `padrao` centralizada sobre a janela
        principal. Em qualquer caso a janela e ENCAIXADA na area util do monitor, para nenhum
        botao ficar fora da tela, e a posicao e gravada ao fechar."""
        janela.posicao_propria = True
        janela._geom_nome = nome
        salvo = posicao_janela.carregar_secundaria(nome)
        if salvo:
            larg, alt, x, y = salvo
        else:
            larg, alt = padrao
            x = self.winfo_rootx() + (self.winfo_width() - larg) // 2
            y = self.winfo_rooty() + (self.winfo_height() - alt) // 2
        larg, alt, x, y = posicao_janela.encaixar_na_area(
            larg, alt, x, y, self._area_visivel(x + larg // 2, y + 40), *minimo)
        janela.geometry(posicao_janela.formatar_geometria(larg, alt, x, y))
        janela.minsize(min(minimo[0], larg), min(minimo[1], alt))
        janela._geom_normal = (larg, alt, x, y)

        def ao_mudar(event, janela=janela):
            if event.widget is not janela:
                return
            try:
                if janela.state() != "normal":
                    return
                atual = posicao_janela.interpretar_geometria(janela.geometry())
            except tk.TclError:
                return
            if atual:
                janela._geom_normal = atual

        def ao_destruir(event, janela=janela, nome=nome):
            if event.widget is janela:
                posicao_janela.salvar_secundaria(nome, *janela._geom_normal)

        janela.bind("<Configure>", ao_mudar, add="+")
        janela.bind("<Destroy>", ao_destruir, add="+")

    def _garantir_visivel(self, janela):
        """Reencaixa na area do monitor uma janela que ficou (parcialmente) fora da tela."""
        try:
            if janela.state() != "normal":
                return
            janela.update_idletasks()
            atual = posicao_janela.interpretar_geometria(janela.geometry())
            if not atual:
                return
            larg, alt, x, y = atual
            area = self._area_visivel(x + larg // 2, y + 40)
            novo = posicao_janela.encaixar_na_area(larg, alt, x, y, area, 1, 1)
            if novo != atual:
                janela.geometry(posicao_janela.formatar_geometria(*novo))
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Posicao da janela principal
    # ------------------------------------------------------------------
    def _restaurar_posicao_janela(self, geometria_padrao):
        """Aplica a posicao/tamanho salvos (se ainda couberem nas telas atuais);
        senao usa a geometria padrao."""
        self._geometria_normal = None
        estado = posicao_janela.carregar()
        ajustado = None
        if estado:
            try:
                ajustado = posicao_janela.ajustar_a_tela(
                    estado, self.winfo_vrootx(), self.winfo_vrooty(),
                    self.winfo_vrootwidth(), self.winfo_vrootheight())
            except tk.TclError:
                ajustado = None
        if ajustado:
            self.geometry(posicao_janela.formatar_geometria(*ajustado))
            self._geometria_normal = ajustado
            if estado["maximizada"]:
                try:
                    self.state("zoomed")
                except tk.TclError:
                    try:
                        self.attributes("-zoomed", True)
                    except tk.TclError:
                        pass
        else:
            self.geometry(geometria_padrao)
        self.bind("<Configure>", self._ao_mudar_geometria, add="+")

    def _ao_mudar_geometria(self, event):
        # Guarda a ultima geometria "normal" (nao maximizada/minimizada): e ela que
        # sera restaurada quando o usuario sair do modo maximizado.
        if event.widget is not self:
            return
        try:
            if self.state() != "normal":
                return
        except tk.TclError:
            return
        atual = posicao_janela.interpretar_geometria(self.geometry())
        if atual:
            self._geometria_normal = atual

    def _salvar_posicao_janela(self):
        try:
            maximizada = self.state() == "zoomed" or bool(self.attributes("-zoomed"))
        except tk.TclError:
            maximizada = False
        if maximizada and self._geometria_normal:
            largura, altura, x, y = self._geometria_normal
        else:
            atual = posicao_janela.interpretar_geometria(self.geometry()) or self._geometria_normal
            if not atual:
                return
            largura, altura, x, y = atual
        posicao_janela.salvar(largura, altura, x, y, maximizada)
