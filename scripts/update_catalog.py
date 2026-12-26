import os
import re
import json
import zipfile
import subprocess
from datetime import datetime

APKS_DIR = "apks"
ICONS_DIR = "icons"
SCREENSHOTS_DIR = "screenshots"
DATA_DIR = "data"
CATALOG_PATH = os.path.join(DATA_DIR, "catalog.json")
META_PATH = os.path.join(DATA_DIR, "meta.json")

os.makedirs(ICONS_DIR, exist_ok=True)
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

SDK_TO_ANDROID = {
    "1": "Android 1.0", "2": "Android 1.1", "3": "Android 1.5",
    "4": "Android 1.6", "5": "Android 2.0", "6": "Android 2.0.1",
    "7": "Android 2.1", "8": "Android 2.2", "9": "Android 2.3",
    "10": "Android 2.3.3", "11": "Android 3.0", "12": "Android 3.1",
    "13": "Android 3.2", "14": "Android 4.0", "15": "Android 4.0.3",
    "16": "Android 4.1", "17": "Android 4.2", "18": "Android 4.3",
    "19": "Android 4.4", "20": "Android 4.4W", "21": "Android 5.0",
    "22": "Android 5.1", "23": "Android 6.0", "24": "Android 7.0",
    "25": "Android 7.1", "26": "Android 8.0", "27": "Android 8.1",
    "28": "Android 9", "29": "Android 10", "30": "Android 11",
    "31": "Android 12", "32": "Android 12L", "33": "Android 13",
    "34": "Android 14", "35": "Android 15", "36": "Android 16"
}

custom_meta = {}
if os.path.exists(META_PATH):
    with open(META_PATH, "r", encoding="utf-8") as f:
        try:
            custom_meta = json.load(f)
        except json.JSONDecodeError:
            custom_meta = {}

def ensure_screenshot_folder(pkg_name):
    folder = os.path.join(SCREENSHOTS_DIR, pkg_name)
    os.makedirs(folder, exist_ok=True)
    keep_file = os.path.join(folder, ".gitkeep")
    if not os.path.exists(keep_file):
        with open(keep_file, "w", encoding="utf-8") as f:
            f.write("")
    return folder

def get_screenshots(pkg_name):
    folder = ensure_screenshot_folder(pkg_name)
    valid_ext = (".png", ".jpg", ".jpeg", ".webp")
    return [
        f"screenshots/{pkg_name}/{fname}"
        for fname in sorted(os.listdir(folder))
        if fname.lower().endswith(valid_ext)
    ]

def get_apk_info(apk_path):
    result = subprocess.run(
        ["aapt", "dump", "badging", apk_path],
        capture_output=True, text=True, check=False
    )
    out = result.stdout

    pkg_match = re.search(r"package: name='([^']+)' versionCode='([^']*)' versionName='([^']*)'", out)
    label_match = re.search(r"application-label:'([^']*)'", out)
    sdk_match = re.search(r"sdkVersion:'([^']*)'", out)
    icons = re.findall(r"application-icon-\d+:'([^']+)'", out)
    icon_in_apk = icons[-1] if icons else None

    if not pkg_match:
        return None

    pkg_name, ver_code, ver_name = pkg_match.groups()
    app_name = label_match.group(1) if label_match else pkg_name
    min_sdk = sdk_match.group(1) if sdk_match else ""
    requirements = SDK_TO_ANDROID.get(min_sdk, f"Android (API {min_sdk})" if min_sdk else "Unknown")

    # Extract icon PNG
    icon_out_path = ""
    if icon_in_apk and icon_in_apk.endswith(".png"):
        icon_filename = f"{pkg_name}.png"
        icon_dest = os.path.join(ICONS_DIR, icon_filename)
        try:
            with zipfile.ZipFile(apk_path, "r") as z:
                with z.open(icon_in_apk) as src, open(icon_dest, "wb") as dst:
                    dst.write(src.read())
            icon_out_path = f"icons/{icon_filename}"
        except Exception as e:
            print(f"Could not extract icon for {pkg_name}: {e}")

    size_bytes = os.path.getsize(apk_path)
    size_str = (
        f"{size_bytes / (1024 * 1024):.2f}MB"
        if size_bytes >= 1024 * 1024
        else f"{size_bytes / 1024:.0f}KB"
    )

    fallback_date = datetime.fromtimestamp(os.path.getmtime(apk_path)).strftime("%Y-%m-%d")

    # Seed data/meta.json with a template if this package isn't there yet
    if pkg_name not in custom_meta:
        custom_meta[pkg_name] = {
            "author": "Unknown",
            "category": "Apps",
            "price": "Free",
            "updated": fallback_date,
            "requirements": requirements,
            "rating": 0.0,
            "description": "No description provided."
        }

    meta = custom_meta[pkg_name]
    screenshots = get_screenshots(pkg_name)

    return {
        "id": pkg_name,
        "name": app_name,
        "version": ver_name,
        "version_code": ver_code,
        "size": size_str,
        "updated": meta.get("updated", fallback_date),
        "requirements": meta.get("requirements", requirements),
        "author": meta.get("author", "Unknown"),
        "price": meta.get("price", "Free"),
        "category": meta.get("category", "Apps"),
        "rating": meta.get("rating", 0.0),
        "description": meta.get("description", "No description provided."),
        "icon": icon_out_path,
        "screenshots": screenshots,
        "download_url": apk_path.replace("\\", "/")
    }

apps = []
if os.path.exists(APKS_DIR):
    for filename in sorted(os.listdir(APKS_DIR)):
        if filename.lower().endswith(".apk"):
            info = get_apk_info(os.path.join(APKS_DIR, filename))
            if info:
                apps.append(info)

# Save seeded/updated meta.json back to disk
with open(META_PATH, "w", encoding="utf-8") as f:
    json.dump(custom_meta, f, indent=2)

# Save catalog.json
catalog = {"store": "My 2014 Store", "apps": apps}
with open(CATALOG_PATH, "w", encoding="utf-8") as f:
    json.dump(catalog, f, indent=2)

print(f"Updated {META_PATH} and {CATALOG_PATH} with {len(apps)} app(s).")
