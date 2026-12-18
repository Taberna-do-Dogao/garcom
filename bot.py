# Garçom v2 - TABERNA DO DOGÃO
# Musica, registro/boas-vindas, niveis/pontos e moderacao basica.
import os, sqlite3, asyncio, random, time, urllib.parse, io
import discord
from discord.ext import commands

TOKEN = os.environ.get("DISCORD_TOKEN")
if not TOKEN and os.path.exists(".env"):
    for linha in open(".env", encoding="utf-8"):
        if linha.startswith("DISCORD_TOKEN="):
            TOKEN = linha.split("=",1)[1].strip()
if not TOKEN:
    raise SystemExit("Falta DISCORD_TOKEN.")

# Ajuste aqui se quiser
CANAL_BEM_VINDO = "bem-vindo"
CANAL_NIVEL = "subir-de-nível"
CARGO_REGISTRADO = "Cliente da Taberna"
XP_POR_MSG = (15, 25)
COOLDOWN_XP = 60

intents = discord.Intents.default()
intents.message_content = True
intents.members = True  # ligar Server Members Intent no portal
bot = commands.Bot(command_prefix="!", intents=intents)

db = sqlite3.connect("garcom.db")
db.execute("CREATE TABLE IF NOT EXISTS pontos (user_id INTEGER PRIMARY KEY, xp INTEGER, nivel INTEGER, ultimo REAL)")
db.execute("CREATE TABLE IF NOT EXISTS registro (user_id INTEGER PRIMARY KEY, quando REAL)")
db.execute("CREATE TABLE IF NOT EXISTS ficha (user_id INTEGER PRIMARY KEY, classe TEXT)")
for coluna in ["msgs INTEGER DEFAULT 0", "voz_min INTEGER DEFAULT 0", "reacoes INTEGER DEFAULT 0", "pedidos INTEGER DEFAULT 0"]:
    try: db.execute(f"ALTER TABLE pontos ADD COLUMN {coluna}")
    except Exception: pass
db.commit()

def nivel_de(xp): return int((xp / 100) ** 0.5)

COR = 0xF5B041
PATAMARES = [(0,"🥷 Ninja"),(3,"⚔️ Espadachim"),(6,"🏴‍☠️ Pirata"),(10,"🥉 Cavaleiro de Bronze"),(15,"🥈 Cavaleiro de Prata"),(21,"🥇 Cavaleiro de Ouro"),(28,"🔥 Sayajin")]
def patamar(nivel):
    atual = PATAMARES[0][1]
    for minimo, nome in PATAMARES:
        if nivel >= minimo: atual = nome
    return atual

# Classes estilo RPG: a pessoa escolhe o caminho e evolui dentro dele conforme o nivel.
# Os patamares anime continuam valendo para todo mundo.
CLASSES = {
 "🥷 Ninja": ["Aprendiz das Sombras","Genin da Taberna","Ninja Furtivo","Jonin","Mestre Shinobi","Kage da Taberna","Ninja Lendário"],
 "⚔️ Espadachim": ["Aprendiz de Espada","Duelista","Espadachim Ágil","Mestre de Lâmina","Espadachim Real","Lâmina Lendária","Deus da Espada"],
 "🏴‍☠️ Pirata": ["Grumete","Marinheiro","Pirata dos Mares","Capitão","Comodoro","Imperador do Mar","Rei dos Piratas"],
 "🛡️ Cavaleiro": ["Escudeiro","Cavaleiro de Bronze","Cavaleiro de Prata","Cavaleiro de Ouro","Paladino Sagrado","Guardião Celestial","Cavaleiro Divino"],
 "🔮 Mago": ["Aprendiz Arcano","Mago Iniciante","Feiticeiro","Arquimago","Mestre dos Elementos","Sábio Supremo","Deus da Magia"],
 "🎵 Bardo": ["Menestrel","Músico da Taberna","Bardo Viajante","Bardo Encantador","Mestre das Canções","Lenda Viva","Voz dos Deuses"],
 "🌿 Druida": ["Guardião da Floresta","Druida Iniciante","Xamã","Druida Ancião","Guardião da Natureza","Espírito da Floresta","Deus da Natureza"],
 "🔥 Sayajin": ["Guerreiro Sayajin","Sayajin Elite","Super Sayajin","Super Sayajin 2","Super Sayajin 3","Super Sayajin Deus","Instinto Superior"],
}
def titulo_classe(classe, nivel):
    evolucoes = CLASSES.get(classe)
    if not evolucoes: return "Sem classe — use !registrar"
    indice = sum(1 for minimo,_ in PATAMARES if nivel >= minimo) - 1
    return evolucoes[max(0,min(indice,len(evolucoes)-1))]
def classe_de(user_id):
    row = db.execute("SELECT classe FROM ficha WHERE user_id=?", (user_id,)).fetchone()
    return row[0] if row else None

