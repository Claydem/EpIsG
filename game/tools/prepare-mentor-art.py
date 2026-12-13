"""Prepare the user's foto originals without generation; originals are never modified.

Requires Pillow + NumPy. Run from any directory. White is removed only in
border-connected regions, so eyes, teeth and the newspaper stay opaque.
"""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from PIL import Image, ImageDraw

GAME = Path(__file__).resolve().parents[1]
SOURCE = GAME.parent / 'foto'
DEST = GAME / 'public/art/mentor'
QA = GAME / 'outputs/mentor-20261013'
POSES = {
    'neutral': ('w8y8xsw8y8xsw8y8', 'Спокойная улыбка, сигара'),
    'thinking': ('7w64f77w64f77w64', 'Рука у подбородка, размышление'),
    'pleased': ('i70zs0i70zs0i70z', 'Два больших пальца вверх, одобрение'),
    'serious': ('44ik1i44ik1i44ik', 'Обеспокоен, приподнятые плечи'),
    'frustrated': ('2tsqaf2tsqaf2tsq', 'Усталость, держится за переносицу'),
    'news': ('btwtcubtwtcubtwt', 'Читает развёрнутую газету'),
    'news-angry': ('8njo958njo958njo', 'Злится из-за газеты'),
    'news-shocked': ('go9r53go9r53go9r', 'Удивлён новостями, сложенная газета'),
    'bashful': ('i3urddi3urddi3ur', 'Смущённая просьба, соединённые пальцы'),
    'bashful-close': ('nzsbkdnzsbkdnzsb', 'Смущённая улыбка, крупный план'),
    'ghost-neutral': ('5mcaz65mcaz65mca', 'Призрак с сигарой'),
    'ghost-thinking': ('gqjutgqjutgqjutg', 'Задумчивый призрак'),
    'ghost-serious': ('ieiba0ieiba0ieib', 'Обеспокоенный призрак, рука за шеей'),
    'ghost-frustrated': ('v71xev71xev71xev', 'Призрак держится за лоб'),
    'ghost-bashful': ('c38v48c38v48c38v', 'Смущённый призрак, соединённые пальцы'),
    'ghost-news-angry': ('ezqq2kezqq2kezqq', 'Призрак злится из-за газеты'),
    'ghost-news': ('vghkmgvghkmgvghk', 'Призрак читает развёрнутую газету'),
    'ghost-explaining': ('zgi0eizgi0eizgi0', 'Призрак с разведёнными руками'),
}


def cutout(source, ghost):
    rgb = Image.open(source).convert('RGB')
    # More pixels than the largest on-screen portrait, without shipping 2 MB JPEGs.
    rgb.thumbnail((1280, 1440), Image.Resampling.LANCZOS)
    pixels = np.asarray(rgb).astype(np.float32)
    distance = 255 - pixels.min(axis=2)
    threshold = 60 if ghost else 78
    candidates = Image.fromarray(np.where(distance < threshold, 255, 0).astype('uint8'))
    # Padding connects all image edges in one fill, including figures cut at the waist.
    padded = Image.new('L', (rgb.width + 2, rgb.height + 2), 255)
    padded.paste(candidates, (1, 1))
    ImageDraw.floodfill(padded, (0, 0), 128)
    outside = np.asarray(padded)[1:-1, 1:-1] == 128
    alpha = np.ones(distance.shape, dtype=np.float32)
    alpha[outside] = np.clip((distance[outside] - 3) / (threshold - 3), 0, 1)
    # Unmatte white at antialiased edges and in translucent cyan glow / cigar smoke.
    rgba = np.zeros((*distance.shape, 4), dtype='uint8')
    rgba[:, :, :3] = np.clip(255 + (pixels - 255) / np.maximum(alpha[:, :, None], .001), 0, 255)
    rgba[:, :, 3] = (alpha * 255).astype('uint8')
    result = Image.fromarray(rgba)
    bbox = result.getchannel('A').point(lambda a: 255 if a > 10 else 0).getbbox()
    result = result.crop(bbox)
    canvas = Image.new('RGBA', (960, 1200), (0, 0, 0, 0))
    result.thumbnail((920, 1160), Image.Resampling.LANCZOS)
    # Keep the waist against the dialogue box; ghost tails remain fully drawn.
    canvas.alpha_composite(result, ((960 - result.width) // 2, 1200 - result.height))
    return canvas


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    QA.mkdir(parents=True, exist_ok=True)
    manifest = {}
    sheet = Image.new('RGB', (5 * 240, ((len(POSES) + 4) // 5) * 330), '#172e35')
    draw = ImageDraw.Draw(sheet)
    for i, (pose, (suffix, description)) in enumerate(POSES.items()):
        source = SOURCE / f'Gemini_Generated_Image_{suffix}.jfif'
        target = DEST / f'{pose}.webp'
        if not sys.argv[1:] or pose in sys.argv[1:] or not target.exists():
            sprite = cutout(source, pose.startswith('ghost-'))
            sprite.save(target, 'WEBP', quality=90, method=6, exact=True)
        else:
            sprite = Image.open(target).convert('RGBA')
        manifest[pose] = {
            'source': source.name, 'sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'description': description, 'file': target.name, 'bytes': target.stat().st_size,
        }
        thumb = sprite.resize((240, 300), Image.Resampling.LANCZOS)
        sheet.paste(thumb, ((i % 5) * 240, (i // 5) * 330), thumb)
        draw.text(((i % 5) * 240 + 12, (i // 5) * 330 + 308), pose, fill='white')
        print(f'{pose}: {target.stat().st_size} bytes', flush=True)
    (DEST / 'sources.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    sheet.save(QA / 'contact-sheet.jpg', quality=93)


if __name__ == '__main__':
    main()
