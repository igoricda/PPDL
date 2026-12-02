
from dataclasses import dataclass
from typing import Optional


class No:





@dataclass
class Programa(No):
    comandos: list


@dataclass
class Bloco(No):
    comandos: list


@dataclass
class Decl(No):                     # num x;   ou   num x = expr;
    tipo: str                       # 'num', 'prop' ou 'texto'
    nome: str
    expr: Optional[No] = None
    linha: int = 0


@dataclass
class Atrib(No):                    # x = expr;
    nome: str
    expr: No
    linha: int = 0


@dataclass
class Se(No):
    cond: No
    bloco_entao: Bloco
    bloco_senao: Optional[Bloco] = None
    linha: int = 0


@dataclass
class Enquanto(No):
    cond: No
    bloco: Bloco
    linha: int = 0


@dataclass
class Para(No):                     # para (tipo var = init; cond; inc_var = inc_expr) bloco
    tipo: str
    var: str
    init: No
    cond: No
    inc_var: str
    inc_expr: No
    bloco: Bloco
    linha: int = 0


@dataclass
class Demonstra(No):                # demonstra(expr);
    expr: No
    linha: int = 0




@dataclass
class Hipotese(No):                 # hipotese()  (como comando ou como valor)
    linha: int = 0


@dataclass
class BinOp(No):
    op: str                         # '+' '-' '*' '/' '<' '>' '<=' '>=' '==' '!=' 'E' 'OU' 'IMPLICA'
    esq: No
    dir: No
    linha: int = 0


@dataclass
class UnOp(No):
    op: str                         # 'NAO'
    expr: No
    linha: int = 0


@dataclass
class Var(No):
    nome: str
    linha: int = 0


@dataclass
class Num(No):
    valor: int
    linha: int = 0


@dataclass
class Texto(No):
    valor: str                      # sem as aspas
    linha: int = 0


@dataclass
class Bool(No):
    valor: bool
    linha: int = 0
