import random
def spam(vezes): return vezes>=4
def mencoes(n): return n>5
def idade_dias(criada, hoje): return (hoje-criada).days
def xp_call(minutos, mult=1.0): return int(minutos*5*mult)
def vencedores(parts,n): return random.sample(parts,min(n,len(parts)))
assert spam(4) and not spam(3)
assert mencoes(6) and not mencoes(5)
assert xp_call(10,1.5)==75
assert len(set(vencedores([1,2,3],2)))==2
print("4 testes passaram: automod, mencoes, xp multiplicador, sorteio sem repeticao")