class EscolhaClasse(discord.ui.View):
    def __init__(self, autor_id):
        super().__init__(timeout=180); self.autor_id = autor_id
        for nome in CLASSES:
            botao = discord.ui.Button(label=nome, style=discord.ButtonStyle.secondary)
            botao.callback = self.criar_callback(nome); self.add_item(botao)
    def criar_callback(self, nome):
        async def callback(interaction):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Essa escolha é de outra pessoa. Digite !registrar para fazer a sua.", ephemeral=True); return
            if classe_de(interaction.user.id):
                await interaction.response.send_message("Sua ficha já foi escolhida e não pode ser trocada.", ephemeral=True); return
            db.execute("INSERT INTO ficha VALUES (?,?)", (interaction.user.id, nome)); db.commit()
            db.execute("INSERT OR IGNORE INTO registro VALUES (?,?)", (interaction.user.id, time.time())); db.commit()
            for nome_cargo in [CARGO_REGISTRADO, nome.split(" ",1)[1]]:
                cargo = discord.utils.get(interaction.guild.roles, name=nome_cargo)
                if cargo is None:
                    try: cargo = await interaction.guild.create_role(name=nome_cargo)
                    except Exception: cargo = None
                if cargo:
                    try: await interaction.user.add_roles(cargo)
                    except Exception: pass
            garantir(interaction.user.id)
            nivel = db.execute("SELECT nivel FROM pontos WHERE user_id=?", (interaction.user.id,)).fetchone()[0]
            e = discord.Embed(title="⚔️ Ficha criada!", description=f"{interaction.user.mention} escolheu o caminho **{nome}**.\nTítulo atual: **{titulo_classe(nome,nivel)}** • Patamar: {patamar(nivel)} (nível {nivel})", color=COR)
            e.add_field(name="Sua evolução", value=" → ".join(CLASSES[nome]), inline=False)
            e.set_footer(text="Suba de nível interagindo: mensagens, call, reações e pedidos de música. !ficha mostra sua ficha.")
            await interaction.response.edit_message(embed=e, view=None)
        return callback

def garantir(user_id):
    db.execute("INSERT OR IGNORE INTO pontos (user_id,xp,nivel,ultimo) VALUES (?,?,?,?)", (user_id,0,0,0)); db.commit()
def somar(user_id, campo, qtd=1):
    garantir(user_id)
    db.execute(f"UPDATE pontos SET {campo}={campo}+? WHERE user_id=?", (qtd,user_id)); db.commit()
def pontos_interacao(row):
    # row: xp, msgs, voz_min, reacoes, pedidos
    return row[0] + row[1]*2 + row[2]*5 + row[3]*3 + row[4]*4

def embed_tocando(titulo, info, autor, fila_qtd=0):
    e = discord.Embed(title="🎵 Tocando agora", description=f"**{titulo}**", color=COR)
    if info.get("thumbnail"): e.set_thumbnail(url=info["thumbnail"])
    dur = info.get("duration")
    if dur: e.add_field(name="Duração", value=f"{dur//60}:{dur%60:02d}")
    if info.get("uploader"): e.add_field(name="Canal", value=info["uploader"])
    e.add_field(name="Pedido por", value=autor.display_name)
    if fila_qtd: e.add_field(name="Na fila", value=str(fila_qtd))
    e.set_footer(text="Garçom • TABERNA DO DOGÃO • !pular próxima • !parar encerra")
    return e
def card_rank(nome, nivel, xp, posicao):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    base = Image.open("fundo-ranking.jpg").convert("RGB").resize((900, 360)).filter(ImageFilter.GaussianBlur(1))
    overlay = Image.new("RGB", base.size, (0,0,0)); base = Image.blend(base, overlay, 0.45)
    d = ImageDraw.Draw(base)
    def fonte(t):
        for caminho in ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"]:
            try: return ImageFont.truetype(caminho, t)
            except Exception: pass
        return ImageFont.load_default()
    d.rounded_rectangle([24,24,876,336], radius=28, outline=(245,176,65), width=4)
    d.text((48,42), nome, font=fonte(44), fill=(255,255,255))
    d.text((48,110), f"Nível {nivel}   •   #{posicao} na Taberna", font=fonte(34), fill=(245,176,65))
    atual = xp - (nivel*nivel*100); meta = ((nivel+1)*(nivel+1)*100) - (nivel*nivel*100)
    d.text((48,175), f"{xp} XP  ({atual}/{meta} para o próximo nível)", font=fonte(28), fill=(230,230,230))
    d.rounded_rectangle([48,245,852,285], radius=18, fill=(60,60,60))
    largura = int(804 * max(0, min(1, atual/meta))) if meta else 804
    if largura: d.rounded_rectangle([48,245,48+largura,285], radius=18, fill=(245,176,65))
    buf = io.BytesIO(); base.save(buf, "PNG"); buf.seek(0); return buf

def card_boas_vindas(nome, avatar_bytes=None):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    base=Image.open("fundo-boas-vindas.jpg").convert("RGB")
    W,H=base.size; d=ImageDraw.Draw(base,"RGBA")
    def fonte(t,bold=True):
        nomes=(["C:/Windows/Fonts/georgiab.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"] if bold else ["C:/Windows/Fonts/georgia.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"])
        for c in nomes:
            try: return ImageFont.truetype(c,t)
            except Exception: pass
        return ImageFont.load_default()
    cx=int(W*0.405); y=int(H*0.63)
    if avatar_bytes:
        try:
            av=ImageOps.fit(Image.open(io.BytesIO(avatar_bytes)).convert("RGB"),(96,96))
            mask=Image.new("L",(96,96),0); ImageDraw.Draw(mask).ellipse([0,0,96,96],fill=255)
            base.paste(av,(cx-48,y-8),mask); d.ellipse([cx-48,y-8,cx+48,y+88],outline=(146,96,38,255),width=5)
            y+=104
        except Exception: pass
    nome=nome[:26]; tam=int(H*0.085)
    while tam>24 and d.textlength(nome,font=fonte(tam))>W*0.42: tam-=3
    d.text((cx-d.textlength(nome,font=fonte(tam))/2,y),nome,font=fonte(tam),fill=(58,34,14,255))
    buf=io.BytesIO(); base.save(buf,"PNG"); buf.seek(0); return buf

