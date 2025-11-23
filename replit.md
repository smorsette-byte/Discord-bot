# Discord Rule Reminder Bot

## Overview
A Discord bot that allows moderators to anonymously send reminders about server rules and etiquette to users. The bot helps maintain a positive server environment by gently reminding users of community guidelines.

## Recent Changes
- **2025-11-23**: Initial project setup
  - Created Discord bot with rule reminder functionality
  - Implemented anonymous messaging system
  - Added configurable rules and custom messages

## Project Architecture
- **Language**: Python 3.11
- **Framework**: discord.py
- **Structure**:
  - `bot.py`: Main bot application with command handlers
  - `rules.json`: Configuration file for server rules and reminder messages
  - `requirements.txt`: Python dependencies

## Features
- Anonymous rule reminders sent via DM
- Customizable rule categories and messages
- Slash commands for moderators
- Logging of reminder actions

## Bot Commands
- `/remind <user> <rule>`: Send an anonymous rule reminder to a user
- `/listrules`: Display all available rule categories
- `/customremind <user> <message>`: Send a custom anonymous reminder

## User Preferences
- None specified yet
