import os
import asyncio
import logging
import sys
import glob
import json
import random
import time

# ==========================================
# 0. AUTO-FIX DATABASE LOCK & BANNER SETUP
# ==========================================

# FIX: Remove stuck bot session to prevent "database is locked" error
SESSION_FOLDER = "sessions"
if not os.path.exists(SESSION_FOLDER):
    os.makedirs(SESSION_FOLDER)

# Auto-delete bot session if it exists to clear sqlite locks
# This is safe because the Bot re-logs in via Token instantly.
bot_session_path = os.path.join(SESSION_FOLDER, "bot_session.session")
if os.path.exists(bot_session_path):
    try:
        os.remove(bot_session_path)
    except Exception:
        pass # Ignore if we can't delete it

try:
    from cfonts import render
except ImportError:
    os.system('pip install python-cfonts')
    from cfonts import render
    
from telethon import TelegramClient, events
from telethon.tl.functions.messages import ImportChatInviteRequest, CheckChatInviteRequest
from telethon.tl.functions.channels import JoinChannelRequest, LeaveChannelRequest, GetFullChannelRequest
from telethon.tl.functions.account import UpdateStatusRequest
from telethon.tl.functions.phone import JoinGroupCallRequest, LeaveGroupCallRequest
from telethon.tl.types import DataJSON
from telethon.errors import (
    SessionPasswordNeededError, 
    UserAlreadyParticipantError, 
    FloodWaitError, 
    InviteHashExpiredError,
    ChannelPrivateError,
    InviteRequestSentError
)

# Colors
RED = "\033[1;31m"
GREEN = "\033[1;32m"
CYAN = "\033[1;36m"
YELLOW = "\033[1;33m"
BLUE = "\033[1;34m"
PURPLE = "\033[1;35m"
WHITE = "\033[1;37m"
RESET = "\033[0m"

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def type_writer(text, delay=0.0007):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def banner():
    clear_screen()
    output = render('kal-mods', colors=['red', 'green'], align='center', font='block')
    print(f"{CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}")
    for line in output.split("\n"):
        type_writer(line)
    print(f"{CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}")
    print(f"{BLUE}      ⚡ HIGH PERFORMANCE TELEGRAM MANAGER ⚡      {RESET}")
    print(f"{CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}\n")

def print_cyber_menu(active_count, vc_count):
    print(f"{YELLOW}╔════════════════════════════════════════════════╗{RESET}")
    print(f"{YELLOW}║ {GREEN}📊 SYSTEM STATUS   {RED}│ {CYAN}Active IDs: {WHITE}{active_count:<4} {RED}│ {CYAN}In VC: {WHITE}{vc_count:<4} {YELLOW}║{RESET}")
    print(f"{YELLOW}╠════════════════════════════════════════════════╣{RESET}")
    print(f"{YELLOW}║ {PURPLE}[ 01 ] {WHITE}Normal Join     {PURPLE}[ 05 ] {WHITE}Refresh IDs     {YELLOW}║{RESET}")
    print(f"{YELLOW}║ {PURPLE}[ 02 ] {WHITE}PRO Join (Fast) {PURPLE}[ 06 ] {WHITE}New Account     {YELLOW}║{RESET}")
    print(f"{YELLOW}║ {PURPLE}[ 03 ] {WHITE}TERI VC (Ultra) {PURPLE}[ 07 ] {WHITE}Check Status    {YELLOW}║{RESET}")
    print(f"{YELLOW}║ {PURPLE}[ 04 ] {WHITE}Leave VC        {PURPLE}[ 08 ] {WHITE}Leave Channels  {YELLOW}║{RESET}")
    print(f"{YELLOW}╚════════════════════════════════════════════════╝{RESET}")

# ==========================================
# 1. CONFIGURATION
# ==========================================

# Reduce logging to avoid clutter
logging.basicConfig(level=logging.ERROR)

DEFAULT_API_ID = 30842203
DEFAULT_API_HASH = "6b64dd14b635b99d5bb820448542f45b"

BOT_TOKEN = '8465451726:AAHGf_do5CyS7Ui1xCPGeYCHx_b4cGypGLI'
ADMIN_IDS = [7204275439, 6001340419, 1608807600]

ACTIVE_CLIENTS = {}
VC_MONITORS = {} 

# ==========================================
# 2. BOT SETUP
# ==========================================

