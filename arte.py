import math,re
def tempo(t):
 m,c=divmod(round(t*100),6000)
 return f'{m//60}:{m%60:02}:{c//100:02}.{c%100:02}'
def limpar(s):
 return re.sub(r'[{}\\\r\n]',' ',s).strip()
def arte(path,c,words,dur,intro):
 lines=['''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: B,Arial,70,&H00FFFFFF,&H0,&H00110E0B,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,5,85,140,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text''']
 def add(a,b,text,layer=2):
  if b-a>.005:lines.append(f'Dialogue: {layer},{tempo(a)},{tempo(b)},B,,0,0,0,,{text}')
 def rect(a,b,x,y,w,h,col,layer=0):
  add(a,b,rf'{{\an7\pos({x},{y})\bord0\shad0\1c&H{col}&\p1}}m 0 0 l {w} 0 {w} {h} 0 {h}',layer)
 gold='44DAFF'
 header=285 if c.get('cobrir_topo') else 184
 if c.get('marca',True):
  rect(0,dur,0,0,1080,header,'18110F')
  add(0,dur,rf'{{\pos(540,{header//2})\fs55\bord0\shad0\fsp5}}ALL{{\c&H44DAFF&}}CUTS')
 if c.get('progresso',True):
  add(0,dur,rf'{{\an7\pos(0,{header})\bord0\shad0\c&H{gold}&\fscx0\t(0,{int(dur*1000)},\fscx100)\p1}}m 0 0 l 1080 0 1080 10 0 10')
 if intro:
  add(0,intro,r'{\pos(520,965)\fs82\fad(90,100)}'+limpar(c['narracao']))
 if c.get('legendas_ativas',True):
  group=[]
  def flush():
   for k,(a,b,w) in enumerate(group):
    end=group[k+1][0] if k+1<len(group) else b
    phrase=' '.join((r'{\c&H44DAFF&}'+limpar(v)+r'{\c&HFFFFFF&}' if j==k else limpar(v)) for j,(_,_,v) in enumerate(group))
    add(a+intro,end+intro,r'{\pos(510,1355)\fs70}'+phrase)
  for item in words:
   if group and (item[0]-group[-1][1]>.36 or len(group)>=5 or sum(len(z[2])+1 for z in group)+len(item[2])>24 or group[-1][2].endswith(('.','?','!'))):
    flush();group=[]
   group.append(item)
  flush()
 if c.get('cta',True) and dur-intro>=5:
  start=intro+min(8,(dur-intro)*.38)
  for i in range(78):
   a=start+i/30;b=a+1/30
   y=round(390-155*(1-min(1,i/7,(77-i)/8))**2)
   if i==0 or i==77:continue
   def tag(x,size,color):
    return rf'{{\pos({x},{y})\fs{size}\c&H{color}&\bord0\shad0}}'
   rect(a,b,157,y-49,706,98,'201914')
   rect(a,b,373,y-41,385,82,'3430DA' if i<40 else '44DAFF',1)
   add(a,b,tag(268,39,gold if i>=20 else 'FFFFFF')+'CURTA')
   add(a,b,tag(566,42,'FFFFFF' if i<40 else '191310')+('INSCREVA-SE' if i<40 else 'INSCRITO'))
   angle=int(16*math.sin(i*1.1)) if i>=54 else 0
   add(a,b,rf'{{\pos(808,{y})\frz{angle}\bord0\shad0\p1}}m 0 19 l 6 13 7 -7 b 7 -28 39 -28 39 -7 l 40 13 46 19 m 16 22 b 18 33 28 33 30 22')
   if 8<i<65:
    x=round(283+min(1,max(0,(i-20)/19))*297+min(1,max(0,(i-42)/12))*233)
    dy=5 if i in (19,20,39,40,54,55) else 21
    add(a,b,rf'{{\an7\pos({x},{y+dy})\bord3\shad0\p1}}m 0 0 l 6 46 16 35 27 53 36 47 24 29 39 27',4)
 path.write_text('\n'.join(lines)+'\n',encoding='utf8')
