"""Renders whole beats on one GPU: python colab.py <out dir> slug:mode [slug:mode ...]. Finished clips are kept in <out>/clips, so it can be started again."""
import sys,os,json,subprocess,time,shutil,glob
OUT=sys.argv[1]; BL=os.environ.get('BLENDER','blender'); SPP=os.environ.get('SPP','32'); W='/content/w'; os.makedirs(W,exist_ok=True)
if not os.path.isdir('art'): sys.exit('run from the repo root')
nf=lambda f:int(subprocess.check_output(['ffprobe','-v','error','-count_packets','-select_streams','v','-show_entries','stream=nb_read_packets','-of','csv=p=0',f]).decode().strip().strip(',') or 0)
for job in sys.argv[2:]:
    slug,mode=job.split(':'); P=json.load(open(f'art/series/data/{slug}.plan.json')); C=P['clips'] if mode=='wide' else P['tall']; p='w' if mode=='wide' else 't'; res='1920x1080' if mode=='wide' else '1080x1920'; K=f'{OUT}/clips/{slug}'; os.makedirs(K,exist_ok=True); fin=f'{OUT}/{slug}-{mode}.mp4'
    if os.path.exists(fin): print('have',fin); continue
    T=time.time(); L=f'{W}/{slug}-{mode}'; os.makedirs(L,exist_ok=True)
    for i,c in enumerate(C):
        k=f'{K}/{p}{i:02d}.mp4'
        if os.path.exists(k) and nf(k)>=c['n']: shutil.copy(k,L); continue
        D=f'{W}/f'; shutil.rmtree(D,ignore_errors=True); os.makedirs(D); t=time.time()
        r=subprocess.run([BL,'-b','-P','art/'+P['script'],'--','art/'+P['data'],D+'/f',res,SPP,str(c['t0']),'0',str(c['n']-1)],env={**os.environ,'GPU':'1'},capture_output=True,text=True); n=len(os.listdir(D)); g=[x for x in r.stdout.splitlines() if x.startswith('GPU')]
        if n<c['n']: print('FAIL',slug,p,i,n,c['n'],r.stdout[-600:],r.stderr[-600:],flush=True); sys.exit(1)
        subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-i',D+'/f%05d.png','-c:v','libx264','-crf','12','-preset','fast','-g','12','-pix_fmt','yuv420p',f'{L}/{p}{i:02d}.mp4'],check=True); shutil.copy(f'{L}/{p}{i:02d}.mp4',k)
        print(f'{time.strftime("%H:%M")} {slug} {p}{i:02d} {c["n"]} frames {(time.time()-t)/c["n"]:.2f} s/frame',g[:1] if i==0 else '',flush=True)
    subprocess.run([sys.executable,'art/series/final.py','art',slug,L,'art/series/data/logo-1080.mp4',f'{W}/{slug}-{mode}.mp4',mode,str(os.cpu_count())],check=True); shutil.copy(f'{W}/{slug}-{mode}.mp4',fin); shutil.rmtree(L); print(f'DONE {slug} {mode} {(time.time()-T)/60:.1f} min',flush=True)
