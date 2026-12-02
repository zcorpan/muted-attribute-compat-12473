# Runs sanity/matrix.html (local only) in a reference browser and prints each scenario's muted value
# next to the expected value for modes 0, 1 and 3. Usage: ref_matrix.py chrome <binary> | safari
import asyncio, json, sys, time
import harness, sanity_matrix_expect as E

base = harness.serve(harness.here('sanity'))
url = base + 'matrix.html'


async def chrome(binary):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path=binary, headless=True, chromium_sandbox=True)
        pg = await br.new_page()
        await pg.goto(url)
        await pg.wait_for_function('window.__autoDone', timeout=20000)
        await pg.click('#go')
        await pg.wait_for_function('window.__goDone', timeout=20000)
        r = await pg.evaluate('window.__results')
        v = br.version
        await br.close()
        return v, r


def safari():
    from selenium import webdriver
    from selenium.webdriver.safari.options import Options
    from selenium.webdriver.safari.service import Service
    o = Options()
    o.use_technology_preview = True
    d = webdriver.Safari(options=o, service=Service(executable_path='/Applications/Safari Technology Preview.app/Contents/MacOS/safaridriver'))
    try:
        d.get(url)
        end = time.time() + 20
        while not d.execute_script('return !!window.__autoDone') and time.time() < end:
            time.sleep(0.3)
        d.find_element('id', 'go').click()
        end = time.time() + 20
        while not d.execute_script('return !!window.__goDone') and time.time() < end:
            time.sleep(0.3)
        return d.capabilities.get('browserVersion'), d.execute_script('return window.__results')
    finally:
        d.quit()


version, res = asyncio.run(chrome(sys.argv[2])) if sys.argv[1] == 'chrome' else safari()
print(f'== {sys.argv[1]} {version}')
for name, exp in E.EXPECT.items():
    got = (res or {}).get(name)
    m = got and got['muted']
    match = [lbl for lbl, want in zip(('mode0', 'mode1', 'mode3'), exp) if want == m]
    print(f"  {name}: muted={m} paused={got and got['paused']} {got and got.get('note') or ''}  matches {','.join(match) or 'none'}")
