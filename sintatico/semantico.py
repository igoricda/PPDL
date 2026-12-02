
from ast_ppdl import Hipotese, Num


TIPOS_DOS_OPERADORES = {
    '+':  ('num', 'num'),   '-':  ('num', 'num'),
    '*':  ('num', 'num'),   '/':  ('num', 'num'),
    '<':  ('num', 'prop'),  '>':  ('num', 'prop'),
    '<=': ('num', 'prop'),  '>=': ('num', 'prop'),
    'E':  ('prop', 'prop'), 'OU': ('prop', 'prop'), 'IMPLICA': ('prop', 'prop'),
}


OPERADORES_DE_IGUALDADE = ('==', '!=')


class Simbolo:
    def __init__(self, nome, tipo, linha, inicializada):
        self.nome = nome
        self.tipo = tipo
        self.linha = linha
        self.inicializada = inicializada
        self.usada = False
        self.avisou_sem_valor = False


class TabelaSimbolos:


    def __init__(self):
        self.escopos = []

    def abrir_escopo(self):
        self.escopos.append({})

    def fechar_escopo(self):
        return self.escopos.pop()

    def declarar(self, nome, tipo, linha, inicializada):

        if nome in self.escopos[-1]:
            return None
        simbolo = Simbolo(nome, tipo, linha, inicializada)
        self.escopos[-1][nome] = simbolo
        return simbolo

    def buscar(self, nome):

        for escopo in reversed(self.escopos):
            if nome in escopo:
                return escopo[nome]
        return None

    def buscar_no_escopo_atual(self, nome):
        return self.escopos[-1].get(nome)


