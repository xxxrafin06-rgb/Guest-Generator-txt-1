"""
========================================
   RAFIN's Free Fire Account Generator
   Author : RAFIN
   Hosted on : Render.com
========================================
"""
from flask import Flask, request, jsonify
import os
import time
import random
import hashlib
import hmac
import json
import threading
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================== RAFIN APP ==================
app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

AUTHOR = "RAFIN"
VERSION = "1.0.0"

AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
APP_ID = 100067

OAUTH_REGISTER_URL = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
OAUTH_TOKEN_URL = "https://100067.connect.garena.com/oauth/guest/token/grant"
MAJOR_REGISTER_URL = "https://loginbp.ppmainecoonghj.com/MajorRegister"
MAJOR_LOGIN_URL = "https://loginbp.ppmainecoonghj.com/MajorLogin"
CHOOSE_REGION_URL = "https://loginbp.ppmainecoonghj.com/ChooseRegion"
GENERATE_NICKNAME_URL = "https://loginbp.ppmainecoonghj.com/GenerateNickname"

REGION_LANG = {
    "BD": "bn", "IND": "hi", "PK": "ur", "SG": "en", "ID": "id",
    "ME": "ar", "US": "en", "BR": "pt", "EU": "en",
}
VALID_REGIONS = set(REGION_LANG.keys())

XOR_KEY = [0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
           0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30]

FIELD_94 = (
    "KqsHT2VL3qIWFzXrd7tzLyveWT/TF90CmPMIC4an51/wSRb217dG1FcXK9o5zpa0MJET/"
    "JqFKWe2STYtUPx8n+Fg8x3SdQ28L46i1kp1COo1dcr7FpJQeZJBFXWkWHHuU1Xewg=="
)
FIELD_102 = bytes.fromhex("47534d1058585f0164")
FIELD_22_HEX = (
    "474752450101010062020000a78910bd098e3ff2e4345d59a31db114ea088f37e32e65"
    "212ff96621793d9eb78720d0bf2ac95176569765247ada5eb01376b3b9931794a4946"
    "d76ef8890779f3f2129317e6e1cb2fdcf7b06247cea343b8d4f167eff85a2e1dfe99"
    "b4583a7e1a155dbe7f7f85cff3b223eb77222ec1228f3ee1ef6ce7f8ca24b00a554"
    "e497328812f8df74c82d519ae3e3ceab436eb145e8a517089a7cef6a4efb22214b2"
    "a4b19989b74807584afe5e52825e7ac60e19a596a9bf02d961de6a0ed2515ec6023"
    "fdb7684d9464b97b21c527ce61b6bee4ef30d20a1fa33a996952d44d44e44f2f86c"
    "768aaf2a7808ad60f91048dca0207961ba7c2555c48341b30190debc775edb2cee24"
    "4cf51fca3760ce4388be2db45e80b813b5beb9c784007b7762d7a1e428affc8a3a4"
    "cd76cbaef648a274297fde33233dccd3f272cb77f39a1affe0365a24954111f768f72"
    "0e77535af024bea2b2726c3bac992374755c3deacf09235e6865d456e651680d115a"
    "751a797225eaacdf9a513cf104526e1a32e5296e111a33ae581a63850837921df848"
    "9adfd41ea895b7cf3f5b2e45d538a6e4f032f590ccbb7daf5fa9c50adadee0799661"
    "4c3f957bda349e6c484fdf55970d1943ad7955a76671298b6d98b636b69ebde6bc94"
    "dbd93ac3393a6ae230130445b2d744189167854a5617be2393e7d8fbb5719a1b4754"
    "1ba466167e3e05a6c244f1301ee2035acf94dffc8adbde747d5cd85e35ead3acc372"
    "a59c4220e54bf63f9d80485f3de2518495c1d0f78c911d2da595911fd2a1989cf17"
    "cf3ded5f6c92dea64d675c555c11df92d6c517ca5d0d61a8962f43f76ec7e87596c"
    "8325ebf9ab0f8e6d2eca33c511ceac6980906ebd68c478665591dcecf788ec6ef34c"
    "fbe3fcc279c6147c5bf91cd43cdc9704236"
)


# ================== RAFIN CORE HELPERS ==================
def xor_open_id(open_id):
    b = open_id.encode("utf-8")
    return bytes(x ^ XOR_KEY[i % len(XOR_KEY)] for i, x in enumerate(b))


