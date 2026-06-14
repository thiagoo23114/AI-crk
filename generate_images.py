import json
import re
from pathlib import Path

base = Path(__file__).resolve().parent
chars_path = base / 'characters.json'
images_dir = base / 'static' / 'images'
images_dir.mkdir(exist_ok=True)

chars = json.loads(chars_path.read_text(encoding='utf-8'))

for ch in chars:
    name = ch.get('name', '')
    initials = ''.join([w[0].upper() for w in name.split() if w][:2])
    if not initials:
        initials = ''.join([c for c in ch.get('id', '') if c.isalnum()])[:2].upper()

    color = ch.get('color_theme') or '#bc8459'
    accent = '#ffffff' if (sum(ord(c) for c in name) % 2) else '#f4e6b3'
    safe_id = re.sub(r'[^a-z0-9]+', '_', ch['id'].lower()).strip('_')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160">
  <defs>
    <linearGradient id="g" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="{color}"/>
      <stop offset="100%" stop-color="#1a1410"/>
    </linearGradient>
  </defs>
  <rect width="160" height="160" rx="36" fill="url(#g)"/>
  <circle cx="120" cy="32" r="24" fill="{accent}" fill-opacity="0.18"/>
  <circle cx="36" cy="124" r="22" fill="#ffffff" fill-opacity="0.10"/>
  <rect x="18" y="18" width="124" height="124" rx="30" fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="2"/>
  <text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="white" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="700" letter-spacing="2">{initials}</text>
</svg>'''

    out = images_dir / f'{safe_id}.svg'
    out.write_text(svg, encoding='utf-8')
    ch['image_url'] = f'static/images/{out.name}'

chars_path.write_text(json.dumps(chars, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'Generated {len(chars)} avatars in {images_dir}')
