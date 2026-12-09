import subprocess, glob, sys
from PIL import Image, ImageDraw, ImageFont
U = '/mnt/user-data/uploads/'
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', 26)
pairs = {  # test: (ref id, ref time)
 't1_lighting': ('002359a2', 4.0), 't2_multi': ('002359a2', 9.0), 't3_numbers': ('002359a2', 31.0),
 't4_paths': ('5f926f3c', 10.0), 't5_type': ('5f926f3c', 45.0), 't6_blue': ('337f970d', 26.0), 't7_story': ('9eb64344', 30.0)}
def grab(path, t, out):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(t), '-i', path, '-frames:v', '1', out], check=True)
    return Image.open(out).convert('RGB')
def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))
for t, (rid, rt) in pairs.items():
    ref = grab(glob.glob(U + rid + '*')[0], rt, '/tmp/ref.png')
    ours = f'tests/out/{t}.mp4'
    d = dur(ours)
    fr = [grab(ours, d * q, f'/tmp/o{k}.png') for k, q in enumerate((0.2, 0.55, 0.92))]
    land = ref.width > ref.height
    cw = 640 if land else 300
    ch = int(cw * ref.height / ref.width)
    sheet = Image.new('RGB', (cw * 4 + 50, ch + 60), (40, 40, 44))
    dr = ImageDraw.Draw(sheet)
    sheet.paste(ref.resize((cw, ch)), (10, 50))
    dr.text((10, 12), 'REFERENCE', font=F, fill=(255, 210, 90))
    for k, im in enumerate(fr):
        sheet.paste(im.resize((cw, int(cw * im.height / im.width))), (20 + cw * (k + 1) + 10 * k, 50))
        dr.text((20 + cw * (k + 1) + 10 * k, 12), f'OURS  {["start", "middle", "end"][k]}', font=F, fill=(140, 220, 255))
    sheet.save(f'tests/compare/{t}.png')
print('ok')
