import discord
from discord.ext import commands
import logging
from utils.embedder import EmbedBuilder
from utils.data_manager import DataManager
from datetime import datetime

logger = logging.getLogger(__name__)

class BalanceCommands(commands.Cog):
    """Commands related to balance management"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
    
    @commands.command(name='saldo')
    async def saldo(self, ctx, membro: discord.Member = None):
        """
        Mostra o saldo de um usuário.
        
        Uso: /saldo [@usuário]
        Exemplo: /saldo @João (ou apenas /saldo para ver seu próprio saldo)
        """
        try:
            target_user = membro or ctx.author
            data = self.data_manager.load_data()
            saldo_usuario = data['saldos'].get(str(target_user.id), 0)
            
            embed = discord.Embed(
                title="💰 Consulta de Saldo",
                color=0x00ff00,
                timestamp=datetime.utcnow()
            )
            embed.add_field(
                name="👤 Usuário",
                value=target_user.display_name,
                inline=True
            )
            embed.add_field(
                name="💎 Saldo",
                value=f"{saldo_usuario:,}",
                inline=True
            )
            
            # Add ranking info
            all_saldos = [(uid, saldo) for uid, saldo in data['saldos'].items() if saldo > 0]
            all_saldos.sort(key=lambda x: x[1], reverse=True)
            
            ranking = next((i+1 for i, (uid, _) in enumerate(all_saldos) if uid == str(target_user.id)), None)
            if ranking:
                embed.add_field(
                    name="🏆 Ranking",
                    value=f"#{ranking} de {len(all_saldos)}",
                    inline=True
                )
            
            embed.set_thumbnail(url=target_user.display_avatar.url)
            await ctx.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Erro em saldo: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro ao consultar o saldo.")
            await ctx.send(embed=embed)
    
    @commands.command(name='adicionar_saldo')
    @commands.has_permissions(manage_guild=True)
    async def adicionar_saldo(self, ctx, membro: discord.Member, valor: int):
        """
        Adiciona saldo a um usuário (apenas moderadores).
        
        Uso: /adicionar_saldo @usuário <valor>
        Exemplo: /adicionar_saldo @João 50000
        """
        try:
            if valor == 0:
                embed = EmbedBuilder.error("Valor inválido", "O valor deve ser diferente de zero.")
                await ctx.send(embed=embed)
                return
            
            data = self.data_manager.load_data()
            id_str = str(membro.id)
            saldo_anterior = data['saldos'].get(id_str, 0)
            data['saldos'][id_str] = saldo_anterior + valor
            novo_saldo = data['saldos'][id_str]
            
            self.data_manager.save_data(data)
            
            # Log transaction
            self.data_manager.add_transaction(
                "manual_adjustment",
                membro.id,
                valor,
                f"Ajuste manual por {ctx.author.display_name}"
            )
            
            # Create embed
            action = "Adicionado" if valor > 0 else "Removido"
            embed = EmbedBuilder.success(
                f"Saldo {action}",
                f"💰 {action} {abs(valor):,} {'ao' if valor > 0 else 'do'} saldo de {membro.mention}.",
                fields=[
                    {
                        "name": "📊 Resumo",
                        "value": f"Saldo anterior: {saldo_anterior:,}\nAlteração: {valor:+,}\nNovo saldo: {novo_saldo:,}",
                        "inline": False
                    }
                ]
            )
            
            await ctx.send(embed=embed)
            logger.info(f"Saldo alterado por {ctx.author}: {valor} para {membro.display_name}")
            
        except ValueError:
            embed = EmbedBuilder.error("Valor inválido", "O valor deve ser um número inteiro.")
            await ctx.send(embed=embed)
        except Exception as e:
            logger.error(f"Erro em adicionar_saldo: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro ao alterar o saldo.")
            await ctx.send(embed=embed)
    
    @commands.command(name='listar_saldos')
    async def listar_saldos(self, ctx, page: int = 1):
        """
        Lista todos os saldos registrados com paginação.
        
        Uso: /listar_saldos [página]
        Exemplo: /listar_saldos 2
        """
        try:
            data = self.data_manager.load_data()
            
            if not data['saldos']:
                embed = EmbedBuilder.info("Saldos", "📭 Nenhum saldo registrado.")
                await ctx.send(embed=embed)
                return
            
            # Prepare saldo info
            saldos_info = []
            for user_id, saldo in data['saldos'].items():
                if saldo != 0:  # Only show non-zero balances
                    try:
                        user = await self.bot.fetch_user(int(user_id))
                        saldos_info.append({
                            'name': user.display_name,
                            'saldo': saldo
                        })
                    except:
                        saldos_info.append({
                            'name': f"Usuário Desconhecido ({user_id})",
                            'saldo': saldo
                        })
            
            if not saldos_info:
                embed = EmbedBuilder.info("Saldos", "📭 Nenhum saldo não-zero encontrado.")
                await ctx.send(embed=embed)
                return
            
            # Sort by balance
            saldos_info.sort(key=lambda x: x['saldo'], reverse=True)
            
            # Pagination
            items_per_page = 15
            total_pages = (len(saldos_info) + items_per_page - 1) // items_per_page
            page = max(1, min(page, total_pages))
            
            start_idx = (page - 1) * items_per_page
            end_idx = start_idx + items_per_page
            page_items = saldos_info[start_idx:end_idx]
            
            # Create embed
            embed = discord.Embed(
                title="📒 Ranking de Saldos",
                color=0x00ff00,
                timestamp=datetime.utcnow()
            )
            
            balance_text = ""
            for i, info in enumerate(page_items, start_idx + 1):
                emoji = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "📊"
                balance_text += f"{emoji} **#{i}** {info['name']} - {info['saldo']:,}\n"
            
            embed.description = balance_text
            embed.set_footer(text=f"Página {page}/{total_pages} • Total: {len(saldos_info)} usuários")
            
            # Add navigation reactions if multiple pages
            message = await ctx.send(embed=embed)
            if total_pages > 1:
                if page > 1:
                    await message.add_reaction('⬅️')
                if page < total_pages:
                    await message.add_reaction('➡️')
            
        except Exception as e:
            logger.error(f"Erro em listar_saldos: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro ao listar os saldos.")
            await ctx.send(embed=embed)
    
    @commands.command(name='historico')
    async def historico(self, ctx, membro: discord.Member = None, limit: int = 10):
        """
        Mostra o histórico de transações de um usuário.
        
        Uso: /historico [@usuário] [limite]
        Exemplo: /historico @João 20
        """
        try:
            target_user = membro or ctx.author
            data = self.data_manager.load_data()
            
            # Filter transactions for the user
            user_transactions = [
                t for t in data['transactions'] 
                if t['user_id'] == str(target_user.id)
            ]
            
            if not user_transactions:
                embed = EmbedBuilder.info(
                    "Histórico de Transações",
                    f"📭 Nenhuma transação encontrada para {target_user.display_name}."
                )
                await ctx.send(embed=embed)
                return
            
            # Sort by most recent first and limit
            user_transactions.sort(key=lambda x: x['timestamp'], reverse=True)
            limited_transactions = user_transactions[:limit]
            
            embed = discord.Embed(
                title=f"📋 Histórico - {target_user.display_name}",
                color=0x0099ff,
                timestamp=datetime.utcnow()
            )
            
            transaction_text = ""
            for i, trans in enumerate(limited_transactions, 1):
                # Parse timestamp
                try:
                    trans_time = datetime.fromisoformat(trans['timestamp'].replace('Z', '+00:00'))
                    time_str = trans_time.strftime("%d/%m %H:%M")
                except:
                    time_str = "Data inválida"
                
                # Format amount with sign and color
                amount = trans['amount']
                sign = "+" if amount > 0 else ""
                
                # Transaction type emoji
                type_emoji = {
                    "loot_distribution": "💰",
                    "manual_adjustment": "⚙️",
                    "loot_registered": "📝",
                    "transfer": "🔄"
                }.get(trans['type'], "📊")
                
                transaction_text += f"{type_emoji} `{time_str}` {sign}{amount:,}\n"
                if trans.get('description'):
                    transaction_text += f"   _{trans['description']}_\n"
                transaction_text += "\n"
            
            embed.description = transaction_text or "Nenhuma transação recente."
            embed.set_footer(
                text=f"Mostrando {len(limited_transactions)} de {len(user_transactions)} transações"
            )
            embed.set_thumbnail(url=target_user.display_avatar.url)
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Erro em historico: {e}")
            embed = EmbedBuilder.error("Erro interno", "Ocorreu um erro ao consultar o histórico.")
            await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(BalanceCommands(bot))
