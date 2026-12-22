import os
import re
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import discord
from discord.ext import commands
from datetime import timedelta

# --- HÅLL BOTEN VAKEN FÖR RENDER + UPTIMEROBOT ---
class KeepAliveHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Sosso Bot is alive!")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        return

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), KeepAliveHandler)
    server.serve_forever()

threading.Thread(target=run_web_server, daemon=True).start()
# -------------------------------------------------

TOKEN = os.getenv("TOKEN")
if not TOKEN and os.path.exists("token.txt"):
    with open("token.txt", "r", encoding="utf-8") as f:
        TOKEN = f.read().strip()

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="?", intents=intents)

def parse_duration(duration_str: str) -> int:
    matches = re.findall(
        r"(\d+)\s*(s|sek|sekund|sekunder|m|min|minut|minuter|h|t|tim|timme|timmar|d|dag|dagar|w|v|vecka|veckor)\b",
        duration_str.lower()
    )
    if not matches:
        return 0

    units = {
        "s": 1, "sek": 1, "sekund": 1, "sekunder": 1,
        "m": 60, "min": 60, "minut": 60, "minuter": 60,
        "h": 3600, "t": 3600, "tim": 3600, "timme": 3600, "timmar": 3600,
        "d": 86400, "dag": 86400, "dagar": 86400,
        "w": 604800, "v": 604800, "vecka": 604800, "veckor": 604800,
    }

    total_seconds = 0
    for amount, unit in matches:
        total_seconds += int(amount) * units[unit]
    return total_seconds

@bot.event
async def on_ready():
    print(f"Sosso Bot online som {bot.user}!")
    print("Prefix: ?")

# --- MODERERINGSKOMMANDON ---

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="Ingen anledning angiven"):
    await member.ban(reason=reason)
    await ctx.send(f"🔨 {member} har bannats.\nAnledning: {reason}")

@bot.command()
@commands.has_permissions(ban_members=True)
async def unban(ctx, user_id: int):
    user = await bot.fetch_user(user_id)
    await ctx.guild.unban(user)
    await ctx.send(f"✅ {user} har avbannats.")

@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="Ingen anledning angiven"):
    await member.kick(reason=reason)
    await ctx.send(f"👢 {member} har sparkats ut.\nAnledning: {reason}")

@bot.command()
@commands.has_permissions(moderate_members=True)
async def mute(ctx, member: discord.Member, duration: str, *, reason="Ingen anledning angiven"):
    seconds = parse_duration(duration)

    if seconds <= 0:
        return await ctx.send("❌ Ogiltig tid! Använd t.ex. `30s`, `10m`, `2h`, `3d` eller `1w` (eller `\"2 veckor\"`).")

    if seconds > 2419200:
        return await ctx.send("❌ Maxtiden för timeout i Discord är **28 dagar** (`4w`).")

    await member.timeout(timedelta(seconds=seconds), reason=reason)
    await ctx.send(f"🔇 {member.mention} har fått timeout i **{duration}**.\nAnledning: {reason}")

@bot.command()
@commands.has_permissions(moderate_members=True)
async def unmute(ctx, member: discord.Member):
    await member.timeout(None)
    await ctx.send(f"🔊 Timeout borttagen för {member}.")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 100):
    if amount <= 0:
        return await ctx.send("Ange ett tal större än 0!", delete_after=3)

    deleted = await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"🧹 Rensade {len(deleted) - 1} meddelanden.", delete_after=3)

@bot.command()
@commands.has_permissions(manage_roles=True)
async def roleadd(ctx, member: discord.Member, role: discord.Role):
    if role >= ctx.guild.me.top_role:
        return await ctx.send("❌ Jag kan inte ge ut en roll som ligger högre eller lika högt som min egen roll.")

    await member.add_roles(role)
    await ctx.send(f"✅ Rollen **{role.name}** har getts till {member.mention}.")

@bot.command()
@commands.has_permissions(manage_roles=True)
async def roleremove(ctx, member: discord.Member, role: discord.Role):
    if role >= ctx.guild.me.top_role:
        return await ctx.send("❌ Jag kan inte ta bort en roll som ligger högre eller lika högt som min egen roll.")

    await member.remove_roles(role)
    await ctx.send(f"✅ Rollen **{role.name}** har tagits bort från {member.mention}.")

@bot.command()
@commands.has_permissions(ban_members=True)
async def bans(ctx):
    entries = [entry async for entry in ctx.guild.bans()]

    if not entries:
        return await ctx.send("Det finns inga bannade medlemmar!")

    for start in range(0, len(entries), 20):
        embed = discord.Embed(
            title="🐾 Sosso Bot – Bannade medlemmar",
            description=f"Totalt bannade: **{len(entries)}**",
            color=discord.Color.red()
        )

        for entry in entries[start:start + 20]:
            embed.add_field(
                name=str(entry.user),
                value=f"User ID: `{entry.user.id}`",
                inline=False
            )

        await ctx.send(embed=embed)

# --- ALLMÄNNA KOMMANDON ---

@bot.command()
async def roles(ctx):
    role_list = "\n".join(
        f"• {role.name} — `{role.id}`"
        for role in ctx.guild.roles
    )

    embed = discord.Embed(
        title="🐾 Sosso Bot – Serverroller",
        description=role_list[:4000],
        color=discord.Color.blurple()
    )

    await ctx.send(embed=embed)

@bot.command()
async def userinfo(ctx, member: discord.Member = None):
    member = member or ctx.author

    embed = discord.Embed(
        title=f"User Information – {member}",
        color=discord.Color.blurple()
    )

    embed.add_field(name="User ID", value=str(member.id))
    embed.add_field(name="Nickname", value=member.display_name)
    embed.add_field(name="Account created", value=discord.utils.format_dt(member.created_at, style="D"))
    embed.add_field(name="Joined server", value=discord.utils.format_dt(member.joined_at, style="D"))
    embed.set_thumbnail(url=member.display_avatar.url)

    await ctx.send(embed=embed)

# --- FELHANTERING ---

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ Du saknar behörighet.")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("❌ Medlemmen hittades inte.")
    elif isinstance(error, commands.RoleNotFound):
        await ctx.send("❌ Rollen hittades inte.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("❌ Du saknar ett argument. Använd ?help.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Felaktigt argument.")
    elif isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, discord.Forbidden):
        await ctx.send("❌ Sosso Bot saknar Discord-behörighet eller rollåtkomst.")
    elif isinstance(error, discord.HTTPException):
        await ctx.send("❌ Discord kunde inte utföra åtgärden.")
    else:
        await ctx.send("❌ Ett oväntat fel uppstod.")
        print(f"Fel: {error}")

bot.run(TOKEN)
