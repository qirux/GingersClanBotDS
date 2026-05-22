import discord
from discord.ext import commands
import aiohttp
import asyncio
import time

# ========== КОНФИГУРАЦИЯ ==========
DISCORD_BOT_TOKEN = 'MTUwNzA1MDgwMTIyNTQwMDU4MQ.GDU22k.kyk6RfwcUoXFMMwGvYzgGVNGO_L6wW-x3wMxJk'

# Основной Telegram API (для привязки/отвязки)
TELEGRAM_API_URL = 'http://gingersclan.bothost.tech'

# ID каналов для логов (замените на свои)
JOIN_LOG_CHANNEL_ID = 1506648487109066793   # <-- канал для входов
LEAVE_LOG_CHANNEL_ID = 1506648516037050488  # <-- канал для выходов

# Список серверов для мониторинга в команде /ping
MONITORED_SERVERS = [
    {"name": "@GingersClan Bot", "url": "http://gingersclan.bothost.tech"},
    {"name": "GingersClan Anketa Bot", "url": "http://gingersclananketa.bothost.tech"}
]

# ==================================

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='/', intents=intents)
start_time = time.time()

async def call_api(endpoint, data=None, method='POST'):
    async with aiohttp.ClientSession() as session:
        url = f"{TELEGRAM_API_URL}/{endpoint}"
        if method == 'GET':
            async with session.get(url) as resp:
                return await resp.json()
        else:
            async with session.post(url, json=data or {}) as resp:
                try:
                    return await resp.json()
                except:
                    return {'error': 'Invalid response'}

async def check_server_status(server_url, timeout=5):
    try:
        start = time.time()
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{server_url}/health", timeout=timeout) as resp:
                latency = round((time.time() - start) * 1000)
                if resp.status == 200:
                    try:
                        data = await resp.json()
                        if data.get('status') == 'ok':
                            return "✅ Работает", latency, None
                        else:
                            return "⚠️ Неизвестный статус", latency, None
                    except:
                        return "⚠️ Неверный ответ", latency, None
                else:
                    return f"❌ HTTP {resp.status}", latency, None
    except asyncio.TimeoutError:
        return "❌ Таймаут", None, "Timeout"
    except Exception as e:
        return "❌ Ошибка", None, str(e)

@bot.event
async def on_ready():
    print(f'✅ Discord бот запущен как {bot.user}')
    await bot.change_presence(status=discord.Status.dnd, activity=discord.Game(name="Roblox"))

# ========== СОБЫТИЯ ВХОДА/ВЫХОДА В РАЗНЫЕ КАНАЛЫ ==========
@bot.event
async def on_member_join(member):
    channel = bot.get_channel(JOIN_LOG_CHANNEL_ID)
    if not channel:
        print(f"❌ Канал для входов с ID {JOIN_LOG_CHANNEL_ID} не найден!")
        return

    embed = discord.Embed(
        title="👋 Добро пожаловать!",
        description=f"{member.mention} присоединился к серверу",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Имя пользователя", value=f"{member.name}#{member.discriminator}" if member.discriminator != '0' else member.name, inline=True)
    embed.add_field(name="ID", value=member.id, inline=True)
    if member.avatar:
        embed.set_thumbnail(url=member.avatar.url)
    embed.set_footer(text=f"Теперь на сервере {len(member.guild.members)} участников")
    await channel.send(embed=embed)

@bot.event
async def on_member_remove(member):
    channel = bot.get_channel(LEAVE_LOG_CHANNEL_ID)
    if not channel:
        print(f"❌ Канал для выходов с ID {LEAVE_LOG_CHANNEL_ID} не найден!")
        return

    embed = discord.Embed(
        title="👋 Пользователь ушёл",
        description=f"{member.mention} (`{member.name}`) покинул сервер",
        color=discord.Color.red(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="ID", value=member.id, inline=True)
    if member.avatar:
        embed.set_thumbnail(url=member.avatar.url)
    embed.set_footer(text=f"Теперь на сервере {len(member.guild.members)} участников")
    await channel.send(embed=embed)

# ========== КОМАНДЫ (только в ЛС) ==========
@bot.command(name='discord_account')
async def discord_account(ctx):
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("Используйте эту команду в личных сообщениях бота")
        return
    discord_id = str(ctx.author.id)
    user = ctx.author
    discord_info = {
        "username": user.name,
        "global_name": user.global_name,
        "avatar": str(user.avatar.url) if user.avatar else None
    }
    resp = await call_api('generate_code', {
        'discord_id': discord_id,
        'discord_info': discord_info
    })
    if 'error' in resp:
        if resp['error'] == 'already_linked':
            await ctx.send(f"✅ Ваш Discord аккаунт уже привязан к Telegram ID `{resp.get('telegram_id')}`.")
        else:
            await ctx.send(f"❌ Ошибка: {resp['error']}")
        return
    code = resp['code']
    await ctx.send(
        f"🔐 Ваш код привязки: **{code}**\n"
        f"Перейдите в Telegram группу и отправьте этот код одним сообщением\n"
        f"Код действителен 5 минут"
    )

@bot.command(name='unlink')
@commands.has_permissions(administrator=True)
async def unlink(ctx):
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("Пожалуйста, используйте эту команду в личных сообщениях бота.")
        return
    discord_id = str(ctx.author.id)
    resp = await call_api('unlink', {'discord_id': discord_id})
    if 'error' in resp:
        await ctx.send(f"❌ Ошибка: {resp['error']}")
    else:
        await ctx.send("✅ Ваш Discord аккаунт отвязан от Telegram")

@bot.command(name='ping')
async def ping(ctx):
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("Эта команда доступна только в личных сообщениях")
        return

    discord_latency = round(bot.latency * 1000)
    uptime_seconds = int(time.time() - start_time)
    uptime_str = f"{uptime_seconds // 3600}ч {(uptime_seconds % 3600) // 60}м {uptime_seconds % 60}с"

    embed = discord.Embed(title="🏓 Pong! Статус системы", color=discord.Color.green())
    embed.add_field(
        name="Discord бот",
        value=f"Пинг: {discord_latency} ms\nАптайм: {uptime_str}",
        inline=False
    )

    for server in MONITORED_SERVERS:
        status, latency, error = await check_server_status(server["url"])
        if latency is not None:
            value = f"{status} (задержка: {latency} ms)"
        else:
            value = f"{status}" + (f" — {error}" if error else "")
        embed.add_field(
            name=server["name"],
            value=value,
            inline=False
        )

    embed.set_footer(text="GC | Бот | Мониторинг")
    await ctx.send(embed=embed)

if __name__ == '__main__':
    bot.run(DISCORD_BOT_TOKEN)