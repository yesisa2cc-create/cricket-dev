"""Club history data layer (1.32.1-ah22): runs tests/hist_unit.js in Node (same functions as the app) so the PR check runs it."""
import subprocess,os
H=os.path.dirname(os.path.abspath(__file__))
p=subprocess.run(['node',os.path.join(H,'hist_unit.js')],capture_output=True,text=True)
print(p.stdout+p.stderr)
print('FAILED: none' if p.returncode==0 else 'FAILED: hist_unit.js')
print([])
