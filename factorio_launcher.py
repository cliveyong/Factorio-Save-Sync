import subprocess
import os
import time
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv, set_key
import winreg
from tkinter import filedialog, Tk
import requests
import platform

# load config
load_dotenv()
ENV_PATH = ".env"
API_BASE = os.getenv("API_BASE")
UPLOAD_ENDPOINT   = f"{API_BASE}/get-upload-url"
DOWNLOAD_ENDPOINT = f"{API_BASE}/get-download-url"

default_paths = [
        r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe",
        r"C:\Program Files\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"
    ]

# Get the Factorio saves directory path based on the operating system
def get_factorio_save_dir():
    system = platform.system()

    if system == "Windows":
        appdata = os.getenv("APPDATA")
        return Path(appdata) / "Factorio" / "saves"
    elif system == "Darwin":  # macOS
        return Path.home() / "Library" / "Application Support" / "factorio" / "saves"
    elif system == "Linux":
        return Path.home() / ".factorio" / "saves"
    else:
        print(f"Unsupported OS: {system}. Please select your Factorio 'saves' folder manually.")
        root = Tk()
        root.withdraw()
        selected = filedialog.askdirectory(title="Select your Factorio 'saves' folder")
        if selected:
            return Path(selected)
        else:
            raise FileNotFoundError("No saves folder selected.")

# Get the save file name from environment variable or ask user to select one
def get_save_file_name():
    saved_name = os.getenv("SAVE_FILE")
    if saved_name:
        save_path = get_local_save_path_from_name(saved_name)
        if save_path.exists():
            return saved_name
        else:
            print(f"Saved file '{saved_name}' not found. Please select a new save file.")

    # Ask user to pick a file
    print("Please select your Factorio save file (.zip)")
    root = Tk()
    root.withdraw()
    initial_dir = str(get_factorio_save_dir())
    selected = filedialog.askopenfilename(
        title="Select Factorio Save File",
        filetypes=[("Factorio Save", "*.zip")],
        initialdir=initial_dir
    )

    if selected:
        selected_name = Path(selected).name
        set_key(ENV_PATH, "SAVE_FILE", selected_name)
        return selected_name
    else:
        raise FileNotFoundError("No save file selected.")

# create the full local path to the save file based on the name and saves directory
def get_local_save_path_from_name(filename):
    saves_dir = get_factorio_save_dir()
    saves_dir.mkdir(parents=True, exist_ok=True)  # ensure the saves dir exists
    return saves_dir / filename

# resolve directory path to factorio game executable
def find_factorio_exe():
    # try path from env file
    path_from_env = os.getenv("FACTORIO_PATH")
    if path_from_env and Path(path_from_env).exists():
        return path_from_env

    # Try common installation paths
    for path in default_paths:
        if Path(path).exists():
            return path
    
    if platform.system() != "Windows":
        return
    else:
        # Try to find via Steam registry
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as steam_key:
                steam_path, _ = winreg.QueryValueEx(steam_key, "SteamPath")
                possible = Path(steam_path) / "steamapps" / "common" / "Factorio" / "bin" / "x64" / "factorio.exe"
                if possible.exists():
                    return str(possible)
        except Exception:
            pass

    # manual selection
    print("Factorio not found automatically. Please select the executable manually.")
    root = Tk()
    root.withdraw()
    selected = filedialog.askopenfilename(
        title="Locate factorio.exe",
        filetypes=[("Executable", "*.exe")]
    )
    if selected:
        set_key(ENV_PATH, "FACTORIO_PATH", selected)
        return selected

    raise FileNotFoundError("Could not locate Factorio executable.")

# # Launch Factorio via Steam (Steam app ID for Factorio = 427520)
# STEAM_COMMAND = ["steam://run/427520"]

# Download the save file from S3 using the API to get a pre-signed URL
def download_save(SAVE_FILE, LOCAL_SAVE_PATH):
    download_url = request_download_url(SAVE_FILE)
    print("Downloading save file from S3...")
    try:
        with open(LOCAL_SAVE_PATH, "wb") as f:
            download_resp = requests.get(download_url)
            download_resp.raise_for_status()
            f.write(download_resp.content)
        print("Download successful.")
    except Exception as e:
        print("Download failed:", e)

def request_download_url(SAVE_FILE):
    print("Requesting download URL from API...")
    try:
        response = requests.get(
            DOWNLOAD_ENDPOINT,
            params={"filename": SAVE_FILE}
        )
        response.raise_for_status()
        download_url = response.json()["download_url"]
        print("Download URL obtained.")
        return download_url
    except Exception as e:
        print("Failed to get download URL:", e)
        return None

# Upload the save file to S3 using the API to get a pre-signed URL
def upload_save(SAVE_FILE, LOCAL_SAVE_PATH):

    upload_url = request_upload_url(SAVE_FILE)
    print("Uploading save to S3...")
    try:
        with open(LOCAL_SAVE_PATH, "rb") as f:
            upload_resp = requests.put(upload_url, data=f)
            upload_resp.raise_for_status()
        print("Upload successful.")
    except Exception as e:
        print("Upload failed:", e)

    backup_filename = create_timestamped_backup_name(SAVE_FILE)
    backup_url = request_upload_url(backup_filename)
    print("Uploading backup save to S3...")
    try:
        # upload backup
        with open(LOCAL_SAVE_PATH, "rb") as f:
            backup_resp = requests.put(backup_url, data=f, params={"filename": backup_filename})
            backup_resp.raise_for_status()
        print("Backup upload successful.")
    except Exception as e:
        print("Backup upload failed:", e)

def request_upload_url(SAVE_FILE):
    print("Requesting upload URL from API...")
    try:
        response = requests.post(
            UPLOAD_ENDPOINT,
            json={"filename": SAVE_FILE}
        )
        response.raise_for_status()
        upload_url = response.json()["upload_url"]
        print("Upload URL obtained.")
        return upload_url
    except Exception as e:
        print("Failed to get upload URL:", e)
        return None

def create_timestamped_backup_name(SAVE_FILE):
    timestamp = datetime.now().strftime("%Y/%m/%d %H:%M")
    backup_filename = f"{SAVE_FILE.rsplit('.', 1)[0]}_backup_{timestamp.replace('/', '-').replace(':', '-')}.zip"
    return backup_filename

# launch the game using the found executable path. wait 5 secs for game to start before returning
def launch_factorio():
    exe_path = find_factorio_exe()
    print(f"Launching Factorio at:\n{exe_path}")
    subprocess.Popen([exe_path])
    print("Waiting 5 seconds for Factorio to start...")
    time.sleep(5) 

# listen for game exit
def wait_for_game_exit():
    print("Waiting for Factorio to close...")
    while True:
        tasks = subprocess.check_output("tasklist", shell=True).decode()
        if "factorio.exe" not in tasks.lower():
            print("Factorio has closed.")
            break
        time.sleep(5)

def main():
    SAVE_FILE = get_save_file_name()
    LOCAL_SAVE_PATH = get_local_save_path_from_name(SAVE_FILE)
    download_save(SAVE_FILE, LOCAL_SAVE_PATH)
    launch_factorio()
    wait_for_game_exit()
    upload_save(SAVE_FILE, LOCAL_SAVE_PATH)

if __name__ == "__main__":
    main()