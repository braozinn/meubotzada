import discord
from discord.ext import commands
import json
import os
import logging
from datetime import datetime
import asyncio
from utils.logger import setup_logging
from utils.data_manager import DataManager

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Bot configuration
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='/', intents=intents, help_command=None)

# Initialize data manager
data_manager = DataManager()

@bot.event
async def on_ready():
    logger.info(f'🤖 Bot conectado como {bot.user}')
    print(f'🤖 Bot conectado como {bot.user}')
    
    # Load cogs
    try:
        await bot.load_extension('cogs.loot_commands')
        await bot.load_extension('cogs.admin_commands')
        await bot.load_extension('cogs.balance_commands')
        logger.info("Todas as extensões carregadas com sucesso")
    except Exception as e:
        logger.error(f"Erro ao carregar extensões: {e}")

@bot.event
async def on_command_error(ctx, error):
    """Global error handler"""
    if isinstance(error, commands.CommandNotFound):
        embed = discord.Embed(
            title="❌ Comando não encontrado",
            description="Use `/help` para ver os comandos disponíveis.",
            color=0xff0000
        )
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="❌ Argumentos insuficientes",
            description=f"Parâmetro obrigatório: `{error.param.name}`\nUse `/help {ctx.command}` para mais informações.",
            color=0xff0000
        )
        await ctx.send(embed=embed)
    elif isinstance(error, commands.BadArgument):
        embed = discord.Embed(
            title="❌ Argumento inválido",
            description="Verifique se os valores inseridos estão corretos.\nUse `/help` para ver exemplos.",
            color=0xff0000
        )
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permissões insuficientes",
            description="Você não tem permissão para usar este comando.",
            color=0xff0000
        )
        await ctx.send(embed=embed)
    else:
        logger.error(f"Erro não tratado: {error}")
        embed = discord.Embed(
            title="❌ Erro interno",
            description="Ocorreu um erro inesperado. Tente novamente em alguns instantes.",
            color=0xff0000
        )
        await ctx.send(embed=embed)

@bot.command(name='help')
async def help_command(ctx, command_name=None):
    """Sistema de ajuda personalizado"""
    if command_name:
        # Help for specific command
        command = bot.get_command(command_name)
        if command:
            embed = discord.Embed(
                title=f"📖 Ajuda - /{command.name}",
                description=command.help or "Nenhuma descrição disponível.",
                color=0x00ff00
            )
            if command.usage:
                embed.add_field(name="Uso", value=f"`/{command.name} {command.usage}`", inline=False)
        else:
            embed = discord.Embed(
                title="❌ Comando não encontrado",
                description=f"O comando `{command_name}` não existe.",
                color=0xff0000
            )
    else:
        # General help
        embed = discord.Embed(
            title="📖 Sistema de Ajuda - Bot de Loot",
            description="Comandos disponíveis organizados por categoria:",
            color=0x00ff00
        )
        
        embed.add_field(
            name="💰 Loot Management",
            value="`/registrar_loot` - Registra um novo loot\n`/distribuir_loot` - Distribui loot automaticamente",
            inline=False
        )
        
        embed.add_field(
            name="💳 Saldos",
            value="`/saldo` - Ver seu saldo\n`/adicionar_saldo` - Adicionar saldo\n`/listar_saldos` - Listar todos os saldos\n`/historico` - Ver histórico de transações",
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Administração",
            value="`/alterar_taxa` - Alterar taxa de split\n`/resetar` - Resetar dados\n`/backup` - Criar backup\n`/restore` - Restaurar backup\n`/stats` - Estatísticas do guild",
            inline=False
        )
        
        embed.set_footer(text="Use /help <comando> para detalhes específicos")
    
    await ctx.send(embed=embed)

if __name__ == "__main__":
    # Ensure data directory exists
    os.makedirs('data', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    # Get token from environment
    token = os.getenv("TOKEN")
    if not token:
        logger.error("TOKEN não encontrado nas variáveis de ambiente")
        print("❌ TOKEN não encontrado nas variáveis de ambiente")
        exit(1)
    
    try:
        bot.run(token)
    except Exception as e:
        logger.error(f"Erro ao iniciar o bot: {e}")
        print(f"❌ Erro ao iniciar o bot: {e}")
