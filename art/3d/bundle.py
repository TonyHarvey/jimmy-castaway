"""One self-contained page with all the art inside, for trying the game in a browser.
usage: bundle.py ASSETSDIR OUT.html"""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); A,OUT=sys.argv[1:3]
page=open(os.path.join(HERE,'../../screensaver/jimmy-castaway.html')).read(); i=page.index('<script'); js=''
for f in('manifest.js','sound.js','xmas.js','act-jimmy.js','act-xmas.js','act-guests.js','scene-day.js','scene-dusk.js','scene-night.js','scene-nightfire.js',*sorted(f for f in os.listdir(A) if f.startswith('lit-'))):
    p=os.path.join(A,f)
    if os.path.exists(p): js+='<script>'+open(p).read()+'</script>\n'
open(OUT,'w').write(page[:i]+js+page[i:]); print(OUT,round(os.path.getsize(OUT)/1e6,1),'MB')
