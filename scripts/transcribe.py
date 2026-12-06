import sys,json
from faster_whisper import WhisperModel
src,out=sys.argv[1],sys.argv[2]
m=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4)
import subprocess,numpy as np
pcm=subprocess.run(['ffmpeg','-v','error','-i',src,'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
audio=np.frombuffer(pcm,np.int16).astype(np.float32)/32768
segs,info=m.transcribe(audio,language='en',word_timestamps=True,vad_filter=True)
data=[]
for s in segs:
    data.append({'start':s.start,'end':s.end,'text':s.text.strip(),'words':[{'s':w.start,'e':w.end,'w':w.word.strip()} for w in s.words]})
    print(f"[{s.start:7.2f}-{s.end:7.2f}] {s.text.strip()}",flush=True)
json.dump(data,open(out,'w'),ensure_ascii=False)
