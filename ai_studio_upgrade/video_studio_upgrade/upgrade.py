from pathlib import Path
import re, shutil, datetime
root = Path.cwd()
main = root/'main.py'
if not (main.exists() and (root/'models').is_dir()):
    raise SystemExit('Run this inside ~/video-creator (main.py and models/ required).')
s = main.read_text()
if 'def main(topic: Optional[str] = None, on_progress=None):' in s:
    print('main.py already upgraded; skipping patch')
else:
    checks = ['STORAGE = get_output_path()', 'def get_content() -> Tuple[str, List[str]]:', 'topic = random.choice(DEFAULT_TOPICS)', 'def main():', '\nmain()']
    missing = [x for x in checks if x not in s]
    if missing:
        raise SystemExit(f'main.py format differs; no edits made. Missing: {missing}')
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    b = root/f'main.py.backup_{stamp}'
    shutil.copy2(main,b)
    s=s.replace('STORAGE = get_output_path()', 'STORAGE = None',1)
    s=s.replace('def get_content() -> Tuple[str, List[str]]:', 'def get_content(topic: Optional[str] = None) -> Tuple[str, List[str]]:',1)
    s=s.replace('topic = random.choice(DEFAULT_TOPICS)', 'topic = topic or random.choice(DEFAULT_TOPICS)',1)
    start=s.index('def main():')
    end=s.index('\n\n# Sample',start)
    replacement='''def main(topic: Optional[str] = None, on_progress=None):
    global STORAGE
    STORAGE = get_output_path()
    def progress(n):
        if on_progress:
            on_progress(n)
    progress(0)
    content, image_prompts = get_content(topic)
    progress(1)
    audio_path = create_audio(content)
    progress(2)
    subtitle = create_subtitle(audio_path)
    progress(3)
    images_folder = create_images(image_prompts)
    progress(4)
    create_video(
        audio_path=audio_path,
        image_folder=images_folder,
        subtitle=subtitle,
        bgm_path="bgms/classic.mp3",
    )
    progress(5)
    return f"{STORAGE}/video.mp4"
'''
    s=s[:start]+replacement+s[end:]
    # Make importing main.py safe so Flask can call it on demand.
    s=re.sub(r'(?m)^main\(\)\s*$', 'if __name__ == "__main__":\n    main()', s, count=1)
    main.write_text(s)
    print(f'Patched main.py; original saved as {b.name}')

src=Path(__file__).parent
shutil.copy2(src/'studio_app.py',root/'studio_app.py')
(root/'templates').mkdir(exist_ok=True)
shutil.copy2(src/'templates'/'studio.html',root/'templates'/'studio.html')
print('UI files ready: studio_app.py and templates/studio.html')
