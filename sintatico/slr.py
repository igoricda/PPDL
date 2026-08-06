# -*- coding: utf-8 -*-
"""
Construção da tabela de análise SLR(1) a partir da gramática (gramatica.py).

Programa' -> Programa
Marcador de fim de entrada: '$'
"""

from collections import defaultdict
from gramatica import REGRAS, SIMBOLO_INICIAL, NAO_TERMINAIS, TERMINAIS

FIM = '$'
SIMBOLO_AUMENTADO = SIMBOLO_INICIAL + "'"

# Regra aumentada 0: Programa' -> Programa
REGRAS_AUM = dict(REGRAS)
REGRAS_AUM[0] = (SIMBOLO_AUMENTADO, (SIMBOLO_INICIAL,))

NAO_TERMINAIS_AUM = NAO_TERMINAIS | {SIMBOLO_AUMENTADO}


# ---------------------------------------------------------------------------
# FIRST
# ---------------------------------------------------------------------------
def calcular_first():
    first = defaultdict(set)
    for t in TERMINAIS:
        first[t] = {t}

    mudou = True
    while mudou:
        mudou = False
        for _, (lhs, rhs) in REGRAS_AUM.items():
            if not rhs:  # produção vazia (não usada nesta gramática, mas suportado)
                if '' not in first[lhs]:
                    first[lhs].add('')
                    mudou = True
                continue

            todos_derivam_vazio = True
            for simb in rhs:
                antes = len(first[lhs])
                first[lhs] |= (first[simb] - {''})
                if len(first[lhs]) != antes:
                    mudou = True
                if '' not in first[simb]:
                    todos_derivam_vazio = False
                    break
            if todos_derivam_vazio:
                if '' not in first[lhs]:
                    first[lhs].add('')
                    mudou = True
    return first


def first_de_sequencia(seq, first):
    """FIRST de uma sequência de símbolos (usado no fecho, embora SLR não precise disso -
    mantido por completude/robustez caso a gramática evolua para LR(1))."""
    resultado = set()
    for simb in seq:
        resultado |= (first[simb] - {''})
        if '' not in first[simb]:
            return resultado
    resultado.add('')
    return resultado


# ---------------------------------------------------------------------------
# FOLLOW
# ---------------------------------------------------------------------------
def calcular_follow(first):
    follow = defaultdict(set)
    follow[SIMBOLO_AUMENTADO].add(FIM)

    mudou = True
    while mudou:
        mudou = False
        for _, (lhs, rhs) in REGRAS_AUM.items():
            for i, simb in enumerate(rhs):
                if simb not in NAO_TERMINAIS_AUM:
                    continue
                resto = rhs[i + 1:]
                if resto:
                    fs = first_de_sequencia(resto, first)
                    antes = len(follow[simb])
                    follow[simb] |= (fs - {''})
                    if '' in fs:
                        follow[simb] |= follow[lhs]
                    if len(follow[simb]) != antes:
                        mudou = True
                else:
                    antes = len(follow[simb])
                    follow[simb] |= follow[lhs]
                    if len(follow[simb]) != antes:
                        mudou = True
    return follow


# ---------------------------------------------------------------------------
# Itens LR(0) e autômato
# ---------------------------------------------------------------------------
# Um item é representado como (numero_regra, posicao_do_ponto)

def fecho(itens):
    itens = set(itens)
    mudou = True
    while mudou:
        mudou = False
        novos = set()
        for (num_regra, pos) in itens:
            lhs, rhs = REGRAS_AUM[num_regra]
            if pos < len(rhs):
                simb = rhs[pos]
                if simb in NAO_TERMINAIS_AUM:
                    for nr, (lhs2, rhs2) in REGRAS_AUM.items():
                        if lhs2 == simb and (nr, 0) not in itens:
                            novos.add((nr, 0))
        if novos:
            itens |= novos
            mudou = True
    return frozenset(itens)


def vai_para(itens, simb):
    movidos = set()
    for (num_regra, pos) in itens:
        lhs, rhs = REGRAS_AUM[num_regra]
        if pos < len(rhs) and rhs[pos] == simb:
            movidos.add((num_regra, pos + 1))
    return fecho(movidos)


