"""Sign-in page messages (1.32.1-ah64): errors in bold red, Forgot password's confirmation in the normal colour, and nothing that says whether an account exists."""
import asyncio,functools,http.server,os,pathlib,threading
from playwright.async_api import async_playwright
HERE=pathlib.Path(__file__).resolve().parent;B=HERE/'_build'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
class H(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(B)));threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://127.0.0.1:%d/'%srv.server_port
FAIL=[]
def ok(n,c,x=''):
  print(('ok   ' if c else 'FAIL ')+n,x if not c else '')
  if not c:FAIL.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME);errs=[]
    for scheme,size in (('light',(390,844)),('dark',(1024,768))):
      pg=await b.new_page(viewport={'width':size[0],'height':size[1]},color_scheme=scheme);pg.set_default_timeout(6000);pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.add_init_script("sessionStorage.setItem('mockout','1')");await pg.goto(U+'#signin');await pg.wait_for_selector('#lf')
      await pg.evaluate("()=>{const A=firebase.auth,o=A();window.AUTH=(si,re)=>{o.signInWithEmailAndPassword=()=>Promise.reject({code:'auth/'+si});o.sendPasswordResetEmail=()=>re?Promise.reject({code:'auth/'+re}):Promise.resolve()};firebase.auth=Object.assign(()=>o,A)}")
      look=lambda:pg.evaluate("()=>{const m=document.querySelector('#lmsg'),c=getComputedStyle(m),d=document.createElement('p');d.className='ferr';d.textContent='x';m.parentNode.append(d);const r=getComputedStyle(d).color;d.remove();return {t:m.innerText.replace(/\\s+/g,' ').trim(),red:c.color===r,bold:+c.fontWeight>=700,link:(m.querySelector('a')||{hash:''}).hash,wide:document.documentElement.scrollWidth>innerWidth}}")
      async def signin(c):
        await pg.evaluate("c=>AUTH(c)",c);await pg.fill('#le','nobody@example.com');await pg.fill('#lp','abcdefgh');await pg.press('#lp','Enter');await pg.wait_for_timeout(250);return await look()
      async def forgot(c=''):
        await pg.evaluate("c=>AUTH('x',c)",c);await pg.click('[data-a=forgotpw]');await pg.wait_for_timeout(250);return await look()
      W=[await signin(c) for c in ('invalid-credential','user-not-found','wrong-password')]
      await pg.screenshot(path=str(B/f'signin_error_{scheme}.png'))
      ok(scheme+': wrong email or password is bold red',all(x['red'] and x['bold'] and not x['wide'] for x in W),W);ok(scheme+': the same words whether or not the account exists',W[0]==W[1]==W[2] and W[0]['t']=='Email or password not recognised. New here? Create an account',W);ok(scheme+': with the way to a new account',W[0]['link']=='#signup')
      t=await signin('too-many-requests');ok(scheme+': too many tries in plain words, no new account line',t['t']=='Too many tries. Wait a few minutes and try again.' and t['red'],t)
      f1,f2=await forgot(),await forgot('user-not-found');ok(scheme+': Forgot password confirms in the normal colour',not f1['red'] and not f1['bold'] and f1['t'].startswith('If nobody@example.com has an account'),f1);ok(scheme+': and says the same with no account',f1==f2,f2)
      await pg.screenshot(path=str(B/f'signin_forgot_{scheme}.png'))
      e=await forgot('invalid-email');ok(scheme+': its own errors are red','look right' in e['t'] and e['red'] and e['bold'],e)
      await pg.fill('#le','');e=await forgot();ok(scheme+': no email typed is red too','Type your email' in e['t'] and e['red'],e)
      await pg.close()
    print('FAILED:','; '.join(FAIL) or 'none');print('page errors',errs);await b.close()
asyncio.run(main())
