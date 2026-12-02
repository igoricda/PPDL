
from ast_ppdl import BinOp

OPERADORES_LOGICOS = {'E': '&&', 'OU': '||'}
OPERADORES_RELACIONAIS = {'<', '>', '<=', '>=', '==', '!='}


class GeradorTAC:

    def __init__(self):
        self.codigo = []
        self.contador_temporarios = 0
        self.contador_rotulos = 0
        self.escopos = []
        self.sombreamentos = {}

    def gerar(self, ast):
        self.visitar(ast)
        return self.codigo

    def visitar(self, no):

        metodo = getattr(self, 'visitar_' + type(no).__name__)
        return metodo(no)



    def emitir(self, instrucao):
        self.codigo.append(instrucao)

    def marcar(self, rotulo):
        self.codigo.append(f'{rotulo}:')

    def novo_temporario(self):
        self.contador_temporarios += 1
        return f't{self.contador_temporarios}'

    def novo_rotulo(self):
        self.contador_rotulos += 1
        return f'L{self.contador_rotulos}'



    def abrir_escopo(self):
        self.escopos.append({})

    def fechar_escopo(self):
        self.escopos.pop()

    def declarar(self, nome):
        nome_tac = nome
        if self.resolver(nome) is not None:
            self.sombreamentos[nome] = self.sombreamentos.get(nome, 0) + 1
            nome_tac = f'{nome}_{self.sombreamentos[nome]}'
        self.escopos[-1][nome] = nome_tac
        return nome_tac

    def resolver(self, nome):
        for escopo in reversed(self.escopos):
            if nome in escopo:
                return escopo[nome]
        return None



    def testar(self, condicao):

        if isinstance(condicao, BinOp) and condicao.op in OPERADORES_RELACIONAIS:
            esquerda = self.visitar(condicao.esq)
            direita = self.visitar(condicao.dir)
            teste = f'{esquerda} {condicao.op} {direita}'
        else:
            teste = f'{self.visitar(condicao)} == 1'

        rotulo_verdadeiro = self.novo_rotulo()
        rotulo_falso = self.novo_rotulo()
        self.emitir(f'if {teste} goto {rotulo_verdadeiro}')
        self.emitir(f'goto {rotulo_falso}')
        self.marcar(rotulo_verdadeiro)
        return rotulo_falso



    def visitar_Bloco(self, no):
        self.abrir_escopo()
        for comando in no.comandos:
            self.visitar(comando)
        self.fechar_escopo()

    def visitar_Programa(self, no):
        self.visitar_Bloco(no)

    def visitar_Decl(self, no):
        valor = self.visitar(no.expr) if no.expr is not None else None
        destino = self.declarar(no.nome)
        if valor is not None:
            self.emitir(f'{destino} = {valor}')

    def visitar_Atrib(self, no):
        valor = self.visitar(no.expr)
        self.emitir(f'{self.resolver(no.nome)} = {valor}')

    def visitar_Demonstra(self, no):
        valor = self.visitar(no.expr)
        self.emitir(f'print {valor}')

    def visitar_Se(self, no):
        rotulo_falso = self.testar(no.cond)
        self.visitar(no.bloco_entao)

        if no.bloco_senao is None:
            self.marcar(rotulo_falso)
            return

        rotulo_fim = self.novo_rotulo()
        self.emitir(f'goto {rotulo_fim}')
        self.marcar(rotulo_falso)
        self.visitar(no.bloco_senao)
        self.marcar(rotulo_fim)

    def visitar_Enquanto(self, no):
        rotulo_inicio = self.novo_rotulo()
        self.marcar(rotulo_inicio)
        rotulo_fim = self.testar(no.cond)
        self.visitar(no.bloco)
        self.emitir(f'goto {rotulo_inicio}')
        self.marcar(rotulo_fim)

    def visitar_Para(self, no):
        self.abrir_escopo()
        valor_inicial = self.visitar(no.init)
        variavel = self.declarar(no.var)
        self.emitir(f'{variavel} = {valor_inicial}')

        rotulo_inicio = self.novo_rotulo()
        self.marcar(rotulo_inicio)
        rotulo_fim = self.testar(no.cond)
        self.visitar(no.bloco)
        incremento = self.visitar(no.inc_expr)
        self.emitir(f'{self.resolver(no.inc_var)} = {incremento}')
        self.emitir(f'goto {rotulo_inicio}')
        self.marcar(rotulo_fim)
        self.fechar_escopo()



    def visitar_Num(self, no):
        return str(no.valor)

    def visitar_Texto(self, no):
        return f'"{no.valor}"'

    def visitar_Bool(self, no):
        return '1' if no.valor else '0'

    def visitar_Var(self, no):
        return self.resolver(no.nome)

    def visitar_Hipotese(self, no):
        temporario = self.novo_temporario()
        self.emitir(f'read {temporario}')
        return temporario

    def visitar_UnOp(self, no):
        operando = self.visitar(no.expr)
        temporario = self.novo_temporario()
        self.emitir(f'{temporario} = !{operando}')
        return temporario

    def visitar_BinOp(self, no):
        esquerda = self.visitar(no.esq)
        direita = self.visitar(no.dir)

        if no.op == 'IMPLICA':          # p IMPLICA q  ==  !p || q
            negado = self.novo_temporario()
            self.emitir(f'{negado} = !{esquerda}')
            esquerda, operador = negado, '||'
        else:
            operador = OPERADORES_LOGICOS.get(no.op, no.op)

        temporario = self.novo_temporario()
        self.emitir(f'{temporario} = {esquerda} {operador} {direita}')
        return temporario
