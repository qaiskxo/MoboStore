import os
import re
import json
import zipfile
import subprocess

APKS_DIR = "apks"
ICONS_DIR = "icons"
SCREENSHOTS_DIR = "screenshots"
DATA_DIR = "data"
CATALOG_PATH = os.path.join(DATA_DIR, "catalog.json")
META_PATH = os.path.join(DATA_DIR, "meta.json")

os.makedirs(ICONS_DIR, exist_ok=True)
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

# Load manual descriptions, ratings, developers, and categories
custom_meta = {}
if os.path.exists(META_PATH):
    with open(META_PATH, "r", encoding="utf-8") as f:
        custom_meta = json.load(f)

def get_screenshots(pkg_name):
    folder = os.path.join(SCREENSHOTS_DIR, pkg_name)
    if not os.path.isdir(folder):
        return []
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
    min_sdk = sdk_match.group(1) if sdk_match else "?"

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
    size_mb = (
        f"{size_bytes / (1024 * 1024):.2f} MB"
        if size_bytes > 1024 * 1024
        else f"{size_bytes / 1024:.0f} KB"
    )

    # Merge custom metadata if it exists
    meta = custom_meta.get(pkg_name, {})

    return {
        "id": pkg_name,
        "name": app_name,
        "developer": meta.get("developer", "Unknown Developer"),
        "category": meta.get("category", "Apps"),
        "rating": meta.get("rating", 0.0),
        "description": meta.get("description", "No description provided."),
        "version": ver_name,
        "version_code": ver_code,
        "min_sdk": min_sdk,
        "size": size_mb,
        "icon": icon_out_path,
        "screenshots": get_screenshots(pkg_name),
        "download_url": apk_path.replace("\\", "/")
    }

apps = []
if os.path.exists(APKS_DIR):
    for filename in sorted(os.listdir(APKS_DIR)):
        if filename.lower().endswith(".apk"):
            info = get_apk_info(os.path.join(APKS_DIR, filename))
            if info:
                apps.append(info)

catalog = {"store": "My 2014 Store", "apps": apps}
with open(CATALOG_PATH, "w", encoding="utf-8") as f:
    json.dump(catalog, f, indent=2)

print(f"Updated {CATALOG_PATH} with {len(apps)} app(s).")
