"""Local AI-Powered Text-to-Video Generation System dashboard. Runs only on 127.0.0.1 by default."""
from flask import Flask, jsonify, render_template, request, send_file, abort
from pathlib import Path
from threading import Thread, Lock
from datetime import datetime
import time, json, traceback, urllib.request

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(ROOT/'templates'))
lock = Lock()
state = {'busy': False, 'step': 0, 'started': None, 'error': None, 'video': None, 'topic': ''}
STEPS = ['Writing the script', 'Recording the narration', 'Timing the captions', 'Generating images', 'Assembling the video']

def list_videos():
    out=[]
    for file in (ROOT/'outputs').glob('*/video.mp4'):
        if not file.is_file(): continue
        rel=file.relative_to(ROOT).as_posix()
        content=file.parent/'content'/'content.txt'
        title='Video '+file.parent.name
        if content.exists():
            try: title=content.read_text(errors='replace').strip().splitlines()[0][:100] or title
            except Exception: pass
        out.append({'path':rel,'title':title,'date':datetime.fromtimestamp(file.stat().st_mtime).strftime('%b %d, %Y • %I:%M %p'), 'number':file.parent.name})
    return sorted(out,key=lambda x:(ROOT/x['path']).stat().st_mtime,reverse=True)[:30]

def worker(topic):
    def progress(step):
        with lock: state['step']=step
    try:
        import main  # Load large AI dependencies only when generation starts.
        video=main.main(topic=topic,on_progress=progress)
        with lock: state.update(busy=False,step=5,video=video,error=None)
    except Exception as exc:
        traceback.print_exc()
        with lock: state.update(busy=False,error=f'{type(exc).__name__}: {exc}')

@app.get('/')
def home(): return render_template('studio.html')

@app.get('/api/status')
def status():
    with lock: result=dict(state)
    result['elapsed']=int(time.time()-result['started']) if result['started'] else 0
    try:
        with urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=0.7): result['ollama']=True
    except Exception: result['ollama']=False
    result['videos']=list_videos()
    return jsonify(result)

@app.post('/api/generate')
def generate():
    data=request.get_json(silent=True) or {}
    topic=str(data.get('prompt','')).strip()
    if not 3<=len(topic)<=300: return jsonify(error='Please enter a prompt between 3 and 300 characters.'),400
    with lock:
        if state['busy']: return jsonify(error='A video is already being generated.'),409
        state.update(busy=True,step=0,started=time.time(),error=None,video=None,topic=topic)
    Thread(target=worker,args=(topic,),daemon=True).start()
    return jsonify(ok=True),202

@app.get('/files/<int:number>/video.mp4')
def video(number):
    file=ROOT/'outputs'/str(number)/'video.mp4'
    if not file.is_file(): abort(404)
    return send_file(file,mimetype='video/mp4',as_attachment=request.args.get('download')=='1',download_name=f'video_{number}.mp4',conditional=True)

if __name__=='__main__':
    app.run(host='127.0.0.1',port=5050,threaded=True,debug=False,use_reloader=False)
