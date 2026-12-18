![Garçom](avatar-garcom.png)

# Garçom — TABERNA DO DOGÃO

Bot do servidor **TABERNA DO DOGÃO**.

**Site oficial:** https://taberna-do-dogao.github.io

## O que o Garçom faz

- **Música na call**
- **Registro RPG com classes**
- **Patamares anime**
- Comandos `!ficha`, `!rank` e `!top`
- **Boas-vindas medieval**
- **Painéis do servidor** e **canais travados de leitura**
- **Moderação básica**

## Como rodar com Python

1. Clone o repositório:

```bash
git clone https://github.com/Taberna-do-Dogao/garcom.git
cd garcom
```

2. Crie um arquivo `.env` com o token do bot. **Nunca compartilhe o token** e não faça commit do `.env` — ele não deve ir para o GitHub. O banco `garcom.db` também fica fora do repositório.
3. Crie um ambiente virtual e instale as dependências do projeto:

```bash
python -m venv .venv
pip install -r requirements.txt
```

4. Execute o bot com `python bot.py` (no Windows, também dá para usar o `ligar.bat`). Veja o `TUTORIAL.md` para mais detalhes.
