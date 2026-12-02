titulo = "Verificacao de aptidao"
maioridade = 1
reprovado = 0
read t1
limite = t1
contador = 0
print titulo
read t2
idade = t2
t3 = idade >= limite
t4 = t3 && maioridade
if t4 == 1 goto L1
goto L2
L1:
t5 = idade - limite
bonus = t5
print bonus
goto L3
L2:
print "nao apto"
L3:
if idade != limite goto L4
goto L5
L4:
L5:
L6:
if contador <= limite goto L7
goto L8
L7:
passo = 1
t6 = contador + passo
contador = t6
goto L6
L8:
i = 0
L9:
if i < limite goto L10
goto L11
L10:
t7 = i * 2
limite_1 = t7
print limite_1
t8 = i + 1
i = t8
goto L9
L11:
t9 = !maioridade
t10 = idade == limite
t11 = t9 || t10
t12 = !t11
t13 = t12 || reprovado
regra = t13
t14 = idade > 17
t15 = regra || 1
t16 = t14 && t15
apto = t16
t17 = idade + limite
t18 = t17 * 2
t19 = 3 / 1
t20 = t18 - t19
soma = t20
print soma
print apto
read t21
