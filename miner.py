
import os
import sys
import hashlib
import subprocess
import urllib.request
import zipfile
import threading
import time
import logging

# =====================================
# PRESET CONFIGURATION
# =====================================

WALLET = "qzYOUR_WALLET_ADDRESS_HERE"
WORKER = "Farm01"
POOL = "stratum+ssl://qtc.kryptex.network:8049"

VERSION = "1.8.2"

DOWNLOAD_URL = (
    "https://github.com/kryptex/krig-miner/releases/download/"
    f"v{VERSION}/krig-miner-{VERSION}-win-x64.zip"
)

SHA256 = "c82155840127270abf9a41c8129a9e3d4559c32a6224982e86b39cafdc6663c4"

DATA_DIR = os.path.join(
    os.environ["LOCALAPPDATA"],
    "QTCMiner",
    VERSION
)

MINER_PATH = os.path.join(DATA_DIR, "krig-miner.exe")
ZIP_PATH = os.path.join(DATA_DIR, "krig.zip")

os.makedirs(DATA_DIR, exist_ok=True)

# =====================================
# LOGGING
# =====================================

logging.basicConfig(
    filename=os.path.join(DATA_DIR, "miner.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

def log(message):
    logging.info(message)

# =====================================
# DOWNLOAD AND VERIFY
# =====================================

def download_miner():

    log("Downloading KRig...")

    digest = hashlib.sha256()

    request = urllib.request.Request(
        DOWNLOAD_URL,
        headers={"User-Agent": "QTCMiner"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        with open(ZIP_PATH, "wb") as file:

            while True:
                chunk = response.read(262144)

                if not chunk:
                    break

                file.write(chunk)
                digest.update(chunk)

    if digest.hexdigest().lower() != SHA256.lower():
        os.remove(ZIP_PATH)
        raise RuntimeError("SHA256 checksum verification failed")

    with zipfile.ZipFile(ZIP_PATH) as archive:

        member = archive.getinfo("krig-miner.exe")

        if member.file_size > 100 * 1024 * 1024:
            raise RuntimeError("Unexpected miner file size")

        with archive.open(member) as source:
            with open(MINER_PATH + ".part", "wb") as target:

                while True:
                    chunk = source.read(1024 * 1024)

                    if not chunk:
                        break

                    target.write(chunk)

    os.replace(MINER_PATH + ".part", MINER_PATH)
    os.remove(ZIP_PATH)

    log("Miner downloaded and verified.")

# =====================================
# MINING
# =====================================

def main():

    if "YOUR_WALLET" in WALLET:
        raise RuntimeError("Configure your wallet first")

    if os.name != "nt":
        raise RuntimeError("Windows only")

    if not os.path.isfile(MINER_PATH):
        download_miner()

    command = [
        MINER_PATH,
        "--coin", "quantus",
        "--url", POOL,
        "--user", f"{WALLET}/{WORKER}",
        "--no-tui"
    ]

    log("Starting QTC mining")
    log("Worker: " + WORKER)

    process = subprocess.Popen(
        command,
        cwd=DATA_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW
    )

    log(f"Miner started. PID: {process.pid}")

    try:
        while process.poll() is None:
            time.sleep(5)

        log(f"Miner exited with code {process.returncode}")

    except KeyboardInterrupt:
        log("Stopping miner...")
        process.terminate()
        process.wait(timeout=10)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("Miner startup failed")
        sys.exit(1)