# Initialize bot (Session file is cleaned at start to avoid locks)
bot = TelegramClient(f'{SESSION_FOLDER}/bot_session', DEFAULT_API_ID, DEFAULT_API_HASH)

@bot.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    if event.sender_id not in ADMIN_IDS: return
    await event.respond(f"🤖 **Bot Running!**\n✅ **{len(ACTIVE_CLIENTS)} IDs Online**\nTermux se command dein.")

@bot.on(events.NewMessage(pattern='/refresh'))
async def refresh_handler(event):
    if event.sender_id not in ADMIN_IDS: return
    await event.respond("🔄 Refreshing all IDs...")
    await refresh_all_clients()
    await event.respond(f"✅ Refresh Complete! {len(ACTIVE_CLIENTS)} IDs Online")

# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def parse_link(link):
    link = link.strip().replace(" ", "")
    for prefix in ["https://", "http://", "www.", "t.me/", "telegram.me/"]:
        link = link.replace(prefix, "")
    if "?" in link: link = link.split("?")[0]
    is_private = False
    identifier = link
    if "joinchat/" in link:
        is_private = True
        identifier = link.split("joinchat/")[1].replace("/", "")
    elif link.startswith("+"):
        is_private = True
        identifier = link[1:].replace("/", "")
    else:
        is_private = False
        identifier = link.replace("@", "").replace("/", "")
    return is_private, identifier

async def refresh_all_clients():
    global ACTIVE_CLIENTS
    print(f"\n{YELLOW}🔄 Refreshing/Reloading from '{SESSION_FOLDER}' folder...{RESET}")
    
    for phone, client in list(ACTIVE_CLIENTS.items()):
        try:
            await client.disconnect()
        except:
            pass
    ACTIVE_CLIENTS.clear()
    await initialize_all_clients()

async def login_new_account():
    print(f"\n{CYAN}📱 New Account Login{RESET}")
    try:
        phone = input(f"{YELLOW}Enter Phone Number (with country code): {RESET}").strip()
        session_path = f"{SESSION_FOLDER}/{phone}"
        
        if os.path.exists(f"{session_path}.session"):
            print(f"{RED}❌ Session file already exists inside {SESSION_FOLDER} for {phone}!{RESET}")
            return

        # Use a temporary client for login
        client = TelegramClient(session_path, DEFAULT_API_ID, DEFAULT_API_HASH)
        await client.connect()
        
        print(f"{YELLOW}📞 Sending code to {phone}...{RESET}")
        await client.send_code_request(phone)
        code = input(f"{YELLOW}Enter the code you received: {RESET}").strip()
        
        try:
            await client.sign_in(phone, code)
        except SessionPasswordNeededError:
            password = input(f"{YELLOW}Enter 2FA password: {RESET}").strip()
            await client.sign_in(password=password)
        
        ACTIVE_CLIENTS[phone] = client
        await client(UpdateStatusRequest(offline=False))
        print(f"{GREEN}✅ Account {phone} Saved to '{SESSION_FOLDER}' folder!{RESET}")
        
    except Exception as e:
        print(f"{RED}❌ Login failed: {e}{RESET}")
        try:
            await client.disconnect()
            if os.path.exists(f"{SESSION_FOLDER}/{phone}.session"):
                os.remove(f"{SESSION_FOLDER}/{phone}.session")
        except:
            pass

async def initialize_all_clients():
    print(f"\n{YELLOW}📂 Scanning '{SESSION_FOLDER}' folder for accounts...{RESET}")
    session_files = glob.glob(f"{SESSION_FOLDER}/*.session")
    # Exclude bot session from user list
    session_files = [f for f in session_files if "bot_session" not in f]
    
    if not session_files:
        print(f"{RED}❌ No user session files found in {SESSION_FOLDER} folder!{RESET}")
        print(f"{YELLOW}Use 'new' command to add accounts.{RESET}")
        return

    print(f"{PURPLE}⚡ SUPER FAST LOADING START ({len(session_files)} IDs)...{RESET}")

    sem = asyncio.Semaphore(40)

    async def load_one_client(session_file):
        async with sem:
            try:
                filename = os.path.basename(session_file)
                phone = filename.replace(".session", "")
                
                client = TelegramClient(f"{SESSION_FOLDER}/{phone}", DEFAULT_API_ID, DEFAULT_API_HASH)
                await client.connect()
                
                if await client.is_user_authorized():
                    try:
                        await client(UpdateStatusRequest(offline=False))
                    except: pass
                    print(f"{GREEN}✅ Loaded: {phone}{RESET}")
                    return phone, client
                else:
                    print(f"{RED}❌ Expired: {phone}{RESET}")
                    await client.disconnect()
                    return None
            except Exception as e:
                print(f"{RED}⚠️ Error loading {session_file}: {e}{RESET}")
                return None

    tasks = [load_one_client(f) for f in session_files]
    results = await asyncio.gather(*tasks)

    count = 0
    for res in results:
        if res:
            ACTIVE_CLIENTS[res[0]] = res[1]
            count += 1

    print(f"\n{CYAN}🔥 Total {count} IDs Online & Ready!{RESET}\n")