def construir_automato():
    estado0 = fecho({(0, 0)})
    estados = [estado0]
    indice_estado = {estado0: 0}
    transicoes = {}  # (indice_estado, simbolo) -> indice_estado_destino

    fila = [0]
    todos_simbolos = TERMINAIS | NAO_TERMINAIS_AUM

    while fila:
        i = fila.pop(0)
        itens = estados[i]
        for simb in todos_simbolos:
            destino = vai_para(itens, simb)
            if not destino:
                continue
            if destino not in indice_estado:
                indice_estado[destino] = len(estados)
                estados.append(destino)
                fila.append(indice_estado[destino])
            transicoes[(i, simb)] = indice_estado[destino]

    return estados, transicoes


# ---------------------------------------------------------------------------
# Tabela SLR(1): ACTION e GOTO
# ---------------------------------------------------------------------------
class ConflitoGramatica(Exception):
    pass


def construir_tabela_slr(verboso=True):
    first = calcular_first()
    follow = calcular_follow(first)
    estados, transicoes = construir_automato()

    ACTION = {}   # (estado, terminal) -> ('shift', estado) | ('reduce', num_regra) | ('accept', None)
    GOTO = {}     # (estado, nao_terminal) -> estado

    conflitos_resolvidos = []

    for i, itens in enumerate(estados):
        # SHIFT e GOTO a partir das transições
        for (origem, simb), destino in transicoes.items():
            if origem != i:
                continue
            if simb in NAO_TERMINAIS_AUM:
                GOTO[(i, simb)] = destino
            else:
                _definir_action(ACTION, i, simb, ('shift', destino), conflitos_resolvidos, itens)

        # REDUCE e ACCEPT a partir dos itens completos (ponto no final)
        for (num_regra, pos) in itens:
            lhs, rhs = REGRAS_AUM[num_regra]
            if pos == len(rhs):
                if num_regra == 0:
                    _definir_action(ACTION, i, FIM, ('accept', None), conflitos_resolvidos, itens)
                else:
                    for term in follow[lhs]:
                        _definir_action(ACTION, i, term, ('reduce', num_regra), conflitos_resolvidos, itens)

    if verboso and conflitos_resolvidos:
        print(f"[SLR] {len(conflitos_resolvidos)} conflito(s) shift/reduce resolvido(s) "
              f"automaticamente preferindo SHIFT (regra clássica para o 'dangling else' "
              f"do SE/SENAO e para associatividade à esquerda dos operadores).")

    return ACTION, GOTO, estados, follow


def _definir_action(ACTION, estado, terminal, nova_acao, log, itens):
    chave = (estado, terminal)
    if chave not in ACTION:
        ACTION[chave] = nova_acao
        return

    atual = ACTION[chave]
    if atual == nova_acao:
        return

    tipo_atual, val_atual = atual
    tipo_novo, val_novo = nova_acao

    # Conflito shift/reduce -> resolve preferindo SHIFT (dangling-else, associatividade à esquerda)
    if {tipo_atual, tipo_novo} == {'shift', 'reduce'}:
        vencedora = atual if tipo_atual == 'shift' else nova_acao
        ACTION[chave] = vencedora
        log.append((estado, terminal, atual, nova_acao, vencedora))
        return

    # Conflito reduce/reduce -> resolve preferindo a regra de menor número
    # (heurística padrão; nesta gramática não deve ocorrer, mas fica protegido)
    if tipo_atual == 'reduce' and tipo_novo == 'reduce':
        vencedora = atual if val_atual <= val_novo else nova_acao
        ACTION[chave] = vencedora
        log.append((estado, terminal, atual, nova_acao, vencedora))
        return

    # Qualquer outro caso inesperado (ex.: shift/shift para símbolos diferentes) não deveria ocorrer
    raise ConflitoGramatica(f"Conflito inesperado no estado {estado}, terminal {terminal}: "
                             f"{atual} vs {nova_acao}")


if __name__ == "__main__":
    ACTION, GOTO, estados, follow = construir_tabela_slr()
    print(f"Estados do autômato LR(0): {len(estados)}")
    print(f"Entradas em ACTION: {len(ACTION)}")
    print(f"Entradas em GOTO:   {len(GOTO)}")