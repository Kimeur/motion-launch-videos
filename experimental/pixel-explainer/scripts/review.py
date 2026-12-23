#!/usr/bin/env python3
"""Look at a video without playing it: contact sheets, cut list, and (for a reference clip) its sound.

    python review.py film.mp4                    info + overview sheet + dense sheet of the first 3 s
    python review.py film.mp4 --range 1.0 1.8    also a dense sheet (10 frames/s) of that span; repeatable
    python review.py ref.mp4 --study             also a frame every 0.5 s, hard cuts, spectrogram, waveform

Writes PNGs into <video>-review/ next to the video. Needs ffmpeg and ffprobe on PATH.
Read the PNGs afterwards: a sheet shows composition, timing and continuity, but not real-time feel or sound,
so say so when you report.
"""
import os, re, subprocess, sys


def run(*a):
    return subprocess.run(a, capture_output=True, text=True)


def sheet(video, out, start, dur, n, cols, width=270, stamp=True):
    fps = n / dur
    vf = f"fps={fps:.6f},scale={width}:-1"
    if stamp:
        vf += ":flags=neighbor,drawtext=text='%{pts\\:hms}':x=4:y=4:fontsize=14:fontcolor=white:box=1:boxcolor=black@0.7"
    rows = -(-n // cols)
    r = run('ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(dur), '-i', video, '-vf', f"{vf},tile={cols}x{rows}", '-frames:v', '1', out)
    if r.returncode != 0 and stamp:            # no drawtext/font in this ffmpeg build: retry without timestamps
        return sheet(video, out, start, dur, n, cols, width, stamp=False)
    print('wrote' if r.returncode == 0 else 'FAILED', out, f'({start:g}s to {start + dur:g}s, {n} frames)')


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith('-'):
        sys.exit(__doc__)
    video = args[0]
    out = os.path.splitext(video)[0] + '-review'
    os.makedirs(out, exist_ok=True)

    info = run('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration,size', '-of', 'compact', video).stdout
    print(info.strip())
    m = re.search(r'duration=([0-9.]+)', info)
    dur = float(m.group(1)) if m else 20.0

    sheet(video, f'{out}/overview.png', 0, dur, 16, 8)
    sheet(video, f'{out}/hook.png', 0, min(3.0, dur), 15, 8)
    i = 0
    while '--range' in args[i:]:
        i = args.index('--range', i)
        a, b = float(args[i + 1]), float(args[i + 2])
        sheet(video, f'{out}/range-{a:g}-{b:g}.png', a, b - a, max(2, round((b - a) * 10)), 8)
        i += 3

    if '--study' in args:
        t, k = 0.0, 0
        while t < dur:                                         # every half second, 10 frames per sheet
            span = min(5.0, dur - t)
            sheet(video, f'{out}/half-seconds-{k}.png', t, span, max(1, round(span * 2)), 5, width=360)
            t += 5.0; k += 1
        cuts = run('ffmpeg', '-hide_banner', '-i', video, '-vf', "select='gt(scene,0.25)',showinfo", '-f', 'null', '-').stderr
        print('hard cuts at (s):', ' '.join(re.findall(r'pts_time:([0-9.]+)', cuts)) or 'none found')
        run('ffmpeg', '-v', 'error', '-y', '-i', video, '-lavfi', 'showspectrumpic=s=1600x500:legend=1:fscale=log', f'{out}/spectrogram.png')
        run('ffmpeg', '-v', 'error', '-y', '-i', video, '-lavfi', 'showwavespic=s=1600x300:split_channels=0', f'{out}/waveform.png')
        vol = run('ffmpeg', '-hide_banner', '-i', video, '-af', 'volumedetect', '-vn', '-f', 'null', '-').stderr
        print('sound:', ' '.join(re.findall(r'(?:mean|max)_volume: [-0-9.]+ dB', vol)) or 'no audio track')
        print(f'wrote {out}/spectrogram.png and waveform.png (steady vertical stripes = a beat; smeared bands = a voice)')


if __name__ == '__main__':
    main()
