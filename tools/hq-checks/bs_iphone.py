"""One real-iPhone Safari session on BrowserStack Automate: sign in with a one-time HQ link, screenshot pages,
check layout, long-press test. Usage: run.py <login link> <base> [device] [os]"""
import json, os, sys, time
from appium import webdriver
from appium.options.common import AppiumOptions

env = dict(l.strip().split("=", 1) for l in open(os.path.expanduser("~/.config/browserstack.env")) if "=" in l and not l.startswith("#"))
LINK, BASE = sys.argv[1], sys.argv[2]
DEV, OS = (sys.argv[3] if len(sys.argv) > 3 else "iPhone 15"), (sys.argv[4] if len(sys.argv) > 4 else "17")
OUT = os.path.join(os.path.dirname(__file__), DEV.replace(" ", "_"))
os.makedirs(OUT, exist_ok=True)

o = AppiumOptions()
o.load_capabilities({"platformName": "iOS", "browserName": "safari", "bstack:options": {
    "deviceName": DEV, "osVersion": OS, "realMobile": "true", "projectName": "HQ", "buildName": "HQ v2 iPhone",
    "sessionName": f"HQ v2 on {DEV}", "video": "false", "networkLogs": "false", "consoleLogs": "disable",
    "userName": env["BROWSERSTACK_USERNAME"], "accessKey": env["BROWSERSTACK_ACCESS_KEY"]}})
t0 = time.time()
d = webdriver.Remote("https://hub-cloud.browserstack.com/wd/hub", options=o)
print("session up in", round(time.time() - t0), "s")
res = []
try:
    d.get(LINK); time.sleep(4)
    CHECK = """const w=innerWidth;return {url:location.pathname,w,docW:document.documentElement.scrollWidth,
      h:document.body.scrollHeight,broken:[...document.images].filter(i=>i.complete&&i.naturalWidth===0&&i.src).length,
      safeTop:getComputedStyle(document.querySelector('.top')||document.body).paddingTop,
      callout:getComputedStyle(document.querySelector('a')||document.body).webkitTouchCallout,
      standalone:navigator.standalone===true}"""
    for path in ["/v2/", "/v2/crew", "/v2/plate", "/v2/ranks", "/v2/me"]:
        d.get(BASE + path); time.sleep(3.5)
        r = d.execute_script(CHECK); res.append(r); print(json.dumps(r))
        d.save_screenshot(f"{OUT}/{path.strip('/').replace('/', '_') or 'home'}.png")
    # long-press a crew face (should NOT show Safari's link menu)
    d.get(BASE + "/v2/crew"); time.sleep(3.5)
    try:
        d.switch_to.context("NATIVE_APP")
        s = d.get_window_size()
        el = None
        d.execute_script("mobile: touchAndHold", {"x": s["width"] * 0.17, "y": s["height"] * 0.62, "duration": 1.5})
        time.sleep(1); d.save_screenshot(f"{OUT}/longpress.png")
        print("long-press done")
    except Exception as e:
        print("long-press failed:", str(e)[:200])
    d.execute_script('browserstack_executor: {"action": "setSessionStatus", "arguments": {"status":"passed","reason":"ran"}}') if d.current_context != "NATIVE_APP" else None
finally:
    d.quit()
    print("minutes used ~", round((time.time() - t0) / 60, 1))