def write_varint(value):
    result = []
    while value > 127:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    result.append(value)
    return bytes(result)


def write_varint_field(field_num, value):
    return write_varint((field_num << 3) | 0) + write_varint(value)


def write_string_field(field_num, value):
    b = value.encode("utf-8")
    return write_varint((field_num << 3) | 2) + write_varint(len(b)) + b


def write_bytes_field(field_num, value):
    return write_varint((field_num << 3) | 2) + write_varint(len(value)) + value


def assemble_proto(fields):
    data = bytearray()
    for k, v in fields.items():
        if isinstance(v, bool):
            data.extend(write_varint_field(k, int(v)))
        elif isinstance(v, int):
            data.extend(write_varint_field(k, v))
        elif isinstance(v, str):
            data.extend(write_string_field(k, v))
        elif isinstance(v, bytes):
            data.extend(write_bytes_field(k, v))
    return bytes(data)


def aes_encrypt(plain):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(plain, AES.block_size))


def read_varint(data, offset):
    result = 0
    shift = 0
    while True:
        byte = data[offset]
        result |= (byte & 0x7F) << shift
        offset += 1
        if not (byte & 0x80):
            break
        shift += 7
    return result, offset


def parse_proto(data):
    result = {}
    offset = 0
    while offset < len(data):
        try:
            tag, offset = read_varint(data, offset)
        except Exception:
            break
        fn = tag >> 3
        wt = tag & 0x7
        if wt == 0:
            value, offset = read_varint(data, offset)
            result[fn] = value
        elif wt == 2:
            length, offset = read_varint(data, offset)
            value = data[offset:offset + length]
            offset += length
            try:
                result[fn] = value.decode("utf-8")
            except Exception:
                result[fn] = value.hex()
        else:
            break
    return result