async def enviar_boas_vindas(canal, membro):
    avatar=None
    try: avatar = await membro.display_avatar.with_size(256).read()
    except Exception: pass
    arquivo = discord.File(card_boas_vindas(membro.display_name, avatar), filename="bem-vindo.png")
    e = discord.Embed(title="🍻 Um novo cliente chegou!", description=f"{membro.mention}, a casa é sua. O Garçom já está a postos.", color=COR)
    e.add_field(name="1️⃣ Leia as regras", value="Canal regras, rapidinho.", inline=False)
    e.add_field(name="2️⃣ Pegue seu cargo", value="Digite `!registrar`", inline=False)
    e.add_field(name="3️⃣ Peça uma música", value="`!tocar nome da música` numa mesa de voz", inline=False)
    e.add_field(name="🏆 Suba de patamar", value="Ninja → Espadachim → Pirata → Cavaleiro de Bronze → Prata → Ouro → Sayajin. Veja com `!rank`", inline=False)
    e.set_image(url="attachment://bem-vindo.png")
    e.set_footer(text="Garçom • TABERNA DO DOGÃO • !menu mostra tudo")
    await canal.send(embed=e, file=arquivo)


@bot.event
async def on_ready():
    try: await bot.tree.sync()
    except Exception as e: print("slash sync erro:", repr(e))
    print(f"Garçom online como {bot.user}")
    if not getattr(bot, "_voz_task", None):
        bot._voz_task = asyncio.create_task(contar_voz())
async def contar_voz():
    while True:
        await asyncio.sleep(60)
        for guild in bot.guilds:
            for canal in guild.voice_channels:
                humanos = [m for m in canal.members if not m.bot]
                if len(humanos) >= 2:  # so conta call com interacao de verdade
                    for m in humanos: somar(m.id, "voz_min")

@bot.event
async def on_member_join(m):
    canal = discord.utils.get(m.guild.text_channels, name=CANAL_BEM_VINDO)
    if canal:
        await enviar_boas_vindas(canal, m)

@bot.command()
async def bemvindo(ctx):
    """Testa a mensagem de boas-vindas com voce mesmo."""
    await enviar_boas_vindas(ctx.channel, ctx.author)

@bot.command()
async def registrar(ctx):
    if classe_de(ctx.author.id):
        return await ctx.send(f"{ctx.author.mention}, sua ficha já foi escolhida uma única vez: **{classe_de(ctx.author.id)}**. Não dá para trocar.")
    e = discord.Embed(title="⚔️ Criação de personagem — TABERNA DO DOGÃO", description=f"{ctx.author.mention}, escolha sua classe. Você evolui dentro dela conforme sobe de nível, e os patamares anime valem para todos.", color=COR)
    for nome, evolucoes in CLASSES.items():
        e.add_field(name=nome, value=f"{evolucoes[0]} → ... → {evolucoes[-1]}", inline=True)
    e.set_footer(text="Escolha com cuidado: é uma única vez e não dá para trocar depois.")
    await ctx.send(embed=e, view=EscolhaClasse(ctx.author.id))

@bot.command()
async def ficha(ctx):
    garantir(ctx.author.id)
    nivel, xp = db.execute("SELECT nivel,xp FROM pontos WHERE user_id=?", (ctx.author.id,)).fetchone()
    classe = classe_de(ctx.author.id)
    e = discord.Embed(title=f"📜 Ficha de {ctx.author.display_name}", color=COR)
    e.add_field(name="Classe", value=classe or "Nenhuma — use !registrar", inline=True)
    e.add_field(name="Título", value=titulo_classe(classe,nivel), inline=True)
    e.add_field(name="Patamar anime", value=f"{patamar(nivel)} • nível {nivel} • {xp} XP", inline=False)
    if classe:
        e.add_field(name="Caminho de evolução", value=" → ".join(CLASSES[classe]), inline=False)
    await ctx.send(embed=e)

@bot.event
async def on_message(msg):
    if msg.author.bot: return
    # Moderação automática: apaga link suspeito de quem não é admin
    import re as _re
    links = _re.findall(r"https?://\S+|discord\.gg/\S+|www\.\S+", msg.content.lower())
    permitidos = ("youtube.com","youtu.be","spotify.com","deezer.com","discord.gg/rvjna6bjq","taberna-do-dogao.github.io","tenor.com","giphy.com")
    if links and not msg.author.guild_permissions.administrator:
        if any(not any(p in l for p in permitidos) for l in links):
            try: await msg.delete()
            except Exception: pass
            await msg.channel.send(f"{msg.author.mention}, link removido pela casa. Só links de música e da Taberna são permitidos.")
            return
    if len(msg.mentions) > 5 and not msg.author.guild_permissions.administrator:
        try: await msg.delete()
        except Exception: pass
        await msg.channel.send(f"{msg.author.mention}, excesso de menções removido."); return
    _chave = (msg.author.id, msg.content.lower())
    _vezes = [t for t in _spam.get(_chave, []) if time.time()-t < 10] + [time.time()]
    _spam[_chave] = _vezes
    if len(_vezes) >= 4 and not msg.author.guild_permissions.administrator:
        try: await msg.delete()
        except Exception: pass
        await msg.channel.send(f"{msg.author.mention}, spam removido. Calma aí."); return
    if msg.content.startswith("!"):
        _row = db.execute("SELECT resposta FROM comandos_custom WHERE gatilho=?", (msg.content[1:].split()[0].lower(),)).fetchone()
        if _row: await msg.channel.send(_row[0]); return
    agora = time.time()
    row = db.execute("SELECT xp,nivel,ultimo FROM pontos WHERE user_id=?", (msg.author.id,)).fetchone()
    if row is None:
        db.execute("INSERT INTO pontos (user_id,xp,nivel,ultimo) VALUES (?,?,?,?)", (msg.author.id, 0, 0, 0)); db.commit(); row = (0,0,0)
    xp, nivel, ultimo = row
    if agora - ultimo >= COOLDOWN_XP:
        xp += random.randint(*XP_POR_MSG); novo = nivel_de(xp)
        db.execute("UPDATE pontos SET xp=?,nivel=?,ultimo=? WHERE user_id=?", (xp, novo, agora, msg.author.id)); db.commit()
        if novo > nivel:
            canal = discord.utils.get(msg.guild.text_channels, name=CANAL_NIVEL) or msg.channel
            await canal.send(embed=discord.Embed(title="⬆️ Subiu de nível!", description=f"{msg.author.mention} chegou ao **nível {novo}** • {patamar(novo)} com {xp} XP. Rodada por conta da casa. 🍺", color=COR))
    somar(msg.author.id, "msgs")
    if bot.user in msg.mentions:
        await msg.channel.send("Pois não? !menu mostra o que eu sirvo. 🍽️")
    await bot.process_commands(msg)

