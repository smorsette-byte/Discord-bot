import discord
from discord import app_commands
import json
import os
from datetime import datetime

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

class RuleReminderBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.rules = self.load_rules()
        
    def load_rules(self):
        try:
            with open('rules.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {
                "categories": {},
                "custom_message_template": "Hello! This is a friendly anonymous reminder from the moderation team."
            }
    
    async def setup_hook(self):
        await self.tree.sync()
        print("Commands synced!")

client = RuleReminderBot()

@client.event
async def on_ready():
    if client.user:
        print(f'Logged in as {client.user} (ID: {client.user.id})')
    print('------')
    print('Available commands:')
    print('- /remind <user> <rule_category>')
    print('- /listrules')
    print('- /customremind <user> <message>')
    print('------')

@client.tree.command(name="remind", description="Send an anonymous rule reminder to a user")
@app_commands.describe(
    user="The user to remind",
    rule_category="The rule category to remind them about"
)
@app_commands.guild_only()
async def remind(interaction: discord.Interaction, user: discord.Member, rule_category: str):
    if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("You need 'Manage Messages' permission to use this command.", ephemeral=True)
        return
    
    if user.bot:
        await interaction.response.send_message("Cannot send reminders to bots.", ephemeral=True)
        return
    
    rule_category_lower = rule_category.lower()
    
    if rule_category_lower not in client.rules['categories']:
        await interaction.response.send_message(
            f"Rule category '{rule_category}' not found. Use `/listrules` to see available categories.",
            ephemeral=True
        )
        return
    
    rule_info = client.rules['categories'][rule_category_lower]
    
    embed = discord.Embed(
        title="🔔 Friendly Reminder",
        description=rule_info['message'],
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    guild_name = interaction.guild.name if interaction.guild else "Server"
    embed.set_footer(text=f"Sent anonymously from {guild_name} moderation team")
    
    try:
        await user.send(embed=embed)
        
        log_embed = discord.Embed(
            title="✅ Reminder Sent",
            description=f"Anonymous reminder sent to {user.mention}",
            color=discord.Color.green()
        )
        log_embed.add_field(name="Category", value=rule_category, inline=True)
        log_embed.add_field(name="Sent by", value=interaction.user.mention, inline=True)
        
        await interaction.response.send_message(embed=log_embed, ephemeral=True)
        
        print(f"[{datetime.now()}] Reminder sent: {interaction.user} -> {user} | Category: {rule_category}")
        
    except discord.Forbidden:
        await interaction.response.send_message(
            f"Cannot send DM to {user.mention}. They may have DMs disabled.",
            ephemeral=True
        )
    except Exception as e:
        await interaction.response.send_message(
            f"An error occurred: {str(e)}",
            ephemeral=True
        )

@client.tree.command(name="listrules", description="List all available rule categories")
async def listrules(interaction: discord.Interaction):
    if not client.rules['categories']:
        await interaction.response.send_message("No rule categories configured yet.", ephemeral=True)
        return
    
    embed = discord.Embed(
        title="📋 Available Rule Categories",
        description="Use `/remind <user> <category>` to send a reminder",
        color=discord.Color.purple()
    )
    
    for category, info in client.rules['categories'].items():
        embed.add_field(
            name=f"**{category}**",
            value=info['description'],
            inline=False
        )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@client.tree.command(name="customremind", description="Send a custom anonymous reminder to a user")
@app_commands.describe(
    user="The user to remind",
    message="The custom message to send"
)
@app_commands.guild_only()
async def customremind(interaction: discord.Interaction, user: discord.Member, message: str):
    if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("You need 'Manage Messages' permission to use this command.", ephemeral=True)
        return
    
    if user.bot:
        await interaction.response.send_message("Cannot send reminders to bots.", ephemeral=True)
        return
    
    if len(message) > 1000:
        await interaction.response.send_message("Message is too long. Please keep it under 1000 characters.", ephemeral=True)
        return
    
    embed = discord.Embed(
        title="🔔 Friendly Reminder",
        description=message,
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    guild_name = interaction.guild.name if interaction.guild else "Server"
    embed.set_footer(text=f"Sent anonymously from {guild_name} moderation team")
    
    try:
        await user.send(embed=embed)
        
        log_embed = discord.Embed(
            title="✅ Custom Reminder Sent",
            description=f"Anonymous reminder sent to {user.mention}",
            color=discord.Color.green()
        )
        log_embed.add_field(name="Message Preview", value=message[:100] + "..." if len(message) > 100 else message, inline=False)
        log_embed.add_field(name="Sent by", value=interaction.user.mention, inline=True)
        
        await interaction.response.send_message(embed=log_embed, ephemeral=True)
        
        print(f"[{datetime.now()}] Custom reminder sent: {interaction.user} -> {user}")
        
    except discord.Forbidden:
        await interaction.response.send_message(
            f"Cannot send DM to {user.mention}. They may have DMs disabled.",
            ephemeral=True
        )
    except Exception as e:
        await interaction.response.send_message(
            f"An error occurred: {str(e)}",
            ephemeral=True
        )

@client.tree.command(name="reloadrules", description="Reload rules from configuration file")
@app_commands.guild_only()
async def reloadrules(interaction: discord.Interaction):
    if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        return
    
    client.rules = client.load_rules()
    await interaction.response.send_message("✅ Rules configuration reloaded successfully!", ephemeral=True)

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