def generate_signature(payload):
    body = json.dumps(payload, separators=(",", ":"))
    return hmac.new(CLIENT_SECRET.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()


# ================== RAFIN API CALLS ==================
def register_guest(session, password):
    payload = {"app_id": APP_ID, "client_type": 2, "password": password, "source": 2}
    headers = {
        "User-Agent": "GarenaMSDK/4.0.42(KB2003 ;Android 13;en;HK;app 2.130.1 2019118332;)",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "Authorization": f"Signature {generate_signature(payload)}",
    }
    body = json.dumps(payload, separators=(",", ":"))
    resp = session.post(OAUTH_REGISTER_URL, data=body, headers=headers, timeout=15)
    if resp.status_code != 200:
        raise Exception(f"Register HTTP {resp.status_code}")
    data = resp.json()
    if data.get("code") != 0:
        raise Exception(f"Register failed: {str(data)[:120]}")
    return str(data["data"]["uid"])


def get_token(session, uid, password):
    payload = {
        "uid": uid, "password": password,
        "response_type": "token", "client_type": "2",
        "client_secret": CLIENT_SECRET, "client_id": "100067",
    }
    headers = {
        "User-Agent": "GarenaMSDK/4.0.30",
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Connection": "Keep-Alive",
    }
    resp = session.post(OAUTH_TOKEN_URL, data=payload, headers=headers, timeout=30)
    if resp.status_code != 200:
        raise Exception(f"Token HTTP {resp.status_code}")
    data = resp.json()
    access_token = data.get("access_token")
    open_id = data.get("open_id")
    if not access_token or not open_id:
        raise Exception(f"Token grant failed: {str(data)[:120]}")
    return access_token, open_id


def generate_nickname(session, open_id):
    encrypted = aes_encrypt(assemble_proto({1: "en", 2: open_id}))
    headers = {
        "Accept-Encoding": "gzip",
        "Authorization": "Bearer",
        "Connection": "Keep-Alive",
        "Content-Type": "application/x-www-form-urlencoded",
        "Expect": "100-continue",
        "Host": GENERATE_NICKNAME_URL.split("/")[2],
        "ReleaseVersion": "OB55",
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1",
        "X-Unity-Version": "2022.3.47f1",
    }
    resp = session.post(GENERATE_NICKNAME_URL, data=encrypted, headers=headers, timeout=30)
    if resp.status_code != 200:
        raise Exception(f"GenerateNickname HTTP {resp.status_code}")
    return resp.text.strip()


def send_major_register(session, name, access_token, open_id, lang="en"):
    field14 = xor_open_id(open_id)
    fields = {
        1: name,
        2: access_token,
        3: open_id,
        5: 102000007,
        6: 4,
        7: 1,
        8: 4,
        13: 1,
        14: field14,
        15: lang,
        16: 1,
        20: "1.132.21",
        21: 1,
        22: bytes.fromhex(FIELD_22_HEX),
    }
    encrypted = aes_encrypt(assemble_proto(fields))
    headers = {
        "Host": MAJOR_REGISTER_URL.split("/")[2],
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": str(int(time.time())),
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Content-Length": str(len(encrypted)),
    }
    resp = session.post(MAJOR_REGISTER_URL, data=encrypted, headers=headers, timeout=30)
    if resp.status_code != 200:
        raise Exception(f"MajorRegister HTTP {resp.status_code}")
    return parse_proto(resp.content)


def build_major_login_payload(access_token, open_id, region="IND", platform=4):
    return {
        3: time.strftime("%Y-%m-%d %H:%M:%S"),
        4: "free fire",
        5: 1,
        7: "1.132.21",
        8: "Android OS 13 / API-33 (TP1A.220624.014/N981USQS7HXE3)",
        9: "Handheld",
        10: "45412",
        11: "WIFI",
        12: 1280,
        13: 720,
        14: "320",
        15: "ARM64 FP ASIMD AES | 2352 | 8",
        16: 5459,
        17: "Mali-G610",
        18: "OpenGL ES 3.2 v1.g18p0-01eac0.45b53a47bd34654ff283f7bb27e30e58",
        19: "Google|4e0be715-71d1-432d-9621-56329b73b43d",
        20: "162.128.105.151",
        21: str(region).lower(),
        22: open_id,
        23: str(platform),
        24: "Handheld",
        25: "samsung SM-N981U",
        29: access_token,
        30: 1,
        41: "45412",
        42: "WIFI",
        57: "1ac4b80ecf0478a44203bf8fac6120f5",
        60: 28294,
        61: 24464,
        62: 2259,
        64: 24592,
        65: 28294,
        66: 24592,
        67: 28294,
        70: int(platform),
        73: 1,
        74: "/data/app/~~uVgJJUOZ9KWaB7F40DHTfg==/com.dts.freefireth-kQI-JMrS4vfgp3LU_8CSpw==/lib/arm64",
        76: 1,
        77: "066a589fa3f5658377634fe7b1d88556|/data/app/~~uVgJJUOZ9KWaB7F40DHTfg==/com.dts.freefireth-kQI-JMrS4vfgp3LU_8CSpw==/base.apk",
        78: 6,
        79: 2,
        81: "64",
        83: "2019121227",
        85: 3,
        86: "OpenGLES2",
        87: 8191,
        88: 4,
        92: 9175,
        93: "3rd_party",
        94: FIELD_94,
        95: 111107,
        96: '{"cur_rate":null,"support_etc2":false}',
        97: 1,
        98: 1,
        99: "4",
        100: "4",
        102: FIELD_102,
        104: 12803,
        105: 1,
        106: (
            "https://dl.bs.freefiremobile.com/live/ABHotUpdates/"
            "|https://core-bs.freefiremobile.com/live/ABHotUpdates/"
            "|ac2c27398b1d5d95a4b6b6e04fa94066"
        ),
        107: "1.d3eddcf3abb3585f",
    }


def send_major_login(session, access_token, open_id, region="IND", platform_type="4"):
    body = build_major_login_payload(access_token, open_id, region, platform_type)
    encrypted = aes_encrypt(assemble_proto(body))
    headers = {
        "Host": "loginbp.ppmainecoonghj.com",
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": "1789636317",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Content-Length": str(len(encrypted)),
    }
    resp = session.post(MAJOR_LOGIN_URL, data=encrypted, headers=headers, timeout=30, verify=False)
    if resp.status_code != 200:
        raise Exception(f"MajorLogin HTTP {resp.status_code}")
    if len(resp.content) <= 64:
        raise Exception("MajorLogin response too short")
    return parse_proto(resp.content[64:])


def send_choose_region(session, jwt, region):
    encrypted = aes_encrypt(assemble_proto({1: region.upper()}))
    headers = {
        "Host": "loginbp.ppmainecoonghj.com",
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": str(int(time.time())),
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Content-Length": str(len(encrypted)),
    }
    resp = session.post(CHOOSE_REGION_URL, data=encrypted, headers=headers, timeout=30, verify=False)
    return resp.status_code, resp.content


# ================== RAFIN ACCOUNT CREATOR ==================
def create_one(region, lang, retries):
    last_err = None
    for attempt in range(retries):
        try:
            session = requests.Session()
            session.verify = False

            password = hashlib.sha256(os.urandom(32)).hexdigest().upper()
            uid = register_guest(session, password)
            access_token, open_id = get_token(session, uid, password)

            try:
                nickname = generate_nickname(session, open_id)
            except Exception:
                nickname = f"RAFIN{random.randint(10000, 99999)}"

            reg_resp = send_major_register(session, nickname, access_token, open_id, lang)
            account_id = reg_resp.get(3)
            if not account_id:
                raise Exception("no account_id")

            login1 = send_major_login(session, access_token, open_id, region, "4")
            jwt1 = login1.get(8)
            if isinstance(jwt1, bytes):
                jwt1 = jwt1.decode("utf-8", errors="ignore")
            if not jwt1:
                raise Exception("no jwt1")

            try:
                send_choose_region(session, jwt1, region)
            except Exception:
                pass

            login2 = send_major_login(session, access_token, open_id, region, "4")
            jwt2 = login2.get(8)
            if isinstance(jwt2, bytes):
                jwt2 = jwt2.decode("utf-8", errors="ignore")
            jwt = jwt2 or jwt1

            client_url = login2.get(10) or login1.get(10) or ""
            if isinstance(client_url, bytes):
                client_url = client_url.decode("utf-8", errors="ignore")

            return {
                "uid": uid,
                "password": password,
                "nickname": nickname,
                "open_id": open_id,
                "access_token": access_token,
                "account_id": account_id,
                "region": region,
                "jwt": jwt,
                "client_url": str(client_url).strip(),
                "made_by": AUTHOR,
            }
        except Exception as e:
            last_err = str(e)
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
    return {"error": last_err or "failed after retries"}


# ================== RAFIN ROUTES ==================
@app.route("/", methods=["GET"])
def root():
    """RAFIN Generator - Home"""
    return jsonify({
        "author": AUTHOR,
        "version": VERSION,
        "title": "RAFIN's Free Fire Account Generator",
        "endpoint": "/Rishu",
        "example": "/Rishu?Region=BD&Gen=2",
        "valid_regions": sorted(VALID_REGIONS),
        "status": "online",
        "hosted_on": "render.com",
    })


@app.route("/health", methods=["GET"])
def health():
    """Render health check"""
    return jsonify({"status": "ok", "author": AUTHOR}), 200


@app.route("/Rishu", methods=["GET"])
def rishu():
    """RAFIN's generator - main endpoint"""
    region = (request.args.get("Region") or "").strip().upper()
    if region not in VALID_REGIONS:
        return jsonify({
            "author": AUTHOR,
            "error": "invalid region",
            "valid": sorted(VALID_REGIONS),
        }), 400

    try:
        gen = int(request.args.get("Gen", "1"))
    except ValueError:
        return jsonify({"author": AUTHOR, "error": "Gen must be an integer"}), 400
    if gen <= 0:
        return jsonify({"author": AUTHOR, "error": "Gen must be > 0"}), 400
    if gen > 50:
        return jsonify({"author": AUTHOR, "error": "Gen too large (max 50 per request)"}), 400

    try:
        threads = int(request.args.get("Threads", "5"))
        if threads <= 0:
            threads = 5
    except ValueError:
        threads = 5

    try:
        retries = int(request.args.get("Retries", "3"))
        if retries <= 0:
            retries = 3
    except ValueError:
        retries = 3

    lang = REGION_LANG.get(region, "en")
    started = time.time()

    accounts = []
    errors = []

    with ThreadPoolExecutor(max_workers=threads) as pool:
        futures = [pool.submit(create_one, region, lang, retries) for _ in range(gen)]
        for fut in as_completed(futures):
            r = fut.result()
            if r.get("error"):
                errors.append(r["error"])
            else:
                accounts.append(r)

    elapsed = round(time.time() - started, 2)

    return jsonify({
        "author": AUTHOR,
        "region": region,
        "requested": gen,
        "generated": len(accounts),
        "failed": len(errors),
        "elapsed_sec": elapsed,
        "accounts": accounts,
        "errors": errors,
    })


# ================== RAFIN ENTRY ==================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"🚀 RAFIN's Generator starting on port {port}")
    app.run(host="0.0.0.0", port=port, threaded=True)