@bot.event
async def on_reaction_add(reaction, user):
    if user.bot: return
    somar(user.id, "reacoes")
    autor = reaction.message.author
    if not autor.bot and autor.id != user.id:
        somar(autor.id, "reacoes")
@bot.command()
async def regras(ctx):
    e = discord.Embed(title="📜 Regras da TABERNA DO DOGÃO", color=COR)
    e.add_field(name="🤝 Respeito", value="Sem xingamento, preconceito ou briga. Discordância sim, falta de respeito não.", inline=False)
    e.add_field(name="💬 Canais", value="Cada assunto no seu canal. Música e comandos do Garçom no bot-comands.", inline=False)
    e.add_field(name="🚫 Spam e links", value="Sem flood, divulgação sem permissão, link suspeito ou arquivo malicioso.", inline=False)
    e.add_field(name="🔊 Call", value="Sem gritar, estourar áudio ou atrapalhar quem está conversando.", inline=False)
    e.add_field(name="⚖️ Moderação", value="Aviso, mute, expulsão ou ban conforme a gravidade. Decisão da moderação é final.", inline=False)
    e.set_footer(text="Quem entra na Taberna, respeita a casa. 🍻")
    await ctx.send(embed=e)
@bot.command()
async def garcom(ctx):
    e = discord.Embed(title="🍽️ Garçom — o que eu faço", description="Use os comandos no canal bot-comands.", color=COR)
    e.add_field(name="🎵 Música", value="!tocar nome/link\n!pular • !parar • !volume 80", inline=True)
    e.add_field(name="⚔️ RPG e níveis", value="!registrar escolha sua classe\n!ficha • !rank • !top\nNinja, Pirata, Mago... evolua até o título lendário", inline=True)
    e.add_field(name="🧾 Utilidades", value="!menu • !tutorial\n!regras • !ping", inline=True)
    await ctx.send(embed=e)
@bot.command()
async def menu(ctx):
    e = discord.Embed(title="🍽️ Menu do Garçom", color=COR)
    e.add_field(name="Taberna", value="!tutorial\n!registrar\n!ficha\n!rank\n!top", inline=True)
    e.add_field(name="Música", value="!tocar nome ou link\n!pular\n!parar", inline=True)
    e.add_field(name="Geral", value="!ping\n@Garçom", inline=True)
    e.set_footer(text="TABERNA DO DOGÃO")
    await ctx.send(embed=e)
@bot.command()
async def tutorial(ctx):
    await ctx.send("📖 Tutorial do Garçom:\n!registrar pega seu cargo\n!rank seu nível e pontos de interação\n!top ranking da Taberna\n!tocar nome da música (entre numa mesa de voz)\n!parar para a música\nModerador: !limpar 20, !expulsar @pessoa motivo")
@bot.command()
async def ping(ctx): await ctx.send(f"Pong! {round(bot.latency*1000)}ms")
@bot.command()
async def rank(ctx):
    garantir(ctx.author.id)
    row = db.execute("SELECT xp,nivel,msgs,voz_min,reacoes,pedidos FROM pontos WHERE user_id=?", (ctx.author.id,)).fetchone()
    total = pontos_interacao((row[0],row[2],row[3],row[4],row[5]))
    todos = db.execute("SELECT xp,msgs,voz_min,reacoes,pedidos FROM pontos").fetchall()
    pos = sum(1 for t in todos if pontos_interacao(t) > total) + 1
    try:
        arquivo = discord.File(card_rank(ctx.author.display_name, row[1], total, pos), filename="rank.png")
        e = discord.Embed(title="🏆 Seu rank na Taberna", description=f"{patamar(row[1])} • {classe_de(ctx.author.id) or 'Sem classe'}: {titulo_classe(classe_de(ctx.author.id),row[1])} • Mensagens: {row[2]} • Call: {row[3]} min • Reações: {row[4]} • Pedidos de música: {row[5]}", color=COR); e.set_image(url="attachment://rank.png")
        await ctx.send(embed=e, file=arquivo)
    except Exception as e:
        print("Erro card rank:", repr(e))
        await ctx.send(f"{ctx.author.mention}: nível {row[1]}, {total} pontos de interação, posição #{pos}.")
@bot.command()
async def top(ctx):
    rows = sorted(db.execute("SELECT user_id,xp,nivel,msgs,voz_min,reacoes,pedidos FROM pontos").fetchall(), key=lambda r: pontos_interacao((r[1],r[3],r[4],r[5],r[6])), reverse=True)[:10]
    linhas = [f"{i+1}. <@{r[0]}> — nível {r[2]} {patamar(r[2])} • {pontos_interacao((r[1],r[3],r[4],r[5],r[6]))} pts • {r[3]} msgs • {r[4]} min call" for i,r in enumerate(rows)] or ["Ninguém pontuou ainda."]
    await ctx.send(embed=discord.Embed(title="🏆 Ranking de Interação da Taberna", description="\n".join(linhas), color=COR))

# Moderacao (so quem tem permissao no servidor)
@bot.command()
@commands.has_permissions(manage_messages=True)
async def limpar(ctx, qtd: int = 10):
    apagadas = await ctx.channel.purge(limit=qtd + 1)
    await ctx.send(f"🧹 Limpei {len(apagadas)-1} mensagens.", delete_after=5)
@bot.command()
@commands.has_permissions(kick_members=True)
async def expulsar(ctx, membro: discord.Member, *, motivo="Sem motivo"):
    await membro.kick(reason=motivo); await ctx.send(f"{membro} foi convidado a se retirar. Motivo: {motivo}")


