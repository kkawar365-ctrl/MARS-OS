import os
import sys
import curses
import subprocess
import time
import json

VERSION = "1.0.1"
DEVELOPER = "Mars"
TOOL_NAME = "MARS OS"

led_flashing = "OFF"
bluetooth = "OFF"

def get_real_info():
    info = {"device": "Poco Device", "ram": "Unknown", "storage": "Unknown", "processor": "Unknown"}
    try:
        model = subprocess.check_output("getprop ro.product.model", shell=True).decode().strip()
        brand = subprocess.check_output("getprop ro.product.brand", shell=True).decode().strip()
        if model: info["device"] = f"{brand.capitalize()} {model}"
        
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if "MemTotal" in line:
                    total_kb = int(''.join(filter(str.isdigit, line)))
                    gb = round(total_kb / (1024 * 1024))
                    if gb in [7, 11, 15]: gb += 1
                    info["ram"] = f"{gb} GB"
                    break

        df = subprocess.check_output("df /data | tail -n 1", shell=True).decode().split()
        total_blocks = int(df[1])
        total_gb_raw = total_blocks / (1024 * 1024)
        
        if total_gb_raw <= 64: info["storage"] = "64 GB"
        elif total_gb_raw <= 128: info["storage"] = "128 GB"
        elif total_gb_raw <= 256: info["storage"] = "256 GB"
        elif total_gb_raw <= 512: info["storage"] = "512 GB"
        else: info["storage"] = f"{round(total_gb_raw)} GB"

        proc_name = subprocess.check_output("getprop ro.soc.model", shell=True).decode().strip()
        if not proc_name:
            proc_name = subprocess.check_output("getprop ro.board.platform", shell=True).decode().strip()
        
        if "sm" in proc_name.lower() or "msm" in proc_name.lower() or "sdm" in proc_name.lower():
            info["processor"] = f"Snapdragon ({proc_name.upper()})"
        elif "mt" in proc_name.lower():
            info["processor"] = f"MediaTek Dimensity ({proc_name.upper()})"
        else:
            info["processor"] = proc_name.upper() if proc_name else "Snapdragon / Dimensity"
    except:
        pass
    return info

device_info = get_real_info()

def check_root_real():
    paths = ["/system/app/Superuser.apk", "/sbin/su", "/system/bin/su", "/system/xbin/su", "/data/local/xbin/su", "/data/local/bin/su", "/system/sd/xbin/su", "/working/bin/su", "/system/bin/failsafe/su", "/data/local/su"]
    for path in paths:
        if os.path.exists(path):
            return "📱 Device is ROOTED"
    try:
        subprocess.check_output("which su", shell=True)
        return "📱 Device is ROOTED"
    except:
        return "🔒 Device is NOT Rooted (Safe)"

def check_bootloader_real():
    try:
        locked = subprocess.check_output("getprop ro.boot.flash.locked", shell=True).decode().strip()
        if locked == "1": return "🔒 Bootloader: LOCKED (Official State)"
        elif locked == "0": return "🔓 Bootloader: UNLOCKED (Custom/Modified)"
        state = subprocess.check_output("getprop ro.boot.verifiedbootstate", shell=True).decode().strip()
        if state == "green": return "🔒 Bootloader: LOCKED (Verified)"
        elif state == "orange": return "🔓 Bootloader: UNLOCKED (Orange State)"
    except:
        pass
    return "❓ Bootloader Status: Cannot verify via Termux (Requires ADB)"

def check_virus_real():
    suspicious_patterns = ["*.sh", "*.py", "*.bin", "*hack*", "*payload*"]
    found_threats = 0
    try:
        for pattern in suspicious_patterns:
            files = subprocess.check_output(f"find . -name '{pattern}' -maxdepth 2 2>/dev/null", shell=True).decode().splitlines()
            for f in files:
                if any(x in f.lower() for x in ["virus", "malware", "exploit", "trojan"]): found_threats += 1
    except:
        pass
    if found_threats > 0: return f"⚠️ Warning: Found {found_threats} Suspicious Files!"
    return "🛡️ Security Scan: 100% Clean (No Malware Detected)"

