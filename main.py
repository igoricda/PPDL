# -*- coding: utf-8 -*-
"""
Códigos de saída: 0 = ok 2 = erro sintático 3 = erro semântico
"""

import os
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
for pasta in ('lexico', 'sintatico'):
    sys.path.insert(0, os.path.join(RAIZ, pasta))

from lexico import analisador_lexico
from sintatico import AnalisadorSLR
from semantico import AnalisadorSemantico
from gerador_tac import GeradorTAC


def imprimir_resultado_semantico(erros, avisos):
    print()
    print("=" * 60)
    if erros:
        print(f"Análise semântica concluída com {len(erros)} erro(s):")
        for erro in erros:
            print(f"  - {erro}")
    else:
        print("Análise semântica concluída: nenhum erro.")
    for aviso in avisos:
        print(f"  ~ {aviso}")
    print("=" * 60)


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 main.py programa.ppdl")
        sys.exit(1)

    arquivo_ppdl = sys.argv[1]
    base = os.path.splitext(arquivo_ppdl)[0]

    analisador_lexico(arquivo_ppdl)

    analisador_sintatico = AnalisadorSLR(base + '.token')
    analisador_sintatico.relatorio(analisador_sintatico.analisar())
    if analisador_sintatico.erros:
        sys.exit(2)
    ast = analisador_sintatico.ast

    erros, avisos = AnalisadorSemantico().analisar(ast)
    imprimir_resultado_semantico(erros, avisos)
    if erros:
        sys.exit(3)

    codigo = '\n'.join(GeradorTAC().gerar(ast))
    with open(base + '.tac', 'w', encoding='utf-8') as arquivo:
        arquivo.write(codigo + '\n')


if __name__ == "__main__":
    main()
