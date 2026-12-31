#!/usr/bin/env python3
"""Create the printable Strada quick-start PDF (requires reportlab)."""
from pathlib import Path
import os
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from render_keymap import load, describe, bounds, ROOT

W, H = letter
OUT = ROOT / 'docs' / 'Strada-Quick-Start.pdf'
fonts = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
if (fonts / 'arial.ttf').exists():
    pdfmetrics.registerFont(TTFont('Body', str(fonts / 'arial.ttf')))
    pdfmetrics.registerFont(TTFont('Bold', str(fonts / 'arialbd.ttf')))
else:
    from reportlab import __file__ as rl_file
    fallback = Path(rl_file).parent / 'fonts'
    pdfmetrics.registerFont(TTFont('Body', str(fallback / 'Vera.ttf')))
    pdfmetrics.registerFont(TTFont('Bold', str(fallback / 'VeraBd.ttf')))

INK = '#000000'; MUTED = '#333333'; TEAL = '#111111'; LIGHT = '#ffffff'; LINE = '#777777'; BG = '#ffffff'
c = canvas.Canvas(str(OUT), pagesize=(W,H), pageCompression=1)
c.setTitle('Strada rev1 | Quick start')
c.setAuthor('Strada')

def col(hexcode): return colors.HexColor(hexcode)
def rect(x, y, w, h, fill, stroke=None, radius=0):
    c.setFillColor(col(fill)); c.setStrokeColor(col(stroke or fill)); c.setLineWidth(.8)
    if radius: c.roundRect(x, H-y-h, w, h, radius, fill=1, stroke=bool(stroke))
    else: c.rect(x, H-y-h, w, h, fill=1, stroke=bool(stroke))
def text(x, y, s, size=11, font='Body', color=INK):
    c.setFillColor(col(color)); c.setFont(font,size); c.drawString(x,H-y-size,s)
def centered(x,y,s,size=11,font='Body',color=INK):
    c.setFillColor(col(color)); c.setFont(font,size); c.drawCentredString(x,H-y-size,s)
def paragraph(x,y,s,width,size=11,color=INK,font='Body',leading=None):
    lines=[]; line=''; leading=leading or size*1.38
    for word in s.split():
        test=(line+' '+word).strip()
        if line and pdfmetrics.stringWidth(test,font,size)>width: lines.append(line); line=word
        else: line=test
    if line: lines.append(line)
    for i,line in enumerate(lines): text(x,y+i*leading,line,size,font,color)
    return y+len(lines)*leading

keys,layers=load()
left,top,right,bottom=bounds(keys)
pad=17; gx=left-pad; gy=top-pad; gw=right-left+2*pad; gh=bottom-top+2*pad

# Monochrome key styles use redundant fill and line patterns, not color.
# Gray fill + dashed border: inherited; double outline: dual role / Studio;
# bold outline + gray fill: Bluetooth; black fill: bootloader.
STYLES = {
    'normal':    ('#ffffff', '#222222', '#000000', 'thin'),
    'dual':      ('#ffffff', '#000000', '#000000', 'double'),
    'bluetooth': ('#dddddd', '#000000', '#000000', 'bold'),
    'boot':      ('#111111', '#111111', '#ffffff', 'bold'),
    'special':   ('#ffffff', '#000000', '#000000', 'double'),
    'inherited': ('#f0f0f0', '#777777', '#333333', 'dashed'),
}


def keybox(x,y,w,h,kind):
    fill,stroke,ink,style=STYLES[kind]
    c.saveState()
    unit=h/94
    c.setFillColor(col(fill)); c.setStrokeColor(col(stroke))
    c.setLineWidth(max(.55/unit if h < 20 else 0, 2.4)*unit if h < 20 else 2.4*unit)
    if style in ('bold','double'):
        c.setLineWidth(max(0.9, 3.8*unit))
    if style=='dashed':
        c.setDash(7*unit,5*unit)
    c.roundRect(x,y,w,h,11*unit,fill=1,stroke=1)
    if style=='double':
        d=6*unit; c.setLineWidth(max(.45,1.5*unit))
        c.roundRect(x+d,y+d,w-2*d,h-2*d,7*unit,fill=0,stroke=1)
    c.restoreState()
    return ink


