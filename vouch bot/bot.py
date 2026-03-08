import discord
from discord.ext import commands, tasks
import json
import os
import random
from datetime import datetime
from keep_alive import keep_alive

# -------------------- INTENTS --------------------
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# -------------------- FILES --------------------
TRADES_FILE = "trades.json"
VOUCHED_FILE = "vouched_for.json"
VOUCH_COUNT_FILE = "vouch_counts.json"

# -------------------- CONFIG --------------------
vouch_name = "Member"
OUTPUT_CHANNEL_ID = 1464980293348884716
vouch_interval = 5

# -------------------- JSON HELPERS --------------------
def load_json(file):
    if not os.path.exists(file):
        return {} if "count" in file else []
    with open(file, "r") as f:
        return json.load(f)

def save_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=4)

# -------------------- TRADE COMMANDS --------------------
@bot.command()
@commands.has_permissions(administrator=True)
async def addtrade(ctx, *, description: str):
    trades = load_json(TRADES_FILE)
    trades.append(description)
    save_json(TRADES_FILE, trades)
    await ctx.send(f"✅ Trade added: `{description}`")

@bot.command()
@commands.has_permissions(administrator=True)
async def removetrade(ctx, *, description: str):
    trades = load_json(TRADES_FILE)
    if description in trades:
        trades.remove(description)
        save_json(TRADES_FILE, trades)
        await ctx.send(f"✅ Trade removed: `{description}`")
    else:
        await ctx.send(f"❌ Trade not found: `{description}`")

@bot.command()
async def listtrades(ctx):
    trades = load_json(TRADES_FILE)

    if not trades:
        await ctx.send("No trades available.")
        return

    embed = discord.Embed(title="📋 Trades List", color=discord.Color.green())

    for t in trades:
        embed.add_field(name="Trade", value=t, inline=False)

    await ctx.send(embed=embed)

# -------------------- VOUCHED USERS --------------------
@bot.command()
@commands.has_permissions(administrator=True)
async def addvouched(ctx, user_id: int):
    users = load_json(VOUCHED_FILE)

    if user_id not in users:
        users.append(user_id)
        save_json(VOUCHED_FILE, users)
        await ctx.send(f"✅ Added user ID: {user_id}")
    else:
        await ctx.send("User already exists.")

@bot.command()
@commands.has_permissions(administrator=True)
async def removevouched(ctx, user_id: int):
    users = load_json(VOUCHED_FILE)

    if user_id in users:
        users.remove(user_id)
        save_json(VOUCHED_FILE, users)
        await ctx.send(f"✅ Removed {user_id}")
    else:
        await ctx.send("User not found.")

@bot.command()
async def listvouched(ctx):
    users = load_json(VOUCHED_FILE)

    if not users:
        await ctx.send("No vouched users.")
        return

    embed = discord.Embed(title="📋 Vouched Users", color=discord.Color.blue())

    for u in users:
        embed.add_field(name="User ID", value=u, inline=False)

    await ctx.send(embed=embed)

# -------------------- VOUCH COUNT --------------------
@bot.command()
async def vouchcount(ctx, user: discord.User):
    counts = load_json(VOUCH_COUNT_FILE)
    count = counts.get(str(user.id), 0)

    await ctx.send(f"📊 {user.name} has **{count}** vouches.")

@bot.command()
@commands.has_permissions(administrator=True)
async def addvouchcount(ctx, user: discord.User, amount: int = 1):
    counts = load_json(VOUCH_COUNT_FILE)

    counts[str(user.id)] = counts.get(str(user.id), 0) + amount

    save_json(VOUCH_COUNT_FILE, counts)

    await ctx.send(f"Added {amount} vouches to {user.name}")

@bot.command()
@commands.has_permissions(administrator=True)
async def removevouchcount(ctx, user: discord.User, amount: int = 1):
    counts = load_json(VOUCH_COUNT_FILE)

    counts[str(user.id)] = max(0, counts.get(str(user.id), 0) - amount)

    save_json(VOUCH_COUNT_FILE, counts)

    await ctx.send(f"Removed {amount} vouches from {user.name}")

# -------------------- AUTO VOUCH LOOP --------------------
@tasks.loop(minutes=1)
async def auto_vouch_loop():

    channel = bot.get_channel(OUTPUT_CHANNEL_ID)

    if channel is None:
        print("Channel not found")
        return

    trades = load_json(TRADES_FILE)
    users = load_json(VOUCHED_FILE)
    counts = load_json(VOUCH_COUNT_FILE)

    if not trades or not users:
        print("Missing trades or users")
        return

    trade_desc = random.choice(trades)
    vouched_user = random.choice(users)

    counts[str(vouched_user)] = counts.get(str(vouched_user), 0) + 1

    save_json(VOUCH_COUNT_FILE, counts)

    embed = discord.Embed(
        title="🚀 VOUCH",
        color=discord.Color.blue(),
        timestamp=datetime.utcnow()
    )

    embed.description = f"{vouch_name} vouched for <@{vouched_user}>"

    embed.add_field(
        name="🔄 TRADE",
        value=f"```{trade_desc}```",
        inline=False
    )

    embed.add_field(
        name="📊 Total Vouches",
        value=counts[str(vouched_user)],
        inline=False
    )

    embed.set_footer(text="Trade Center Vouch System")

    await channel.send(embed=embed)

@auto_vouch_loop.before_loop
async def before_auto_vouch():
    await bot.wait_until_ready()

async def start_auto_vouch():
    auto_vouch_loop.change_interval(minutes=vouch_interval)

    if not auto_vouch_loop.is_running():
        auto_vouch_loop.start()

# -------------------- LOOP COMMANDS --------------------
@bot.command()
@commands.has_permissions(administrator=True)
async def startvouch(ctx):

    await start_auto_vouch()

    await ctx.send(f"Auto vouch started every {vouch_interval} minutes")

@bot.command()
@commands.has_permissions(administrator=True)
async def stopvouch(ctx):

    if auto_vouch_loop.is_running():
        auto_vouch_loop.cancel()
        await ctx.send("Auto vouch stopped")

@bot.command()
@commands.has_permissions(administrator=True)
async def setinterval(ctx, minutes: int):

    global vouch_interval

    if minutes < 1:
        await ctx.send("Minimum 1 minute")
        return

    vouch_interval = minutes

    if auto_vouch_loop.is_running():
        auto_vouch_loop.cancel()
        auto_vouch_loop.change_interval(minutes=vouch_interval)
        auto_vouch_loop.start()

    await ctx.send(f"Interval updated to {minutes} minutes")

# -------------------- EVENTS --------------------
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    await start_auto_vouch()

# -------------------- START BOT --------------------
keep_alive()

TOKEN = os.getenv("TOKEN")

try:
    bot.run(TOKEN)
except Exception as e:
    print("Bot crashed:", e)
