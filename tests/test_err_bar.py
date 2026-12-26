"""Red error bar (1.32.1-ai37): iOS Safari's IndexedDB hiccup ("Attempt to get records from database
without an in-progress transaction") is not shown; any other uncaught promise error still is."""
import asyncio, os, pathlib
from playwright.async_api import async_playwright
HERE = pathlib.Path(__file__).resolve().parent
U = (HERE / '_build' / 'index.html').as_uri()
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
fails = []
def chk(n, ok):
    print(n, bool(ok))
    if not ok: fails.append(n)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        pg = await (await b.new_context(viewport={'width': 400, 'height': 800})).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(U + '#home'); await pg.wait_for_timeout(800)
        bar = "(document.getElementById('errbar')||{}).textContent||''"
        await pg.evaluate("setTimeout(()=>{new DOMException('Attempt to get records from database without an in-progress transaction','UnknownError')},0)"); await pg.wait_for_timeout(900)
        chk('Safari storage hiccup: no red bar', await pg.evaluate(bar) == '')
        await pg.evaluate("setTimeout(()=>{new DOMException('Connection to Indexed Database server lost. Refresh the page to try again','UnknownError')},0)"); await pg.wait_for_timeout(900)
        chk('...nor the "server lost" form', await pg.evaluate(bar) == '')
        await pg.evaluate("setTimeout(()=>{Promise.reject(new Error('Real problem 42'))},0)"); await pg.wait_for_timeout(900)
        chk('any other promise error still shows the red bar', 'Real problem 42' in await pg.evaluate(bar))
        print('FAILED:', ', '.join(fails) or 'none')
        print('page errors', [e for e in errs if 'Real problem 42' not in e and 'in-progress transaction' not in e and 'Indexed Database' not in e])
        await b.close()
asyncio.run(main())
