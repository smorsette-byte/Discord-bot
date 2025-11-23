import discord
from discord import app_commands
import json
import os
import sqlite3

from datetime import datetime
from typing import Optional

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

class RuleReminderBot(discord.Client):
    def __init__(self, intents):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.active_threads = {}
        self.setup_database()
        self.config = self.load_config()
        
    def load_config(self):
        try:
            with open('config.json', 'r') as f:
                config = json.load(f)
                # Migrate old single role format to new array format
                if 'bot_user_role_id' in config and 'bot_user_role_ids' not in config:
                    old_role_id = config.pop('bot_user_role_id')
                    config['bot_user_role_ids'] = [old_role_id] if old_role_id else []
                    self.save_config_direct(config)
                return config
        except FileNotFoundError:
            return {
                "bot_user_role_ids": [],
                "log_channel_id": None,
                "reminder_templates": {}
            }
    
    def save_config_direct(self, config):
        with open('config.json', 'w') as f:
            json.dump(config, f, indent=2)
    
    def save_config(self):
        with open('config.json', 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def setup_database(self):
        import sqlite3 
        self.db_conn = sqlite3.connect('templates.db')
        self.db_cursor = self.db_conn.cursor()

        self.db_cursor.execute("""
            CREATE TABLE IF NOT EXISTS templates (
                name TEXT PRIMARY KEY,
                message TEXT NOT NULL,
                admin_id INTEGER
            )
        """)
        
        self.db_cursor.execute("""
            CREATE TABLE IF NOT EXISTS active_threads (
                thread_id INTEGER PRIMARY KEY,
                reminded_user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                template TEXT NOT NULL,
                log_message_id INTEGER,
                log_thread_id INTEGER
            )
        """)
        
        # Migrate existing table if columns don't exist
        self.db_cursor.execute("PRAGMA table_info(active_threads)")
        columns = [row[1] for row in self.db_cursor.fetchall()]
        if 'log_message_id' not in columns:
            try:
                self.db_cursor.execute("ALTER TABLE active_threads ADD COLUMN log_message_id INTEGER")
            except sqlite3.OperationalError:
                pass
        if 'log_thread_id' not in columns:
            try:
                self.db_cursor.execute("ALTER TABLE active_threads ADD COLUMN log_thread_id INTEGER")
            except sqlite3.OperationalError:
                pass
        
        self.db_conn.commit()
        print("Template database initialized.")
        self.load_active_threads()
        
    def load_active_threads(self):
        self.db_cursor.execute("SELECT * FROM active_threads")
        rows = self.db_cursor.fetchall()
        for row in rows:
            if len(row) == 6:
                thread_id, reminded_user_id, moderator_id, template, log_message_id, log_thread_id = row
            elif len(row) == 5:
                thread_id, reminded_user_id, moderator_id, template, log_message_id = row
                log_thread_id = None
            else:
                thread_id, reminded_user_id, moderator_id, template = row
                log_message_id = None
                log_thread_id = None
            self.active_threads[thread_id] = {
                'reminded_user_id': reminded_user_id,
                'moderator_id': moderator_id,
                'template': template,
                'log_message_id': log_message_id,
                'log_thread_id': log_thread_id
            }
    
    def save_active_thread(self, thread_id: int, reminded_user_id: int, moderator_id: int, template: str, log_message_id: Optional[int] = None, log_thread_id: Optional[int] = None):
        self.db_cursor.execute(
            "INSERT OR REPLACE INTO active_threads (thread_id, reminded_user_id, moderator_id, template, log_message_id, log_thread_id) VALUES (?, ?, ?, ?, ?, ?)",
            (thread_id, reminded_user_id, moderator_id, template, log_message_id, log_thread_id)
        )
        self.db_conn.commit()
        self.active_threads[thread_id] = {
            'reminded_user_id': reminded_user_id,
            'moderator_id': moderator_id,
            'template': template,
            'log_message_id': log_message_id,
            'log_thread_id': log_thread_id
        }
    
    def has_bot_user_role(self, member: discord.Member) -> bool:
        # Check if user is admin (always allowed)
        if member.guild_permissions.administrator:
            return True
        
        # Check if user has any of the authorized roles
        authorized_role_ids = self.config.get('bot_user_role_ids', [])
        if not authorized_role_ids:
            return False  # No roles configured, deny access (unless admin)
        
        return any(role.id in authorized_role_ids for role in member.roles)
    
    async def create_private_reminder_thread(self, reminder_msg: discord.Message, 
                                            reminded_user: discord.Member,
                                            moderator: discord.Member,
                                            guild: discord.Guild) -> Optional[discord.Thread]:
        try:
            if not isinstance(reminder_msg.channel, discord.TextChannel):
                return None
            
            thread = await reminder_msg.channel.create_thread(
                name=f"🔒 Moderator Discussion - {reminded_user.display_name}",
                type=discord.ChannelType.private_thread,
                auto_archive_duration=1440,
                invitable=False
            )
            
            await thread.add_user(reminded_user)
            await thread.add_user(moderator)
            
            # Add all members with any authorized role
            authorized_role_ids = self.config.get('bot_user_role_ids', [])
            for role_id in authorized_role_ids:
                role = guild.get_role(role_id)
                if role:
                    for member in guild.members:
                        if role in member.roles and member.id != moderator.id:
                            try:
                                await thread.add_user(member)
                            except (discord.HTTPException, discord.Forbidden):
                                pass
            
            return thread
        except discord.HTTPException as e:
            print(f"Error creating private thread: {e}")
            return None
    
    async def log_reminder(self, guild: discord.Guild, moderator: discord.Member, 
                          reminded_user: discord.Member, message: str, 
                          template_name: Optional[str] = None, 
                          original_message: Optional[discord.Message] = None):
        if not self.config.get('log_channel_id'):
            return (None, None)
        
        log_channel = guild.get_channel(self.config['log_channel_id'])
        if not log_channel or not isinstance(log_channel, discord.TextChannel):
            return (None, None)
        
        embed = discord.Embed(
            title="📝 Reminder Sent",
            color=discord.Color.orange(),
            timestamp=datetime.now()
        )
        embed.add_field(name="Moderator", value=moderator.mention, inline=True)
        embed.add_field(name="User Reminded", value=reminded_user.mention, inline=True)
        embed.add_field(name="Template", value=template_name or "Custom", inline=True)
        embed.add_field(name="Message", value=message[:1000], inline=False)
        
        if original_message:
            embed.add_field(
                name="Referenced Message", 
                value=f"[Jump to message]({original_message.jump_url})", 
                inline=False
            )
        
        log_msg = await log_channel.send(embed=embed)
        
        # Create a thread on the log message for thread replies
        try:
            log_thread = await log_msg.create_thread(
                name=f"📋 Replies - {reminded_user.display_name}",
                auto_archive_duration=1440
            )
            return (log_msg.id, log_thread.id)
        except discord.HTTPException:
            return (log_msg.id, None)
    
    async def log_thread_reply(self, guild: discord.Guild, author: discord.Member, 
                              thread: discord.Thread, message_content: str, is_from_command: bool = False):
        if not self.config.get('log_channel_id'):
            return
        
        log_channel = guild.get_channel(self.config['log_channel_id'])
        if not log_channel or not isinstance(log_channel, discord.TextChannel):
            return
        
        # Get reminder context from active threads
        thread_info = self.active_threads.get(thread.id)
        
        # Determine if this is a user reply or moderator reply
        # is_from_command=True means they used /reply command (moderator)
        # is_from_command=False means they posted naturally in thread (user)
        if is_from_command:
            title = f"👮 MODERATOR REPLY - {author.name}"
            color = discord.Color.blue()
            sender_type = "Moderator"
        else:
            title = f"👤 USER REPLY - {author.name}"
            color = discord.Color.green()
            sender_type = "User"
        
        embed = discord.Embed(
            title=title,
            color=color,
            timestamp=datetime.now()
        )
        embed.add_field(name="Sender Type", value=sender_type, inline=True)
        embed.add_field(name="Sent By", value=author.mention, inline=True)
        
        # Add reminder context if available
        if thread_info:
            reminded_user_id = thread_info.get('reminded_user_id')
            template = thread_info.get('template')
            reminded_user = guild.get_member(reminded_user_id)
            
            if reminded_user:
                embed.add_field(name="Reminded User", value=reminded_user.mention, inline=True)
            if template:
                embed.add_field(name="Template", value=template, inline=True)
        
        embed.add_field(name="Message", value=message_content[:1000], inline=False)
        
        # Post to the thread under the log message
        if thread_info and thread_info.get('log_thread_id'):
            try:
                log_thread = client.get_channel(thread_info['log_thread_id'])
                if log_thread is None:
                    log_thread = await client.fetch_channel(thread_info['log_thread_id'])
                if isinstance(log_thread, discord.Thread):
                    await log_thread.send(embed=embed)
                else:
                    await log_channel.send(embed=embed)
            except (discord.NotFound, discord.HTTPException, discord.Forbidden):
                # Fallback to regular send if thread not found
                await log_channel.send(embed=embed)
        else:
            await log_channel.send(embed=embed)
    
    async def setup_hook(self):
        await self.tree.sync()
        print("Commands synced!")

client = RuleReminderBot(intents=intents)

@client.event
async def on_ready():
    if client.user:
        print(f'Logged in as {client.user} (ID: {client.user.id})')
    print('------')
    print('Bot is ready!')
    print('Available commands:')
    print('- /setup - Configure the bot log channel')
    print('- /addrole - Add a role that can use bot commands')
    print('- /removerole - Remove a role that can use bot commands')
    print('- /listroles - List all authorized roles')
    print('- /remind - Send a reminder with a template')
    print('- /customremind - Send a custom reminder')
    print('- /reply - Reply anonymously in a reminder thread')
    print('- /addtemplate - Add a new reminder template')
    print('- /listtemplates - List all available templates')
    print('- /deletetemplate - Delete a template')
    print('------')

@client.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    
    if isinstance(message.channel, discord.Thread):
        if message.channel.id in client.active_threads:
            thread_info = client.active_threads[message.channel.id]
            reminded_user_id = thread_info.get('reminded_user_id')
            
            if message.author.id == reminded_user_id and message.guild and isinstance(message.author, discord.Member):
                await client.log_thread_reply(
                    message.guild,
                    message.author,
                    message.channel,
                    message.content,
                    is_from_command=False
                )

async def template_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    templates = client.config.get('reminder_templates', {})
    choices = [
        app_commands.Choice(name=template_id, value=template_id)
        for template_id in templates.keys()
        if current.lower() in template_id.lower()
    ]
    return choices[:25]

async def member_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    if not interaction.guild:
        return []
    
    members = interaction.guild.members
    choices = [
        app_commands.Choice(name=member.display_name, value=str(member.id))
        for member in members
        if not member.bot and current.lower() in member.display_name.lower()
    ]
    return choices[:25]

@client.tree.command(name="setup", description="Configure the bot log channel (Admin only)")
@app_commands.describe(
    log_channel="The channel where reminders will be logged"
)
@app_commands.guild_only()
async def setup(interaction: discord.Interaction, log_channel: discord.TextChannel):
    if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        return
    
    client.config['log_channel_id'] = log_channel.id
    client.save_config()
    
    embed = discord.Embed(
        title="✅ Bot Configured",
        description="The bot has been successfully configured!",
        color=discord.Color.green()
    )
    embed.add_field(name="Log Channel", value=log_channel.mention, inline=False)
    embed.add_field(name="Note", value="Use `/addrole` to add roles that can use the bot commands.", inline=False)
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@client.tree.command(name="addrole", description="Add a role that can use bot commands (Admin only)")
@app_commands.describe(role="The role to add")
@app_commands.guild_only()
async def addrole(interaction: discord.Interaction, role: discord.Role):
    if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        return
    
    authorized_role_ids = client.config.get('bot_user_role_ids', [])
    
    if role.id in authorized_role_ids:
        await interaction.response.send_message(f"The role {role.mention} is already authorized.", ephemeral=True)
        return
    
    authorized_role_ids.append(role.id)
    client.config['bot_user_role_ids'] = authorized_role_ids
    client.save_config()
    
    embed = discord.Embed(
        title="✅ Role Added",
        description=f"The role {role.mention} can now use bot commands.",
        color=discord.Color.green()
    )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@client.tree.command(name="removerole", description="Remove a role that can use bot commands (Admin only)")
@app_commands.describe(role="The role to remove")
@app_commands.guild_only()
async def removerole(interaction: discord.Interaction, role: discord.Role):
    if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        return
    
    authorized_role_ids = client.config.get('bot_user_role_ids', [])
    
    if role.id not in authorized_role_ids:
        await interaction.response.send_message(f"The role {role.mention} is not authorized.", ephemeral=True)
        return
    
    authorized_role_ids.remove(role.id)
    client.config['bot_user_role_ids'] = authorized_role_ids
    client.save_config()
    
    embed = discord.Embed(
        title="✅ Role Removed",
        description=f"The role {role.mention} can no longer use bot commands.",
        color=discord.Color.green()
    )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@client.tree.command(name="listroles", description="List all authorized roles (Admin only)")
@app_commands.guild_only()
async def listroles(interaction: discord.Interaction):
    if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        return
    
    authorized_role_ids = client.config.get('bot_user_role_ids', [])
    
    if not authorized_role_ids:
        await interaction.response.send_message("No roles are currently authorized. Use `/addrole` to add one.", ephemeral=True)
        return
    
    embed = discord.Embed(
        title="🔐 Authorized Roles",
        description="Roles that can use bot commands:",
        color=discord.Color.blue()
    )
    
    for role_id in authorized_role_ids:
        role = interaction.guild.get_role(role_id) if interaction.guild else None
        if role:
            embed.add_field(name=role.name, value=role.mention, inline=False)
        else:
            embed.add_field(name="Unknown Role", value=f"ID: {role_id} (role was deleted)", inline=False)
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@client.tree.command(name="remind", description="Send a reminder using a template")
@app_commands.describe(
    user="The user to remind",
    template="The reminder template to use",
    message_link="Optional: Link to the message that needs attention"
)
@app_commands.autocomplete(user=member_autocomplete, template=template_autocomplete)
@app_commands.guild_only()
async def remind(interaction: discord.Interaction, user: str, 
                 template: str, message_link: Optional[str] = None):
    if not isinstance(interaction.user, discord.Member):
        return
    
    if not client.has_bot_user_role(interaction.user):
        await interaction.response.send_message(
            "You don't have permission to use this command.", 
            ephemeral=True
        )
        return
    
    # Convert user ID string to member object
    try:
        user_id = int(user)
        reminded_user = interaction.guild.get_member(user_id) if interaction.guild else None
        if not reminded_user:
            await interaction.response.send_message("User not found.", ephemeral=True)
            return
    except (ValueError, AttributeError):
        await interaction.response.send_message("Invalid user selection.", ephemeral=True)
        return
    
    if reminded_user.bot:
        await interaction.response.send_message("Cannot send reminders to bots.", ephemeral=True)
        return
    
    if template not in client.config['reminder_templates']:
        await interaction.response.send_message(
            f"Template '{template}' not found. Use `/listtemplates` to see available templates.",
            ephemeral=True
        )
        return
    
    await interaction.response.send_message("Processing reminder...", ephemeral=True)
    
    template_data = client.config['reminder_templates'][template]
    message_content = template_data['message']
    
    referenced_message = None
    if message_link:
        try:
            parts = message_link.split('/')
            channel_id = int(parts[-2])
            message_id = int(parts[-1])
            channel = interaction.guild.get_channel(channel_id) if interaction.guild else None
            if channel and isinstance(channel, discord.TextChannel):
                referenced_message = await channel.fetch_message(message_id)
        except:
            pass
    
    if not isinstance(interaction.channel, discord.TextChannel):
        return
    
    embed = discord.Embed(
        title="🔔 Reminder",
        description=message_content,
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    embed.set_footer(text="Sent anonymously by the moderation team")
    
    content = f"{reminded_user.mention}"
    if referenced_message:
        content += f" regarding [this message]({referenced_message.jump_url})"
    
    reminder_msg = await interaction.channel.send(content=content, embed=embed)
    
    if not interaction.guild:
        return
    
    thread = await client.create_private_reminder_thread(
        reminder_msg,
        reminded_user,
        interaction.user,
        interaction.guild
    )
    
    if not thread:
        return
    
    authorized_role_ids = client.config.get('bot_user_role_ids', [])
    role_mentions = []
    if interaction.guild:
        for role_id in authorized_role_ids:
            role = interaction.guild.get_role(role_id)
            if role:
                role_mentions.append(role.mention)
    
    bot_role_mention = ", ".join(role_mentions) if role_mentions else "moderators"
    
    privacy_embed = discord.Embed(
        title="🔒 Private Discussion Thread",
        description=f"{reminded_user.mention} This is a private thread for discussing [the reminder]({reminder_msg.jump_url}) with the moderation team.",
        color=discord.Color.purple()
    )
    privacy_embed.add_field(
        name="Privacy",
        value=f"This is a **true private thread**. Only {reminded_user.mention}, members with roles ({bot_role_mention}), and the bot can see this conversation.",
        inline=False
    )
    privacy_embed.add_field(
        name="Purpose",
        value="Use this space for constructive dialogue about the reminder. Moderators can reply anonymously using `/reply`.",
        inline=False
    )
    
    await thread.send(embed=privacy_embed)
    
    log_message_id = None
    log_thread_id = None
    if interaction.guild:
        log_message_id, log_thread_id = await client.log_reminder(
            interaction.guild,
            interaction.user,
            reminded_user,
            message_content,
            template,
            referenced_message
        )
    
    client.save_active_thread(thread.id, reminded_user.id, interaction.user.id, template, log_message_id, log_thread_id)
    

@client.tree.command(name="customremind", description="Send a custom reminder message")
@app_commands.describe(
    user="The user to remind",
    message="The custom reminder message",
    message_link="Optional: Link to the message that needs attention"
)
@app_commands.autocomplete(user=member_autocomplete)
@app_commands.guild_only()
async def customremind(interaction: discord.Interaction, user: str, 
                       message: str, message_link: Optional[str] = None):
    if not isinstance(interaction.user, discord.Member):
        return
    
    if not client.has_bot_user_role(interaction.user):
        await interaction.response.send_message(
            "You don't have permission to use this command.", 
            ephemeral=True
        )
        return
    
    # Convert user ID string to member object
    try:
        user_id = int(user)
        reminded_user = interaction.guild.get_member(user_id) if interaction.guild else None
        if not reminded_user:
            await interaction.response.send_message("User not found.", ephemeral=True)
            return
    except (ValueError, AttributeError):
        await interaction.response.send_message("Invalid user selection.", ephemeral=True)
        return
    
    if reminded_user.bot:
        await interaction.response.send_message("Cannot send reminders to bots.", ephemeral=True)
        return
    
    if len(message) > 1000:
        await interaction.response.send_message("Message is too long. Please keep it under 1000 characters.", ephemeral=True)
        return
    
    await interaction.response.send_message("Processing reminder...", ephemeral=True)
    
    referenced_message = None
    if message_link:
        try:
            parts = message_link.split('/')
            channel_id = int(parts[-2])
            message_id = int(parts[-1])
            channel = interaction.guild.get_channel(channel_id) if interaction.guild else None
            if channel and isinstance(channel, discord.TextChannel):
                referenced_message = await channel.fetch_message(message_id)
        except:
            pass
    
    if not isinstance(interaction.channel, discord.TextChannel):
        return
    
    embed = discord.Embed(
        title="🔔 Reminder",
        description=message,
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    embed.set_footer(text="Sent anonymously by the moderation team")
    
    content = f"{reminded_user.mention}"
    if referenced_message:
        content += f" regarding [this message]({referenced_message.jump_url})"
    
    reminder_msg = await interaction.channel.send(content=content, embed=embed)
    
    if not interaction.guild:
        return
    
    thread = await client.create_private_reminder_thread(
        reminder_msg,
        reminded_user,
        interaction.user,
        interaction.guild
    )
    
    if not thread:
        return
    
    authorized_role_ids = client.config.get('bot_user_role_ids', [])
    role_mentions = []
    if interaction.guild:
        for role_id in authorized_role_ids:
            role = interaction.guild.get_role(role_id)
            if role:
                role_mentions.append(role.mention)
    
    bot_role_mention = ", ".join(role_mentions) if role_mentions else "moderators"
    
    privacy_embed = discord.Embed(
        title="🔒 Private Discussion Thread",
        description=f"{reminded_user.mention} This is a private thread for discussing [the reminder]({reminder_msg.jump_url}) with the moderation team.",
        color=discord.Color.purple()
    )
    privacy_embed.add_field(
        name="Privacy",
        value=f"This is a **true private thread**. Only {reminded_user.mention}, members with roles ({bot_role_mention}), and the bot can see this conversation.",
        inline=False
    )
    privacy_embed.add_field(
        name="Purpose",
        value="Use this space for constructive dialogue about the reminder. Moderators can reply anonymously using `/reply`.",
        inline=False
    )
    
    await thread.send(embed=privacy_embed)
    
    log_message_id = None
    log_thread_id = None
    if interaction.guild:
        log_message_id, log_thread_id = await client.log_reminder(
            interaction.guild,
            interaction.user,
            reminded_user,
            message,
            None,
            referenced_message
        )
    
    client.save_active_thread(thread.id, reminded_user.id, interaction.user.id, 'custom', log_message_id, log_thread_id)
    

@client.tree.command(name="reply", description="Reply anonymously in a reminder thread")
@app_commands.describe(message="Your anonymous reply")
@app_commands.guild_only()
async def reply(interaction: discord.Interaction, message: str):
    if not isinstance(interaction.user, discord.Member):
        return
    
    # Respond immediately to avoid timeout
    await interaction.response.defer(ephemeral=True)
    
    if not client.has_bot_user_role(interaction.user):
        await interaction.followup.send(
            "You don't have permission to use this command.", 
            ephemeral=True
        )
        return
    
    if not isinstance(interaction.channel, discord.Thread):
        await interaction.followup.send(
            "This command can only be used in reminder threads.",
            ephemeral=True
        )
        return
    
    if interaction.channel.id not in client.active_threads:
        await interaction.followup.send(
            "This doesn't appear to be an active reminder thread.",
            ephemeral=True
        )
        return
    
    embed = discord.Embed(
        description=message,
        color=discord.Color.purple(),
        timestamp=datetime.now()
    )
    embed.set_author(name="Moderation Team", icon_url=interaction.guild.icon.url if interaction.guild and interaction.guild.icon else None)
    
    await interaction.channel.send(embed=embed)
    
    if interaction.guild:
        await client.log_thread_reply(
            interaction.guild,
            interaction.user,
            interaction.channel,
            message,
            is_from_command=True
        )
    
    await interaction.followup.send("✅ Anonymous reply sent", ephemeral=True)

@client.tree.command(name="addtemplate", description="Add a new reminder template")
@app_commands.describe(
    template_name="Short name for the template (lowercase, no spaces)",
    display_name="Display name for the template",
    message="The reminder message"
)
@app_commands.guild_only()
async def addtemplate(interaction: discord.Interaction, template_name: str, 
                     display_name: str, message: str):
    if not isinstance(interaction.user, discord.Member):
        return
    
    if not client.has_bot_user_role(interaction.user):
        await interaction.response.send_message(
            "You don't have permission to use this command.", 
            ephemeral=True
        )
        return
    
    template_name = template_name.lower().replace(' ', '_')
    
    client.config['reminder_templates'][template_name] = {
        'name': display_name,
        'message': message
    }
    client.save_config()
    
    await interaction.response.send_message(
        f"✅ Template '{template_name}' has been added!",
        ephemeral=True
    )

@client.tree.command(name="deletetemplate", description="Delete a reminder template")
@app_commands.describe(template_name="The template to delete")
@app_commands.autocomplete(template_name=template_autocomplete)
@app_commands.guild_only()
async def deletetemplate(interaction: discord.Interaction, template_name: str):
    if not isinstance(interaction.user, discord.Member):
        return
    
    if not client.has_bot_user_role(interaction.user):
        await interaction.response.send_message(
            "You don't have permission to use this command.", 
            ephemeral=True
        )
        return
    
    template_name = template_name.lower().replace(' ', '_')
    
    if template_name not in client.config['reminder_templates']:
        await interaction.response.send_message(
            f"Template '{template_name}' not found.",
            ephemeral=True
        )
        return
    
    deleted_template = client.config['reminder_templates'].pop(template_name)
    client.save_config()
    
    await interaction.response.send_message(
        f"✅ Template '{template_name}' has been deleted!",
        ephemeral=True
    )

@client.tree.command(name="listtemplates", description="List all available reminder templates")
@app_commands.guild_only()
async def listtemplates(interaction: discord.Interaction):
    if not isinstance(interaction.user, discord.Member):
        return
    
    if not client.has_bot_user_role(interaction.user):
        await interaction.response.send_message(
            "You don't have permission to use this command.", 
            ephemeral=True
        )
        return
    
    if not client.config['reminder_templates']:
        await interaction.response.send_message("No templates configured yet.", ephemeral=True)
        return
    
    embed = discord.Embed(
        title="📋 Available Reminder Templates",
        description="Use `/remind <user> <template>` to send a reminder",
        color=discord.Color.purple()
    )
    
    for template_id, template_data in client.config['reminder_templates'].items():
        embed.add_field(
            name=f"**{template_id}** - {template_data['name']}",
            value=template_data['message'][:100] + "..." if len(template_data['message']) > 100 else template_data['message'],
            inline=False
        )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

def main():
    token = os.getenv('DISCORD_BOT_TOKEN')
    
    if not token:
        print("Error: DISCORD_BOT_TOKEN environment variable not set!")
        print("Please add your Discord bot token to the Secrets.")
        return
    
    try:
        client.run(token)
    except discord.LoginFailure:
        print("Error: Invalid Discord bot token!")
    except Exception as e:
        print(f"Error starting bot: {e}")

if __name__ == "__main__":
    main()
