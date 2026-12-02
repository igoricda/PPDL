from ast_ppdl import (
    Programa, Bloco, Decl, Atrib, Se, Enquanto, Para, Demonstra,
    Hipotese, BinOp, UnOp, Var, Num, Texto, Bool,
)


def linha_de(token):
    return int(token.linha)


def repassa(filhos):

    return filhos[0]



def programa(filhos):                      
    lista_comandos, = filhos
    return Programa(lista_comandos)


def lista_comandos_varios(filhos):          
    lista_comandos, comando = filhos
    return lista_comandos + [comando]


def lista_comandos_um(filhos):              
    comando, = filhos
    return [comando]


def bloco_com_comandos(filhos):             
    _, lista_comandos, _ = filhos
    return Bloco(lista_comandos)


def bloco_vazio(filhos):                    
    return Bloco([])




def declaracao_sem_valor(filhos):          
    tipo, id, _ = filhos
    return Decl(tipo, id.valor, None, linha=linha_de(id))


def declaracao_com_valor(filhos):           
    tipo, id, _, expressao, _ = filhos
    return Decl(tipo, id.valor, expressao, linha=linha_de(id))


def tipo_num(filhos):                      
    return 'num'


def tipo_prop(filhos):                     
    return 'prop'


def tipo_texto(filhos):                    
    return 'texto'


def atribuicao(filhos):                    
    id, _, expressao, _ = filhos
    return Atrib(id.valor, expressao, linha=linha_de(id))




def comando_hipotese(filhos):               
    palavra, _, _, _ = filhos
    return Hipotese(linha=linha_de(palavra))


def comando_demonstra(filhos):              
    palavra, _, expressao, _, _ = filhos
    return Demonstra(expressao, linha=linha_de(palavra))




def se_sem_senao(filhos):                   
    palavra, _, condicao, _, bloco = filhos
    return Se(condicao, bloco, None, linha=linha_de(palavra))


def se_com_senao(filhos):                   
    palavra, _, condicao, _, bloco_entao, _, bloco_senao = filhos
    return Se(condicao, bloco_entao, bloco_senao, linha=linha_de(palavra))


def enquanto(filhos):                      
    palavra, _, condicao, _, bloco = filhos
    return Enquanto(condicao, bloco, linha=linha_de(palavra))


def para(filhos):

    (palavra, _, tipo, variavel, _, valor_inicial, _,
     condicao, _, variavel_incremento, _, valor_incremento, _, bloco) = filhos
    return Para(tipo, variavel.valor, valor_inicial, condicao,
                variavel_incremento.valor, valor_incremento, bloco,
                linha=linha_de(palavra))




def operacao_binaria(filhos):

    esquerda, operador, direita = filhos
    return BinOp(operador.valor, esquerda, direita, linha=linha_de(operador))


def negacao(filhos):                       
    palavra, fator = filhos
    return UnOp('NAO', fator, linha=linha_de(palavra))


def parenteses(filhos):                    
    _, expressao, _ = filhos
    return expressao


def variavel(filhos):                      
    id, = filhos
    return Var(id.valor, linha=linha_de(id))


def numero(filhos):                        
    inteiro, = filhos
    return Num(int(inteiro.valor), linha=linha_de(inteiro))


def texto(filhos):                        
    string, = filhos
    return Texto(string.valor[1:-1], linha=linha_de(string))     


def verdadeiro(filhos):                     
    palavra, = filhos
    return Bool(True, linha=linha_de(palavra))


def falso(filhos):                          
    palavra, = filhos
    return Bool(False, linha=linha_de(palavra))


def hipotese_como_valor(filhos):          
    palavra, _, _ = filhos
    return Hipotese(linha=linha_de(palavra))




ACOES = {
    1: programa,
    2: lista_comandos_varios,
    3: lista_comandos_um,

    4: repassa,                
    5: repassa,                
    6: repassa,                 
    7: repassa,              
    8: repassa,                
    9: repassa,                 

    10: declaracao_sem_valor,
    11: declaracao_com_valor,
    12: tipo_num,
    13: tipo_prop,
    14: tipo_texto,
    15: atribuicao,
    16: comando_hipotese,
    17: comando_demonstra,
    18: se_sem_senao,
    19: se_com_senao,
    20: enquanto,
    21: para,
    22: bloco_com_comandos,
    23: bloco_vazio,

    24: repassa,                
    25: operacao_binaria,       
    26: repassa,                
    27: operacao_binaria,       
    28: repassa,                
    29: operacao_binaria,       
    30: repassa,                
    31: operacao_binaria,       
    32: repassa,                
    33: operacao_binaria,       
    34: operacao_binaria,     
    35: repassa,                
    36: operacao_binaria,    
    37: operacao_binaria,      
    38: repassa,              

    39: negacao,
    40: parenteses,
    41: variavel,
    42: numero,
    43: texto,
    44: verdadeiro,
    45: falso,
    46: hipotese_como_valor,
}