class ControlesMusica(discord.ui.View):
    def __init__(self, ctx):
        super().__init__(timeout=None); self.ctx = ctx
    @discord.ui.button(label="Pausar/Continuar", emoji="⏯️", style=discord.ButtonStyle.secondary)
    async def pausar(self, interaction, button):
        vc = interaction.guild.voice_client
        if vc and vc.is_playing(): vc.pause(); await interaction.response.send_message("⏸️ Pausado.", ephemeral=True)
        elif vc and vc.is_paused(): vc.resume(); await interaction.response.send_message("▶️ Continuando.", ephemeral=True)
        else: await interaction.response.send_message("Nada tocando agora.", ephemeral=True)
    @discord.ui.button(label="Pular", emoji="⏭️", style=discord.ButtonStyle.primary)
    async def pular_btn(self, interaction, button):
        vc = interaction.guild.voice_client
        if vc and (vc.is_playing() or vc.is_paused()):
            vc.stop(); await interaction.response.send_message("⏭️ Pulando...", ephemeral=True)
        else: await interaction.response.send_message("Nada tocando agora.", ephemeral=True)
    @discord.ui.button(label="Anterior", emoji="⏮️", style=discord.ButtonStyle.secondary)
    async def anterior_btn(self, interaction, button):
        gid = interaction.guild.id
        if not historico.get(gid):
            return await interaction.response.send_message("Não tem música anterior.", ephemeral=True)
        item = historico[gid].pop()
        if atual.get(gid): filas.setdefault(gid, []).insert(0, atual[gid]); atual[gid] = None
        vc = interaction.guild.voice_client
        if vc:
            vc.stop(); await asyncio.sleep(0.5); tocar_item(self.ctx, item)
        await interaction.response.send_message(f"⏮️ Voltando: {item['titulo']}", ephemeral=True)
    @discord.ui.button(label="Loop", emoji="🔁", style=discord.ButtonStyle.secondary)
    async def loop_btn(self, interaction, button):
        gid = interaction.guild.id
        ordem = ["off","musica","fila"]
        loops[gid] = ordem[(ordem.index(loops.get(gid,"off"))+1)%3]
        nomes = {"off":"desligado","musica":"repetir esta música","fila":"repetir a fila"}
        await interaction.response.send_message(f"🔁 Loop: {nomes[loops[gid]]}", ephemeral=True)
    @discord.ui.button(label="Fila", emoji="🎵", style=discord.ButtonStyle.secondary)
    async def fila_btn(self, interaction, button):
        await interaction.response.send_message(embed=embed_playlist(interaction.guild.id), ephemeral=True)
    @discord.ui.button(label="Volume -", emoji="🔉", style=discord.ButtonStyle.secondary)
    async def volume_menos(self, interaction, button):
        await self._volume(interaction, -0.1)
    @discord.ui.button(label="Volume +", emoji="🔊", style=discord.ButtonStyle.secondary)
    async def volume_mais(self, interaction, button):
        await self._volume(interaction, 0.1)
    async def _volume(self, interaction, delta):
        gid = interaction.guild.id
        volumes[gid] = max(0.0, min(1.5, volumes.get(gid, 1.0) + delta))
        vc = interaction.guild.voice_client
        if vc and isinstance(vc.source, discord.PCMVolumeTransformer):
            vc.source.volume = volumes[gid]
        await interaction.response.send_message(f"🔊 Volume: {int(volumes[gid]*100)}% (vale na próxima música)", ephemeral=True)
    @discord.ui.button(label="Parar", emoji="⏹️", style=discord.ButtonStyle.danger)
    async def parar_btn(self, interaction, button):
        vc = interaction.guild.voice_client
        filas[interaction.guild.id] = []
        if vc: vc.stop(); await vc.disconnect()
        await interaction.response.send_message("⏹️ Música parada, mesa liberada.", ephemeral=True)

# Musica: requer FFmpeg instalado no PC e yt-dlp (requirements)
filas = {}
atual = {}
historico = {}
loops = {}  # off, musica, fila
volumes = {}  # guild_id -> 0.0 a 1.5, padrao 1.0

CANAL_LOGS = "logs-musica"
async def canal_logs(guild):
    canal = discord.utils.get(guild.text_channels, name=CANAL_LOGS)
    if canal is None:
        canal = await guild.create_text_channel(CANAL_LOGS, topic="Tocando agora, fila e controles do Garçom")
    return canal

async def limpar_logs(guild):
    canal = discord.utils.get(guild.text_channels, name=CANAL_LOGS)
    if canal:
        try:
            await canal.purge(limit=100, check=lambda m: m.author == bot.user)
        except Exception as e:
            print("limpar_logs erro:", repr(e))
async def responder_musica(ctx, *args, **kwargs):
    canal = await canal_logs(ctx.guild)
    msg = await canal.send(*args, **kwargs)
    try:
        await ctx.message.delete(delay=3)
    except Exception:
        pass
    if ctx.channel.id != canal.id:
        try:
            aviso = await ctx.send(f"🎵 Acompanhe em {canal.mention}")
            await aviso.delete(delay=5)
        except Exception:
            pass
    return msg
def buscar_audio(busca):
    import yt_dlp, os
    os.makedirs("cache-musicas", exist_ok=True)
    opts = {"format": "bestaudio[ext=m4a]/bestaudio/best", "quiet": True, "noplaylist": True,
            "default_search": "ytsearch1", "remote_components": ["ejs:github"],
            "outtmpl": "cache-musicas/%(id)s.%(ext)s", "overwrites": False}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(busca, download=True)
        if "entries" in info: info = info["entries"][0]
        info["arquivo"] = ydl.prepare_filename(info)
    return info