def diagram(index,x,y,width):
    scale=width/gw; height=gh*scale
    rect(x,y,width,height,'#ffffff',radius=6)
    c.saveState(); c.translate(x-gx*scale,H-y+gy*scale); c.scale(scale,scale)
    for pos,(kw,kh,kx,ky,rot,rx,ry) in keys.items():
        binding=layers[index][pos]; inherit=binding=='&trans'
        labels,kind=describe(layers[0][pos] if inherit else binding)
        labels=[{'Backspace':'Bksp','Hold LShift':'Hold Shift','Hold RShift':'Hold Shift'}.get(t,t) for t in labels]
        style='inherited' if inherit else kind
        c.saveState(); c.translate(rx,-ry); c.rotate(-rot/100)
        ink=keybox(kx-rx+3,-(ky-ry+kh)+3,kw-6,kh-6,style)
        cx=kx-rx+kw/2; cy=ky-ry+kh/2
        for j,label in enumerate(labels):
            face='Bold' if j==0 else 'Body'
            preferred=34 if j==0 else 22
            size=min(preferred,(kw-17)/max(.1,pdfmetrics.stringWidth(label,face,1)))
            baseline=cy+size*.32 if len(labels)==1 else cy+(-5 if j==0 else 25)
            c.setFont(face,size); c.setFillColor(col(ink)); c.drawCentredString(cx,-baseline,label)
        c.restoreState()
    c.restoreState()
    return height

def legend(x,y,label,kind):
    keybox(x,H-y-13,13,13,kind); text(x+19,y-1,label,9,'Body',MUTED)

# One-page letter portrait layout: two full-width maps, then pairing guide.
M=24
CW=W-2*M
rect(0,0,W,6,TEAL)
text(M,20,'STRADA',12,'Bold',TEAL)
text(M+61,15,'Quick start',25,'Bold')
text(423,23,'REV 1  /  68 KEYS',9,'Bold',MUTED)
rect(M,50,CW,25,LIGHT,LINE,radius=5)
text(M+9,57,'Fn: hold Esc (left half) or hold the dedicated Fn key (right half).',10.5,'Bold',TEAL)

text(M,84,'BASE  /  Layer 0',10.5,'Bold')
legend(456,84,'Tap / hold or Fn','dual')
dh=diagram(0,M,99,CW)
fn_y=99+dh+8
text(M,fn_y,'FN  /  Layer 1',10.5,'Bold')
legend(164,fn_y,'Base binding','inherited'); legend(265,fn_y,'Bluetooth','bluetooth'); legend(352,fn_y,'Bootloader','boot'); legend(450,fn_y,'Studio unlock','special')
end_y=fn_y+15+diagram(1,M,fn_y+15,CW)

# Pairing instructions below both diagrams.
guide_y=end_y+12
text(M,guide_y,'Connect via Bluetooth',17,'Bold')

def step(n,y,title,body):
    rect(M,y,20,20,'#ffffff',INK,radius=4); centered(M+10,y+3,str(n),11,'Bold',INK)
    text(M+28,y-1,title,10.7,'Bold')
    return paragraph(M+28,y+13,body,270,9.6,MUTED,leading=12.2)+8

y=guide_y+25
y=step(1,y,'Power on both halves','They link automatically. Only the left half appears in Bluetooth settings.')
y=step(2,y,'Select an unused slot','Hold Fn and tap Q, W, E, R or T to select slots 1-5.')
y=step(3,y,'Pair on your device','Open Bluetooth settings, select Add device if needed, then choose Strada rev1 and follow the prompts.')

rx=345; rw=W-M-rx
rect(rx,guide_y+25,rw,123,BG,LINE,7)
text(rx+10,guide_y+33,'Bluetooth slots  /  Hold Fn +',11,'Bold')
for i,k in enumerate('QWERT'):
    xx=rx+10+i*45
    rect(xx,guide_y+52,39,22,'#ffffff',LINE,4)
    centered(xx+19.5,guide_y+55,k,12,'Bold')
    centered(xx+19.5,guide_y+78,f'BT {i+1}',9,'Bold',TEAL)
text(rx+10,guide_y+96,'Fn + [  clears selected slot',10.3,'Bold','#000000')
paragraph(rx+10,guide_y+110,'Select its slot to switch devices.',rw-20,9.5,MUTED)

trouble_y=max(y,guide_y+151)+3
rect(M,trouble_y,CW,49,'#ffffff',LINE,radius=5)
text(M+9,trouble_y+5,'Troubleshooting',10,'Bold')
paragraph(M+9,trouble_y+19,'Forget Strada on the host, select the intended slot, press Fn + [, then pair again. If typing goes to USB instead of Bluetooth, unplug the left USB data cable and use battery power.',CW-18,9.5,MUTED,leading=11.5)
assert trouble_y+49 <= H-24, trouble_y
c.setStrokeColor(col(LINE)); c.line(M,17,W-M,17)
text(M,H-13,'STRADA REV1  /  QUICK START',7,'Bold',MUTED)
c.setFont('Body',7); c.setFillColor(col(MUTED)); c.drawRightString(W-M,5,'zmk.dev/docs/troubleshooting/connection-issues')
c.save()
print(OUT)
