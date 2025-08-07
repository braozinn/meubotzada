import discord
from datetime import datetime

class EmbedBuilder:
    """Utility class for creating consistent embed messages"""
    
    @staticmethod
    def success(title, description, fields=None):
        """Create a success embed"""
        embed = discord.Embed(
            title=f"✅ {title}",
            description=description,
            color=0x00ff00,
            timestamp=datetime.utcnow()
        )
        if fields:
            for field in fields:
                embed.add_field(**field)
        return embed
    
    @staticmethod
    def error(title, description):
        """Create an error embed"""
        embed = discord.Embed(
            title=f"❌ {title}",
            description=description,
            color=0xff0000,
            timestamp=datetime.utcnow()
        )
        return embed
    
    @staticmethod
    def info(title, description, fields=None):
        """Create an info embed"""
        embed = discord.Embed(
            title=f"ℹ️ {title}",
            description=description,
            color=0x0099ff,
            timestamp=datetime.utcnow()
        )
        if fields:
            for field in fields:
                embed.add_field(**field)
        return embed
    
    @staticmethod
    def warning(title, description):
        """Create a warning embed"""
        embed = discord.Embed(
            title=f"⚠️ {title}",
            description=description,
            color=0xffff00,
            timestamp=datetime.utcnow()
        )
        return embed
    
    @staticmethod
    def loot_summary(total, sacolinhas, participantes, taxa, por_pessoa, liquido):
        """Create a loot summary embed"""
        embed = discord.Embed(
            title="💰 Resumo do Loot",
            color=0xffd700,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="💎 Valor Total", value=f"{total:,}", inline=True)
        embed.add_field(name="🪙 Sacolinhas", value=f"{sacolinhas:,}", inline=True)
        embed.add_field(name="📊 Taxa", value=f"{taxa}%", inline=True)
        embed.add_field(name="💰 Valor Líquido", value=f"{liquido:,}", inline=True)
        embed.add_field(name="👥 Participantes", value=f"{participantes}", inline=True)
        embed.add_field(name="📤 Por Pessoa", value=f"{por_pessoa:,}", inline=True)
        
        return embed
    
    @staticmethod
    def balance_list(saldos_info):
        """Create a balance list embed"""
        embed = discord.Embed(
            title="📒 Saldos Atuais",
            color=0x00ff00,
            timestamp=datetime.utcnow()
        )
        
        if not saldos_info:
            embed.description = "📭 Nenhum saldo registrado."
            return embed
        
        # Sort by balance descending
        sorted_saldos = sorted(saldos_info, key=lambda x: x['saldo'], reverse=True)
        
        balance_text = ""
        for i, info in enumerate(sorted_saldos[:20], 1):  # Show top 20
            balance_text += f"{i}. **{info['name']}** - {info['saldo']:,}\n"
        
        embed.description = balance_text
        
        if len(saldos_info) > 20:
            embed.set_footer(text=f"Mostrando top 20 de {len(saldos_info)} usuários")
        
        return embed
