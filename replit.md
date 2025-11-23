# Discord Rule Reminder Bot

## Overview
A Discord bot that allows moderators to anonymously send reminders about server rules and etiquette in public channels with private discussion threads. The bot helps maintain a positive server environment by gently reminding users of community guidelines.

## Recent Changes
- **2025-11-23**: Multiple role support added
  - Changed from single role to array of authorized roles
  - Added `/addrole` command to add roles that can use the bot
  - Added `/removerole` command to remove roles
  - Added `/listroles` command to list all authorized roles
  - Updated `/setup` command to only configure log channel
  - Automatic config migration from old format to new format
  - All users with ANY authorized role can now use the bot

- **2025-11-23**: Complete bot rebuild with advanced features
  - Implemented in-channel public reminders with user/message tagging
  - Added private thread creation for each reminder
  - Created role-based permission system
  - Implemented anonymous reply system for moderators
  - Added comprehensive logging to dedicated log channel
  - Created template management system for common reminders
  - Added custom reminder support
  - Implemented thread reply logging

## Project Architecture
- **Language**: Python 3.11
- **Framework**: discord.py
- **Storage**: SQLite database for active threads, JSON config for settings
- **Structure**:
  - `bot.py`: Main bot application with all command handlers
  - `config.json`: Bot configuration (authorized roles array, log channel, templates)
  - `templates.db`: SQLite database storing active reminder threads
  - `README.md`: User-facing documentation

## Features
- **In-Channel Reminders**: Send anonymous reminders in public channels
- **Private Threads**: Auto-create private threads for reminder discussions
- **Multiple Role Support**: Multiple roles can use the bot, easy management
- **Anonymous Replies**: Moderators can reply anonymously in threads
- **Comprehensive Logging**: All actions logged to dedicated channel with nested threads
- **Template System**: Pre-configured and custom reminder templates with autocomplete
- **Message Tagging**: Reference specific messages that need attention

## Bot Commands

### Admin Commands
- `/setup <channel>`: Configure log channel (admin only)
- `/addrole <role>`: Add a role that can use bot (admin only)
- `/removerole <role>`: Remove a role that can use bot (admin only)
- `/listroles`: View all authorized roles (admin only)

### Moderator Commands (require any authorized role)
- `/remind <user> <template> [message_link]`: Send templated reminder
- `/customremind <user> <message> [message_link]`: Send custom reminder
- `/reply <message>`: Reply anonymously in reminder threads
- `/addtemplate <name> <display_name> <message>`: Add new template
- `/deletetemplate <name>`: Delete a template
- `/listtemplates`: View all templates

## Technical Details

### Role Management
- Roles stored as array in `bot_user_role_ids` in config.json
- Any user with ANY authorized role can use all bot commands
- Administrators always have access regardless of roles
- Multiple roles automatically added to private reminder threads

### Database
- `templates.db`: Stores active reminder threads with thread ID, user ID, moderator ID, template name
- Tracks log message IDs and log thread IDs for nested reply logging
- Persists across bot restarts

### Configuration
- Auto-migrates from old single-role format to new multi-role format on startup
- Config saved after any command that modifies roles or settings
- Roles that no longer exist are preserved in config but marked as "deleted" when listed

## User Preferences
- User wants reminders sent in public channels (not DMs)
- User wants private threads for follow-up discussions
- User wants multiple roles to be able to use the bot
- User wants comprehensive logging of all bot actions
- User wants both templates and custom message support
- User wants easy role management without reconfiguring the entire bot
