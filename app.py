# app.py
from flask import Flask, request, jsonify
from playwright.sync_api import sync_playwright
import requests, time, random, re, html
from urllib.parse import quote

app = Flask(__name__)

# === CONFIG ===
TEMPMail_API_TOKEN = "81|GuaySUpBVlxxVCTUSVsv0yP0c5Ki9xo2mzNvAAJu1d32858b"
PASSWORD = "Mayday2023@@@"
REQUIRED_KEY = "bettercallghaith"

FIRST_NAMES = ["James","Olivia","Sophia","Lucas","Emma","Noah","Ava","Liam","Isabella","Mia"]
LAST_NAMES  = ["Smith","Johnson","Brown","Davis","Wilson","Moore","Taylor","Anderson","Thomas","Jackson"]

def create_email():
    r = requests.post("https://api.tempmail.co/v1/addresses",
                      headers={"Authorization": f"Bearer {TEMPMail_API_TOKEN}"})
    email = r.json().get("email") or r.json().get("data", {}).get("email")
    return email

def get_verification_link(email):
    headers = {"Authorization": f"Bearer {TEMPMail_API_TOKEN}"}
    for _ in range(60):
        try:
            inbox = requests.get(f"https://api.tempmail.co/v1/addresses/{quote(email)}/emails",
                                 headers=headers).json()
            for msg in inbox.get("data", []):
                if "vocloner" in msg.get("from", "").lower():
                    uuid = msg["uuid"]
                    body = requests.get(f"https://api.tempmail.co/v1/emails/{uuid}",
                                        headers=headers).json()["data"]["body"]
                    match = re.search(r'https://vocloner\.com/verify\.php\?token=[a-f0-9]+', body)
                    if match:
                        return html.unescape(match.group(0))
        except: pass
        time.sleep(2)
    return None

def create_vocloner_account():
    email = create_email()
    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}".split()
    first, last = name[0], name[1]

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        context = browser.new_context(viewport={"width": 1200, "height": 800})
        page = context.new_page()

        try:
            page.goto("https://vocloner.com/signup.php", wait_until="networkidle")
            page.fill('input[name="first_name"]', first)
            page.fill('input[name="last_name"]', last)
            page.fill('input[name="email"]', email)
            page.fill('input[name="password"]', PASSWORD)
            page.check('input[name="agree"]')
            page.click('button[type="submit"]')
            page.wait_for_load_state("networkidle", timeout=15000)

            link = get_verification_link(email)
            if link:
                page.goto(link, wait_until="networkidle", timeout=20000)
                time.sleep(5)

            return {"email": email, "password": PASSWORD, "name": f"{first} {last}", "status": "verified"}
        finally:
            browser.close()

@app.route('/create', methods=['POST'])
def create():
    key = request.headers.get("Authorization", "").replace("Bearer ", "")
    if key != REQUIRED_KEY:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        acc = create_vocloner_account()
        return jsonify({"success": True, "account": acc})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/')
def home():
    return "Vocloner Creator API – Send POST to /create with Authorization: Bearer bettercallghaith"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
