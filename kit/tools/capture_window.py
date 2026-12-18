"""Photograph the game window without taking focus.

    python kit/tools/capture_window.py <process name or id> shot.png
    python kit/tools/capture_window.py <process> shot.png --crop 0,0,400,200 --scale 2
    python kit/tools/capture_window.py <process> burst.png --frames 25 --every 40

For something on screen only briefly use --frames: the gap between frames must be well under the time the thing is visible, or "it was
not there" only means nobody was looking. Each frame is saved as <name>_<milliseconds>ms.png, with the time it was really taken. Windows
can manage about one every 40 ms; macOS and Linux are slower.

On Windows the picture is the window's client area, and the window may be covered. macOS includes the title bar.
"""
import argparse
import os
import sys
import tempfile

from PIL import Image

import processes
from platforms import current


def crop_box(text):
    try:
        x, y, width, height = (int(n) for n in text.split(','))
    except ValueError:
        raise argparse.ArgumentTypeError('--crop needs four numbers: x,y,width,height')
    return x, y, x + width, y + height


def finish(source, out, box, scale):
    with Image.open(source) as image:
        image = image.convert('RGB')
        if box:
            image = image.crop(box)
        if scale != 1:
            image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.LANCZOS)
        image.save(out)
    print(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('process')
    ap.add_argument('out')
    ap.add_argument('--crop', type=crop_box)
    ap.add_argument('--scale', type=float, default=1)
    ap.add_argument('--frames', type=int, default=1)
    ap.add_argument('--every', type=int, default=40, metavar='MS')
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        shots = current.capture(processes.find(args.process), args.frames, args.every, folder)
        if len(shots) != args.frames:
            sys.exit(f'asked for {args.frames} pictures and got {len(shots)}')
        stem, extension = os.path.splitext(args.out)
        for at, path in shots:
            finish(path, args.out if args.frames == 1 else f'{stem}_{at:05d}ms{extension}', args.crop, args.scale)


if __name__ == '__main__':
    main()