def fonte_de(item, gid):
    return discord.FFmpegOpusAudio(item["arquivo"], options=f"-vn -b:a 64k -af volume={volumes.get(gid, 1.0)}")
def tocar_item(ctx, item):
    gid = ctx.guild.id
    if atual.get(gid): historico.setdefault(gid, []).append(atual[gid])
    atual[gid] = item
    ctx.voice_client.play(fonte_de(item, gid), after=lambda e: tocar_proxima(ctx))
def tocar_proxima(ctx):
    gid = ctx.guild.id
    if not ctx.voice_client: return
    modo = loops.get(gid, "off")
    if modo == "musica" and atual.get(gid):
        item = atual[gid]; atual[gid] = None; tocar_item(ctx, item); return
    fila = filas.get(gid, [])
    if fila:
        item = fila.pop(0)
        if modo == "fila": fila.append(item)
        tocar_item(ctx, item)
    else:
        if atual.get(gid): historico.setdefault(gid, []).append(atual[gid]); atual[gid] = None
@bot.command()
async def tocar(ctx, *, busca: str):
    if not ctx.author.voice:
        return await responder_musica(ctx, "Entra numa mesa de voz primeiro. 🔊")
    somar(ctx.author.id, "pedidos")
    await responder_musica(ctx, f"🔎 Procurando: {busca}")
    if "open.spotify.com" in busca:
        try:
            import urllib.request, json
            url = "https://open.spotify.com/oembed?url=" + urllib.parse.quote(busca, safe="")
            with urllib.request.urlopen(url, timeout=10) as r:
                titulo = json.loads(r.read()).get("title", "")
            if titulo: busca = titulo
        except Exception as e:
            print("Spotify erro:", e)
    if "deezer.com" in busca:
        try:
            import urllib.request, json
            url = "https://api.deezer.com/oembed?url=" + urllib.parse.quote(busca, safe="") + "&format=json"
            with urllib.request.urlopen(url, timeout=10) as r:
                titulo = json.loads(r.read()).get("title", "")
            if titulo: busca = titulo
        except Exception as e:
            print("Deezer erro:", e)
    try:
        canal = ctx.author.voice.channel
        busca_task = asyncio.ensure_future(asyncio.get_event_loop().run_in_executor(None, buscar_audio, busca))
        vc = ctx.voice_client
        if vc is None:
            vc = await canal.connect()
        elif vc.channel != canal:
            await vc.move_to(canal)
        info = await busca_task
        titulo = info.get("title", "musica")
        item = {"arquivo": info["arquivo"], "titulo": titulo}
        if vc.is_playing() or vc.is_paused():
            filas.setdefault(ctx.guild.id, []).append(item)
            await responder_musica(ctx, embed=discord.Embed(title="🎵 Entrou na fila", description=f"**{titulo}**", color=COR))
        else:
            tocar_item(ctx, item)
            await responder_musica(ctx, embed=embed_tocando(titulo, info, ctx.author, len(filas.get(ctx.guild.id, []))), view=ControlesMusica(ctx))
    except Exception as e:
        print("Erro musica:", repr(e))
        await responder_musica(ctx, f"Não consegui tocar. Erro: {type(e).__name__}: {e}. Confere FFmpeg instalado e permissão Conectar/Falar do Garçom na mesa.")
@bot.command()
async def parar(ctx):
    if ctx.voice_client:
        filas[ctx.guild.id] = []; atual[ctx.guild.id] = None; ctx.voice_client.stop(); await ctx.voice_client.disconnect()
        await limpar_logs(ctx.guild)
        await responder_musica(ctx, "⏹️ Música parada, mesa liberada. Logs limpos.")
@bot.command()
async def testesom(ctx):
    if not ctx.author.voice:
        return await responder_musica(ctx, "Entra numa mesa de voz primeiro. 🔊")
    vc = ctx.voice_client or await ctx.author.voice.channel.connect()
    fonte = discord.FFmpegOpusAudio("sine=frequency=440:duration=3", before_options="-f lavfi", options="-af volume=0.5")
    vc.play(fonte, after=lambda e: print("testesom terminou, erro:", e))
    await responder_musica(ctx, "🔊 Tocando um apito de teste por 3 segundos. Ouviu?")
@bot.command(name="volume")
async def volume_cmd(ctx, valor: int = None):
    if valor is None:
        return await responder_musica(ctx, f"🔊 Volume atual: {int(volumes.get(ctx.guild.id,1.0)*100)}%. Use !volume 0 a 150.")
    volumes[ctx.guild.id] = max(0.0, min(1.5, valor/100))
    if ctx.voice_client and isinstance(ctx.voice_client.source, discord.PCMVolumeTransformer):
        ctx.voice_client.source.volume = volumes[ctx.guild.id]
    await responder_musica(ctx, f"🔊 Volume ajustado para {int(volumes[ctx.guild.id]*100)}% (vale na próxima música).")
@bot.command()
async def pular(ctx):
    if ctx.voice_client and (ctx.voice_client.is_playing() or ctx.voice_client.is_paused()):
        proxima = filas.get(ctx.guild.id, [])
        ctx.voice_client.stop()
        await responder_musica(ctx, f"⏭️ Pulando para: **{proxima[0]['titulo']}**" if proxima else "⏭️ Pulando. Fila vazia, música encerrada. !anterior volta.")
    else:
        await responder_musica(ctx, "Nada tocando agora.")


def embed_playlist(gid):
    linhas = []
    if atual.get(gid): linhas.append(f"▶️ **Tocando agora:** {atual[gid]['titulo']}")
    fila = filas.get(gid, [])
    linhas += [f"{i+1}. {it['titulo']}" for i, it in enumerate(fila)]
    if historico.get(gid): linhas.append(f"⏮️ Anterior: {historico[gid][-1]['titulo']}")
    nomes = {"off":"desligado","musica":"esta música","fila":"fila inteira"}
    e = discord.Embed(title="🎵 Playlist da Taberna", description="\n".join(linhas) or "Playlist vazia. Peça com !tocar nome da música.", color=COR)
    e.set_footer(text=f"Loop: {nomes[loops.get(gid,'off')]} • Volume: {int(volumes.get(gid,1.0)*100)}% • !anterior volta • !pular próxima")
    return e
