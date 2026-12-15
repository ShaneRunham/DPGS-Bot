"""Real iPhone: sign in in Safari, Share > Add to Home Screen, open the home-screen app, screenshot."""
import os, sys, time
from appium import webdriver
from appium.options.common import AppiumOptions
from appium.webdriver.common.appiumby import AppiumBy as By
env = dict(l.strip().split("=", 1) for l in open(os.path.expanduser("~/.config/browserstack.env")) if "=" in l)
LINK, BASE = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(__file__), "a2hs"); os.makedirs(OUT, exist_ok=True)
o = AppiumOptions()
o.load_capabilities({"platformName": "iOS", "browserName": "safari", "bstack:options": {
    "deviceName": "iPhone 15", "osVersion": "17", "realMobile": "true", "projectName": "HQ", "buildName": "HQ v2 iPhone",
    "sessionName": "Add to Home Screen", "video": "false", "networkLogs": "false",
    "userName": env["BROWSERSTACK_USERNAME"], "accessKey": env["BROWSERSTACK_ACCESS_KEY"]}})
t0 = time.time(); d = webdriver.Remote("https://hub-cloud.browserstack.com/wd/hub", options=o)
n = 0
def shot(name):
    global n; n += 1; d.save_screenshot(f"{OUT}/{n:02d}-{name}.png")
def tap(label, how=By.ACCESSIBILITY_ID, wait=8):
    end = time.time() + wait
    while time.time() < end:
        els = d.find_elements(how, label)
        if els: els[0].click(); return True
        time.sleep(0.5)
    raise RuntimeError(f"not found: {label}")
try:
    d.get(LINK); time.sleep(4); d.get(BASE + "/v2/"); time.sleep(4)
    d.switch_to.context("NATIVE_APP"); shot("safari")
    tap("ShareButton") if d.find_elements(By.ACCESSIBILITY_ID, "ShareButton") else tap("Share")
    time.sleep(2); shot("sheet")
    for _ in range(4):
        if d.find_elements(By.ACCESSIBILITY_ID, "Add to Home Screen"): break
        d.execute_script("mobile: swipe", {"direction": "up"}); time.sleep(1)
    tap("Add to Home Screen"); time.sleep(2); shot("addsheet")
    tap("Add"); time.sleep(3); shot("after-add")
    # it lands on the home screen with the new icon; tap it
    tap("DPGS HQ", wait=10); time.sleep(6); shot("app")
    time.sleep(4); shot("app2")
    print("ok")
except Exception as e:
    print("FAILED:", str(e)[:300]); shot("fail")
    open(f"{OUT}/source.xml", "w").write(d.page_source)
finally:
    d.quit(); print("minutes ~", round((time.time() - t0) / 60, 1))
