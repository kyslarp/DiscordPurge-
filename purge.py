import os
import asyncio
import random
from dotenv import load_dotenv
import discord

load_dotenv()
USER_TOKEN = os.getenv("USER_TOKEN")

intents = discord.Intents.default()
intents.messages = True
intents.dm_messages = True
intents.guilds = True

client = discord.Client(intents=intents)

async def delete_my_messages_only(channel):
    """Delete only your own messages (this usually works)"""
    if hasattr(channel, 'recipient'):
        channel_name = f"DM with {channel.recipient.name}"
    else:
        channel_name = f"#{channel.name}" if hasattr(channel, 'name') else f"Channel {channel.id}"
    
    print(f"Deleting YOUR messages in: {channel_name}")
    
    try:
        your_messages = []
        async for message in channel.history(limit=None):
            if message.author.id == client.user.id:
                your_messages.append(message)
        
        print(f"Found {len(your_messages)} of YOUR messages to delete")
        
        deleted_count = 0
        for message in your_messages:
            try:
                await message.delete()
                deleted_count += 1
                print(f"Deleted your message {deleted_count}/{len(your_messages)}")
                
                # Random delay to avoid detection
                await asyncio.sleep(random.uniform(1.0, 3.0))
                
            except discord.HTTPException as e:
                if e.code == 50003:
                    print("Cannot delete other user's messages - skipping...")
                    continue
                elif e.status == 429:
                    wait_time = getattr(e, 'retry_after', 5)
                    print(f"Rate limited, waiting {wait_time} seconds...")
                    await asyncio.sleep(wait_time)
                    # Retry this message
                    try:
                        await message.delete()
                        deleted_count += 1
                    except:
                        pass
                else:
                    print(f"Error deleting message: {e}")
        
        print(f"Successfully deleted {deleted_count} of your messages")
        return deleted_count
        
    except Exception as e:
        print(f"Error: {e}")
        return 0

async def find_channel_by_id(channel_id):
    """Find channel by ID (group chats or servers)"""
    try:
        channel_id = int(channel_id)
        channel = client.get_channel(channel_id)
        if channel:
            return channel
    except ValueError:
        pass
    return None

async def terminal_interface():

    print("="*50)
    print("Commands:")
    print("  @username        - Delete YOUR messages with user")
    print("  !channel_id      - Delete YOUR messages in channel")
    print("  list             - Show all DM conversations")
    print("  list_channels    - Show group/server channels")
    print("  exit             - Quit")
    print("="*50)
    
    while True:
        try:
            command = input("\n>>> ").strip()
            
            if command.lower() == 'exit':
                await client.close()
                break
                
            elif command.lower() == 'list':
                print("\nYour DM Conversations:")
                print("-" * 40)
                for channel in client.private_channels:
                    if isinstance(channel, discord.DMChannel):
                        user = channel.recipient
                        your_msg_count = 0
                        total_msg_count = 0
                        async for message in channel.history(limit=None):
                            total_msg_count += 1
                            if message.author.id == client.user.id:
                                your_msg_count += 1
                        
                        print(f"@{user.name} - Your messages: {your_msg_count}/{total_msg_count} total")
                continue
                
            elif command.lower() == 'list_channels':
                print("\nAccessible Group/Server Channels:")
                print("-" * 40)
                
                # Group DMs
                for channel in client.private_channels:
                    if isinstance(channel, discord.GroupChannel):
                        your_msg_count = 0
                        total_msg_count = 0
                        async for message in channel.history(limit=1):  # Just check accessibility
                            total_msg_count = 1
                        print(f"Group: {channel.name} - ID: {channel.id}")
                
                # Server channels
                for guild in client.guilds:
                    print(f"\nServer: {guild.name}")
                    for channel in guild.text_channels:
                        try:
                            # Check if we can read messages
                            async for message in channel.history(limit=1):
                                pass
                            your_msg_count = 0
                            async for message in channel.history(limit=None):
                                if message.author.id == client.user.id:
                                    your_msg_count += 1
                            print(f"  #{channel.name} - ID: {channel.id} - Your messages: {your_msg_count}")
                        except:
                            print(f"  #{channel.name} - ID: {channel.id} - No access")
                continue
            
            # Check for channel ID command: !channel_id
            elif command.startswith('!'):
                channel_id = command[1:].strip()  # Remove the ! and any spaces
                channel = await find_channel_by_id(channel_id)
                
                if channel:
                    if hasattr(channel, 'name'):
                        channel_name = f"#{channel.name}"
                    else:
                        channel_name = f"Channel {channel.id}"
                    
                    print(f"Found channel: {channel_name}")
                    
                    # Count your messages
                    your_msg_count = 0
                    async for message in channel.history(limit=None):
                        if message.author.id == client.user.id:
                            your_msg_count += 1
                    
                    if your_msg_count > 0:
                        confirm = input(f"Delete {your_msg_count} of YOUR messages in this channel? (y/N): ").strip().lower()
                        if confirm == 'y':
                            await delete_my_messages_only(channel)
                        else:
                            print("Cancelled.")
                    else:
                        print("You have no messages in this channel to delete.")
                else:
                    print(f"Channel with ID '{channel_id}' not found or no access")
            
            # Check for @username pattern
            elif command.startswith('@'):
                username = command.lstrip('@')
                user_found = None
                channel_found = None
                
                # Find user and channel
                for channel in client.private_channels:
                    if isinstance(channel, discord.DMChannel):
                        if channel.recipient.name.lower() == username.lower():
                            user_found = channel.recipient
                            channel_found = channel
                            break
                
                if user_found and channel_found:
                    print(f"Found DM with: {user_found.name}")
                    
                    # Count messages first
                    your_msg_count = 0
                    total_msg_count = 0
                    async for message in channel_found.history(limit=None):
                        total_msg_count += 1
                        if message.author.id == client.user.id:
                            your_msg_count += 1
                    
                    print(f"Total messages: {total_msg_count}")
                    print(f"Your messages: {your_msg_count}")
                    
                    if your_msg_count > 0:
                        confirm = input(f"Delete {your_msg_count} of YOUR messages? (y/N): ").strip().lower()
                        if confirm == 'y':
                            await delete_my_messages_only(channel_found)
                        else:
                            print("Cancelled.")
                    else:
                        print("You have no messages in this DM to delete.")
                else:
                    print(f"DM with '{username}' not found")
                    
            else:
                print("Unknown command. Use: @username, !channel_id, list, list_channels, or exit")
                
        except KeyboardInterrupt:
            print("\nGoodbye!")
            await client.close()
            break
        except Exception as e:
            print(f"Error: {e}")

@client.event
async def on_ready():
    print(f'Logged in as {client.user}')
    asyncio.create_task(terminal_interface())

if __name__ == "__main__":
    client.run(USER_TOKEN, bot=False)