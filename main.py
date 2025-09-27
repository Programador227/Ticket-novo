import discord
from discord.ext import commands
from discord import app_commands

# ================= CONFIG =================
TOKEN = "MTQyMTUyOTYxNTAxNjM5ODkwOA.G0REQg.HjxydLUM82BzcVqFTjKGiDWO4FriktLVSjk88A"
# ==========================================

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

# "Banco de dados" em memória
configs = {}

def get_config(guild_id):
    if guild_id not in configs:
        configs[guild_id] = {
            "staff_role": None,
            "log_channel": None,
            "ticket_category": None
        }
    return configs[guild_id]

# ================= VIEW: MENU =================
class ConfigMenu(discord.ui.View):
    def __init__(self, guild_id):
        super().__init__(timeout=None)
        self.guild_id = guild_id

    @discord.ui.button(label="🎭 Staff", style=discord.ButtonStyle.blurple)
    async def set_staff(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Mencione o cargo da staff:", ephemeral=True)

        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel
        msg = await bot.wait_for("message", check=check)
        role = msg.role_mentions[0] if msg.role_mentions else None

        if role:
            get_config(self.guild_id)["staff_role"] = role.id
            await interaction.followup.send(f"✅ Cargo da staff definido: {role.mention}", ephemeral=True)
        else:
            await interaction.followup.send("⚠️ Nenhum cargo mencionado.", ephemeral=True)

    @discord.ui.button(label="📑 Logs", style=discord.ButtonStyle.green)
    async def set_logs(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Mencione o canal de logs:", ephemeral=True)

        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel
        msg = await bot.wait_for("message", check=check)
        channel = msg.channel_mentions[0] if msg.channel_mentions else None

        if channel:
            get_config(self.guild_id)["log_channel"] = channel.id
            await interaction.followup.send(f"✅ Canal de logs definido: {channel.mention}", ephemeral=True)
        else:
            await interaction.followup.send("⚠️ Nenhum canal mencionado.", ephemeral=True)

    @discord.ui.button(label="📂 Categoria", style=discord.ButtonStyle.gray)
    async def set_category(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Digite o nome da categoria:", ephemeral=True)

        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel
        msg = await bot.wait_for("message", check=check)

        category = discord.utils.get(interaction.guild.categories, name=msg.content)
        if category:
            get_config(self.guild_id)["ticket_category"] = category.id
            await interaction.followup.send(f"✅ Categoria definida: {category.name}", ephemeral=True)
        else:
            await interaction.followup.send("⚠️ Categoria não encontrada.", ephemeral=True)

    @discord.ui.button(label="🎫 Criar Painel", style=discord.ButtonStyle.red)
    async def create_panel(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="🎫 Sistema de Tickets",
            description="Clique no botão abaixo para abrir um ticket com a staff.",
            color=discord.Color.blue()
        )
        await interaction.channel.send(embed=embed, view=TicketView())
        await interaction.response.send_message("✅ Painel criado!", ephemeral=True)

# ================= VIEW: TICKET =================
class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🎟️ Abrir Ticket", style=discord.ButtonStyle.green)
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = get_config(interaction.guild.id)
        guild = interaction.guild

        # Verifica categoria
        category = guild.get_channel(cfg["ticket_category"]) if cfg["ticket_category"] else None
        if not category:
            category = await guild.create_category("TICKETS")
            cfg["ticket_category"] = category.id

        staff_role = guild.get_role(cfg["staff_role"]) if cfg["staff_role"] else None

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)

        channel = await guild.create_text_channel(
            f"ticket-{interaction.user.name}",
            category=category,
            overwrites=overwrites
        )

        await channel.send(
            f"🎟️ Olá {interaction.user.mention}, explique seu problema.\nA equipe da staff foi notificada.",
            view=CloseTicketView()
        )
        await interaction.response.send_message(f"✅ Ticket criado: {channel.mention}", ephemeral=True)

class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="❌ Fechar Ticket", style=discord.ButtonStyle.red)
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        cfg = get_config(interaction.guild.id)
        log_channel = interaction.guild.get_channel(cfg["log_channel"]) if cfg["log_channel"] else None

        messages = [f"{m.author}: {m.content}" async for m in channel.history(limit=100, oldest_first=True)]
        transcript = "\n".join(messages) if messages else "Sem mensagens."

        if log_channel:
            await log_channel.send(
                f"📑 Transcrição do ticket `{channel.name}`\nFechado por: {interaction.user.mention}\n```{transcript[:1900]}```"
            )

        await channel.delete()

# ================= SLASH COMMAND =================
@bot.tree.command(name="menu", description="Abrir painel de configuração do bot")
async def menu(interaction: discord.Interaction):
    guild_id = interaction.guild.id
    cfg = get_config(guild_id)

    embed = discord.Embed(
        title="⚙️ Painel de Configuração",
        description="Use os botões abaixo para configurar o bot.",
        color=discord.Color.blurple()
    )
    embed.add_field(name="🎭 Staff", value=f"<@&{cfg['staff_role']}>" if cfg['staff_role'] else "❌", inline=False)
    embed.add_field(name="📑 Logs", value=f"<#{cfg['log_channel']}>" if cfg['log_channel'] else "❌", inline=False)
    embed.add_field(name="📂 Categoria", value=f"<#{cfg['ticket_category']}>" if cfg['ticket_category'] else "❌", inline=False)

    await interaction.response.send_message(embed=embed, view=ConfigMenu(guild_id), ephemeral=True)

# ================= ON READY =================
@bot.event
async def on_ready():
    await bot.tree.sync()  # sync global para bot público
    print(f"✅ Bot online como {bot.user}")

bot.run(TOKEN)
