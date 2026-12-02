SIMBOLO_INICIAL = 'Programa'

REGRAS = {
    1:  ('Programa',          ('ListaComandos',)),
    2:  ('ListaComandos',     ('ListaComandos', 'Comando')),
    3:  ('ListaComandos',     ('Comando',)),

    4:  ('Comando',           ('Declaracao',)),
    5:  ('Comando',           ('Atribuicao',)),
    6:  ('Comando',           ('EstruturaSe',)),
    7:  ('Comando',           ('EstruturaEnquanto',)),
    8:  ('Comando',           ('EstruturaPara',)),
    9:  ('Comando',           ('EntradaSaida',)),

    10: ('Declaracao',        ('Tipo', 'ID', 'PONTO_VIRGULA')),
    11: ('Declaracao',        ('Tipo', 'ID', 'ATRIB', 'Expressao', 'PONTO_VIRGULA')),
    12: ('Tipo',              ('NUM',)),
    13: ('Tipo',              ('PROP',)),
    14: ('Tipo',              ('TEXTO',)),

    15: ('Atribuicao',        ('ID', 'ATRIB', 'Expressao', 'PONTO_VIRGULA')),

    16: ('EntradaSaida',      ('HIPOTESE', 'ABRE_PAR', 'FECHA_PAR', 'PONTO_VIRGULA')),
    17: ('EntradaSaida',      ('DEMONSTRA', 'ABRE_PAR', 'Expressao', 'FECHA_PAR', 'PONTO_VIRGULA')),

    18: ('EstruturaSe',       ('SE', 'ABRE_PAR', 'Expressao', 'FECHA_PAR', 'Bloco')),
    19: ('EstruturaSe',       ('SE', 'ABRE_PAR', 'Expressao', 'FECHA_PAR', 'Bloco', 'SENAO', 'Bloco')),
    20: ('EstruturaEnquanto', ('ENQUANTO', 'ABRE_PAR', 'Expressao', 'FECHA_PAR', 'Bloco')),

    21: ('EstruturaPara',     ('PARA', 'ABRE_PAR', 'Tipo', 'ID', 'ATRIB', 'Expressao', 'PONTO_VIRGULA',
                                'Expressao', 'PONTO_VIRGULA', 'ID', 'ATRIB', 'Expressao', 'FECHA_PAR', 'Bloco')),

    22: ('Bloco',             ('ABRE_CHAVE', 'ListaComandos', 'FECHA_CHAVE')),
    23: ('Bloco',             ('ABRE_CHAVE', 'FECHA_CHAVE')),

    24: ('Expressao',         ('ExpLogica',)),

    25: ('ExpLogica',         ('ExpLogica', 'IMPLICA', 'ExpOu')),
    26: ('ExpLogica',         ('ExpOu',)),

    27: ('ExpOu',             ('ExpOu', 'OU', 'ExpE')),
    28: ('ExpOu',             ('ExpE',)),

    29: ('ExpE',              ('ExpE', 'E', 'ExpRel')),
    30: ('ExpE',              ('ExpRel',)),

    31: ('ExpRel',            ('ExpRel', 'OP_REL', 'ExpArit')),
    32: ('ExpRel',            ('ExpArit',)),

    33: ('ExpArit',           ('ExpArit', 'OP_SOMA', 'Termo')),
    34: ('ExpArit',           ('ExpArit', 'OP_SUB', 'Termo')),
    35: ('ExpArit',           ('Termo',)),

    36: ('Termo',             ('Termo', 'OP_MULT', 'Fator')),
    37: ('Termo',             ('Termo', 'OP_DIV', 'Fator')),
    38: ('Termo',             ('Fator',)),

    39: ('Fator',             ('NAO', 'Fator')),
    40: ('Fator',             ('ABRE_PAR', 'Expressao', 'FECHA_PAR')),
    41: ('Fator',             ('ID',)),
    42: ('Fator',             ('INT',)),
    43: ('Fator',             ('STRING',)),
    44: ('Fator',             ('VERDADEIRO',)),
    45: ('Fator',             ('FALSO',)),


    46: ('Fator',             ('HIPOTESE', 'ABRE_PAR', 'FECHA_PAR')),
}


NAO_TERMINAIS = {lhs for lhs, _ in REGRAS.values()}


TERMINAIS = set()
for _, rhs in REGRAS.values():
    for simb in rhs:
        if simb not in NAO_TERMINAIS:
            TERMINAIS.add(simb)
