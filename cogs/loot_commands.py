import discord
from discord.ext import commands
import logging
from utils.embedder import EmbedBuilder
from utils.data_manager import DataManager

logger = logging.getLogger(__name__)

class LootCommands(commands.Cog):
    """Commands related to loot management"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
    
    @commands.command(name='registrar_loot')
    async def registrar_loot(self, ctx, total: int, sacolinhas: int, participantes: int):
        """
        Registra um novo loot e mostra os cálculos.
        
        Uso: /registrar_loot <total> <sacolinhas> <participantes>
        Exemplo: /registrar_loot 1000000 50000 5
        """
        try:
            # Validate inputs
            if total <= 0:
                embed = EmbedBuilder.error("Valor inválido", "O valor total deve ser maior que zero.")
                await ctx.send(embed=embed)
                return
            
            if sacolinhas < 0:
                embed = EmbedBuilder.error("Valor inválido", "O valor das sacolinhas não pode ser negativo.")
                await ctx.send(embed=embed)
                return
            
            if participantes <= 0:
                embed = EmbedBuilder.error("Valor inválido", "O número de participantes deve ser maior que zero.")
                await ctx.send(embed=embed)
                return
            
            if sacolinhas >= total:
                embed = EmbedBuilder.error("Valor inválido", "O valor das sacolinhas não pode ser maior ou igual ao total.")
                await ctx.send(embed=embed)
                return
            
            # Load data and calculate
            data = self.data_manager.load_data()
            taxa = data['taxa']
            liquido = total - sacolinhas
            com_taxa = liquido * (1 - taxa / 100)
            por_pessoa = int(com_taxa / participantes)
            
            # Create embed
            embed = EmbedBuilder.loot_summary(total, sacolinhas, participantes, taxa, por_pessoa, liquido)
            
            # Add reaction buttons for distribution
            message = await ctx.send(embed=embed)
            await message.add_reaction('✅')  # Confirm distribution
            await message.add_reaction('❌')  # Cancel
            
            # Update stats
            self.data_manager.update_stats(loot_value=total, participants=participantes)
            
            # Log transaction
            self.data_manager.add_transaction(
                "loot_registered",
                ctx.author.id,
                total,
                f"Loot registrado - {participantes} participantes"
            )
            
            logger.info(f"Loot registrado por {ctx.author}: {total} total, {participantes} participantes")
            
        except ValueError:
            embed = EmbedBuilder.error("Argumentos inválidos", "Certifique-se de que todos os valores são números inteiros.")
            await ctx.send(embed=embed)
        except Exception as e:
            logger.error(f"Erro em registrar_loot: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro ao registrar o loot.")
            await ctx.send(embed=embed)
    
    @commands.command(name='distribuir_loot')
    async def distribuir_loot(self, ctx, total: int, sacolinhas: int, *participantes: discord.Member):
        """
        Distribui loot automaticamente entre os participantes mencionados.
        
        Uso: /distribuir_loot <total> <sacolinhas> @user1 @user2 @user3...
        Exemplo: /distribuir_loot 1000000 50000 @João @Maria @Pedro
        """
        try:
            # Validate inputs
            if total <= 0:
                embed = EmbedBuilder.error("Valor inválido", "O valor total deve ser maior que zero.")
                await ctx.send(embed=embed)
                return
            
            if sacolinhas < 0:
                embed = EmbedBuilder.error("Valor inválido", "O valor das sacolinhas não pode ser negativo.")
                await ctx.send(embed=embed)
                return
            
            if not participantes:
                embed = EmbedBuilder.error("Participantes necessários", "Mencione pelo menos um participante.")
                await ctx.send(embed=embed)
                return
            
            if sacolinhas >= total:
                embed = EmbedBuilder.error("Valor inválido", "O valor das sacolinhas não pode ser maior ou igual ao total.")
                await ctx.send(embed=embed)
                return
            
            # Load data and calculate
            data = self.data_manager.load_data()
            taxa = data['taxa']
            liquido = total - sacolinhas
            com_taxa = liquido * (1 - taxa / 100)
            por_pessoa = int(com_taxa / len(participantes))
            
            # Show summary first
            embed = EmbedBuilder.loot_summary(total, sacolinhas, len(participantes), taxa, por_pessoa, liquido)
            embed.add_field(
                name="👥 Participantes",
                value=", ".join([p.display_name for p in participantes]),
                inline=False
            )
            
            message = await ctx.send(embed=embed)
            await message.add_reaction('✅')  # Confirm
            await message.add_reaction('❌')  # Cancel
            
            def check(reaction, user):
                return user == ctx.author and str(reaction.emoji) in ['✅', '❌'] and reaction.message.id == message.id
            
            try:
                reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
                
                if str(reaction.emoji) == '✅':
                    # Distribute the loot
                    for participante in participantes:
                        user_id = str(participante.id)
                        data['saldos'][user_id] = data['saldos'].get(user_id, 0) + por_pessoa
                        
                        # Log transaction
                        self.data_manager.add_transaction(
                            "loot_distribution",
                            participante.id,
                            por_pessoa,
                            f"Distribuição de loot - Total: {total}"
                        )
                    
                    # Save data
                    self.data_manager.save_data(data)
                    
                    # Update stats
                    self.data_manager.update_stats(loot_value=total, participants=len(participantes))
                    
                    # Success message
                    embed = EmbedBuilder.success(
                        "Loot Distribuído",
                        f"✅ {por_pessoa:,} adicionado ao saldo de cada participante.",
                        fields=[{
                            "name": "📊 Resumo",
                            "value": f"Total distribuído: {por_pessoa * len(participantes):,}\nParticipantes: {len(participantes)}",
                            "inline": False
                        }]
                    )
                    await message.edit(embed=embed)
                    
                    logger.info(f"Loot distribuído por {ctx.author}: {por_pessoa} para {len(participantes)} participantes")
                    
                else:
                    embed = EmbedBuilder.warning("Distribuição Cancelada", "A distribuição do loot foi cancelada.")
                    await message.edit(embed=embed)
                
                await message.clear_reactions()
                
            except TimeoutError:
                embed = EmbedBuilder.warning("Tempo Esgotado", "Tempo para confirmação esgotado. Distribuição cancelada.")
                await message.edit(embed=embed)
                await message.clear_reactions()
            
        except ValueError:
            embed = EmbedBuilder.error("Argumentos inválidos", "Certifique-se de que os valores são números inteiros válidos.")
            await ctx.send(embed=embed)
        except Exception as e:
            logger.error(f"Erro em distribuir_loot: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro ao distribuir o loot.")
            await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(LootCommands(bot))
