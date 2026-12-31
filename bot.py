import discord
from discord.ext import commands

import os
TOKEN = os.getenv("TOKEN")

MAIN_GUILD_ID = 1501551009661583390    # ID основного сервера
STAFF_GUILD_ID = 1586479942328123454   # ID нового стафф-сервера
STAFF_CHANNEL_ID = 1586479943766908970 # ID канала на стафф-сервере, куда нужен доступ этим ролям

# Роли, которым автоматически откроется доступ к каналу STAFF_CHANNEL_ID
ACCESS_ROLE_NAMES = {
    "Master",
    "Curator",
    "Assistant",
    "Administrator",
    "Administaror",
    "Tech Administrator",
    "Tech Administaror",
    "Staff Administrator",
    "Staff Administator",
    "Global",
    "Angel",
}

intents = discord.Intents.default()
intents.members = True  # Обязательно включить в Developer Portal -> Bot -> Server Members Intent

bot = commands.Bot(command_prefix="!", intents=intents)


async def ensure_channel_access(guild: discord.Guild, role: discord.Role):
    """Автоматически открывает доступ к каналу, если роль есть в списке руководства."""
    if role.name not in ACCESS_ROLE_NAMES:
        return

    channel = guild.get_channel(STAFF_CHANNEL_ID)
    if not channel:
        return

    # Закрываем канал для @everyone, если ещё не закрыт
    everyone_overwrite = channel.overwrites_for(guild.default_role)
    if everyone_overwrite.view_channel is not False:
        await channel.set_permissions(
            guild.default_role,
            view_channel=False,
            send_messages=False,
            connect=False
        )

    # Выдаём доступ нужной роли
    await channel.set_permissions(
        role,
        view_channel=True,
        send_messages=True,
        read_message_history=True,
        connect=True,
        speak=True
    )


async def copy_and_give_roles(staff_member: discord.Member):
    main_guild = bot.get_guild(MAIN_GUILD_ID)
    if not main_guild:
        print("Ошибка: основной сервер не найден.")
        return

    # Получаем участника с основного сервера
    main_member = main_guild.get_member(staff_member.id)
    if not main_member:
        try:
            main_member = await main_guild.fetch_member(staff_member.id)
        except discord.NotFound:
            print(f"Пользователь {staff_member} не найден на основном сервере.")
            return

    staff_guild = staff_member.guild
    existing_roles_by_name = {role.name: role for role in staff_guild.roles}
    roles_to_assign = []

    for main_role in main_member.roles:
        # Пропускаем @everyone и системные роли интеграций/ботов
        if main_role.is_default() or main_role.managed:
            continue

        target_role = existing_roles_by_name.get(main_role.name)

        # Если роли ещё нет на стафф-сервере — создаём её с тем же названием и цветом
        if not target_role:
            target_role = await staff_guild.create_role(
                name=main_role.name,
                colour=main_role.colour,
                hoist=main_role.hoist,
                mentionable=main_role.mentionable,
                reason="Автосоздание роли с основного сервера"
            )
            existing_roles_by_name[target_role.name] = target_role

        # Если роль входит в список руководства — сразу даём ей доступ к каналу
        await ensure_channel_access(staff_guild, target_role)

        if target_role not in staff_member.roles and target_role < staff_guild.me.top_role:
            roles_to_assign.append(target_role)

    if roles_to_assign:
        await staff_member.add_roles(
            *roles_to_assign,
            reason="Автовыдача всех ролей при входе на стафф-сервер"
        )
        print(f"Для {staff_member} выданы роли: {[r.name for r in roles_to_assign]}")


@bot.event
async def on_ready():
    print(f"Бот {bot.user} запущен и готов выдавать роли на стафф-сервере.")


@bot.event
async def on_member_join(member: discord.Member):
    # Срабатывает автоматически при входе любого человека на стафф-сервер
    if member.guild.id != STAFF_GUILD_ID:
        return
    await copy_and_give_roles(member)


bot.run(TOKEN)