class AnalisadorSemantico:

    def __init__(self):
        self.tabela = TabelaSimbolos()
        self.erros = []         
        self.avisos = []

    def analisar(self, ast):

        self.visitar(ast)
        return self.ordenar_por_linha(self.erros), self.ordenar_por_linha(self.avisos)

    def ordenar_por_linha(self, ocorrencias):

        mensagens = []
        for linha, mensagem in sorted(ocorrencias, key=lambda ocorrencia: ocorrencia[0]):
            if mensagem not in mensagens:
                mensagens.append(mensagem)
        return mensagens

    def erro(self, linha, mensagem):
        self.erros.append((linha, f"Erro Semântico [linha {linha}]: {mensagem}"))

    def aviso(self, linha, mensagem):
        self.avisos.append((linha, f"Aviso Semântico [linha {linha}]: {mensagem}"))



    def visitar(self, no):
        """Chama o método visitar_<Classe> correspondente ao nó (ex.: visitar_BinOp)."""
        metodo = getattr(self, 'visitar_' + type(no).__name__)
        return metodo(no)

    def abrir_escopo(self):
        self.tabela.abrir_escopo()

    def fechar_escopo(self):
        escopo = self.tabela.fechar_escopo()
        for simbolo in escopo.values():
            if not simbolo.usada:
                self.aviso(simbolo.linha,
                           f"variável '{simbolo.nome}' declarada mas nunca lida")

    def checar_atribuicao(self, tipo_alvo, expr, linha, nome):
        if isinstance(expr, Hipotese):      # hipotese() assume o tipo do destino
            return
        tipo = self.visitar(expr)
        if tipo != 'erro' and tipo != tipo_alvo:
            self.erro(linha, f"não é possível atribuir {tipo} a '{nome}' (tipo {tipo_alvo})")

    def checar_condicao(self, expr, linha, comando):
        tipo = self.visitar(expr)
        if tipo not in ('prop', 'erro'):
            self.erro(linha, f"a condição do '{comando}' deve ser prop, recebeu {tipo}")



    def visitar_Programa(self, no):
        self.visitar_Bloco(no)

    def visitar_Bloco(self, no):
        self.abrir_escopo()
        for comando in no.comandos:
            self.visitar(comando)
        self.fechar_escopo()

    def visitar_Decl(self, no):

        if no.expr is not None:
            self.checar_atribuicao(no.tipo, no.expr, no.linha, no.nome)

        simbolo = self.tabela.declarar(no.nome, no.tipo, no.linha,
                                       inicializada=no.expr is not None)
        if simbolo is None:
            anterior = self.tabela.buscar_no_escopo_atual(no.nome)
            self.erro(no.linha,
                      f"'{no.nome}' já foi declarada neste escopo (linha {anterior.linha})")

    def visitar_Atrib(self, no):
        simbolo = self.tabela.buscar(no.nome)
        if simbolo is None:
            self.erro(no.linha, f"'{no.nome}' não foi declarada")
            self.visitar(no.expr)
            return

        self.checar_atribuicao(simbolo.tipo, no.expr, no.linha, no.nome)
        simbolo.inicializada = True

    def visitar_Se(self, no):
        self.checar_condicao(no.cond, no.linha, 'se')
        self.visitar(no.bloco_entao)
        if no.bloco_senao is not None:
            self.visitar(no.bloco_senao)

    def visitar_Enquanto(self, no):
        self.checar_condicao(no.cond, no.linha, 'enquanto')
        self.visitar(no.bloco)

    def visitar_Para(self, no):
        self.abrir_escopo()            

        if no.tipo != 'num':
            self.erro(no.linha,
                      f"a variável de controle '{no.var}' do 'para' deve ser num, não {no.tipo}")
        self.checar_atribuicao(no.tipo, no.init, no.linha, no.var)
        self.tabela.declarar(no.var, no.tipo, no.linha, inicializada=True)

        self.checar_condicao(no.cond, no.linha, 'para')

        simbolo = self.tabela.buscar(no.inc_var)
        if simbolo is None:
            self.erro(no.linha, f"'{no.inc_var}' não foi declarada")
            self.visitar(no.inc_expr)
        else:
            if no.inc_var != no.var:
                self.aviso(no.linha,
                           f"o incremento do 'para' altera '{no.inc_var}', "
                           f"e não a variável de controle '{no.var}'")
            self.checar_atribuicao(simbolo.tipo, no.inc_expr, no.linha, no.inc_var)
            simbolo.inicializada = True

        self.visitar(no.bloco)
        self.fechar_escopo()

    def visitar_Demonstra(self, no):
        self.visitar(no.expr)          



    def visitar_Num(self, no):
        return 'num'

    def visitar_Texto(self, no):
        return 'texto'

    def visitar_Bool(self, no):
        return 'prop'

    def visitar_Hipotese(self, no):
        return 'num'

    def visitar_Var(self, no):
        simbolo = self.tabela.buscar(no.nome)
        if simbolo is None:
            self.erro(no.linha, f"'{no.nome}' não foi declarada")
            return 'erro'

        simbolo.usada = True
        if not simbolo.inicializada and not simbolo.avisou_sem_valor:
            simbolo.avisou_sem_valor = True
            self.aviso(no.linha, f"'{no.nome}' é lida antes de receber algum valor")
        return simbolo.tipo

    def visitar_UnOp(self, no):
        tipo = self.visitar(no.expr)
        if tipo == 'erro':
            return 'erro'
        if tipo != 'prop':
            self.erro(no.linha, f"'{no.op}' exige operando prop, recebeu {tipo}")
            return 'erro'
        return 'prop'

    def visitar_BinOp(self, no):
        tipo_esq = self.visitar(no.esq)
        tipo_dir = self.visitar(no.dir)

        if 'erro' in (tipo_esq, tipo_dir):      
            return 'erro'

        if no.op in OPERADORES_DE_IGUALDADE:
            if tipo_esq == tipo_dir:
                return 'prop'
            self.erro(no.linha, f"'{no.op}' exige operandos do mesmo tipo, "
                                f"recebeu {tipo_esq} e {tipo_dir}")
            return 'erro'

        tipo_exigido, tipo_resultado = TIPOS_DOS_OPERADORES[no.op]
        if tipo_esq != tipo_exigido or tipo_dir != tipo_exigido:
            self.erro(no.linha, f"'{no.op}' exige operandos {tipo_exigido}, "
                                f"recebeu {tipo_esq} e {tipo_dir}")
            return 'erro'

        if no.op == '/' and isinstance(no.dir, Num) and no.dir.valor == 0:
            self.aviso(no.linha, "divisão por zero")
        return tipo_resultado
