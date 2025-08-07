# Overview

This is a Discord bot designed for managing loot distribution and balance tracking in gaming communities. The bot provides commands for registering loot drops, calculating splits with customizable tax rates, managing user balances, and administrative functions. It features a modular architecture with separate cogs for different command categories and utility modules for data management, logging, and embed creation.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Bot Framework
- **Discord.py**: Uses the discord.py library for Discord API integration
- **Commands Extension**: Implements the commands extension pattern for organized command handling
- **Cog System**: Modular command organization with separate cogs for different functionalities:
  - `loot_commands.py`: Handles loot registration and calculations
  - `admin_commands.py`: Administrative functions like tax rate management
  - `balance_commands.py`: Balance queries and user account management

## Data Storage
- **JSON-based Persistence**: Uses a simple JSON file (`data.json`) for data storage
- **Data Manager**: Centralized data management through `DataManager` class that handles:
  - Loading and saving data
  - Backup creation and management
  - Transaction logging
  - Data validation and migration
- **Backup System**: Automatic backup functionality with configurable retention

## Core Data Structure
- **Tax Rates**: Configurable split percentages for loot distribution
- **User Balances**: Per-user balance tracking with Discord user ID mapping
- **Transaction History**: Complete audit trail of all operations
- **Statistics**: Aggregated data including total loots, values, and participants
- **Settings**: Configurable bot behavior parameters

## Utility Modules
- **Logging System**: Comprehensive logging with file rotation and multiple severity levels
- **Embed Builder**: Standardized Discord embed creation for consistent UI
- **Error Handling**: Global error handling with user-friendly error messages

## Command Architecture
- **Permission-based Access**: Admin commands require Discord server permissions
- **Input Validation**: Comprehensive validation for all user inputs
- **Calculation Engine**: Automatic loot split calculations with tax deductions
- **Balance Management**: Real-time balance updates and queries

## Design Patterns
- **Separation of Concerns**: Clear separation between command handling, data management, and utility functions
- **Single Responsibility**: Each module has a focused, single purpose
- **Error Resilience**: Graceful error handling and recovery mechanisms

# External Dependencies

## Discord Integration
- **Discord.py Library**: Primary dependency for Discord bot functionality
- **Discord API**: Real-time communication with Discord servers
- **Discord Permissions System**: Leverages Discord's built-in permission management

## File System
- **JSON Files**: Local file system storage for persistent data
- **Log Files**: File-based logging system with automatic rotation
- **Backup Directory**: Local backup storage with configurable retention

## Python Standard Library
- **datetime**: Timestamp management and date operations
- **json**: Data serialization and deserialization
- **logging**: Comprehensive logging functionality
- **os**: File system operations and directory management
- **shutil**: File operations for backup management
- **asyncio**: Asynchronous operation support for Discord integration