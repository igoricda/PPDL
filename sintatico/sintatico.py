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
from slr import construir_tabela_slr, FIM


INICIO_DE_COMANDO = {
    'SE',
    'ENQUANTO',
    'PARA',
    'NUM',
    'PROP',
    'TEXTO',
    'HIPOTESE',
    'DEMONSTRA'
}

TOKENS_SINCRONIZACAO = {
    'PONTO_VIRGULA',
    'FECHA_CHAVE',
    FIM
} | INICIO_DE_COMANDO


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

        self.pilha_estados = [0]
        self.pilha_simbolos = ['$']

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
        """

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

        # Nova pilha independente.
        sub.pilha_estados = [0]
        sub.pilha_simbolos = ['$']

        # Não imprime os erros aqui.
        # Eles serão incorporados ao analisador principal.
        sub.analisar(emitir_erros=False)

        return sub.erros

    def recuperar(self):
        """
        Recupera um erro sintático sem descartar silenciosamente
        o conteúdo de blocos.

        Quando encontra:

            {

        durante a recuperação, o conteúdo até o '}' correspondente
        é analisado separadamente.

        Também existe um limite de segurança para evitar loops
        infinitos caso a gramática seja alterada futuramente.
        """

        limite = max(
            100,
            len(self.tokens) * 4 + 10
        )

        tentativas = 0

        while (
            self.pos < len(self.tokens)
            and tentativas < limite
        ):

            tentativas += 1

            tok = self.token_atual()

            # ----------------------------------------------------------
            # BLOCO ENCONTRADO DURANTE A RECUPERAÇÃO
            # ----------------------------------------------------------

            if tok.tipo == 'ABRE_CHAVE':

                fim = self._encontrar_fecho_bloco(
                    self.pos
                )

                # Não encontrou '}'.
                if fim is None:

                    # Mesmo sem o fechamento, verificamos o conteúdo
                    # para não esconder erros internos.
                    erros_sub = self._verificar_bloco_descartado(
                        self.pos,
                        len(self.tokens) - 1
                    )

                    self.erros.extend(erros_sub)

                    self.pos = len(self.tokens) - 1
                    return False

                # Analisa o conteúdo do bloco.
                erros_sub = self._verificar_bloco_descartado(
                    self.pos,
                    fim
                )
                self.erros.extend(erros_sub)
                # Continua depois do '}'.
                self.pos = fim + 1
                continue
            # ----------------------------------------------------------
            # TOKEN DE SINCRONIZAÇÃO
            # ----------------------------------------------------------
            if tok.tipo in TOKENS_SINCRONIZACAO:
                estado_aceitante = None
                prof_aceitante = None
                # Procura um estado que aceite o token.
                for prof in range(
                    len(self.pilha_estados) - 1,
                    -1,
                    -1
                ):
                    estado = self.pilha_estados[prof]
                    if (estado, tok.tipo) in self.ACTION:
                        estado_aceitante = estado
                        prof_aceitante = prof
                        break
                # Encontrou um ponto válido de recuperação.
                if estado_aceitante is not None:
                    del self.pilha_estados[
                        prof_aceitante + 1:
                    ]
                    del self.pilha_simbolos[
                        prof_aceitante + 1:
                    ]
                    return True
                # EOF sem recuperação possível.
                if tok.tipo == FIM:
                    return False
                # Token de sincronização inválido:
                # descarta definitivamente.
                self.pos += 1
                continue
            # ----------------------------------------------------------
            # TOKEN NORMAL
            # ----------------------------------------------------------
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