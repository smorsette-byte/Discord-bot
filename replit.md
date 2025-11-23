# Discord Rule Reminder Bot

## Overview
A Discord bot that allows moderators to anonymously send reminders about server rules and etiquette in public channels with private discussion threads. The bot helps maintain a positive server environment by gently reminding users of community guidelines.

## Recent Changes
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
- **Structure**:
  - `bot.py`: Main bot application with all command handlers
  - `config.json`: Bot configuration (authorized role, log channel, templates)
  - `README.md`: User-facing documentation

## Features
- **In-Channel Reminders**: Send anonymous reminders in public channels
- **Private Threads**: Auto-create private threads for reminder discussions
- **Role-Based Access**: Only users with configured role can use bot
- **Anonymous Replies**: Moderators can reply anonymously in threads
- **Comprehensive Logging**: All actions logged to dedicated channel
- **Template System**: Pre-configured and custom reminder templates
- **Message Tagging**: Reference specific messages that need attention

## Bot Commands
- `/setup <role> <channel>`: Configure bot (admin only)
- `/remind <user> <template> [message_link]`: Send templated reminder
- `/customremind <user> <message> [message_link]`: Send custom reminder
- `/reply <message>`: Reply anonymously in reminder threads
- `/addtemplate <name> <display_name> <message>`: Add new template
- `/deletetemplate <name>`: Delete a template
- `/listtemplates`: View all templates

## User Preferences
- User wants reminders sent in public channels (not DMs)
- User wants private threads for follow-up discussions
- User wants role-based permissions for bot access
- User wants comprehensive logging of all bot actions
- User wants both templates and custom message support