async def keep_online_loop():
    while True:
        if not ACTIVE_CLIENTS:
            await asyncio.sleep(10)
            continue
        for phone, client in ACTIVE_CLIENTS.items():
            try:
                if not client.is_connected():
                    await client.connect()
                await client(UpdateStatusRequest(offline=False))
            except: pass
        await asyncio.sleep(30)

# ==========================================
# 4. MONITORING TASK (VC)
# ==========================================

async def monitor_and_stay_in_vc(client, entity, phone):
    print(f"{BLUE}[{phone}] 🛡️ VC Guard Active.{RESET}")
    while True:
        if phone not in VC_MONITORS: break
        try:
            full_chat = await client(GetFullChannelRequest(entity))
            call_obj = full_chat.full_chat.call
            if not call_obj:
                print(f"{RED}[{phone}] 📉 VC Ended. Stopping monitor.{RESET}")
                if phone in VC_MONITORS: del VC_MONITORS[phone]
                break

            try:
                my_ssrc = random.randint(10000, 99999999)
                params = DataJSON(data=json.dumps({"min_version": 2, "ssrc": my_ssrc, "muted": True}))
                await client(JoinGroupCallRequest(call=call_obj, join_as=await client.get_input_entity('me'), params=params, muted=True))
            except UserAlreadyParticipantError: pass
            except Exception: pass
        except Exception: pass
        await asyncio.sleep(15)

# ==========================================
# 5. WORKER TASKS
# ==========================================

async def _worker_vc_join(client, phone, identifier, is_private):
    try:
        entity = None
        try:
            if is_private:
                try:
                    updates = await client(ImportChatInviteRequest(identifier))
                    if updates.chats: entity = updates.chats[0]
                    print(f"{GREEN}[{phone}] Joined (Private).{RESET}")
                except UserAlreadyParticipantError:
                    try:
                        invite_info = await client(CheckChatInviteRequest(identifier))
                        if hasattr(invite_info, 'chat'): entity = invite_info.chat
                        elif hasattr(invite_info, 'title'):
                            target_title = invite_info.title
                            async for dialog in client.iter_dialogs(limit=None):
                                if dialog.title == target_title:
                                    entity = dialog.entity
                                    break
                    except: pass
            else:
                try:
                    await client(JoinChannelRequest(identifier))
                except: pass
                entity = await client.get_entity(identifier)
        except: return 0

        if not entity: return 0

        try:
            full_chat = await client(GetFullChannelRequest(entity))
            if not full_chat.full_chat.call: return 0
            
            if phone in VC_MONITORS: VC_MONITORS[phone].cancel()
            
            call_obj = full_chat.full_chat.call
            joined = False
            try:
                my_ssrc = random.randint(10000, 99999999)
                params = DataJSON(data=json.dumps({"min_version": 2, "ssrc": my_ssrc, "muted": True}))
                await client(JoinGroupCallRequest(call=call_obj, join_as=await client.get_input_entity('me'), params=params, muted=True))
                joined = True
            except Exception as e:
                if "SSRC" in str(e):
                    try:
                        my_ssrc = random.randint(10000, 99999999)
                        params = DataJSON(data=json.dumps({"min_version": 2, "ssrc": my_ssrc, "muted": True}))
                        await client(JoinGroupCallRequest(call=call_obj, join_as=await client.get_input_entity('me'), params=params, muted=True))
                        joined = True
                    except: pass

            if joined:
                print(f"{GREEN}[{phone}] ✅ Joined VC (Muted){RESET}")
                VC_MONITORS[phone] = asyncio.create_task(monitor_and_stay_in_vc(client, entity, phone))
                return 1
        except: pass
    except: pass
    return 0

