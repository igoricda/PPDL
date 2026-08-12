# -*- coding: utf-8 -*-
"""
Analisador Sintático SLR (bottom-up) para a linguagem PPDL.

Uso:
    python3 sintatico.py arquivo.token

Lê o arquivo de tokens gerado pelo lexico.py,
monta a tabela SLR(1) a partir da gramática (gramatica.py /
slr.py) e executa o algoritmo clássico shift-reduce.
"""

import sys
import re

from gramatica import REGRAS
from slr import construir_tabela_slr, FIM, REGRAS_AUM

LINHA_REGEX = re.compile(r'^<([^,]+),\s*(.*),\s*(\d+)>\s*$')

# Nomes amigáveis (literais, quando aplicável) usados nas mensagens de erro
# no lugar do nome interno do token. Tokens que não aparecem aqui são
# exibidos com o próprio nome do tipo (fallback).
#
# Observação: os quatro tipos de operador aritmético (OP_SOMA, OP_SUB,
# OP_MULT, OP_DIV) são agrupados sob o mesmo rótulo, assim como o token
# de fim de arquivo, de forma que não aparecem repetidos na lista de
# "esperado um de".
NOME_AMIGAVEL = {
    'ABRE_PAR':      "'('",
    'FECHA_PAR':     "')'",
    'ABRE_CHAVE':    "'{'",
    'FECHA_CHAVE':   "'}'",
    'PONTO_VIRGULA': "';'",
    'ATRIB':         "'='",

    'OP_SOMA':       "operador aritmético (+, -, *, /)",
    'OP_SUB':        "operador aritmético (+, -, *, /)",
    'OP_MULT':       "operador aritmético (+, -, *, /)",
    'OP_DIV':        "operador aritmético (+, -, *, /)",
    'OP_REL':        "operador relacional (==, !=, >, <, >=, <=)",

    'E':             "'E'",
    'OU':            "'OU'",
    'NAO':           "'NAO'",
    'IMPLICA':       "'IMPLICA'",

    'ID':            "identificador",
    'INT':           "número inteiro",
    'STRING':        "texto entre aspas",
    'VERDADEIRO':    "'verdadeiro'",
    'FALSO':         "'falso'",

    'NUM':           "'num'",
    'PROP':          "'prop'",
    'TEXTO':         "'texto'",
    'SE':            "'se'",
    'SENAO':         "'senao'",
    'ENQUANTO':      "'enquanto'",
    'PARA':          "'para'",
    'HIPOTESE':      "'hipotese'",
    'DEMONSTRA':     "'demonstra'",

    FIM:             "fim de arquivo",
}

def nome_amigavel(tipo_token):
    """Converte o tipo interno de um token em algo legível para o usuário,
    trazendo o literal (ex.: ';') quando fizer sentido, ou agrupando
    variantes (ex.: os OP_* aritméticos) num único rótulo."""
    return NOME_AMIGAVEL.get(tipo_token, tipo_token)

class Token:
    __slots__ = ('tipo', 'valor', 'linha')

    def __init__(self, tipo, valor, linha=None):
        self.tipo = tipo
        self.valor = valor
        self.linha = linha

    def __repr__(self):
        return f"<{self.tipo}, {self.valor}>"

