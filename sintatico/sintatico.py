# -*- coding: utf-8 -*-
"""
Analisador Sintático SLR (bottom-up) para a linguagem PPDL.

Uso:
    python3 sintatico.py arquivo.token

Lê o arquivo de tokens gerado pelo lexico.py,
monta a tabela SLR(1) a partir da gramática (gramatica.py /
slr.py) e executa o algoritmo clássico shift-reduce:

    - Pilha de estados (self.pilha_estados) começa em [0]
    - Pilha de símbolos (self.pilha_simbolos) começa em ['$']
    - A cada passo consulta ACTION[estado_topo, token_atual]:
        * shift s   -> empilha token e o novo estado s, avança para o próximo token
        * reduce r  -> desempilha len(rhs da regra r) símbolos/estados,
                       empilha o não-terminal da regra e consulta GOTO
        * accept    -> programa sintaticamente válido
        * (vazio)   -> ERRO SINTÁTICO -> entra em modo pânico (ver recuperar())

Modo pânico:
    1. Reporta o erro (posição/linha, token encontrado, tokens esperados).
    2. Descarta tokens de entrada até achar um "token de sincronização"
       (PONTO_VIRGULA, FECHA_CHAVE ou $) que seja aceito por ALGUM estado
       presente na pilha atual.
    3. Desempilha a pilha até o estado que aceita esse token de sincronização.
    4. Retoma a análise normalmente a partir dali.
"""

import sys
import re

from gramatica import REGRAS
from slr import construir_tabela_slr, FIM


# Conjunto de tokens usados como "âncora" na recuperação em modo pânico:
# fim de comando (;), fim de bloco (}), fim de arquivo ($) e, também, as
# palavras-chave que iniciam um novo Comando - isso permite retomar a
# análise no próximo comando válido em vez de só no próximo ';' ou '}',
# evitando que erros isolados façam a recuperação "pular" até o fim do
# arquivo quando existe um ponto de reinício seguro mais próximo.
INICIO_DE_COMANDO = {'SE', 'ENQUANTO', 'PARA', 'NUM', 'PROP', 'TEXTO', 'HIPOTESE', 'DEMONSTRA'}
TOKENS_SINCRONIZACAO = {'PONTO_VIRGULA', 'FECHA_CHAVE', FIM} | INICIO_DE_COMANDO

