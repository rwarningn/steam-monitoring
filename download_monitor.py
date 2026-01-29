import os
import winreg
import time
import re

def get_steam_path():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        path, _ = winreg.QueryValueEx(key, "SteamPath")
        winreg.CloseKey(key)
        return os.path.abspath(path)
    
    except Exception as e:
        return None

def get_game_name(steam_path, app_id):
    manifest_path = os.path.join(steam_path, "steamapps", f"appmanifest_{app_id}.acf")
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                content = f.read()
                match = re.search(r'"name"\s+"([^"]+)"', content)
                if match:
                    return match.group(1)
                
        except: pass

    return f"AppID {app_id}"

def parse_steam_logic(steam_path):
    log_path = os.path.join(steam_path, "logs", "content_log.txt")
    if not os.path.exists(log_path):
        return "Log not found"

    try:
        with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
            chunk = lines[-500:] if len(lines) > 500 else lines
            
        active_app = None
        current_speed = 0.0
        is_paused = False

        for line in reversed(chunk):
            speed_match = re.search(r"Current download rate:\s+([\d.]+)\s+Mbps", line)
            if speed_match:
                current_speed = float(speed_match.group(1))
                break

        # looking for a game that is CURRENTLY active
        for line in reversed(chunk):
            if "Downloading" in line or "update started" in line:
                app_match = re.search(r"AppID (\d+)", line)
                if app_match:
                    active_app = app_match.group(1)
                    break
        
        if active_app:
            for line in reversed(chunk):
                if f"AppID {active_app}" in line:
                    if any(x in line for x in ["Suspended", "canceled", "stopped", "Disabled"]):
                        is_paused = True
                        break
                    if "Downloading" in line or "update started" in line:
                        is_paused = False
                        break

        if not active_app:
            return "No active download processes"

        game_name = get_game_name(steam_path, active_app)

        if is_paused or current_speed < 0.01:
            return f"Game: {game_name} | status: Paused"
        else:
            return f"Game: {game_name} | Speed: {current_speed:.2f} Mbps (~{current_speed/8:.2f} MB/s)"

    except Exception as e:
        return f"Error: {e}"

def main():
    path = get_steam_path()
    if not path:
        print("Steam not found")
        return

    for i in range(1, 6):
        status = parse_steam_logic(path)
        print(f"[{i}/5] {time.strftime('%H:%M:%S')} - {status}")
        if i < 5:
            time.sleep(60)

if __name__ == "__main__":
    main()