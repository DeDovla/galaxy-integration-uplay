import os
from definitions import System, SYSTEM
import re
import certifi
import ssl
import logging as log
from urllib.request import Request, urlopen
import json

UBISOFT_REGISTRY = "SOFTWARE\\Ubisoft"
STEAM_REGISTRY = "Software\\Valve\\Steam"
UBISOFT_REGISTRY_LAUNCHER = "SOFTWARE\\Ubisoft\\Launcher"
UBISOFT_REGISTRY_LAUNCHER_INSTALLS = "SOFTWARE\\Ubisoft\\Launcher\\Installs"
LOCAL_APPDATA = os.getenv("LOCALAPPDATA")
APPDATA_PATH = os.path.join(LOCAL_APPDATA, "Ubisoft Game Launcher")


if SYSTEM == System.WINDOWS:
    UBISOFT_SETTINGS_YAML = os.path.join(LOCAL_APPDATA, 'Ubisoft Game Launcher', 'settings.yml')

UBISOFT_CONFIGURATIONS_BLACKLISTED_NAMES = ["gamename", "l1", '', 'ubisoft game', 'name']

CHROME_USERAGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/72.0.3626.121 Safari/537.36"
URL = "https://store.ubisoft.com/on/demandware.store/Sites-us_ubisoft-Site/en-US/UPlayConnect-GetAPISettingsJson" # updated API IDs
REQ = Request(URL, headers={"User-Agent": CHROME_USERAGENT})

# On some machines the Windows Certificate Store is malformed. As this is the case there is now more try-except blocks to use certifi instead when sending the request.
try:
    with urlopen(REQ) as response:
        DATA = json.load(response) # response as JSON
except Exception as e:
    log.warning(f"Primary HTTPS request failed, retrying with certifi CA: {e}")
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())   
    with urlopen(REQ, context=SSL_CONTEXT) as response:
        DATA = json.load(response) # response as JSON
        
try:
    CLUB_APPID = DATA["app-id"]
    CLUB_GENOME_ID = DATA["genome-id"]
except KeyError as e:
    raise RuntimeError(f"Required key missing in response: {e}")

AUTH_PARAMS = {
    "window_title": "Login | Ubisoft WebAuth",
    "window_width": 460,
    "window_height": 690,
    "start_uri": f"https://connect.ubisoft.com/login?appId={CLUB_APPID}&genomeId={CLUB_GENOME_ID}&lang=en-US&nextUrl=https:%2F%2Fconnect.ubisoft.com%2Fready",
    "end_uri_regex": r".*rememberMeTicket.*"
}

def regex_pattern(regex):
    return ".*" + re.escape(regex) + ".*"


AUTH_JS = {regex_pattern(r"connect.ubisoft.com/ready"): [
            r'''
            window.location.replace("https://connect.ubisoft.com/change_domain/"); 

            '''
        ],
            regex_pattern(r"connect.ubisoft.com/change_domain"): [
            r'''
            window.location.replace(localStorage.getItem("PRODloginData") +","+ localStorage.getItem("PRODrememberMe") +"," + localStorage.getItem("PRODlastProfile"));

            '''
        ]}

