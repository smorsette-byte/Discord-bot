# Discord Rule Reminder Bot

A Discord bot that allows moderators to anonymously send reminders about server rules and etiquette directly in chat channels, with private thread discussions.

## Features

✨ **In-Channel Reminders** - Send anonymous reminders in the main chat that everyone can see
🔒 **Private Threads** - Automatic private discussion threads for each reminder
👥 **Multiple Role Support** - Multiple roles can use the bot, easy role management
💬 **Anonymous Replies** - Bot users can reply anonymously in reminder threads
📝 **Comprehensive Logging** - All reminders and thread replies are logged
📋 **Custom Templates** - Create reusable reminder templates or send custom messages
🔗 **Message Tagging** - Tag specific messages that need attention

## Setup Instructions

### 1. Discord Bot Setup

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to the "Bot" section and create a bot
4. Copy your bot token
5. Enable these Privileged Gateway Intents:
   - **Message Content Intent** ✅
   - **Server Members Intent** ✅

### 2. Invite Bot to Server

Use this URL (replace `YOUR_CLIENT_ID` with your application's client ID):
```
https://discord.com/api/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=534927056960&scope=bot%20applications.commands
```

Required Permissions:
- Manage Threads
- Send Messages
- Send Messages in Threads
- Create Private Threads ⭐ (Required for privacy)
- Embed Links
- Read Message History

### 3. Configure Bot in Discord

Once the bot is in your server, run:
```
/setup #log-channel
```

- `#log-channel` - The channel where all reminders will be logged (only visible to bot users)

Then add roles that can use the bot:
```
/addrole @Moderator
/addrole @Admin
```

You can add as many roles as you want!

## Commands

### For Bot Users (with configured role)

**`/remind <user> <template> [message_link]`**
- Send a reminder using a pre-configured template
- Example: `/remind @User spam`
- Example with message link: `/remind @User ontopic https://discord.com/channels/...`

**`/customremind <user> <message> [message_link]`**
- Send a custom reminder message
- Example: `/customremind @User Please avoid posting off-topic content in this channel`

**`/reply <message>`**
- Reply anonymously in a reminder thread (must be used inside a thread)
- Example: `/reply Thank you for understanding!`

**`/addtemplate <template_name> <display_name> <message>`**
- Add a new reminder template
- Example: `/addtemplate toxicity "Toxic Behavior" Please keep conversations respectful and avoid toxic behavior.`

**`/listtemplates`**
- View all available reminder templates

**`/deletetemplate <template_name>`**
- Delete a reminder template (with autocomplete dropdown)

### For Administrators

**`/setup <log_channel>`**
- Configure the bot with the logging channel

**`/addrole <role>`**
- Add a role that can use bot commands
- Example: `/addrole @Moderator`

**`/removerole <role>`**
- Remove a role that can use bot commands
- Example: `/removerole @Moderator`

**`/listroles`**
- View all authorized roles for the bot

## Pre-configured Templates

The bot comes with these default templates:
- `respectful` - Treat others with respect and kindness
- `spam` - Avoid spam and excessive posting
- `ontopic` - Stay on topic in channels
- `language` - Use appropriate language
- `rules` - Review server rules

## How It Works

1. **Send Reminder**: A bot user uses `/remind` or `/customremind` in any channel
2. **Public Message**: The bot posts an anonymous reminder tagging the user
3. **Private Thread**: A private thread is automatically created under the reminder
4. **Discussion**: The reminded user and bot users can discuss in the thread
5. **Anonymous Replies**: Bot users can reply anonymously using `/reply` in the thread
6. **Logging**: Everything is logged in the designated log channel

## Thread Privacy

Reminder threads are created as **true private threads** with enforced access control:

**How Privacy Works:**
- Threads are created as Discord private threads (not from the message, but from the channel)
- Only explicitly invited users can see and access the thread:
  - The reminded user
  - The moderator who sent the reminder  
  - All users with any of the configured bot user roles
  - The bot itself

**What This Means:**
- ✅ The private thread is **completely hidden** from other server members
- ✅ Only invited participants can see or send messages
- ✅ True privacy enforcement by Discord's API
- ✅ The thread includes a link to the original reminder message for context

**Server Requirements:**
- The server must be boosted to **Level 2** or higher for private threads
- The bot needs the "Create Private Threads" permission

**Note**: Server administrators with "Manage Threads" permission can always access threads (Discord limitation).

## Log Channel

The log channel records:
- Who sent each reminder
- Who was reminded
- What template or message was used
- Timestamp
- Referenced message (if any)
- All thread replies with authors
- Nested thread structure showing replies under each reminder

## Multiple Role Management

You can now easily manage which roles can use the bot:

1. **Add roles** with `/addrole @RoleName`
2. **Remove roles** with `/removerole @RoleName`
3. **List all roles** with `/listroles`

All users with any of the configured roles will:
- Be able to use `/remind`, `/customremind`, and `/reply` commands
- Be automatically added to private reminder threads
- Have access to template management commands

## Adding Your Bot Token

Add your Discord bot token as a secret named `DISCORD_BOT_TOKEN` in the Replit Secrets panel.

## Running the Bot

The bot will automatically start when you run this Repl. Make sure your token is configured first!