@bot.command()
async def fila(ctx):
    await responder_musica(ctx, embed=embed_playlist(ctx.guild.id))
@bot.command()
async def loop(ctx, modo: str = None):
    modos = {"off":"desligado","musica":"repetir esta música","fila":"repetir a fila"}
    if modo not in modos:
        return await responder_musica(ctx, f"Loop atual: {modos[loops.get(ctx.guild.id,'off')]}. Use !loop musica, !loop fila ou !loop off.")
    loops[ctx.guild.id] = modo
    await responder_musica(ctx, f"🔁 Loop: {modos[modo]}.")
@bot.command()
async def anterior(ctx):
    gid = ctx.guild.id
    if not historico.get(gid):
        return await responder_musica(ctx, "Não tem música anterior.")
    item = historico[gid].pop()
    if atual.get(gid): filas.setdefault(gid, []).insert(0, atual[gid]); atual[gid] = None
    if ctx.voice_client:
        ctx.voice_client.stop()
        await asyncio.sleep(0.5)
        tocar_item(ctx, item)
        await responder_musica(ctx, f"⏮️ Voltando: **{item['titulo']}**")
@bot.command()
async def assistir(ctx, *, link: str = ""):
    import re, time as _t
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", link)
    if not m:
        return await ctx.send("Uso: !assistir link do YouTube. Eu abro a sala da Taberna sincronizada.")
    inicio = int(_t.time())
    sala = f"https://taberna-do-dogao.github.io/assistir.html?v={m.group(1)}&t={inicio}"
    await ctx.send(f"📺 **Sala de cinema da Taberna** — todo mundo entra pelo mesmo link e vê no mesmo ponto:\n{sala}")

@bot.tree.command(name="play", description="Toca uma música (resposta detalhada em #logs-musica)")
async def play_slash(interaction: discord.Interaction, busca: str):
    await interaction.response.send_message("🎵 Música pedida! Acompanhe em #logs-musica", ephemeral=True)
    ctx = await bot.get_context(interaction)
    await tocar(ctx, busca=busca)
# ===== Expansao: moderacao, tickets, sorteios, sugestoes, minigame, IA =====
db.execute("CREATE TABLE IF NOT EXISTS comandos_custom (gatilho TEXT PRIMARY KEY, resposta TEXT)")
db.execute("CREATE TABLE IF NOT EXISTS sorteios (id INTEGER PRIMARY KEY AUTOINCREMENT, premio TEXT, fim REAL, vencedores INTEGER, participantes TEXT, encerrado INTEGER DEFAULT 0)")
db.execute("CREATE TABLE IF NOT EXISTS recordes (user_id INTEGER PRIMARY KEY, melhor_ms INTEGER)")
db.commit()
_spam = {}
async def canal_logs_geral(guild):
    c = discord.utils.get(guild.text_channels, name="logs-taberna")
    if c is None:
        try: c = await guild.create_text_channel("logs-taberna", topic="Entradas, saídas e moderação")
        except Exception: return None
    return c
@bot.event
async def on_member_remove(m):
    c = await canal_logs_geral(m.guild)
    if c: await c.send(f"🚪 Saiu: {m.mention} ({m}) ID {m.id} • conta criada {m.created_at:%d/%m/%Y} • cargos: {', '.join(r.name for r in m.roles[1:]) or 'nenhum'}")
class VerificarView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="Verificar", emoji="✅", style=discord.ButtonStyle.success, custom_id="verificar_taberna")
    async def verificar(self, interaction, button):
        cargo = discord.utils.get(interaction.guild.roles, name=CARGO_REGISTRADO) or await interaction.guild.create_role(name=CARGO_REGISTRADO)
        await interaction.user.add_roles(cargo)
        await interaction.response.send_message("Verificado! Bem-vindo à Taberna. Use !registrar para escolher sua classe.", ephemeral=True)
@bot.command()
@commands.has_permissions(manage_guild=True)
async def painel_verificacao(ctx):
    await ctx.send(embed=discord.Embed(title="✅ Verificação da Taberna", description="Clique em Verificar para liberar seu acesso.", color=COR), view=VerificarView())
@bot.command()
@commands.has_permissions(manage_guild=True)
async def comando_criar(ctx, gatilho: str, *, resposta: str):
    db.execute("INSERT INTO comandos_custom VALUES (?,?) ON CONFLICT(gatilho) DO UPDATE SET resposta=excluded.resposta", (gatilho.lower(), resposta)); db.commit()
    await ctx.send(f"Comando !{gatilho} criado.")
@bot.command()
@commands.has_permissions(manage_guild=True)
async def comando_remover(ctx, gatilho: str):
    db.execute("DELETE FROM comandos_custom WHERE gatilho=?", (gatilho.lower(),)); db.commit(); await ctx.send("Removido.")
@bot.command()
async def comandos_custom(ctx):
    rows = db.execute("SELECT gatilho FROM comandos_custom").fetchall()
    await ctx.send("Comandos da casa: " + (", ".join("!"+r[0] for r in rows) or "nenhum"))
class TicketView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="Abrir ticket", emoji="🎫", style=discord.ButtonStyle.primary, custom_id="ticket_abrir")
    async def abrir(self, interaction, button):
        guild = interaction.guild
        overwrites = {guild.default_role: discord.PermissionOverwrite(view_channel=False), interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True), guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)}
        canal = await guild.create_text_channel(f"ticket-{interaction.user.name}", overwrites=overwrites)
        await canal.send(f"{interaction.user.mention}, ticket aberto. A equipe já vem. Use !fechar_ticket para encerrar.")
        await interaction.response.send_message(f"Ticket criado: {canal.mention}", ephemeral=True)
