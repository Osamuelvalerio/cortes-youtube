from pathlib import Path
import os,sys,json,subprocess as sp,shutil,re,time,tempfile,hashlib,wave,math
from arte import arte
from datetime import datetime
R=Path(__file__).resolve().parent
home=R.parent
def save(p,d):
 p.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def check(ok,msg):
 if not ok:raise ValueError(msg)
def run(*args,cwd=None):
 sp.run(['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y',*args],check=True,cwd=cwd)
def probe(p):
 d=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
 v=next(s for s in d['streams'] if s['codec_type']=='video')
 check(any(s['codec_type']=='audio' for s in d['streams']),'Vídeo sem áudio')
 return float(d['format']['duration']),v['width'],v['height']
def models(voice=False):
 import requests
 for line in (R/'hashes.txt').read_text().splitlines():
  sha,name=line.split()
  if ('onnx' in name)!=voice:continue
  file=R/name
  if file.exists() and hashlib.sha256(file.read_bytes()).hexdigest()==sha:continue
  file.parent.mkdir(parents=True,exist_ok=True)
  url='https://huggingface.co/'+('rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/' if voice else 'Systran/faster-whisper-base/resolve/main/')+file.name
  print('Baixando modelo',file.name)
  part=file.with_name(file.name+'.part')
  with requests.get(url,stream=True,timeout=150) as resp,part.open('wb') as f:
   resp.raise_for_status()
   for chunk in resp.iter_content(1024*512):f.write(chunk)
  check(hashlib.sha256(part.read_bytes()).hexdigest()==sha,'Modelo diferente do testado: '+name)
  part.replace(file)