async def process_voice_join_teri(raw_link):
    is_private, identifier = parse_link(raw_link)
    print(f"\n{PURPLE}🎤 TERI MODE: Fast Joining... (Wait a moment){RESET}")
    
    tasks = []
    for phone, client in ACTIVE_CLIENTS.items():
        await asyncio.sleep(random.uniform(0.05, 0.2)) 
        tasks.append(_worker_vc_join(client, phone, identifier, is_private))
    
    results = await asyncio.gather(*tasks)
    total_joined = sum(results)
    print(f"\n{GREEN}✅ FAST VC JOIN COMPLETED. Total Joined: {total_joined}{RESET}")

async def _worker_leave_all(client, phone):
    try:
        dialogs = await client.get_dialogs()
        for dialog in dialogs:
            try:
                if hasattr(dialog.entity, 'broadcast') or hasattr(dialog.entity, 'megagroup'):
                    await client(LeaveChannelRequest(dialog.entity))
                    print(f"{YELLOW}[{phone}] Left: {dialog.entity.title}{RESET}")
            except: pass
    except: pass

async def leave_all_channels_from_all_ids():
    print(f"\n{RED}⚠️ WARNING: LEAVING ALL CHANNELS...{RESET}")
    confirm = input(f"{RED}Type 'YES' to confirm: {RESET}").strip()
    if confirm != "YES": return
    
    tasks = []
    for phone, client in ACTIVE_CLIENTS.items():
        tasks.append(_worker_leave_all(client, phone))
    await asyncio.gather(*tasks)
    print(f"\n{GREEN}🎉 DONE{RESET}")

async def _worker_leave_vc(client, phone):
    try:
        dialogs = await client.get_dialogs(limit=30)
        for dialog in dialogs:
            try:
                entity = dialog.entity
                full_chat = await client(GetFullChannelRequest(entity))
                if full_chat.full_chat.call:
                    await client(LeaveGroupCallRequest(full_chat.full_chat.call))
                    print(f"{YELLOW}[{phone}] Left VC{RESET}")
            except: pass
    except: pass

async def leave_voice_chat_all():
    print(f"\n{RED}🚪 LEAVING VOICE CHATS...{RESET}")
    for phone in list(VC_MONITORS.keys()):
        VC_MONITORS[phone].cancel()
        del VC_MONITORS[phone]
    
    tasks = []
    for phone, client in ACTIVE_CLIENTS.items():
        tasks.append(_worker_leave_vc(client, phone))
    await asyncio.gather(*tasks)
    print(f"\n{GREEN}✅ Finished Leaving.{RESET}")

async def process_termux_join(raw_link, qty):
    is_private, identifier = parse_link(raw_link)
    print(f"\n{CYAN}--- STARTING TASK ---{RESET}")
    successful_joins = 0
    
    for phone, client in ACTIVE_CLIENTS.items():
        if successful_joins >= qty: break
        try:
            if is_private: await client(ImportChatInviteRequest(identifier))
            else: await client(JoinChannelRequest(identifier))
            print(f"{GREEN}[SUCCESS] {phone} Joined!{RESET}")
            successful_joins += 1  
            await asyncio.sleep(0.5)
        except Exception as e:
            if "Already" in str(e):
                print(f"{YELLOW}[SKIP] {phone} Already Joined.{RESET}")
                successful_joins += 1
            elif "Wait" in str(e):
                print(f"{RED}FloodWait on {phone}{RESET}")
    print(f"\n{YELLOW}Done. Total: {successful_joins}/{qty}{RESET}")

async def _worker_pro(client, phone, identifier, is_private):
    try:
        try:
            if is_private: await client(ImportChatInviteRequest(identifier))
            else: await client(JoinChannelRequest(identifier))
            print(f"{GREEN}[{phone}] Request Sent{RESET}")
        except UserAlreadyParticipantError:
            try:
                entity = await client.get_input_entity(identifier)
                await client(LeaveChannelRequest(entity))
                await asyncio.sleep(1)
                if is_private: await client(ImportChatInviteRequest(identifier))
                else: await client(JoinChannelRequest(identifier))
                print(f"{GREEN}[{phone}] Re-Joined!{RESET}")
            except: pass
    except: pass