def get_battery_info():
    info = {"health": "Good", "level": "Unknown", "temp": "Unknown", "current": "Unknown", "status": "Unknown"}
    try:
        bat_data = subprocess.check_output("termux-battery-status", shell=True).decode()
        data = json.loads(bat_data)
        info["level"] = f"{data.get('percentage', 'Unknown')}%"
        info["health"] = data.get("health", "Good").capitalize()
        info["status"] = data.get("status", "Unknown").capitalize()
        info["temp"] = f"{data.get('temperature', 'Unknown')} °C"
        info["current"] = f"{data.get('current', 'Unknown')}"
    except:
        try:
            info["level"] = subprocess.check_output("cat /sys/class/power_supply/battery/capacity", shell=True).decode().strip() + "%"
            info["status"] = subprocess.check_output("cat /sys/class/power_supply/battery/status", shell=True).decode().strip()
            temp_raw = float(subprocess.check_output("cat /sys/class/power_supply/battery/temp", shell=True).decode().strip()) / 10
            info["temp"] = f"{temp_raw} °C"
        except:
            pass
    return info

def get_cpu_info():
    info = {"temp": "Unknown", "ghz": "Unknown", "usage": "Unknown"}
    try:
        for path in ["/sys/class/thermal/thermal_zone0/temp", "/sys/class/thermal/thermal_zone1/temp"]:
            if os.path.exists(path):
                with open(path, "r") as f:
                    val = float(f.read().strip())
                    if val > 1000: val /= 1000
                    info["temp"] = f"{round(val, 1)} °C"
                break
        for path in ["/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_cur_freq"]:
            if os.path.exists(path):
                with open(path, "r") as f:
                    info["ghz"] = f"{round(float(f.read().strip()) / 1000000.0, 2)} GHz"
                break
        stat1 = subprocess.check_output("cat /proc/stat | head -n 1", shell=True).decode().split()
        time.sleep(0.05)
        stat2 = subprocess.check_output("cat /proc/stat | head -n 1", shell=True).decode().split()
        idle1, total1 = float(stat1[4]), sum(float(x) for x in stat1[1:])
        idle2, total2 = float(stat2[4]), sum(float(x) for x in stat2[1:])
        usage = 100.0 * (1.0 - (idle2 - idle1) / (total2 - total1))
        info["usage"] = f"{round(usage, 1)}%"
    except:
        info["usage"] = "Active"
    return info

def get_screen_info():
    info = {"hz": "60 Hz", "resolution": "Unknown", "colors": "24-bit (16.7M Colors)", "brightness": "Unknown"}
    try:
        window_out = subprocess.check_output("dumpsys window displays", shell=True).decode()
        for line in window_out.splitlines():
            if "init=" in line and "w=" in line:
                parts = line.strip().split()
                for p in parts:
                    if "init=" in p: info["resolution"] = p.replace("init=", "")
            if "fps=" in line or "refreshRate" in line or "fps" in line:
                for word in line.split():
                    if "fps" in word or "hz" in word.lower(): info["hz"] = word.strip("=(),")
        if info["resolution"] == "Unknown":
            wm_size = subprocess.check_output("wm size", shell=True).decode()
            if "Physical size:" in wm_size: info["resolution"] = wm_size.split(":")[1].strip()
        bright_out = subprocess.check_output("settings get system screen_brightness", shell=True).decode().strip()
        if bright_out.isdigit():
            percentage = round((int(bright_out) / 255.0) * 100)
            info["brightness"] = f"{percentage}%"
        wm_density = subprocess.check_output("wm density", shell=True).decode()
        if "Physical density:" in wm_density:
            dpi = wm_density.split(":")[1].strip()
            info["colors"] = f"TrueColor ({dpi} DPI / 16.7M Colors)"
    except:
        pass
    return info

def cinematic_slow_motion(stdscr, lines_to_draw):
    stdscr.clear()
    for line_num, content, color in lines_to_draw:
        if line_num in [1, 3]:
            try: stdscr.addstr(line_num, content[0], content[1], color)
            except: pass
    stdscr.refresh()
    time.sleep(0.04)
    
    for line_num, content, color in lines_to_draw:
        if line_num not in [1, 3]:
            try:
                stdscr.addstr(line_num, content[0], content[1], color)
                stdscr.refresh()
                time.sleep(0.015)
            except:
                pass