class AnalisadorSLR:

    def __init__(self, arquivo_tokens):
        self.tokens = []
        self.pos = 0
        self.erros = []
        self.carregar_tokens(arquivo_tokens)
        self.ACTION, self.GOTO, self.estados, self.follow = \
            construir_tabela_slr(verboso=True)
        self.REGRAS = REGRAS
        self.REGRAS_AUM = REGRAS_AUM
        self.pilha_estados = [0]
        self.pilha_simbolos = ['$']
        self._reducoes_forcadas = self._calcular_reducoes_forcadas()

    def _calcular_reducoes_forcadas(self):
        """
        Para cada estado, se TODAS as entradas de ACTION nesse estado forem
        reduce pela MESMA regra (e não houver nenhum shift/accept), então
        esse estado vai reduzir por aquela regra não importa qual seja o
        próximo token - a redução não consome entrada, então é sempre
        segura de aplicar mesmo com um lookahead "errado".

        Sem isso, um erro sintático pode ser detectado um passo cedo demais
        (num estado que só existe para aguardar essa redução obrigatória),
        fazendo o modo pânico agir sobre uma pilha que na verdade ainda não
        tinha se "assentado" - ver AnalisadorSLR.analisar().
        """
        por_estado = {}
        for (estado, term), acao in self.ACTION.items():
            por_estado.setdefault(estado, set()).add(acao)

        forcadas = {}
        for estado, acoes in por_estado.items():
            if len(acoes) == 1:
                (tipo, valor), = acoes
                if tipo == 'reduce':
                    forcadas[estado] = valor
        return forcadas

    # ------------------------------------------------------------------
    # Carregamento dos tokens
    # ------------------------------------------------------------------

    def carregar_tokens(self, arquivo_tokens):

        try:
            with open(arquivo_tokens, 'r', encoding='utf-8') as f:
                linhas = [
                    l.rstrip('\n')
                    for l in f
                    if l.strip() != ''
                ]

        except FileNotFoundError:
            print(f"Erro: Arquivo {arquivo_tokens} não encontrado.")
            sys.exit(1)

        for linha in linhas:
            m = LINHA_REGEX.match(linha)
            if not m:
                print(
                    f"Aviso: linha de token mal formada e ignorada: "
                    f"{linha!r}"
                )
                continue
            tipo, valor, num_linha = (
                m.group(1).strip(),
                m.group(2),
                m.group(3)
            )
            self.tokens.append(
                Token(tipo, valor, num_linha)
            )

        self.tokens.append(
            Token(
                FIM,
                FIM,
                self.tokens[-1].linha if self.tokens else None
            )
        )

    # ------------------------------------------------------------------
    # Utilitários
    # ------------------------------------------------------------------

    def token_atual(self):
        return self.tokens[self.pos]
    
    def posicao_str(self, tok):
        if tok.linha is not None:
            return f"linha {tok.linha}"
        return f"token #{self.pos + 1}"

    def esperados_no_estado(self, estado):
        esperados = sorted({
            nome_amigavel(term)
            for (e, term) in self.ACTION
            if e == estado
        })
        return esperados

    # ------------------------------------------------------------------
    # Recuperação de erro
    # ------------------------------------------------------------------

    def _encontrar_fecho_bloco(self, inicio):
        """
        Encontra o '}' correspondente ao '{' localizado em 'inicio'.
        Considera também blocos aninhados.
        """
        profundidade = 0
        for i in range(inicio, len(self.tokens)):
            tipo = self.tokens[i].tipo
            if tipo == 'ABRE_CHAVE':
                profundidade += 1
            elif tipo == 'FECHA_CHAVE':
                profundidade -= 1
                if profundidade == 0:
                    return i
        return None

    def _verificar_bloco_descartado(self, inicio, fim):
        """
        Analisa novamente o conteúdo de um bloco que seria descartado
        durante a recuperação.
        O conteúdo do bloco corresponde a ListaComandos.
        Como:
            Programa -> ListaComandos
        podemos reutilizar a mesma tabela SLR começando em estado 0.

        Bloco vazio ({}) é válido (regra 23: Bloco -> ABRE_CHAVE FECHA_CHAVE)
        e não passa por ListaComandos, então nem tenta reanalisar - senão
        geraria um erro falso (ListaComandos nunca deriva vazio).
        """
        if fim <= inicio + 1:
            return []

        sub = object.__new__(AnalisadorSLR)
        # Copia somente os tokens internos do bloco.
        sub.tokens = [
            Token(t.tipo, t.valor, t.linha)
            for t in self.tokens[inicio + 1:fim]
        ]
        linha = (
            self.tokens[fim].linha
            if fim < len(self.tokens)
            else None
        )
        # Adiciona EOF artificial.
        sub.tokens.append(
            Token(FIM, FIM, linha)
        )
        sub.pos = 0
        sub.erros = []
        # Reutiliza a mesma tabela SLR.
        sub.ACTION = self.ACTION
        sub.GOTO = self.GOTO
        sub.estados = self.estados
        sub.follow = self.follow
        sub.REGRAS = self.REGRAS
        sub.REGRAS_AUM = self.REGRAS_AUM
        sub._reducoes_forcadas = self._reducoes_forcadas
        # Nova pilha independente.
        sub.pilha_estados = [0]
        sub.pilha_simbolos = ['$']
        # Não imprime os erros aqui.
        # Eles serão incorporados ao analisador principal.
        sub.analisar(emitir_erros=False)

        return sub.erros

    def _estados_reinicio(self):
        """
        Calcula, uma única vez, o conjunto de estados que representam um
        ponto seguro de reinício: estados cujo conjunto de itens LR(0)
        contém um item da forma "... -> ... . Comando" - ou seja, estados
        onde a gramática está literalmente prestes a começar a reconhecer
        um novo Comando do zero (logo após um '{', no começo do programa,
        ou logo após o Comando anterior ter sido reduzido dentro de uma
        ListaComandos).

        """
        if not hasattr(self, '_cache_estados_reinicio'):
            cache = set()
            for indice, itens in enumerate(self.estados):
                for (num_regra, pos) in itens:
                    _, rhs = self.REGRAS_AUM.get(num_regra, (None, ()))
                    if pos < len(rhs) and rhs[pos] == 'Comando':
                        cache.add(indice)
                        break
            self._cache_estados_reinicio = cache
        return self._cache_estados_reinicio

    def recuperar(self):
        
        estados_reinicio = self._estados_reinicio()

        prof_alvo = None
        for prof in range(len(self.pilha_estados) - 1, -1, -1):
            if self.pilha_estados[prof] in estados_reinicio:
                prof_alvo = prof
                break

        if prof_alvo is None:
            # Não existe nenhum ponto de reinício na pilha atual (não deve
            # acontecer nesta gramática, já que o estado inicial e o
            # estado "logo após '{'" sempre qualificam) - sem alternativa
            # segura, desiste.
            return False

        estado_alvo = self.pilha_estados[prof_alvo]

        limite = max(100, len(self.tokens) * 4 + 10)
        tentativas = 0

        while self.pos < len(self.tokens) and tentativas < limite:
            tentativas += 1
            tok = self.token_atual()

            # ----------------------------------------------------------
            # BLOCO ENCONTRADO DURANTE A VARREDURA: não descarta sem
            # verificar - re-analisa o conteúdo separadamente e guarda
            # os erros encontrados, mas continua procurando o ponto de
            # sincronização depois dele.
            # ----------------------------------------------------------
            if tok.tipo == 'ABRE_CHAVE':
                fim = self._encontrar_fecho_bloco(self.pos)
                if fim is None:
                    erros_sub = self._verificar_bloco_descartado(
                        self.pos, len(self.tokens) - 1
                    )
                    self.erros.extend(erros_sub)
                    self.pos = len(self.tokens) - 1
                    continue
                erros_sub = self._verificar_bloco_descartado(self.pos, fim)
                self.erros.extend(erros_sub)
                self.pos = fim + 1
                continue

            # ----------------------------------------------------------
            # Encontrou um token que o estado de reinício aceita de fato:
            # desempilha até lá (uma só vez) e retoma a análise normal.
            # ----------------------------------------------------------
            if (estado_alvo, tok.tipo) in self.ACTION:
                del self.pilha_estados[prof_alvo + 1:]
                del self.pilha_simbolos[prof_alvo + 1:]
                return True

            if tok.tipo == FIM:
                return False

            self.pos += 1

        return False
    # ------------------------------------------------------------------
    # Analisador shift-reduce
    # ------------------------------------------------------------------
    def analisar(self, emitir_erros=True):
        passos = []
        while True:
            estado_topo = self.pilha_estados[-1]
            tok = self.token_atual()
            acao = self.ACTION.get(
                (estado_topo, tok.tipo)
            )
            # ----------------------------------------------------------
            # ERRO SINTÁTICO
            # ----------------------------------------------------------
            if acao is None:
                # Antes de declarar erro: se o estado do topo só tem uma
                # única ação possível (reduce pela mesma regra, não importa
                # o lookahead), essa redução é obrigatória e não consome
                # entrada - aplica ela primeiro. Só é erro de verdade se,
                # mesmo depois de "assentar" essas reduções pendentes,
                # ainda não houver ação para o token atual.
                if estado_topo in self._reducoes_forcadas:
                    acao = ('reduce', self._reducoes_forcadas[estado_topo])

            if acao is None:
                esperados = self.esperados_no_estado(
                    estado_topo
                )
                msg = (
                    f"Erro Sintático "
                    f"[{self.posicao_str(tok)}]: "
                    f"token inesperado "
                    f"{tok.tipo} ('{tok.valor}'). "
                    f"Esperado um de: "
                    f"{', '.join(esperados) if esperados else '(nada - fim inválido)'}"
                )
                self.erros.append(msg)
                if emitir_erros:
                    print(msg)
                if not self.recuperar():
                    if emitir_erros:
                        print(
                            "Recuperação de erro falhou: "
                            "fim de arquivo atingido durante "
                            "o modo pânico."
                        )
                    break
                continue
            tipo_acao, valor_acao = acao

            # ----------------------------------------------------------
            # SHIFT
            # ----------------------------------------------------------

            if tipo_acao == 'shift':
                self.pilha_simbolos.append(
                    tok.tipo
                )
                self.pilha_estados.append(
                    valor_acao
                )
                passos.append(
                    f"SHIFT {tok.tipo} -> "
                    f"estado {valor_acao}"
                )
                self.pos += 1

            # ----------------------------------------------------------
            # REDUCE
            # ----------------------------------------------------------

            elif tipo_acao == 'reduce':
                num_regra = valor_acao
                lhs, rhs = self.REGRAS[
                    num_regra
                ]
                n = len(rhs)
                if n > 0:

                    del self.pilha_estados[-n:]
                    del self.pilha_simbolos[-n:]
                estado_topo_novo = (
                    self.pilha_estados[-1]
                )
                goto = self.GOTO.get(
                    (
                        estado_topo_novo,
                        lhs
                    )
                )
                if goto is None:
                    msg = (
                        f"Erro Sintático interno "
                        f"[{self.posicao_str(tok)}]: "
                        f"falha de GOTO após reduzir "
                        f"pela regra {num_regra} "
                        f"({lhs})."
                    )
                    self.erros.append(msg)
                    if emitir_erros:
                        print(msg)
                    if not self.recuperar():
                        break
                    continue
                self.pilha_simbolos.append(
                    lhs
                )
                self.pilha_estados.append(
                    goto
                )
                passos.append(
                    f"REDUCE regra {num_regra}: "
                    f"{lhs} -> "
                    f"{' '.join(rhs) if rhs else 'ε'}"
                )
            # ----------------------------------------------------------
            # ACCEPT
            # ----------------------------------------------------------
            elif tipo_acao == 'accept':
                passos.append("ACCEPT")
                break
        return passos
    # ------------------------------------------------------------------
    # Relatório
    # ------------------------------------------------------------------

    def relatorio(
        self,
        passos,
        mostrar_trace=False
    ):
        print()
        print("=" * 60)
        if not self.erros:
            print(
                "Análise sintática concluída: "
                "PROGRAMA VÁLIDO (nenhum erro)."
            )
        else:
            print(
                f"Análise sintática concluída com "
                f"{len(self.erros)} erro(s) sintático(s):"
            )
            for e in self.erros:
                print(f"  - {e}")
        print("=" * 60)
        if mostrar_trace:
            print(
                "\nDerivação (shift/reduce), "
                "passo a passo:"
            )
            for p in passos:
                print(" ", p)

def main():
    if len(sys.argv) < 2:
        print(
            "Uso: python3 sintatico.py "
            "arquivo.token [--trace]"
        )
        sys.exit(1)
    arquivo = sys.argv[1]
    mostrar_trace = (
        '--trace' in sys.argv
    )
    analisador = AnalisadorSLR(
        arquivo
    )
    passos = analisador.analisar()
    analisador.relatorio(
        passos,
        mostrar_trace=mostrar_trace
    )
    sys.exit(
        0 if not analisador.erros else 2
    )

if __name__ == "__main__":
    main()