async def process_pro_mode(raw_link):
    is_private, identifier = parse_link(raw_link)
    print(f"\n{PURPLE}🚀 PRO MODE STARTED (FAST){RESET}")
    tasks = []
    for phone, client in ACTIVE_CLIENTS.items():
        tasks.append(_worker_pro(client, phone, identifier, is_private))
    await asyncio.gather(*tasks)
    print(f"\n{GREEN}✅ PRO MODE FINISHED.{RESET}")

async def test_channel_check(raw_link, qty):
    is_private, identifier = parse_link(raw_link)
    count = 0
    for phone, client in ACTIVE_CLIENTS.items():
        if count >= qty: break
        try:
            if is_private: await client(ImportChatInviteRequest(identifier))
            else: await client(JoinChannelRequest(identifier))
            print(f"{GREEN}[{phone}] Joined{RESET}")
        except: print(f"{YELLOW}[{phone}] Checked{RESET}")
        count += 1
        await asyncio.sleep(0.1)

# ==========================================
# 6. CONSOLE INPUT LOOP
# ==========================================

async def console_input_loop():
    banner()
    print_cyber_menu(len(ACTIVE_CLIENTS), len(VC_MONITORS))

    loop = asyncio.get_running_loop()

    while True:
        try:
            command = await loop.run_in_executor(None, input, f"\n{RED}root@kal-mods{WHITE}:~# {RESET}")
            cmd = command.lower().strip()
            
            if cmd == "exit":
                # Clean exit
                for c in ACTIVE_CLIENTS.values(): await c.disconnect()
                await bot.disconnect()
                sys.exit()
            elif cmd in ["refresh", "05"]:
                await refresh_all_clients()
                banner()
                print_cyber_menu(len(ACTIVE_CLIENTS), len(VC_MONITORS))
            elif cmd in ["new", "06"]:
                await login_new_account()
            elif cmd in ["status", "07"]:
                print(f"\n{CYAN}Status: {len(ACTIVE_CLIENTS)} IDs Online")
                print(f"{BLUE}IDs in VC Monitoring: {len(VC_MONITORS)}{RESET}\n")
            elif cmd in ["join", "01"]:
                link = await loop.run_in_executor(None, input, f"{YELLOW}Enter Link: {RESET}")
                qty = await loop.run_in_executor(None, input, f"{YELLOW}Qty: {RESET}")
                if link and qty.isdigit(): await process_termux_join(link, int(qty))
            elif cmd in ["pro", "02"]:
                link = await loop.run_in_executor(None, input, f"{PURPLE}Enter Link: {RESET}")
                if link: await process_pro_mode(link)
            elif cmd in ["teri", "03"]:
                link = await loop.run_in_executor(None, input, f"{BLUE}Enter VC Link: {RESET}")
                if link: await process_voice_join_teri(link)
            elif cmd in ["leavevc", "04"]:
                await leave_voice_chat_all()
            elif cmd in ["leaveall", "08"]:
                await leave_all_channels_from_all_ids()
            elif cmd == "test":
                link = await loop.run_in_executor(None, input, f"{GREEN}Enter Link: {RESET}")
                qty = await loop.run_in_executor(None, input, f"{GREEN}Qty: {RESET}")
                if link and qty.isdigit(): await test_channel_check(link, int(qty))
        except KeyboardInterrupt:
            print("\nExiting...")
            sys.exit()
        except Exception as e:
            print(f"Error: {e}")

# ==========================================
# 7. MAIN EXECUTION
# ==========================================

async def main():
    try:
        await bot.start(bot_token=BOT_TOKEN)
    except Exception as e:
        if "locked" in str(e):
            print(f"{RED}⚠️ Database Locked. Restarting fresh...{RESET}")
            if os.path.exists(f"{SESSION_FOLDER}/bot_session.session"):
                os.remove(f"{SESSION_FOLDER}/bot_session.session")
            await bot.start(bot_token=BOT_TOKEN)
        else:
            raise e
            
    await initialize_all_clients()
    
    tasks = [
        asyncio.create_task(bot.run_until_disconnected()),
        asyncio.create_task(keep_online_loop()),
        asyncio.create_task(console_input_loop())
    ]
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    banner()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBye!")
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")