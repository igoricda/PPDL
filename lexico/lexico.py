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

    
    MAPA_ARIT = {
        '+': 'OP_SOMA',
        '-': 'OP_SUB',
        '*': 'OP_MULT',
        '/': 'OP_DIV'
    }

    specs = [
        ('NEWLINE',   r'\n'),                   # Quebra de linha
        ('INT',       r'\d+'),                  # Números inteiros (literais)
        ('ID_PR',     r'[a-zA-Z][a-zA-Z0-9]*'), # Identificadores ou PRs
        ('STRING',    r'"[^"\n]*"'),            # Strings literais
        ('OP_REL',    r'==|!=|>=|<=|>|<'),      # Operadores Relacionais
        ('ATRIB',     r'='),                    # Atribuição
        ('OP_ARIT',   r'[+\-*/]'),              # Operadores Aritméticos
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
            # Se for palavra reservada, o tipo vira a própria palavra em MAIÚSCULAS
            tipo = valor.upper() if valor in PR else 'ID'
            
        elif tipo == 'DELIM':
            # Busca o nome específico do delimitador no dicionário
            tipo = MAPA_DELIM.get(valor, 'DELIM')

        elif tipo == 'OP_ARIT':
            # Busca o nome específico do operador aritmético no dicionário
            tipo = MAPA_ARIT.get(valor, 'OP_ARIT')

        elif tipo == 'ERRO':
            print(f"Erro Léxico [Linha {linha_atual}, Coluna {coluna}]: Caractere inválido '{valor}'")
            continue
            
        tokens_saida.append(f"<{tipo}, {valor}, {linha_atual}>")

    # Escrita no arquivo de saída - agora cada token já carrega sua linha
    # (formato <TIPO, valor, linha>), eliminando a necessidade do antigo
    # arquivo auxiliar .linhas.
    nome_saida = arquivo_entrada.replace('.ppdl', '') + ".token"
    with open(nome_saida, 'w', encoding='utf-8') as f:
        f.write('\n'.join(tokens_saida))

    print(f"Análise concluída. Tokens salvos em: {nome_saida}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        analisador_lexico(sys.argv[1])
    else:
        print("Uso: python lexico.py codigo.ppdl")