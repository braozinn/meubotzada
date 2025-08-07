
import discord
from discord.ext import commands
import json
import os

intents = discord.Intents.default()
bot = commands.Bot(command_prefix='/', intents=intents)

# Carregar os dados
def carregar_dados():
    with open('data.json', 'r') as f:
        return json.load(f)

# Salvar os dados
def salvar_dados(dados):
    with open('data.json', 'w') as f:
        json.dump(dados, f, indent=4)

@bot.event
async def on_ready():
    print(f'🤖 Bot conectado como {bot.user}')

@bot.command()
async def alterar_taxa(ctx, nova_taxa: int):
    dados = carregar_dados()
    dados['taxa'] = nova_taxa
    salvar_dados(dados)
    await ctx.send(f'✅ Taxa de split alterada para {nova_taxa}%')

@bot.command()
async def adicionar_saldo(ctx, membro: discord.Member, valor: int):
    dados = carregar_dados()
    id_str = str(membro.id)
    dados['saldos'][id_str] = dados['saldos'].get(id_str, 0) + valor
    salvar_dados(dados)
    await ctx.send(f'💰 Adicionado {valor} ao saldo de {membro.mention}.')

@bot.command()
async def saldo(ctx):
    dados = carregar_dados()
    saldo_usuario = dados['saldos'].get(str(ctx.author.id), 0)
    await ctx.send(f'@{ctx.author.display_name}, seu saldo é: {saldo_usuario}')

@bot.command()
async def registrar_loot(ctx, total: int, sacolinhas: int, participantes: int):
    dados = carregar_dados()
    taxa = dados['taxa']
    liquido = total - sacolinhas
    com_taxa = liquido * (1 - taxa / 100)
    por_pessoa = int(com_taxa / participantes)
    
    await ctx.send(
        f"💰 Loot total: {total}\n"
        f"🪙 Prata nas sacolinhas: {sacolinhas}\n"
        f"👥 Participantes: {participantes}\n"
        f"📊 Taxa atual: {taxa}%\n"
        f"📤 Valor por pessoa: {por_pessoa}"
    )

@bot.command()
async def listar_saldos(ctx):
    dados = carregar_dados()
    if not dados['saldos']:
        await ctx.send("📭 Nenhum saldo registrado.")
        return
    linhas = []
    for user_id, saldo in dados['saldos'].items():
        membro = await bot.fetch_user(int(user_id))
        linhas.append(f"{membro.name} – {saldo}")
    await ctx.send("📒 **Saldos atuais:**\n" + "\n".join(linhas))

@bot.command()
@commands.has_permissions(administrator=True)
async def resetar(ctx):
    dados = {"taxa": 10, "saldos": {}}
    salvar_dados(dados)
    await ctx.send("⚠️ Todos os saldos e configurações foram resetados.")

bot.run(os.getenv("TOKEN"))
