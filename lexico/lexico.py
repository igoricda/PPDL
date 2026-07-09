import re
import sys

def analisador_lexico(arquivo_entrada):
    # Definição das Palavras-Reservadas
    PR = {'prop', 'num', 'texto', 'se', 'senao', 'enquanto', 'para', 
          'hipotese', 'demonstra', 'verdadeiro', 'falso', 'E', 'OU', 'NAO', 'IMPLICA'}

    # Mapa para individualizar os delimitadores
    MAPA_DELIM = {
        '(': 'ABRE_PAR',
        ')': 'FECHA_PAR',
        '{': 'ABRE_CHAVE',
        '}': 'FECHA_CHAVE',
        ';': 'PONTO_VIRGULA'
    }

    # Especificações dos tokens 
    specs = [
        ('NEWLINE',   r'\n'),                   # Quebra de linha
        ('INT',       r'\d+'),                  # Números inteiros (literais)
        ('ID_PR',     r'[a-zA-Z][a-zA-Z0-9]*'), # Identificadores ou PRs
        ('TEXTO',     r'"[^"\n]*"'),            # Strings
        ('OP_REL',    r'==|!=|>=|<=|>|<'),      # Operadores Relacionais
        ('ATRIB',     r'='),                    # Atribuição
        ('OP_SOMA',   r'\+'),                   # Operador de Adição
        ('OP_SUB',    r'-'),                    # Operador de Subtração
        ('OP_MULT',   r'\*'),                   # Operador de Multiplicação
        ('OP_DIV',    r'/'),                    # Operador de Divisão
        ('DELIM',     r'[(){};]'),              # Delimitadores
        ('ESPACO',    r'[ \t]+'),               # Ignorar espaços e tabs
        ('ERRO',      r'.'),                    # Qualquer outro caractere
    ]

    # Compila a regex unificada 
    regex_principal = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in specs)
    
    try:
        with open(arquivo_entrada, 'r', encoding='utf-8') as f:
            codigo = f.read()
    except FileNotFoundError:
        print(f"Erro: Arquivo {arquivo_entrada} não encontrado.")
        return

    tokens_saida = []
    
    linha_atual = 1
    inicio_linha = 0
    
    for mo in re.finditer(regex_principal, codigo):
        tipo = mo.lastgroup
        valor = mo.group(tipo)
        
        # Para report de erro e controle de linhas
        if tipo == 'NEWLINE':
            linha_atual += 1
            inicio_linha = mo.end() 
            continue

        # Ignorar espacos    
        elif tipo == 'ESPACO':
            continue
        
        coluna = mo.start() - inicio_linha + 1

        # Lógica de individualização dos tokens
        if tipo == 'ID_PR':
            tipo = valor.upper() if valor in PR else 'ID'
            
        elif tipo == 'DELIM':
            tipo = MAPA_DELIM.get(valor, 'DELIM')
            
        elif tipo == 'ERRO':
            print(f"Erro Léxico [Linha {linha_atual}, Coluna {coluna}]: Caractere inválido '{valor}'")
            continue
            
        # ALTERAÇÃO AQUI: Adicionando linha e coluna ao output do token
        tokens_saida.append(f"<{tipo}, {valor}, {linha_atual}, {coluna}>")

    # Escrita no arquivo de saída
    nome_saida = arquivo_entrada.replace('.ppdl', '') + ".token"
    with open(nome_saida, 'w', encoding='utf-8') as f:
        f.write('\n'.join(tokens_saida))
    
    print(f"Análise concluída. Tokens salvos em: {nome_saida}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        analisador_lexico(sys.argv[1])
    else:
        print("Uso: python lexico.py codigo.ppdl")