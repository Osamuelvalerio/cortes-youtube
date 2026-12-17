from pathlib import Path
import cv2 as cv,numpy as np,sys,subprocess as sp,json
from ai_edge_litert.interpreter import Interpreter
import importlib.util
model=Path(importlib.util.find_spec('mediapipe').origin).parent/'modules/face_detection/face_detection_short_range.tflite'
net=Interpreter(model_path=str(model),num_threads=2)
net.allocate_tensors()
anchors=np.array([((x+.5)/n,(y+.5)/n) for n,k in [(16,2),(8,6)] for y in range(n) for x in range(n) for _ in range(k)])
def detect(f):
 boxes=[]
 for start,width in [(0,1),(0,.57),(.43,.57)]:
  a=int(start*f.shape[1]);b=int((start+width)*f.shape[1])
  im=f[:,a:b]
  h,w=im.shape[:2]
  size=max(h,w)
  buf=np.zeros((size,size,3),np.uint8)
  top,left=(size-h)//2,(size-w)//2
  buf[top:top+h,left:left+w]=im
  inp=cv.resize(buf,(128,128),interpolation=cv.INTER_AREA)[:,:,::-1].astype('float32')/127.5-1
  net.set_tensor(net.get_input_details()[0]['index'],inp[None])
  net.invoke()
  reg,scores=sorted([net.get_tensor(t['index'])[0] for t in net.get_output_details()],key=lambda x:-x.shape[-1])
  for i in np.where(scores[:,0]>.55)[0]:
   x,y=(anchors[i]+reg[i,:2]/128)*size
   d=reg[i,2]*size/128
   if left+d*.25<x<left+w-d*.25 and top<y<top+h:boxes.append((float(scores[i,0]),float((x-left+a)/f.shape[1]),float((y-top)/h),float(d/h)))
 faces=[]
 for s,x,y,d in sorted(boxes,reverse=True):
  if all(np.hypot((x-u)*1.78,y-v)>.5*max(d,r) for u,v,r in faces):faces.append((x,y,d))
 return sorted(faces,key=lambda f:-f[2])
def scan(src):
 cap=cv.VideoCapture(str(src))
 fps=cap.get(cv.CAP_PROP_FPS)
 shots=[];prev=None;i=0
 while True:
  ok,f=cap.read()
  if not ok:break
  g=cv.cvtColor(cv.resize(f,(160,90)),cv.COLOR_BGR2GRAY)
  if prev is None or cv.absdiff(prev,g).mean()>42:shots.append([i,[]])
  prev=g
  if (i-shots[-1][0])%max(1,round(fps/4))==0:
   small=cv.resize(f,(768,432))
   divider=float((g[:,79:81].min(axis=1)<45).mean())>.94
   shots[-1][1].append([divider,detect(small)])
  i+=1
 cap.release()
 if not shots:raise ValueError('Video vazio ou ausente')
 return fps,i,shots
def decide(samples):
 faces=[b for _,b in samples if b]
 if sum(a for a,b in samples)>len(samples)*.6 and sum(any(x<.5 for x,y,d in b) and any(x>.5 for x,y,d in b) for b in faces)>.25*len(samples):return 'dupla',.5
 if len(faces)<.5*len(samples):return 'aberto',.5
 primary=[max(b,key=lambda z:z[2]-.22*abs(z[0]-.5)) for b in faces]
 x,y,d=np.median(primary,axis=0)
 if d<.16 or np.std([p[0] for p in primary])>.115:return 'aberto',.5
 pairs=[]
 for b in faces:
  strong=sorted(t for t in b if t[2]>=max(.155,d*.83) and .12<t[0]<.88)
  if len(strong)==2 and strong[1][0]-strong[0][0]>.23:pairs.append(strong)
 if len(pairs)>.65*len(samples):return 'dupla',float(np.clip(np.mean(np.median(pairs,axis=0)[:,0]),.36,.64))
 return 'solo',float(x)
def render(src,out,scan,width):
 fps,total,shots=scan
 plan={n:decide(s) for n,s in shots}
 print(plan,flush=True)
 out.with_suffix('.json').write_text(json.dumps([dict(segundo=round(n/fps,3),modo=m,centro=x) for n,(m,x) in plan.items()],indent=2))
 cap=cv.VideoCapture(str(src));height=width*16//9
 pipe=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{width}x{height}','-r',str(fps),'-i','-','-i',str(src),'-map','0:v','-map','1:a?','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(out)],stdin=sp.PIPE)
 try:
  for i in range(total):
   ok,f=cap.read()
   if not ok:raise ValueError('Falha na leitura')
   if i in plan:mode,x=plan[i]
   h,w=f.shape[:2]
   def crop(img,H,center):
    a,b=img.shape[:2];cw=min(b,round(a*width/H));ch=min(a,round(cw*H/width))
    l=max(0,min(b-cw,round(center-cw/2)));t=(a-ch)//3
    return cv.resize(img[t:t+ch,l:l+cw],(width,H))
   if mode=='solo':frame=crop(f,height,x*w)
   elif mode=='dupla':
    k=int(x*w)
    frame=np.vstack([crop(f[:,:k-6],height//2,(k-6)/2),crop(f[:,k+6:],height//2,(w-k-6)/2)])
    frame[height//2-2:height//2+2]=255
   else:
    frame=cv.resize(cv.GaussianBlur(cv.resize(f,(18,32)),(11,11),4)//3,(width,height))
    H=round(width*h/w);t=(height-H)//2
    frame[t:t+H]=cv.resize(f,(width,H),interpolation=cv.INTER_AREA)
   pipe.stdin.write(frame.tobytes())
 finally:
  cap.release();pipe.stdin.close();rc=pipe.wait()
 if rc:raise SystemExit(rc)
