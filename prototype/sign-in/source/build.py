import re,base64,json
s=open('/tmp/app.html').read();i=s.find('const PH={');j=s.find('};',i);ph=json.loads(s[i+9:j+1])
u=lambda f:'data:image/webp;base64,'+base64.b64encode(open(f,'rb').read()).decode()
t=open('src2.html').read();need=set(re.findall(r"ic\('([a-z-]+)'\)|i:'([a-z-]+)'",t));need={a or b for a,b in need}
t=t.replace('@@LOGO@@',u('/tmp/logo.webp')).replace('@@MARK@@',u('/mnt/project-files/screens/logo-home/mark.webp')).replace('@@PH@@',json.dumps({k:ph[k] for k in need}))
open('site/index.html','w').write(t);print(len(t),need)