@bot.command()
@commands.has_permissions(manage_guild=True)
async def painel_tickets(ctx):
    await ctx.send(embed=discord.Embed(title="🎫 Tickets da Taberna", description="Suporte, denúncias e parcerias: clique para abrir.", color=COR), view=TicketView())
@bot.command()
async def fechar_ticket(ctx):
    if not ctx.channel.name.startswith("ticket-"): return await ctx.send("Isso só funciona dentro de um ticket.")
    msgs = [f"{m.author}: {m.content}" async for m in ctx.channel.history(limit=200)]
    logs = await canal_logs_geral(ctx.guild)
    if logs: await logs.send(file=discord.File(io.BytesIO("\n".join(reversed(msgs)).encode()), filename=f"{ctx.channel.name}.txt"))
    await ctx.channel.delete()
class SorteioView(discord.ui.View):
    def __init__(self, sid): super().__init__(timeout=None); self.sid = sid
    @discord.ui.button(label="Participar", emoji="🎁", style=discord.ButtonStyle.success)
    async def participar(self, interaction, button):
        row = db.execute("SELECT participantes,encerrado FROM sorteios WHERE id=?", (self.sid,)).fetchone()
        if not row or row[1]: return await interaction.response.send_message("Sorteio encerrado.", ephemeral=True)
        parts = [p for p in row[0].split(",") if p]
        if str(interaction.user.id) in parts: return await interaction.response.send_message("Você já está participando.", ephemeral=True)
        parts.append(str(interaction.user.id))
        db.execute("UPDATE sorteios SET participantes=? WHERE id=?", (",".join(parts), self.sid)); db.commit()
        await interaction.response.send_message(f"Participando! Total: {len(parts)}", ephemeral=True)
async def encerrar_sorteio(ctx, sid):
    row = db.execute("SELECT premio,vencedores,participantes,encerrado FROM sorteios WHERE id=?", (sid,)).fetchone()
    if not row or row[3]: return
    db.execute("UPDATE sorteios SET encerrado=1 WHERE id=?", (sid,)); db.commit()
    parts = [p for p in row[2].split(",") if p]
    ganhadores = random.sample(parts, min(row[1], len(parts))) if parts else []
    await ctx.send(f"🎁 Sorteio **{row[0]}** encerrado! Vencedor(es): " + (", ".join(f"<@{g}>" for g in ganhadores) or "ninguém participou"))
@bot.command()
@commands.has_permissions(manage_guild=True)
async def sorteio(ctx, minutos: int, vencedores: int, *, premio: str):
    cur = db.execute("INSERT INTO sorteios (premio,fim,vencedores,participantes) VALUES (?,?,?,?)", (premio, time.time()+minutos*60, vencedores, "")); db.commit()
    await ctx.send(embed=discord.Embed(title=f"🎁 Sorteio: {premio}", description=f"{vencedores} vencedor(es) • termina em {minutos} min", color=COR), view=SorteioView(cur.lastrowid))
    await asyncio.sleep(minutos*60); await encerrar_sorteio(ctx, cur.lastrowid)
class SugestaoView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None); self.sim=0; self.nao=0
    @discord.ui.button(label="Aprovar", emoji="👍", style=discord.ButtonStyle.success)
    async def sim_btn(self, interaction, button): self.sim+=1; await interaction.response.send_message(f"👍 {self.sim} • 👎 {self.nao}", ephemeral=True)
    @discord.ui.button(label="Reprovar", emoji="👎", style=discord.ButtonStyle.danger)
    async def nao_btn(self, interaction, button): self.nao+=1; await interaction.response.send_message(f"👍 {self.sim} • 👎 {self.nao}", ephemeral=True)
@bot.command()
async def sugerir(ctx, *, texto: str):
    canal = discord.utils.get(ctx.guild.text_channels, name="sugestoes") or ctx.channel
    await canal.send(embed=discord.Embed(title="💡 Sugestão", description=texto, color=COR).set_footer(text=f"por {ctx.author}"), view=SugestaoView())
@bot.command()
async def reacao(ctx):
    await ctx.send("⏱️ Prepare-se... quando eu disser JÁ, digite !ja o mais rápido que puder!")
    await asyncio.sleep(random.uniform(2,5)); inicio=time.time(); await ctx.send("JÁ!")
    def check(m): return m.channel==ctx.channel and m.content.lower()=="!ja" and not m.author.bot
    try:
        m = await bot.wait_for("message", check=check, timeout=10)
        ms = int((time.time()-inicio)*1000)
        row = db.execute("SELECT melhor_ms FROM recordes WHERE user_id=?", (m.author.id,)).fetchone()
        if not row or ms < row[0]:
            db.execute("INSERT INTO recordes VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET melhor_ms=excluded.melhor_ms", (m.author.id, ms)); db.commit()
        await ctx.send(f"⚡ {m.author.mention} reagiu em **{ms}ms**!")
    except asyncio.TimeoutError:
        await ctx.send("Ninguém reagiu a tempo.")
@bot.command()
@commands.cooldown(1, 30, commands.BucketType.user)
async def ia(ctx, *, pergunta: str):
    if not os.environ.get("AI_API_KEY"):
        return await ctx.send("IA ainda não configurada: falta AI_API_KEY no .env do Garçom.")
    await ctx.send("IA configurada, provedor a plugar no .env.")
print("opus carregado:", discord.opus.is_loaded())
if not discord.opus.is_loaded():
    for nome in ["opus", "libopus-0", "libopus"]:
        try:
            discord.opus.load_opus(nome); print("opus carregado via", nome); break
        except Exception as e:
            print("opus falhou", nome, e)
bot.run(TOKEN)