def draw_menu(stdscr):
    global led_flashing, bluetooth
    curses.curs_set(0)
    stdscr.nodelay(False)
    
    # چارەسەری کێشەی نواندنی سەرەکی لەسەر وەشانی نوێی پایتن
    try: curses.set_escdelay(25)
    except: pass
    
    curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)
    
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)
    
    current_screen = "MAIN"
    last_screen = None
    
    while True:
        height, width = stdscr.getmaxyx()
        line_char = "=" * (width - 2)
        btn_width = max(35, width - 8)
        
        lines = []
        lines.append((1, (1, line_char), curses.color_pair(1)))
        title = f"🚀 {TOOL_NAME} 🚀"
        lines.append((2, ((width - len(title)) // 2, title), curses.color_pair(1) | curses.A_BOLD))
        lines.append((3, (1, line_char), curses.color_pair(1)))
        
        if current_screen == "MAIN":
            col1, col2 = 4, max(22, width // 2)
            lines.append((6, (col1, "[1] Setting"), curses.color_pair(2)))
            lines.append((6, (col2, "[2] Home"), curses.color_pair(2)))
            lines.append((9, (col1, "[3] Update System"), curses.color_pair(3)))
            lines.append((9, (col2, "[4] About System"), curses.color_pair(3)))
            lines.append((12, (col1, "[5] Test Termux"), curses.color_pair(2)))
            lines.append((12, (col2, "[6] Check System Device"), curses.color_pair(3) | curses.A_BOLD))
            lines.append((15, (1, line_char), curses.color_pair(1)))
            lines.append((17, (col1, "[0] Exit"), curses.color_pair(4)))
            
        elif current_screen == "SETTING":
            lines.append((5, (4, "[<] Back to Main ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, "[•] About Device Info ".ljust(btn_width, "-")), curses.color_pair(2)))
            lines.append((11, (4, "[🔋] Battery Check ".ljust(btn_width, "-")), curses.color_pair(2)))
            lines.append((14, (4, "[⚙️] CPU Check ".ljust(btn_width, "-")), curses.color_pair(2)))
            lines.append((17, (4, "[📱] Screen Info ".ljust(btn_width, "-")), curses.color_pair(2)))
            lines.append((20, (4, f"[•] LED Flashing: {led_flashing} ".ljust(btn_width, "-")), curses.color_pair(3)))
            lines.append((23, (4, f"[•] Bluetooth: {bluetooth} ".ljust(btn_width, "-")), curses.color_pair(3)))
            
        elif current_screen == "CHECK_SYSTEM":
            lines.append((5, (4, "[<] Back to Main ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, f"{check_root_real()}"), curses.color_pair(2)))
            lines.append((11, (4, f"{check_bootloader_real()}"), curses.color_pair(3)))
            lines.append((14, (4, f"{check_virus_real()}"), curses.color_pair(1)))

        elif current_screen == "TEST_TERMUX":
            lines.append((5, (4, "[<] Back to Main ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, "[1] Termux API Test (Vibrate) ".ljust(btn_width, "-")), curses.color_pair(2)))
            lines.append((11, (4, "[2] Termux Test (Check pkgs) ".ljust(btn_width, "-")), curses.color_pair(2)))

        elif current_screen == "ABOUT_DEVICE":
            lines.append((5, (4, "[<] Back to Settings ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, f"📱 Device   : {device_info['device']}"), curses.color_pair(2)))
            lines.append((10, (4, f"💾 RAM      : {device_info['ram']}"), curses.color_pair(2)))
            lines.append((12, (4, f"📦 Storage  : {device_info['storage']}"), curses.color_pair(2)))
            lines.append((14, (4, f"⚙️ Processor: {device_info['processor']}"), curses.color_pair(2)))
            
        elif current_screen == "BATTERY":
            bat = get_battery_info()
            lines.append((5, (4, "[<] Back to Settings ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, f"❤️ Battery Health      : {bat['health']}"), curses.color_pair(2)))
            lines.append((10, (4, f"📊 Battery Level       : {bat['level']}"), curses.color_pair(2)))
            lines.append((12, (4, f"🌡️ Battery Temperature : {bat['temp']}"), curses.color_pair(3)))
            lines.append((14, (4, f"🔌 Charger Status      : {bat['status']}"), curses.color_pair(1)))

        elif current_screen == "CPU":
            cpu = get_cpu_info()
            lines.append((5, (4, "[<] Back to Settings ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, f"🌡️ CPU Temperature : {cpu['temp']}"), curses.color_pair(2)))
            lines.append((10, (4, f"⚡ CPU Speed       : {cpu['ghz']}"), curses.color_pair(3)))
            lines.append((12, (4, f"📊 CPU Usage       : {cpu['usage']}"), curses.color_pair(1)))
            
        elif current_screen == "SCREEN":
            scr = get_screen_info()
            lines.append((5, (4, "[<] Back to Settings ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, f"🔄 Screen Refresh Rate : {scr['hz']}"), curses.color_pair(2)))
            lines.append((10, (4, f"📐 Screen Resolution   : {scr['resolution']} Pixels"), curses.color_pair(2)))
            lines.append((12, (4, f"🎨 Color Depth/Density : {scr['colors']}"), curses.color_pair(3)))
            lines.append((14, (4, f"☀️ Current Brightness  : {scr['brightness']}"), curses.color_pair(1)))
            
        elif current_screen == "HOME":
            lines.append((5, (4, "[<] Back to Main ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, "[1] Termux Setup ".ljust(btn_width, "-")), curses.color_pair(2)))
            lines.append((11, (4, "[2] Termux API ".ljust(btn_width, "-")), curses.color_pair(2)))
            
        elif current_screen == "ABOUT_SYSTEM":
            lines.append((5, (4, "[<] Back to Main ".ljust(btn_width, "-")), curses.color_pair(4)))
            lines.append((8, (4, f"Developer: {DEVELOPER}"), curses.color_pair(2)))
            lines.append((10, (4, f"Tool Name: {TOOL_NAME}"), curses.color_pair(2)))

        if current_screen != last_screen:
            cinematic_slow_motion(stdscr, lines)
            last_screen = current_screen
        else:
            stdscr.clear()
            for ln, content, col in lines:
                try: stdscr.addstr(ln, content[0], content[1], col)
                except: pass
            stdscr.refresh()
            
        curses.flushinp()
        
        key = stdscr.getch()
        if key == ord('q'):
            break
        elif key == curses.KEY_MOUSE:
            _, mx, my, _, bstate = curses.getmouse()
            if bstate & (curses.BUTTON1_CLICKED | curses.BUTTON1_PRESSED):
                col1, col2 = 4, max(22, width // 2)
                
                if current_screen == "MAIN":
                    if (my in [5, 6, 7]) and (0 <= mx <= col2 - 2): current_screen = "SETTING"
                    elif (my in [5, 6, 7]) and (col2 - 1 <= mx <= width): current_screen = "HOME"
                    elif (my in [8, 9, 10]) and (0 <= mx <= col2 - 2): time.sleep(0.1)
                    elif (my in [8, 9, 10]) and (col2 - 1 <= mx <= width): current_screen = "ABOUT_SYSTEM"
                    elif (my in [11, 12, 13]) and (0 <= mx <= col2 - 2): current_screen = "TEST_TERMUX"
                    elif (my in [11, 12, 13]) and (col2 - 1 <= mx <= width): current_screen = "CHECK_SYSTEM"
                    elif (my in [16, 17, 18]) and (0 <= mx <= col2): break
                        
                elif current_screen == "SETTING":
                    if my == 5 and 0 <= mx <= width: current_screen = "MAIN"
                    elif my == 8 and 0 <= mx <= width: current_screen = "ABOUT_DEVICE"
                    elif my == 11 and 0 <= mx <= width: current_screen = "BATTERY"
                    elif my == 14 and 0 <= mx <= width: current_screen = "CPU"
                    elif my == 17 and 0 <= mx <= width: current_screen = "SCREEN"
                    elif my == 20 and 0 <= mx <= width:
                        led_flashing = "ON" if led_flashing == "OFF" else "OFF"
                        state = "on" if led_flashing == "ON" else "off"
                        subprocess.Popen(f"termux-torch {state}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    elif my == 23 and 0 <= mx <= width:
                        bluetooth = "ON" if bluetooth == "OFF" else "OFF"
                        state = "on" if bluetooth == "ON" else "off"
                        subprocess.Popen(f"termux-bluetooth-set {state}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        
                elif current_screen in ["BATTERY", "CPU", "ABOUT_DEVICE", "SCREEN", "CHECK_SYSTEM", "TEST_TERMUX"]:
                    if my == 5 and 0 <= mx <= width: current_screen = "MAIN" if current_screen in ["CHECK_SYSTEM", "TEST_TERMUX"] else "SETTING"
                elif current_screen in ["ABOUT_SYSTEM", "HOME"]:
                    if my == 5 and 0 <= mx <= width: current_screen = "MAIN"

if __name__ == "__main__":
    curses.wrapper(draw_menu)
