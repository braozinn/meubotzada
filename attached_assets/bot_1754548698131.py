
import discord
from discord import app_commands
import json
import os
import re

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

GUILD_ID = None  # Substitua por um ID de servidor específico se quiser registrar localmente

def formatar_numero(numero):
    """Formata número com pontos como separadores de milhares"""
    return f"{numero:,}".replace(',', '.')

def carregar_dados():
    with open('data.json', 'r') as f:
        return json.load(f)

def salvar_dados(dados):
    with open('data.json', 'w') as f:
        json.dump(dados, f, indent=4)

@client.event
async def on_ready():
    print(f'🤖 Bot conectado como {client.user}')
    try:
        synced = await tree.sync()
        print(f'Slash commands sincronizados: {[cmd.name for cmd in synced]}')
    except Exception as e:
        print(f'Erro ao sincronizar comandos: {e}')

@tree.command(name="alterar_taxa", description="Altera a taxa do split")
@app_commands.describe(nova_taxa="Nova taxa (%)")
async def alterar_taxa(interaction: discord.Interaction, nova_taxa: int):
    dados = carregar_dados()
    dados["taxa"] = nova_taxa
    salvar_dados(dados)
    await interaction.response.send_message(f"✅ Taxa de split alterada para {nova_taxa}%")

@tree.command(name="adicionar_saldo", description="Adiciona saldo para um usuário")
@app_commands.describe(usuario="Usuário que vai receber", valor="Valor a adicionar")
async def adicionar_saldo(interaction: discord.Interaction, usuario: discord.User, valor: int):
    dados = carregar_dados()
    id_str = str(usuario.id)
    dados["saldos"][id_str] = dados["saldos"].get(id_str, 0) + valor
    salvar_dados(dados)
    await interaction.response.send_message(f"💰 Adicionado {formatar_numero(valor)} ao saldo de {usuario.display_name}.")

@tree.command(name="remover_saldo", description="Remove saldo de um usuário")
@app_commands.describe(usuario="Usuário que vai ter saldo removido", valor="Valor a remover")
async def remover_saldo(interaction: discord.Interaction, usuario: discord.User, valor: int):
    dados = carregar_dados()
    id_str = str(usuario.id)
    saldo_atual = dados["saldos"].get(id_str, 0)
    dados["saldos"][id_str] = saldo_atual - valor
    salvar_dados(dados)
    await interaction.response.send_message(f"💸 Removido {formatar_numero(valor)} do saldo de {usuario.display_name}. Novo saldo: {formatar_numero(dados['saldos'][id_str])}")

@tree.command(name="saldo", description="Mostra seu saldo atual")
async def saldo(interaction: discord.Interaction):
    dados = carregar_dados()
    saldo_usuario = dados["saldos"].get(str(interaction.user.id), 0)
    await interaction.response.send_message(f"💳 {interaction.user.display_name}, seu saldo é: {formatar_numero(saldo_usuario)}")

@tree.command(name="registrar_loot", description="Registra um loot e divide entre os participantes")
@app_commands.describe(
    prata="Prata obtida", 
    loot="Valor do loot", 
    repair="Custos de reparo", 
    participantes_divisao="Usuários para dividir o saldo entre eles (ex: @user1 @user2)"
)
async def registrar_loot(interaction: discord.Interaction, prata: int, loot: int, repair: int, participantes_divisao: str):
    dados = carregar_dados()
    taxa = dados["taxa"]
    loot_total = prata + loot
    liquido = loot_total - repair
    com_taxa = liquido * (1 - taxa / 100)
    
    # Process division participants (who get the balance divided among them)
    divisao_ids = []
    if participantes_divisao:
        mentions_divisao = re.findall(r'<@!?(\d+)>', participantes_divisao)
        divisao_ids = [int(user_id) for user_id in mentions_divisao]
    
    # Calculate division value and update balances for participants
    valor_por_divisao = 0
    if divisao_ids:
        valor_por_divisao = int(com_taxa / len(divisao_ids))
        for user_id in divisao_ids:
            id_str = str(user_id)
            saldo_atual = dados["saldos"].get(id_str, 0)
            dados["saldos"][id_str] = saldo_atual + valor_por_divisao
    
    salvar_dados(dados)
    
    # Prepare response message
    response_lines = [
        f"🪙 Prata: {formatar_numero(prata)}",
        f"⚔️ Loot: {formatar_numero(loot)}",
        f"💰 Loot total: {formatar_numero(loot_total)}",
        f"🔧 Custos de reparo: {formatar_numero(repair)}",
        f"💎 Líquido: {formatar_numero(liquido)}",
        f"📊 Taxa atual: {taxa}%",
        f"💰 Valor após taxa: {formatar_numero(com_taxa)}"
    ]
    
    if divisao_ids:
        response_lines.append(f"👥 Participantes: {len(divisao_ids)}")
        response_lines.append(f"📤 Valor por pessoa: {formatar_numero(valor_por_divisao)}")

    await interaction.response.send_message("\n".join(response_lines))

@tree.command(name="listar_saldos", description="Mostra a lista de todos os saldos")
async def listar_saldos(interaction: discord.Interaction):
    # Respond immediately to avoid timeout
    await interaction.response.defer()
    
    dados = carregar_dados()
    if not dados["saldos"]:
        await interaction.followup.send("📭 Nenhum saldo registrado.")
        return
    
    linhas = []
    # Sort saldos by value (highest to lowest)
    saldos_ordenados = sorted(dados["saldos"].items(), key=lambda x: x[1], reverse=True)
    
    total_balance = 0
    for user_id, saldo in saldos_ordenados:
        total_balance += saldo
        try:
            user = await client.fetch_user(int(user_id))
            linhas.append(f"{user.mention} – {formatar_numero(saldo)}")
        except:
            # If user fetch fails, use user ID as fallback
            linhas.append(f"<@{user_id}> – {formatar_numero(saldo)}")
    
    # Add total balance at the end
    linhas.append(f"\n💰 **Total a pagar: {formatar_numero(total_balance)}**")
    
    # Split message if too long
    message = "📒 **Saldos atuais:**\n" + "\n".join(linhas)
    if len(message) > 2000:
        # Split into chunks if message is too long
        chunks = []
        current_chunk = "📒 **Saldos atuais:**\n"
        for linha in linhas:
            if len(current_chunk + linha + "\n") > 1900:
                chunks.append(current_chunk)
                current_chunk = linha + "\n"
            else:
                current_chunk += linha + "\n"
        if current_chunk:
            chunks.append(current_chunk)
        
        await interaction.followup.send(chunks[0])
        for chunk in chunks[1:]:
            await interaction.followup.send(chunk)
    else:
        await interaction.followup.send(message)

@tree.command(name="resetar", description="(Admin) Reseta os saldos e taxa")
async def resetar(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Você não tem permissão para isso.", ephemeral=True)
        return
    dados = {"taxa": 10, "saldos": {}}
    salvar_dados(dados)
    await interaction.response.send_message("⚠️ Todos os saldos e configurações foram resetados.")

client.run(os.getenv("TOKEN"))