def source(s):
 s=s.strip().strip('"')
 if not s.startswith(('http://','https://')) and Path(s).is_file():return Path(s).resolve()
 m=re.fullmatch(r'(?:(?:https?://)?(?:(?:www|m|music)\.)?(?:youtube\.com/(?:watch\?v=|shorts/|live/)|youtu\.be/))?([\w-]{11})(?:[?&#].*)?',s,re.ASCII)
 check(m,'Informe o link do YouTube, ID ou caminho do arquivo.')
 id=m[1];folder=home/'downloads';folder.mkdir(exist_ok=True)
 file=folder/(id+'.mp4')
 if not file.exists():
  sp.run([sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist','-f','bv*[height<=1080]+ba/b[height<=1080]/b','--merge-output-format','mp4','--remux-video','mp4','-o',str(folder/(id+'.%(ext)s')),'https://www.youtube.com/watch?v='+id],check=True)
 return file
def transcribe(src,work,dur):
 import numpy as np
 from faster_whisper import WhisperModel
 models()
 model=WhisperModel(str(R/'modelos/wh'),device='cpu',compute_type='int8')
 entries=[]
 for t in range(0,math.ceil(dur),300):
  if dur-t<.05:break
  print('Transcrevendo',t,'de',round(dur),'s')
  raw=sp.check_output(['ffmpeg','-loglevel','error','-ss',str(t),'-i',str(src),'-t','300','-ac','1','-ar','16000','-f','f32le','-'])
  segments,_=model.transcribe(np.frombuffer(raw,dtype='float32').copy(),language='pt',word_timestamps=True,condition_on_previous_text=False)
  for seg in segments:
   for w in seg.words or []:
    if w.word.strip() and w.end>w.start:entries.append([round(t+w.start,2),round(t+w.end,2),w.word.strip()])
 check(entries,'Nenhuma fala localizada.')
 save(work/'palavras.json',entries)
 return entries
def prepare(src,work,dur):
 work.mkdir(parents=True,exist_ok=True)
 key=[str(src),src.stat().st_size,src.stat().st_mtime_ns]
 cache=work/'palavras.json'
 if cache.exists() and (work/'fonte.json').exists() and read(work/'fonte.json')==key:words=read(cache)
 else:
  words=transcribe(src,work,dur)
  save(work/'fonte.json',key)
 template={'video':src.name,'cortes':[{'nome':'Curto_01','trechos':[[0,round(min(20,dur),2)]],'narracao':'Escreva aqui o contexto do corte.','cta':True,'marca':True,'progresso':True,'legendas_ativas':True}]}
 save(work/'modelo.json',template)
 lines=['Fonte '+src.name+' | duração em segundos '+str(dur),'Selecione cortes completos, início e fim em segundos do original, narração curta em português. Devolva um JSON Allcuts V3 seguindo o exemplo. Omita legendas para sincronização automática.','Exemplo: '+json.dumps(template,ensure_ascii=False)]
 text=[]
 for i,(a,b,w) in enumerate(words):
  if not text:start=a
  text.append(w)
  if w.endswith(('.','?','!')) or len(text)>=12 or i==len(words)-1 or words[i+1][0]-b>.55:
   lines.append(f'[{start:.2f} - {b:.2f}] '+' '.join(text));text=[]
 (work/'transcricao.txt').write_text('\n'.join(lines),encoding='utf8')
 return words
def validate(d,src,dur):
 check(isinstance(d,dict),'Objeto JSON esperado')
 if d.get('video'):check(Path(d['video'].replace('\\','/')).stem.lower()==src.stem.lower(),'O JSON corresponde a outro vídeo.')
 cuts=d.get('cortes',[d])
 check(isinstance(cuts,list) and 1<=len(cuts)<=30,'Informe 1 a 30 cortes.')
 for c in cuts:
  check(re.fullmatch('[A-Za-z0-9_-]{1,70}',c.get('nome','')),'Nome inválido. Use letras, números, - ou _.')
  check(1<=len(c['trechos'])<=30,'Trechos ausentes')
  for a,b in c['trechos']:check(0<=a<b<=dur and b-a>=.15,'Confira o intervalo '+str([a,b]))
  check(sum(b-a for a,b in c['trechos'])<=180,'Máximo de 180 segundos de falas.')
  check(isinstance(c.get('narracao',''),str) and len(c.get('narracao',''))<=160,'Narração muito longa')
  for a,b,k,s in c.get('legendas',[]):check(0<=a<b and k in ('L','T') and isinstance(s,str),'Legenda inválida')
 return cuts
def subtitles(c,words):
 manual=[v for v in c.get('legendas',[]) if v[2]=='L']
 if manual:
  out=[]
  for a,b,_,s in manual:
   tokens=s.split()
   for i,v in enumerate(tokens):out.append([a+(b-a)*i/len(tokens),a+(b-a)*(i+1)/len(tokens),v])
  return out
 off=0;out=[]
 for a,b in c['trechos']:
  out.extend([[off+max(0,x-a),off+min(y,b)-a,w] for x,y,w in words if a<=(x+y)/2<b])
  off+=b-a
 return out
def render(src,c,words,work):
 name=c['nome'];print('Montando',name)
 out=Path(tempfile.mkdtemp(prefix=name+'_'+datetime.now().strftime('%m%d_%H%M%S')+'_',dir=work))
 save(out/'corte.json',c)
 with tempfile.TemporaryDirectory(dir=out) as tmp:
  p=Path(tmp);raw=p/'bruto.mp4';v=p/'vertical.mp4'
  args=[];filters=[];inputs=''
  for i,(a,b) in enumerate(c['trechos']):
   args+=['-ss',str(a),'-t',str(b-a),'-i',src]
   filters.extend([f'[{i}:v]setpts=PTS-STARTPTS,fps=30[v{i}]',f'[{i}:a]asetpts=PTS-STARTPTS,aresample=48000[a{i}]'])
   inputs+=f'[v{i}][a{i}]'
  filters.append(inputs+f"concat=n={len(c['trechos'])}:v=1:a=1[v][a]")
  run(*args,'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','16','-c:a','aac',raw)
  dur,w,h=probe(raw)
  if w>h and c.get('rastreio',True):
   import rostos
   rostos.render(raw,v,rostos.scan(raw),1080)
   shutil.copy(v.with_suffix('.json'),out/'planos.json')
  else:
   run('-i',raw,'-vf','scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1','-preset','veryfast','-crf','16','-c:a','copy',v)
  intro=0;inputs=['-i',v]
  vf='[0:v]setsar=1';af='[0:a]aresample=48000,aformat=channel_layouts=stereo'
  if c.get('narracao','').strip():
   models(True)
   from piper_tts import PiperVoice
   wav=out/'narracao.wav'
   with wave.open(str(wav),'wb') as audio:PiperVoice.load(str(R/'modelos/pt_BR-faber-medium.onnx')).synthesize_wav(c['narracao'],audio)
   with wave.open(str(wav)) as audio:intro=math.ceil((audio.getnframes()/audio.getframerate()+.12)*30)/30
   inputs+=['-i',wav]
   vf+=f',tpad=start_mode=clone:start_duration={intro},eq=brightness=-0.32:enable=lt(t\\,{intro})'
   af=f'[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={intro}[intro];'+af+'[body];[intro][body]concat=n=2:v=0:a=1'
  subs=subtitles(c,words)
  check(subs or not c.get('legendas_ativas',True),'Sem legendas no intervalo. Confira os tempos.')
  save(out/'palavras_corte.json',subs)
  arte(out/'legendas.ass',c,subs,dur+intro,intro)
  graph=vf+',ass=legendas.ass,format=yuv420p[v];'+af+',alimiter=limit=0.94:latency=1[a]'
  def encode(*encoder):
   run(*inputs,'-filter_complex',graph,'-map','[v]','-map','[a]',*encoder,'-c:a','aac','-b:a','192k','-movflags','+faststart',p/'final.mp4',cwd=out)
  if shutil.which('nvidia-smi') and c.get('nvenc',True):
   try:encode('-c:v','h264_nvenc','-cq','19','-b:v','0')
   except sp.CalledProcessError:print('Tentando CPU');encode('-c:v','libx264','-crf','18','-preset','veryfast')
  else:encode('-c:v','libx264','-crf','18','-preset','veryfast')
  seconds,x,y=probe(p/'final.mp4')
  check((x,y)==(1080,1920) and abs(seconds-dur-intro)<.35,'Duração ou resolução incorreta')
  (p/'final.mp4').replace(out/'final.mp4')
  print('Concluído:',out/'final.mp4')
 return out
def wait_plan(inbox,src,dur):
 inbox.mkdir(parents=True,exist_ok=True)
 print('Aguardando JSON em',inbox)
 if os.name=='nt':os.startfile(str(inbox.parent))
 seen={}
 while True:
  for f in sorted(inbox.glob('*.json')):
   try:
    stamp=f.stat().st_mtime_ns
    if seen.get(f)==stamp:continue
    time.sleep(.7)
    if f.stat().st_mtime_ns!=stamp:continue
    seen[f]=stamp
    return f,validate(read(f),src,dur)
   except (ValueError,OSError,TypeError,AttributeError,KeyError) as err:print(f.name,err,'Corrija e salve novamente.')
  time.sleep(1)
def main():
 for binary in ['ffprobe','ffmpeg']:check(shutil.which(binary),'Instale FFmpeg e abra novamente.')
 s=sys.argv[1] if len(sys.argv)>1 else input('Cole o link do YouTube, ID ou caminho do MP4 e pressione Enter: ').strip()
 demo=s=='--teste'
 plan=None
 if demo:
  src=R/'amostra.mp4'
  if not src.exists():
   # Teste sem mídia privada usando uma locução sintética.
   from piper_tts import PiperVoice
   models(True)
   with tempfile.TemporaryDirectory() as t:
    wav=Path(t)/'teste.wav'
    with wave.open(str(wav),'wb') as stream:PiperVoice.load(str(R/'modelos/pt_BR-faber-medium.onnx')).synthesize_wav('Este vídeo testa a criação automática de cortes. Observe como as palavras são destacadas durante a fala. O programa também adiciona a animação de inscrição e uma barra de progresso.',stream)
    src=R/'teste_local.mp4'
    run('-f','lavfi','-i','color=c=0x102840:s=720x1280:r=30','-i',wav,'-shortest','-c:v','libx264','-preset','ultrafast','-c:a','aac',src)
 elif s.lower().endswith('.json'):
  plan=Path(s.strip('"')).resolve()
  filename=Path(read(plan)['video'].replace('\\','/')).name
  src=home/'downloads'/filename
  if not src.exists():src=source(Path(filename).stem)
 else:src=source(s)
 dur=probe(src)[0]
 work=R/'trabalhos'/src.stem
 words=prepare(src,work,dur)
 print('Envie ao chat:',work/'transcricao.txt')
 if demo:
  d=read(R/'exemplo.json') if src.name=='amostra.mp4' else dict(nome='Teste',trechos=[[0,dur]],narracao='Como funciona o Allcuts?')
  cuts=validate(d,src,dur)
 elif plan:cuts=validate(read(plan),src,dur)
 else:plan,cuts=wait_plan(work/'entrada',src,dur)
 for c in cuts:
  out=render(src,c,words,work)
 if not demo and plan.parent==work/'entrada':
  plan.rename(work/(str(time.time_ns())+'_'+plan.name))
 if os.name=='nt':os.startfile(str(out if len(cuts)==1 else work))
if __name__=='__main__':main()
