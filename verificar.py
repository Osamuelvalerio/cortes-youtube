from allcuts import *
from threading import Thread
def test():
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'entrada';p.mkdir()
  f=p/'teste.json';f.write_text('{')
  def put():
   time.sleep(1.2)
   save(f,dict(video='orig.mp4',cortes=[dict(nome='Um',trechos=[[0,1],[3,5]]),dict(nome='Dois',trechos=[[2,4]])]))
  Thread(target=put).start()
  _,cuts=wait_plan(p,Path('orig.mp4'),5)
  assert len(cuts)==2
  assert subtitles(cuts[0],[[3,4,'fim']])==[[1,2,'fim']]
  for bad in [dict(video='outro.mp4'),dict(nome='a',trechos=[[3,10]]),dict(nome='../a',trechos=[[0,2]])]:
   try:validate(bad,Path('orig.mp4'),5)
   except ValueError:continue
   raise AssertionError(bad)
 print('Testes OK')
if __name__=='__main__':test()
