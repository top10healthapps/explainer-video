"""DOC voice v2. Auditions never approve themselves or write production audio."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from settings import ROOT, read, pacing

PROFILE = ROOT/'channels/doc/voice-v2.json'
BANK = Path(os.getenv('DOC_VOICE_BANK', '/Volumes/Extreme SSD/YOUTUBE/HP CHANNELS/video-js/explainer-video/VOICE-LIBRARY/DOC'))
CFG = read(PROFILE)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def identity():
    if os.getenv('KOKORO_VOICE', CFG['voice']) != CFG['voice']:
        raise ValueError('DOC speaker override refused')
    files = [PROFILE, Path(__file__), ROOT/'core/longform/voice.py', ROOT/'core/longform/prosody.py',
             ROOT/'.venv/model.onnx', ROOT/'.venv/voices.bin']
    return {**CFG, 'pacing':pacing, 'sha256':{f.name:digest(f) for f in files}}


def speed(tag):
    limit = CFG['maxPaceChange']
    ratio = 1 if tag=='normal' else sum(pacing[tag])/2/CFG['targetWpm']
    return CFG['speed'] * min(1+limit,max(1-limit,ratio))


def synthesizer():
    import onnxruntime as rt
    from kokoro_onnx import Kokoro
    options = rt.SessionOptions()
    options.intra_op_num_threads = 3
    options.enable_cpu_mem_arena = False
    session = rt.InferenceSession(str(ROOT/'.venv/model.onnx'), options, providers=['CPUExecutionProvider'])
    model = Kokoro.from_session(session, str(ROOT/'.venv/voices.bin'))

    def say(text, tag):
        audio, sr = model.create(text,voice=CFG['voice'],lang=CFG['lang'],speed=speed(tag))
        if sr != CFG['sampleRate']:
            raise ValueError('Unexpected sample rate')
        return audio, sr
    return say


def master(src, dst):
    import numpy as np
    import soundfile as sf
    x, sr = sf.read(src,dtype='float32')
    if sr!=CFG['sampleRate'] or x.ndim!=1:
        raise ValueError('Expected mono DOC narration')
    # 20 ms overlapping frames. Reduce only sibilant bins, with tapered band edges.
    hop = sr//100
    window = np.sqrt(np.hanning(2*hop+1)[:-1])
    z = np.pad(x,(hop,2*hop))
    out = np.zeros_like(z)
    lo,hi = CFG['deEssHz']
    mask = np.interp(np.fft.rfftfreq(2*hop,1/sr),[lo-600,lo,hi,hi+600],[0,1,1,0])
    frames = np.lib.stride_tricks.sliding_window_view(z,2*hop)[::hop]
    for start in range(0,len(frames),1024):
        spec = np.fft.rfft(frames[start:start+1024]*window)
        power = abs(spec)**2
        ratio = np.sqrt((power*mask).sum(1)/(power.sum(1)+1e-12))
        strength = np.clip((ratio-.34)*2,0,1)*np.clip(np.sqrt(power.sum(1))/5,0,1)
        y = np.fft.irfft(spec*10**(-CFG['maxReductionDb']*strength[:,None]*mask/20))*window
        for j, frame in enumerate(y):
            i = (start+j)*hop
            out[i:i+2*hop] += frame
    filters = (f"highpass=f={CFG['highpassHz']},acompressor=threshold=0.125:ratio={CFG['compressionRatio']}:attack=12:release=130,"
               f"loudnorm=I={CFG['lufs']}:TP={CFG['truePeak']}:LRA=8,aresample={sr},apad=whole_len={len(x)},atrim=end_sample={len(x)}")
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-af',filters,str(dst)],
                   input=out[hop:hop+len(x)].tobytes(),check=True)


def audition(project):
    import review
    key = review.require(project,project/'script.txt')
    profile = identity()
    import tempfile
    from voice import generate
    BANK.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='v2.1-'+key[:8]+'-',dir=BANK))
    rows = generate(project/'script.txt',folder,True)
    words = sum(len(row['text'].split()) for row in rows)
    seconds = rows[-1]['endFrame']/CFG['sampleRate']
    if not CFG['range'][0]<=words<=CFG['range'][1] or seconds<57:
        raise ValueError('Choose a representative 57–60 second excerpt')
    mp3 = folder/'DOC-Voice-v2-60s.mp3'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(folder/'reference.wav'),'-b:a','160k',str(mp3)],check=True)
    record = dict(profile=profile,script=key,words=words,seconds=60,spokenSeconds=seconds,
                  reference=digest(folder/'reference.wav'),sample=digest(mp3))
    (folder/'candidate.json').write_text(json.dumps(record,indent=2))
    print(mp3,words,seconds,record['sample'])


def validate(folder, sample):
    record = read(folder/'candidate.json')
    if (record['profile'] != identity() or sample != record['sample']
            or digest(folder/'DOC-Voice-v2-60s.mp3') != sample
            or digest(folder/'reference.wav') != record['reference']):
        raise ValueError('DOC voice changed. Audition and approve the new version.')
    return record


def approve(folder, sample, reply):
    if folder.resolve().parent != BANK.resolve() or not reply.strip():
        raise ValueError('Explicit approval of a DOC library sample required')
    validate(folder,sample)
    receipt = BANK/('approved-'+sample+'.json')
    with receipt.open('x') as f:
        json.dump(dict(folder=folder.name,sample=sample,reply=reply),f,ensure_ascii=False)
    (BANK/'active.txt').write_text(sample)


def require():
    if not (BANK/'active.txt').is_file():
        raise ValueError('WAIT_FOR_DOC_VOICE_APPROVAL')
    sample = (BANK/'active.txt').read_text().strip()
    receipt = read(BANK/('approved-'+sample+'.json'))
    if receipt['sample']!=sample or not receipt['reply'].strip():
        raise ValueError('Invalid DOC voice approval')
    return validate(BANK/receipt['folder'],sample)


def wpm_allowed(project, result):
    """Channel range, or an owner exception bound to this exact narration and script."""
    low, high = CFG['range']
    if low <= result['wpm'] <= high:
        return True
    path = Path(project)/'voice-exception.json'
    if not path.is_file():
        return False
    exception = read(path)
    return (bool(str(exception.get('reply', '')).strip())
            and exception.get('wavSHA') == result.get('wavSHA')
            and exception.get('scriptSHA') == result.get('scriptSHA'))


def verify(project):
    record = require()
    result = read(project/'voice-profile.json')
    if (result.get('docVoice')!=record or result.get('voice')!=CFG['voice']
            or result.get('wavSHA')!=digest(project/'narration.wav')
            or (project/'voice-digest').read_text().strip()!=result.get('scriptSHA')
            or not wpm_allowed(project,result)):
        raise ValueError('DOC voice mismatch or out of range. Review narration before assembly.')


if __name__ == '__main__':
    import sys
    if sys.argv[1]=='audition':
        audition(Path(sys.argv[2]))
    elif sys.argv[1]=='approve-voice':
        approve(Path(sys.argv[2]),sys.argv[3],sys.argv[4])
    else:
        raise ValueError('Unknown DOC voice command')