LINHA_REGEX = re.compile(r'^<([^,]+),\s*(.*),\s*(\d+)>\s*$')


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

        # Tabela SLR(1) construída a partir da gramática 
        self.ACTION, self.GOTO, self.estados, self.follow = construir_tabela_slr(verboso=True)
        self.REGRAS = REGRAS

        # Pilha do analisador bottom-up: guarda os ESTADOS do autômato
        self.pilha_estados = [0]
        # Pilha auxiliar: guarda os SÍMBOLOS (terminais e não-terminais) - só
        # para permitir imprimir/depurar a derivação; quem manda no algoritmo
        # é a pilha de estados.(regras.py / slr.py)
        self.pilha_simbolos = ['$']

    # ------------------------------------------------------------------
    # Carregamento dos tokens
    # ------------------------------------------------------------------
    def carregar_tokens(self, arquivo_tokens):
        # A linha de cada token agora vem embutida no próprio .token
        # (formato "<TIPO, valor, linha>"), gerado pelo lexico.py - não
        # depende mais de nenhum arquivo auxiliar.
        try:
            with open(arquivo_tokens, 'r', encoding='utf-8') as f:
                linhas = [l.rstrip('\n') for l in f if l.strip() != '']
        except FileNotFoundError:
            print(f"Erro: Arquivo {arquivo_tokens} não encontrado.")
            sys.exit(1)

        for linha in linhas:
            m = LINHA_REGEX.match(linha)
            if not m:
                print(f"Aviso: linha de token mal formada e ignorada: {linha!r}")
                continue
            tipo, valor, num_linha = m.group(1).strip(), m.group(2), m.group(3)
            self.tokens.append(Token(tipo, valor, num_linha))

        # Marcador de fim de entrada
        self.tokens.append(Token(FIM, FIM, self.tokens[-1].linha if self.tokens else None))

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
        """Lista os terminais que teriam uma ação válida (shift/reduce/accept)
        nesse estado - usado só para mensagens de erro mais úteis."""
        esperados = sorted({term for (e, term) in self.ACTION if e == estado})
        return esperados

    # ------------------------------------------------------------------
    # Modo pânico: recuperação de erro sintático
    # ------------------------------------------------------------------
    def recuperar(self):
        """Descarta tokens até um token de sincronização que algum estado da
        pilha atual saiba tratar, desempilhando até esse estado. Retorna True
        se conseguiu se recuperar, False se chegou ao fim da entrada.

        Para não "engolir" blocos inteiros ao procurar um ';'  mantém-se uma contagem de profundidade de chaves:
        um PONTO_VIRGULA só é candidato a sincronização se estiver no mesmo
        nível de chaves em que o erro ocorreu (profundidade 0); um
        FECHA_CHAVE só é candidato quando ele fecha um bloco do próprio
        nível em que estamos (profundidade 0 antes de decrementar) - se ele
        fecha um bloco que foi aberto DURANTE a própria varredura de
        recuperação, apenas descontamos a profundidade e seguimos.
        """
        profundidade = 0

        while self.pos < len(self.tokens):
            tok = self.token_atual()

            if tok.tipo == 'ABRE_CHAVE':
                profundidade += 1
                self.pos += 1
                continue

            if tok.tipo == 'FECHA_CHAVE' and profundidade > 0:
                # Fecha um bloco que foi aberto durante a varredura: não é
                # um ponto de sincronização válido para o erro original.
                profundidade -= 1
                self.pos += 1
                continue

            if tok.tipo in TOKENS_SINCRONIZACAO and profundidade == 0:
                # Procura, de cima para baixo na pilha, um estado que aceite
                # esse token de sincronização.
                for prof in range(len(self.pilha_estados) - 1, -1, -1):
                    estado = self.pilha_estados[prof]
                    if (estado, tok.tipo) in self.ACTION:
                        # Desempilha até esse estado e retoma a análise dali.
                        del self.pilha_estados[prof + 1:]
                        del self.pilha_simbolos[prof + 1:]
                        return True

                # Nenhum estado da pilha aceita nem o próprio token de
                # sincronização: descarta-o também e continua procurando.
                if tok.tipo == FIM:
                    return False
                self.pos += 1
                continue

            # Não é token de sincronização utilizável agora: descarta e
            # segue procurando.
            self.pos += 1

        return False

    # ------------------------------------------------------------------
    # Laço principal shift-reduce
    # ------------------------------------------------------------------
    def analisar(self):
        passos = []  # trace opcional para relatório

        while True:
            estado_topo = self.pilha_estados[-1]
            tok = self.token_atual()
            acao = self.ACTION.get((estado_topo, tok.tipo))

            if acao is None:
                esperados = self.esperados_no_estado(estado_topo)
                msg = (f"Erro Sintático [{self.posicao_str(tok)}]: token inesperado "
                       f"{tok.tipo} ('{tok.valor}'). Esperado um de: {', '.join(esperados) if esperados else '(nada - fim inválido)'}")
                self.erros.append(msg)
                print(msg)

                if not self.recuperar():
                    print("Recuperação de erro falhou: fim de arquivo atingido durante o modo pânico.")
                    break
                # Após recuperar, volta ao topo do laço e tenta de novo com o
                # (possivelmente novo) token atual, sem consumir passo extra.
                continue

            tipo_acao, valor_acao = acao

            if tipo_acao == 'shift':
                self.pilha_simbolos.append(tok.tipo)
                self.pilha_estados.append(valor_acao)
                passos.append(f"SHIFT {tok.tipo} -> estado {valor_acao}")
                self.pos += 1

            elif tipo_acao == 'reduce':
                num_regra = valor_acao
                lhs, rhs = self.REGRAS[num_regra]
                n = len(rhs)
                if n > 0:
                    del self.pilha_estados[-n:]
                    del self.pilha_simbolos[-n:]
                estado_topo_novo = self.pilha_estados[-1]
                goto = self.GOTO.get((estado_topo_novo, lhs))
                if goto is None:
                    # Não deveria acontecer numa tabela SLR consistente; tratamos
                    # como erro sintático e entramos em modo pânico por segurança.
                    msg = (f"Erro Sintático interno [{self.posicao_str(tok)}]: falha de GOTO "
                           f"após reduzir pela regra {num_regra} ({lhs}).")
                    self.erros.append(msg)
                    print(msg)
                    if not self.recuperar():
                        break
                    continue
                self.pilha_simbolos.append(lhs)
                self.pilha_estados.append(goto)
                passos.append(f"REDUCE regra {num_regra}: {lhs} -> {' '.join(rhs) if rhs else 'ε'}")

            elif tipo_acao == 'accept':
                passos.append("ACCEPT")
                break

        return passos

    # ------------------------------------------------------------------
    def relatorio(self, passos, mostrar_trace=False):
        print()
        print("=" * 60)
        if not self.erros:
            print("Análise sintática concluída: PROGRAMA VÁLIDO (nenhum erro).")
        else:
            print(f"Análise sintática concluída com {len(self.erros)} erro(s) sintático(s):")
            for e in self.erros:
                print(f"  - {e}")
        print("=" * 60)

        if mostrar_trace:
            print("\nDerivação (shift/reduce), passo a passo:")
            for p in passos:
                print(" ", p)


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 sintatico.py arquivo.token [--trace]")
        sys.exit(1)

    arquivo = sys.argv[1]
    mostrar_trace = '--trace' in sys.argv

    analisador = AnalisadorSLR(arquivo)
    passos = analisador.analisar()
    analisador.relatorio(passos, mostrar_trace=mostrar_trace)

    sys.exit(0 if not analisador.erros else 2)


if __name__ == "__main__":
    main()