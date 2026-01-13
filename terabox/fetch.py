from playwright.sync_api import sync_playwright
import json
import time
import os
import re
from . import auth, config

def login(remote_name, username=None, password=None):
    with sync_playwright() as p:
        print("Launching browser...")
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        print("Navigating to Terabox Login...")
        page.goto("https://www.1024terabox.com/main?category=all")

        try:
            page.wait_for_load_state("networkidle", timeout=5000)
        except:
            pass

        if "passport" in page.url or "login" in page.url or page.get_by_text("Log in").count() > 0 or page.locator(".login-btn").count() > 0:
            print("Login required.")
            try:
                if page.get_by_text("Log in").is_visible():
                    page.get_by_text("Log in").click()
                elif page.locator(".login-btn").is_visible():
                    page.locator(".login-btn").click()
            except Exception:
                pass

            print("Waiting for login inputs...")
            try:
                page.wait_for_selector(".email-input, [placeholder='Enter your email']", timeout=10000)
                
                # Use provided credentials if available
                user_to_use = username
                pass_to_use = password
                
                print(f"Auto-filling credentials for {user_to_use}...")
                page.fill(".email-input", user_to_use)
                page.fill(".pwd-input", pass_to_use)
                time.sleep(1)
                
                submit_btn = page.locator(".login-submit-btn")
                try:
                    submit_btn.expect_not_to_have_class(re.compile(r"btn-disabled"), timeout=5000)
                except:
                    pass

                print("Submitting form...")
                submit_btn.click()
                print("Waiting for login redirect...")
                page.wait_for_timeout(5000)
            except Exception as e:
                print(f"Auto-login failed: {e}. Please login manually.")

        print("Navigating directly to https://dm.1024terabox.com/main...")
        page.goto("https://dm.1024terabox.com/main")
        try:
            page.wait_for_load_state("load", timeout=10000)
        except:
            pass
        page.wait_for_timeout(5000)

        print(f"Login success. Saving session for remote '{remote_name}'...")
        session_data = {
            "cookies": context.cookies(),
            "js_token": js_token,
            "bdstoken": bdstoken,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
        }

        config.save_remote(remote_name, session_data)
        browser.close()

def get_user_info(remote_name):
    session, js_token, bdstoken, _ = auth.get_session_and_params(remote_name)
    
    # 1. Get UK (User Key) first
    uk_url = "https://dm.1024terabox.com/api/check/login"
    uk = None
    try:
        r = session.get(uk_url, params={"app_id": "250528", "jsToken": js_token})
        if r.status_code == 200:
            uk = r.json().get("uk")
    except:
        pass
        
    if not uk:
        return "Unknown"

    # 2. Get User Details
    url = "https://dm.1024terabox.com/api/user/getinfo"
    params = {
        "app_id": "250528",
        "web": "1",
        "channel": "dubox",
        "clienttype": "0",
        "jsToken": js_token,
        "bdstoken": bdstoken,
        "user_list": f"[{uk}]"
    }
    try:
        r = session.get(url, params=params)
        r.raise_for_status()
        data = r.json()
        if data.get("errno") == 0:
            records = data.get("records", [])
            if records:
                # Prioritize email, then uname, then nick_name
                email = records[0].get("email")
                if email and "****" in email: # masked email
                    return f"{records[0].get('uname')} ({email})"
                return email or records[0].get("uname") or records[0].get("nick_name")
        return "Unknown"
    except:
        return "Unknown"
