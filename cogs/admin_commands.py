import discord
from discord.ext import commands
import logging
from utils.embedder import EmbedBuilder
from utils.data_manager import DataManager
from datetime import datetime

logger = logging.getLogger(__name__)

class AdminCommands(commands.Cog):
    """Administrative commands for bot management"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
    
    @commands.command(name='alterar_taxa')
    @commands.has_permissions(manage_guild=True)
    async def alterar_taxa(self, ctx, nova_taxa: int):
        """
        Altera a taxa de split do guild (apenas moderadores).
        
        Uso: /alterar_taxa <nova_taxa>
        Exemplo: /alterar_taxa 15
        """
        try:
            if nova_taxa < 0 or nova_taxa > 100:
                embed = EmbedBuilder.error("Taxa inválida", "A taxa deve estar entre 0% e 100%.")
                await ctx.send(embed=embed)
                return
            
            data = self.data_manager.load_data()
            taxa_anterior = data['taxa']
            data['taxa'] = nova_taxa
            self.data_manager.save_data(data)
            
            # Log transaction
            self.data_manager.add_transaction(
                "tax_change",
                ctx.author.id,
                0,
                f"Taxa alterada de {taxa_anterior}% para {nova_taxa}%"
            )
            
            embed = EmbedBuilder.success(
                "Taxa Alterada",
                f"✅ Taxa de split alterada de **{taxa_anterior}%** para **{nova_taxa}%**.",
                fields=[{
                    "name": "ℹ️ Informação",
                    "value": "A nova taxa será aplicada nos próximos loots registrados.",
                    "inline": False
                }]
            )
            
            await ctx.send(embed=embed)
            logger.info(f"Taxa alterada por {ctx.author}: {taxa_anterior}% -> {nova_taxa}%")
            
        except ValueError:
            embed = EmbedBuilder.error("Valor inválido", "A taxa deve ser um número inteiro.")
            await ctx.send(embed=embed)
        except Exception as e:
            logger.error(f"Erro em alterar_taxa: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro ao alterar a taxa.")
            await ctx.send(embed=embed)
    
    @commands.command(name='resetar')
    @commands.has_permissions(administrator=True)
    async def resetar(self, ctx):
        """
        Reseta todos os dados do bot (apenas administradores).
        
        Uso: /resetar
        ATENÇÃO: Esta ação é irreversível!
        """
        try:
            # Confirmation embed
            embed = EmbedBuilder.warning(
                "⚠️ CONFIRMAÇÃO NECESSÁRIA",
                "**ATENÇÃO:** Esta ação irá resetar TODOS os dados:\n"
                "• Todos os saldos serão zerados\n"
                "• Histórico de transações será apagado\n"
                "• Estatísticas serão resetadas\n"
                "• Taxa voltará para 10%\n\n"
                "**Esta ação é IRREVERSÍVEL!**\n\n"
                "Reaja com ✅ para confirmar ou ❌ para cancelar."
            )
            
            message = await ctx.send(embed=embed)
            await message.add_reaction('✅')
            await message.add_reaction('❌')
            
            def check(reaction, user):
                return user == ctx.author and str(reaction.emoji) in ['✅', '❌'] and reaction.message.id == message.id
            
            try:
                reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
                
                if str(reaction.emoji) == '✅':
                    # Create backup before reset
                    self.data_manager._create_backup()
                    
                    # Reset data
                    reset_data = {
                        "taxa": 10,
                        "saldos": {},
                        "transactions": [],
                        "stats": {
                            "total_loots": 0,
                            "total_value": 0,
                            "total_participants": 0,
                            "last_reset": datetime.utcnow().isoformat()
                        },
                        "settings": {
                            "auto_backup": True,
                            "max_transaction_history": 1000
                        }
                    }
                    
                    self.data_manager.save_data(reset_data)
                    
                    embed = EmbedBuilder.success(
                        "Dados Resetados",
                        "⚠️ Todos os saldos e configurações foram resetados.\n"
                        "Um backup foi criado automaticamente antes do reset."
                    )
                    await message.edit(embed=embed)
                    
                    logger.warning(f"RESET executado por {ctx.author}")
                    
                else:
                    embed = EmbedBuilder.info("Reset Cancelado", "Operação de reset cancelada.")
                    await message.edit(embed=embed)
                
                await message.clear_reactions()
                
            except TimeoutError:
                embed = EmbedBuilder.warning("Tempo Esgotado", "Tempo para confirmação esgotado. Reset cancelado.")
                await message.edit(embed=embed)
                await message.clear_reactions()
            
        except Exception as e:
            logger.error(f"Erro em resetar: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro durante o reset.")
            await ctx.send(embed=embed)
    
    @commands.command(name='backup')
    @commands.has_permissions(manage_guild=True)
    async def backup(self, ctx):
        """
        Cria um backup manual dos dados.
        
        Uso: /backup
        """
        try:
            self.data_manager._create_backup()
            
            embed = EmbedBuilder.success(
                "Backup Criado",
                f"✅ Backup criado com sucesso em {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}."
            )
            
            await ctx.send(embed=embed)
            logger.info(f"Backup manual criado por {ctx.author}")
            
        except Exception as e:
            logger.error(f"Erro ao criar backup: {e}")
            embed = EmbedBuilder.error("Erro no Backup", "Ocorreu um erro ao criar o backup.")
            await ctx.send(embed=embed)
    
    @commands.command(name='restore')
    @commands.has_permissions(administrator=True)
    async def restore(self, ctx, backup_filename=None):
        """
        Restaura dados de um backup.
        
        Uso: /restore [nome_do_backup]
        Exemplo: /restore data_backup_20231207_143022.json
        """
        try:
            available_backups = self.data_manager.list_backups()
            
            if not available_backups:
                embed = EmbedBuilder.error("Nenhum Backup", "Não há backups disponíveis para restauração.")
                await ctx.send(embed=embed)
                return
            
            if not backup_filename:
                # Show available backups
                embed = discord.Embed(
                    title="📁 Backups Disponíveis",
                    description="Use `/restore <nome_do_arquivo>` para restaurar:",
                    color=0x0099ff
                )
                
                backup_list = ""
                for i, backup in enumerate(available_backups[:10], 1):
                    # Extract date from filename
                    try:
                        date_part = backup.split('_')[2] + '_' + backup.split('_')[3].replace('.json', '')
                        date_obj = datetime.strptime(date_part, '%Y%m%d_%H%M%S')
                        date_str = date_obj.strftime('%d/%m/%Y %H:%M:%S')
                    except:
                        date_str = "Data inválida"
                    
                    backup_list += f"{i}. `{backup}`\n   📅 {date_str}\n\n"
                
                embed.description += f"\n\n{backup_list}"
                
                if len(available_backups) > 10:
                    embed.set_footer(text=f"Mostrando 10 de {len(available_backups)} backups")
                
                await ctx.send(embed=embed)
                return
            
            if backup_filename not in available_backups:
                embed = EmbedBuilder.error("Backup não encontrado", f"O backup `{backup_filename}` não foi encontrado.")
                await ctx.send(embed=embed)
                return
            
            # Confirmation
            embed = EmbedBuilder.warning(
                "⚠️ CONFIRMAÇÃO DE RESTAURAÇÃO",
                f"**ATENÇÃO:** Você está prestes a restaurar o backup:\n"
                f"`{backup_filename}`\n\n"
                "**Isso irá sobrescrever todos os dados atuais!**\n"
                "Um backup dos dados atuais será criado automaticamente.\n\n"
                "Reaja com ✅ para confirmar ou ❌ para cancelar."
            )
            
            message = await ctx.send(embed=embed)
            await message.add_reaction('✅')
            await message.add_reaction('❌')
            
            def check(reaction, user):
                return user == ctx.author and str(reaction.emoji) in ['✅', '❌'] and reaction.message.id == message.id
            
            try:
                reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
                
                if str(reaction.emoji) == '✅':
                    # Restore backup
                    self.data_manager.restore_backup(backup_filename)
                    
                    embed = EmbedBuilder.success(
                        "Backup Restaurado",
                        f"✅ Dados restaurados com sucesso do backup `{backup_filename}`.\n"
                        "Um backup dos dados anteriores foi criado automaticamente."
                    )
                    await message.edit(embed=embed)
                    
                    logger.warning(f"Backup restaurado por {ctx.author}: {backup_filename}")
                    
                else:
                    embed = EmbedBuilder.info("Restauração Cancelada", "Operação de restauração cancelada.")
                    await message.edit(embed=embed)
                
                await message.clear_reactions()
                
            except TimeoutError:
                embed = EmbedBuilder.warning("Tempo Esgotado", "Tempo para confirmação esgotado. Restauração cancelada.")
                await message.edit(embed=embed)
                await message.clear_reactions()
            
        except Exception as e:
            logger.error(f"Erro em restore: {e}")
            embed = EmbedBuilder.error("Erro na Restauração", "Ocorreu um erro durante a restauração.")
            await ctx.send(embed=embed)
    
    @commands.command(name='stats')
    async def stats(self, ctx):
        """
        Mostra estatísticas gerais do guild.
        
        Uso: /stats
        """
        try:
            data = self.data_manager.load_data()
            stats = data.get('stats', {})
            
            embed = discord.Embed(
                title="📊 Estatísticas do Guild",
                color=0x0099ff,
                timestamp=datetime.utcnow()
            )
            
            # General stats
            embed.add_field(
                name="💰 Loots Registrados",
                value=f"{stats.get('total_loots', 0):,}",
                inline=True
            )
            embed.add_field(
                name="💎 Valor Total",
                value=f"{stats.get('total_value', 0):,}",
                inline=True
            )
            embed.add_field(
                name="👥 Participações",
                value=f"{stats.get('total_participants', 0):,}",
                inline=True
            )
            
            # Current settings
            embed.add_field(
                name="📊 Taxa Atual",
                value=f"{data.get('taxa', 10)}%",
                inline=True
            )
            embed.add_field(
                name="👤 Usuários com Saldo",
                value=f"{len([s for s in data.get('saldos', {}).values() if s != 0])}",
                inline=True
            )
            embed.add_field(
                name="📝 Transações",
                value=f"{len(data.get('transactions', []))}",
                inline=True
            )
            
            # Calculate averages
            total_loots = stats.get('total_loots', 0)
            if total_loots > 0:
                avg_loot = stats.get('total_value', 0) / total_loots
                avg_participants = stats.get('total_participants', 0) / total_loots
                
                embed.add_field(
                    name="📈 Média por Loot",
                    value=f"{avg_loot:,.0f}",
                    inline=True
                )
                embed.add_field(
                    name="📈 Média de Participantes",
                    value=f"{avg_participants:.1f}",
                    inline=True
                )
            
            # Last reset info
            if stats.get('last_reset'):
                try:
                    reset_date = datetime.fromisoformat(stats['last_reset'].replace('Z', '+00:00'))
                    embed.add_field(
                        name="🔄 Último Reset",
                        value=reset_date.strftime('%d/%m/%Y %H:%M'),
                        inline=True
                    )
                except:
                    pass
            
            # Total balance
            total_balance = sum(data.get('saldos', {}).values())
            embed.add_field(
                name="💰 Saldo Total",
                value=f"{total_balance:,}",
                inline=True
            )
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Erro em stats: {e}")
            embed = EmbedBuilder.error("Erro nas Estatísticas", "Ocorreu um erro ao gerar as estatísticas.")
            await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(AdminCommands(bot))
