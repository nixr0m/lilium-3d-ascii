import tkinter as tk
from tkinter import font
import time
import html
from datetime import datetime
from pathlib import Path
import numpy as np

RAMP = np.array(list('.:-=+*#%@'))
BG = '#08090f'
PARTICLE_COUNT = 200
PARTICLE_CHARS = np.array(list('.*+:o'))
PARTICLE_COLORS = np.array([
    [224, 228, 255],
    [195, 183, 245],
    [248, 202, 220],
    [235, 231, 248],
])
POLLEN_COUNT = 32
POLLEN_CHARS = np.array(['*', '·', '+', '°'])
POLLEN_GOLD = np.array([253, 224, 71])
POLLEN_LIME = np.array([163, 230, 53])
THEME_NAMES = (
    'Classic White/Silver',
    'Asiatic Pink/Magenta/Violet',
    'Cyberpunk Gold/Teal',
)
THEME_PALETTES = np.array([
    [[20, 92, 56], [48, 132, 78], [218, 224, 237], [255, 255, 255], [178, 199, 153], [220, 227, 190], [194, 205, 122]],
    [[72, 78, 40], [104, 112, 54], [180, 75, 155], [255, 170, 219], [145, 106, 210], [145, 114, 210], [228, 159, 230]],
    [[22, 150, 143], [39, 220, 192], [239, 132, 48], [255, 216, 104], [255, 236, 132], [80, 235, 215], [255, 174, 70]],
], dtype=float)

def smooth(x):
    x=np.clip(x,0,1); return x*x*(3-2*x)

class FallingParticles:
    def __init__(self, count):
        self.count=count; self.rng=np.random.default_rng()
        self.x=np.zeros(count); self.y=np.zeros(count); self.age=np.zeros(count)
        self.life=np.ones(count); self.depth=np.zeros(count); self.speed=np.zeros(count)
        self.drift=np.zeros(count); self.brightness=np.zeros(count); self.phase=np.zeros(count)
        self.color=np.zeros(count,dtype=int); self.char=np.zeros(count,dtype=int); self.size=np.zeros(count,dtype=int)
        self.items=[None]*count; self.layers=np.full(count,-1)
        self.fonts=[font.Font(family='DejaVu Sans Mono',size=size) for size in range(7,12)]
        self.spawn(np.ones(count,dtype=bool),initial=True)

    def spawn(self, mask, initial=False):
        amount=int(np.count_nonzero(mask))
        if not amount: return
        rng=self.rng
        self.depth[mask]=rng.random(amount)
        self.life[mask]=rng.uniform(18,42,amount)
        self.age[mask]=rng.uniform(0,self.life[mask]) if initial else 0
        self.speed[mask]=rng.uniform(8,23,amount)*(.48+.72*self.depth[mask])
        self.drift[mask]=rng.uniform(-3,3,amount)*(.35+.75*self.depth[mask])
        self.brightness[mask]=rng.uniform(.42,.78,amount)
        self.phase[mask]=rng.uniform(0,2*np.pi,amount)
        self.color[mask]=rng.integers(0,len(PARTICLE_COLORS),amount)
        self.char[mask]=rng.integers(0,len(PARTICLE_CHARS),amount)
        self.size[mask]=np.clip(rng.integers(0,3,amount)+np.rint(self.depth[mask]*2).astype(int),0,4)
        if initial:
            self.x[mask]=rng.random(amount)
            self.y[mask]=rng.random(amount)
            return
        edge=rng.integers(0,3,amount)
        self.x[mask]=np.where(edge==0,rng.random(amount),np.where(edge==1,-.015,1.015))
        self.y[mask]=np.where(edge==0,-.025,rng.random(amount))

    def update(self, dt, now, width, height, canvas, wind_mode=False):
        self.age+=dt
        wind=1.5+1.1*np.sin(now*.17+self.phase)
        turbulence=0
        if wind_mode:
            wind+=34+12*np.sin(now*1.1+self.phase)
            turbulence=2*np.sin(now*2.4+self.phase)
        self.x+=(self.drift+wind)*dt/max(1,width)
        self.y+=(self.speed+turbulence)*dt/max(1,height)
        expired=(self.age>=self.life)|(self.x < -.04)|(self.x > 1.04)|(self.y > 1.04)
        self.spawn(expired)

        fade=smooth(np.minimum(self.age/1.8,(self.life-self.age)/3.2))
        twinkle=.82+.18*np.sin(now*2.2+self.phase)
        intensity=self.brightness*(.18+.82*self.depth)*fade*twinkle
        palette=PARTICLE_COLORS[self.color]
        background=np.array([8,9,15])
        rgb=np.clip(background+(palette-background)*intensity[:,None],0,255).astype(int)
        layer=(self.depth>=.52).astype(int)

        for i in range(self.count):
            tag='particles-front' if layer[i] else 'particles-back'
            color='#%02x%02x%02x'%tuple(rgb[i])
            x=self.x[i]*width; y=self.y[i]*height
            item=self.items[i]
            if item is None or self.layers[i]!=layer[i]:
                if item is not None: canvas.delete(item)
                item=canvas.create_text(x,y,text=PARTICLE_CHARS[self.char[i]],fill=color,
                                       font=self.fonts[self.size[i]],anchor='center',tags=tag)
                self.items[i]=item; self.layers[i]=layer[i]
            else:
                canvas.coords(item,x,y)
                canvas.itemconfigure(item,text=PARTICLE_CHARS[self.char[i]],fill=color,
                                     font=self.fonts[self.size[i]])
        canvas.tag_lower('particles-back')

class FloatingPollen:
    def __init__(self, count):
        self.count=count; self.rng=np.random.default_rng()
        self.x=np.zeros(count); self.y=np.zeros(count); self.age=np.zeros(count)
        self.life=np.ones(count); self.speed=np.zeros(count); self.drift=np.zeros(count)
        self.phase=np.zeros(count); self.sway=np.zeros(count)
        self.char=np.zeros(count,dtype=int); self.size=np.zeros(count,dtype=int)
        self.items=[None]*count; self.fonts=[font.Font(family='DejaVu Sans Mono',size=size) for size in (8,9,10)]
        self.initialized=False; self.visible=False

    def spawn(self, mask, origin_x, origin_y, initial=False):
        amount=int(np.count_nonzero(mask))
        if not amount: return
        rng=self.rng
        self.life[mask]=rng.uniform(5,9,amount)
        self.age[mask]=rng.uniform(0,2.2,amount) if initial else 0
        self.speed[mask]=rng.uniform(16,30,amount)
        self.drift[mask]=rng.uniform(-5,5,amount)
        self.phase[mask]=rng.uniform(0,2*np.pi,amount)
        self.sway[mask]=rng.uniform(4,11,amount)
        self.char[mask]=rng.integers(0,len(POLLEN_CHARS),amount)
        self.size[mask]=rng.integers(0,len(self.fonts),amount)
        self.x[mask]=origin_x+rng.uniform(-10,10,amount)
        if initial:
            self.y[mask]=origin_y-self.speed[mask]*self.age[mask]
        else:
            self.y[mask]=origin_y-rng.uniform(0,4,amount)

    def update(self, dt, now, origin_x, origin_y, width, height, canvas, enabled, bloom, wind_mode):
        if not enabled or bloom<.15:
            if self.visible:
                canvas.delete('pollen')
                self.items=[None]*self.count
                self.visible=False
            self.initialized=False
            return
        if not self.initialized:
            self.spawn(np.ones(self.count,dtype=bool),origin_x,origin_y,initial=True)
            self.initialized=True

        self.age+=dt
        horizontal=self.drift+self.sway*np.sin(now*1.35+self.phase)
        if wind_mode: horizontal+=28
        turbulence=1.6*np.sin(now*2.1+self.phase) if wind_mode else 0
        self.x+=horizontal*dt
        self.y+=(-self.speed+turbulence)*dt
        expired=(self.age>=self.life)|(self.y < -18)|(self.x < -18)|(self.x > width+18)
        self.spawn(expired,origin_x,origin_y)

        progress=np.clip(self.age/self.life,0,1)
        rgb=POLLEN_GOLD+(POLLEN_LIME-POLLEN_GOLD)*smooth(progress)[:,None]
        fade=smooth(np.minimum(self.age/.45,(self.life-self.age)/1.25))
        brightness=fade*(.84+.16*np.sin(now*2.5+self.phase))
        background=np.array([8,9,15])
        colors=np.clip(background+(rgb-background)*brightness[:,None],0,255).astype(int)
        for i in range(self.count):
            color='#%02x%02x%02x'%tuple(colors[i])
            if self.items[i] is None:
                self.items[i]=canvas.create_text(
                    self.x[i],self.y[i],text=POLLEN_CHARS[self.char[i]],fill=color,
                    font=self.fonts[self.size[i]],anchor='center',tags='pollen')
            else:
                canvas.coords(self.items[i],self.x[i],self.y[i])
                canvas.itemconfigure(self.items[i],text=POLLEN_CHARS[self.char[i]],fill=color,
                                     font=self.fonts[self.size[i]])
        self.visible=True

def bend_points(points, t):
    height=np.clip((points[...,2]+2.65)/4.2,0,1.4)
    bend=height**1.7
    points[...,0]+=np.sin(t*1.25+height*2.4)*bend*.22
    points[...,1]+=np.sin(t*1.05+height*2.4+.8)*bend*.08
    return points

def flower(t, palette, wind_mode=False):
    grow=smooth(t/4); bloom=smooth((t-2)/9)
    parts=[]; normals=[]; colors=[]
    u,v=np.meshgrid(np.linspace(0,1,110),np.linspace(-1,1,55))
    top=-2.65+3.85*grow
    def add(x,y,z,rgb):
        p=np.stack(np.broadcast_arrays(x,y,z),axis=-1)
        if wind_mode: p=bend_points(p,t)
        n=np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1))
        n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
        parts.append(p.reshape(-1,3)); normals.append(n.reshape(-1,3)); colors.append(np.broadcast_to(rgb,p.shape).reshape(-1,3))
    a,b=np.meshgrid(np.linspace(0,1,120),np.linspace(0,2*np.pi,28))
    add(.075*np.cos(b)+.12*np.sin(a*3)*grow,.075*np.sin(b),-2.65+(top+2.65)*a,palette[0])
    for k,(ang,h) in enumerate([(0,.28),(2.5,.48),(4.7,.65)]):
        g=smooth((grow-h)/.35); r=1.55*u*g; w=.29*v*np.sin(np.pi*u)*g
        add(r*np.cos(ang)-w*np.sin(ang),r*np.sin(ang)+w*np.cos(ang),-2.65+3.85*h*grow+g*(.85*u-.25*u**3+.3*v*v*np.sin(np.pi*u)),palette[1])
    for k in range(6):
        ang=k*np.pi/3+.035*np.sin(k*4); g=smooth((bloom-.035*(k%3))/.93)
        size=.12+.88*grow; length=2.55*(1-.09*(k%2)); wave=.065*np.sin(t*1.7+k+u*4)*u*u*g
        r=size*(.09+length*u*(.12+.88*g)); w=size*(.12+.88*g)*(.64-.09*(k%2))*np.sin(np.pi*u)**.78*v
        z=top+size*((1-g)*2.35*u+g*(1.35*np.sin(np.pi*u*.9)-1.45*u**4+.38*v*v*np.sin(np.pi*u)+wave))
        base=palette[2]; edge=palette[3]; mix=np.clip(abs(v)*.65+u*.25,0,1)[...,None]
        rgb=base*(1-mix)+edge*mix
        throat=np.exp(-u*9)[...,None]; rgb=rgb*(1-throat)+palette[4]*throat
        freckles=(np.sin(u*103+k)*np.cos(v*47+k)>.83)&(u>.16)&(u<.65)&(abs(v)<.7)
        rgb=np.where(freckles[...,None],rgb*.48,rgb)
        add(r*np.cos(ang)-w*np.sin(ang),r*np.sin(ang)+w*np.cos(ang),z,rgb)
    for k in range(6):
        ang=k*np.pi/3+.2; a,b=np.meshgrid(np.linspace(0,1,45),np.linspace(0,2*np.pi,12)); r=(.09+.54*a)*bloom
        add(r*np.cos(ang)+.023*np.cos(b),r*np.sin(ang)+.023*np.sin(b),top+a*1.35*bloom,palette[5])
        a,b=np.meshgrid(np.linspace(0,np.pi,18),np.linspace(0,2*np.pi,20)); r=.63*bloom
        add(r*np.cos(ang)+.075*np.sin(a)*np.cos(b),r*np.sin(ang)+.075*np.sin(a)*np.sin(b),top+1.35*bloom+.17*np.cos(a)*bloom,palette[6])
    return np.concatenate(parts),np.concatenate(normals),np.concatenate(colors)

class Lilium:
    def __init__(self,root):
        self.root=root; root.title('Lilium 3D | Midnight Bloom'); root.geometry('1100x800'); root.configure(bg=BG)
        self.canvas=tk.Canvas(root,bg=BG,highlightthickness=0); self.canvas.pack(fill='both',expand=True)
        self.font=font.Font(family='DejaVu Sans Mono',size=8); self.cw=self.font.measure('M'); self.ch=self.font.metrics('linespace')
        self.t=0.; self.angle=.2; self.tilt=.48; self.zoom=1.; self.drag=None; self.paused=False; self.full=False; self.last=time.monotonic(); self.items={}
        self.theme_index=0; self.palette=THEME_PALETTES[0].copy(); self.target_palette=self.palette.copy()
        self.dynamic_light=True; self.menu_visible=False
        self.wind_mode=False; self.pollen_enabled=True; self.wind_offset=0.
        self.menu_title_font=font.Font(family='DejaVu Sans Mono',size=10,weight='bold')
        self.menu_body_font=font.Font(family='DejaVu Sans Mono',size=9)
        self.toast_font=font.Font(family='DejaVu Sans Mono',size=9)
        self.toast_text=None; self.toast_started=0.; self.toast_items=None
        self.stars=np.random.default_rng(42).random((100,4))
        self.particles=FallingParticles(PARTICLE_COUNT)
        self.pollen=FloatingPollen(POLLEN_COUNT)
        self.canvas.bind('<Button-1>',lambda e:setattr(self,'drag',(e.x,e.y))); self.canvas.bind('<B1-Motion>',self.move); self.canvas.bind('<ButtonRelease-1>',lambda e:setattr(self,'drag',None))
        self.canvas.bind('<MouseWheel>',lambda e:self.zoom_by(1.12 if e.delta>0 else 1/1.12)); self.canvas.bind('<Button-4>',lambda e:self.zoom_by(1.12)); self.canvas.bind('<Button-5>',lambda e:self.zoom_by(1/1.12))
        for index in range(len(THEME_NAMES)):
            root.bind(str(index+1),lambda e,index=index:self.set_theme(index))
        root.bind('l',self.toggle_light); root.bind('L',self.toggle_light)
        root.bind('m',self.toggle_menu); root.bind('M',self.toggle_menu)
        root.bind('w',self.toggle_wind); root.bind('W',self.toggle_wind)
        root.bind('p',self.toggle_pollen); root.bind('P',self.toggle_pollen)
        root.bind('s',self.save_snapshot); root.bind('S',self.save_snapshot)
        root.bind('<F11>',self.fullscreen); root.bind('<Escape>',self.escape); root.bind('<space>',lambda e:setattr(self,'paused',not self.paused)); root.bind('<r>',lambda e:setattr(self,'t',0.)); root.bind('<q>',lambda e:root.destroy()); self.tick()
    def zoom_by(self,f): self.zoom=float(np.clip(self.zoom*f,.45,3))
    def fullscreen(self,e=None): self.full=not self.full; self.root.attributes('-fullscreen',self.full)
    def set_theme(self,index):
        self.theme_index=index; self.target_palette=THEME_PALETTES[index]
        if self.menu_visible: self.draw_menu()
    def toggle_light(self,e=None):
        self.dynamic_light=not self.dynamic_light
        if self.menu_visible: self.draw_menu()
    def toggle_wind(self,e=None):
        self.wind_mode=not self.wind_mode
        if self.menu_visible: self.draw_menu()
    def toggle_pollen(self,e=None):
        self.pollen_enabled=not self.pollen_enabled
        if self.menu_visible: self.draw_menu()
    def toggle_menu(self,e=None):
        self.menu_visible=not self.menu_visible
        if self.menu_visible: self.draw_menu()
        else: self.canvas.delete('menu-overlay')
    def draw_menu(self):
        self.canvas.delete('menu-overlay')
        rows=[
            ('Active Theme',THEME_NAMES[self.theme_index],True),
            ('Light Mode','ORBITING' if self.dynamic_light else 'STATIC',True),
            ('Wind Physics','ON' if self.wind_mode else 'OFF',True),
            ('Glowing Pollen','ON' if self.pollen_enabled else 'OFF',True),
            ('[1-3] Color Themes','',False),
            ('[L] Dynamic Light','',False),
            ('[W] Wind Physics','',False),
            ('[P] Glowing Pollen','',False),
            ('[S] Save ASCII Snapshot (.txt/.html)','',False),
            ('[M] Hide Menu','',False),
        ]
        first_y=55; row_spacing=22
        bottom=first_y+(len(rows)-1)*row_spacing+self.menu_body_font.metrics('linespace')+14
        self.canvas.create_rectangle(16,16,340,bottom,fill='#111116',outline='#393640',width=1,
                                     tags=('menu-overlay','menu-background'))
        self.canvas.create_text(28,28,anchor='nw',text='LILIUM 3D  /  CONTROLS',
                               fill='#e4e4e7',font=self.menu_title_font,tags=('menu-overlay','menu-text'))
        for index,(label,value,is_status) in enumerate(rows):
            y=first_y+index*row_spacing
            self.canvas.create_text(28,y,anchor='nw',text=label,
                                   fill='#e4e4e7' if is_status else '#a1a1aa',
                                   font=self.menu_body_font,tags=('menu-overlay','menu-text'))
            if value:
                self.canvas.create_text(142,y,anchor='nw',text=value,fill='#a1a1aa',
                                       font=self.menu_body_font,tags=('menu-overlay','menu-text'))
        self.canvas.tag_raise('menu-text','menu-background')
    def snapshot_frame(self):
        width=max(1,self.canvas.winfo_width()); height=max(1,self.canvas.winfo_height())
        cols=max(1,int(np.ceil(width/self.cw))); rows=max(1,int(np.ceil(height/self.ch)))
        chars=np.full((rows,cols),' ',dtype='<U1')
        colors=np.full((rows,cols),'',dtype=object)
        excluded={'menu-overlay','snapshot-toast'}
        for item in self.canvas.find_all():
            if excluded.intersection(self.canvas.gettags(item)) or self.canvas.type(item)!='text':
                continue
            text=self.canvas.itemcget(item,'text')
            if len(text)!=1: continue
            x,y=self.canvas.coords(item)
            if not (0<=x<width and 0<=y<height): continue
            column=min(cols-1,int(round(x/self.cw)))
            row=min(rows-1,int(round(y/self.ch)))
            chars[row,column]=text
            colors[row,column]=self.canvas.itemcget(item,'fill') or '#ffffff'
        return chars,colors
    def save_snapshot(self,e=None):
        chars,colors=self.snapshot_frame()
        text='\n'.join(''.join(row) for row in chars)+'\n'
        html_rows=[]
        for row,row_colors in zip(chars,colors):
            pieces=[]; column=0
            while column<len(row):
                if row[column]==' ':
                    pieces.append(' '); column+=1
                    continue
                color=row_colors[column] or '#ffffff'; end=column+1
                while end<len(row) and row[end]!=' ' and row_colors[end]==color:
                    end+=1
                content=html.escape(''.join(row[column:end]))
                pieces.append(f'<span style="color:{color}">{content}</span>')
                column=end
            html_rows.append(''.join(pieces))
        page='''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lilium ASCII Snapshot</title>
<style>
html,body{background:#050508;color:#d4d4d8;margin:0}
body{padding:16px}
pre{line-height:1;font-family:monospace;white-space:pre;margin:0}
</style>
</head>
<body><pre>'''+ '\n'.join(html_rows) + '''</pre></body>
</html>
'''
        try:
            directory=Path.cwd()/'snapshots'
            directory.mkdir(parents=True,exist_ok=True)
            stem='lilium_'+datetime.now().strftime('%Y%m%d_%H%M%S')
            txt_path=directory/f'{stem}.txt'; html_path=directory/f'{stem}.html'
            suffix=1
            while txt_path.exists() or html_path.exists():
                stem=f'lilium_{datetime.now().strftime("%Y%m%d_%H%M%S")}_{suffix:02d}'
                txt_path=directory/f'{stem}.txt'; html_path=directory/f'{stem}.html'
                suffix+=1
            txt_path.write_text(text,encoding='utf-8')
            html_path.write_text(page,encoding='utf-8')
        except OSError as error:
            self.show_toast(f'Snapshot save failed: {error}')
            return
        self.show_toast(f'Saved snapshot: {txt_path.relative_to(Path.cwd())}')
    def show_toast(self,text):
        if self.toast_items is not None: self.canvas.delete('snapshot-toast')
        self.toast_text=text; self.toast_started=time.monotonic(); self.toast_items=None
    def update_toast(self,now,width,height):
        if self.toast_text is None: return
        elapsed=now-self.toast_started
        if elapsed>=2.5:
            self.canvas.delete('snapshot-toast')
            self.toast_text=None; self.toast_items=None
            return
        fade=1-smooth(elapsed/2.5)
        background=np.array([8,9,15]); panel=np.array([28,28,36]); foreground=np.array([212,212,220])
        panel_color='#%02x%02x%02x'%tuple(np.clip(background+(panel-background)*fade,0,255).astype(int))
        text_color='#%02x%02x%02x'%tuple(np.clip(background+(foreground-background)*fade,0,255).astype(int))
        pad_x=10; pad_y=6; x2=width-16; y2=height-16
        x1=x2-self.toast_font.measure(self.toast_text)-2*pad_x
        y1=y2-self.toast_font.metrics('linespace')-2*pad_y
        if self.toast_items is None:
            panel_id=self.canvas.create_rectangle(x1,y1,x2,y2,fill=panel_color,outline=panel_color,
                                                  tags='snapshot-toast')
            text_id=self.canvas.create_text(x2-pad_x,y2-pad_y,anchor='se',text=self.toast_text,
                                            fill=text_color,font=self.toast_font,tags='snapshot-toast')
            self.toast_items=(panel_id,text_id)
        else:
            panel_id,text_id=self.toast_items
            self.canvas.coords(panel_id,x1,y1,x2,y2)
            self.canvas.itemconfigure(panel_id,fill=panel_color,outline=panel_color)
            self.canvas.coords(text_id,x2-pad_x,y2-pad_y)
            self.canvas.itemconfigure(text_id,text=self.toast_text,fill=text_color)
        self.canvas.tag_raise('snapshot-toast')
    def escape(self,e=None):
        if self.menu_visible: self.toggle_menu()
        elif self.full: self.fullscreen()
        else: self.root.destroy()
    def move(self,e):
        if self.drag:
            self.angle+=(e.x-self.drag[0])*.012; self.tilt=float(np.clip(self.tilt+(e.y-self.drag[1])*.009,-1.3,1.3)); self.drag=(e.x,e.y)
    def tick(self):
        now=time.monotonic(); dt=min(now-self.last,.12); self.last=now
        if not self.paused:
            self.t+=dt
            if self.drag is None: self.angle+=dt*.20
            if self.wind_mode:
                self.wind_offset=(self.wind_offset+dt*38/max(1,self.canvas.winfo_width()))%1
        self.palette+=(self.target_palette-self.palette)*min(1,dt*3.5)
        p,n,rgb=flower(self.t,self.palette,self.wind_mode); c,s=np.cos(self.angle),np.sin(self.angle); ct,st=np.cos(self.tilt),np.sin(self.tilt)
        px=p[:,0]*c-p[:,1]*s; py=p[:,0]*s+p[:,1]*c; depth=py*ct+p[:,2]*st; vert=p[:,2]*ct-py*st
        w=max(1,self.canvas.winfo_width()); h=max(1,self.canvas.winfo_height()); cols=max(1,w//self.cw); rows=max(1,h//self.ch); scale=min(w/6.7,h/6.8)*self.zoom; persp=10/(10-depth)
        self.particles.update(dt if not self.paused else 0,self.t,w,h,self.canvas,self.wind_mode)
        x=np.rint((w/2+px*scale*persp)/self.cw).astype(int); y=np.rint((h/2-vert*scale*persp)/self.ch).astype(int)
        nx=n[:,0]*c-n[:,1]*s; ny=n[:,0]*s+n[:,1]*c
        if self.dynamic_light:
            light_angle=self.t*.55; lx=.65*np.cos(light_angle); ly=.65*np.sin(light_angle); lz=.76
        else: lx,ly,lz=-.42,-.48,.77
        light=np.clip(abs(lx*nx+ly*ny+lz*n[:,2]),0,1)
        shade=np.clip((2+light*6).astype(int),0,8); rgb=np.clip(rgb*(.38+.62*light[:,None]),0,255).astype(int)
        idx=np.flatnonzero((x>=0)&(x<cols)&(y>=0)&(y<rows)); idx=idx[np.argsort(-depth[idx])]; cells=y[idx]*cols+x[idx]; _,first=np.unique(cells,return_index=True); idx=idx[first]
        self.canvas.delete('stars')
        for a,b,phase,size in self.stars:
            lum=int(45+75*(.5+.5*np.sin(self.t*.8+phase*20))); color='#%02x%02x%02x'%(lum,lum,min(255,lum+25))
            wind_x=self.wind_offset*(.7+size*1.3)*w
            wind_y=4*np.sin(self.t*2.4+phase*27) if self.wind_mode else 0
            xx=(a*w+7*np.sin(self.t*.2+phase*20)+wind_x)%w
            yy=(b*h-self.t*(2+size*3)+wind_y)%h
            self.canvas.create_text(xx,yy,text='+' if size>.93 else '.',fill=color,font=self.font,tags='stars')
        self.canvas.tag_lower('stars'); active=set()
        for i in idx:
            key=(int(x[i]),int(y[i])); active.add(key); color='#%02x%02x%02x'%tuple(rgb[i]); char=RAMP[shade[i]]
            if key in self.items:
                item,oldchar,oldcolor=self.items[key]
                if (char,color)!=(oldchar,oldcolor): self.canvas.itemconfigure(item,text=char,fill=color); self.items[key]=(item,char,color)
            else:
                item=self.canvas.create_text(key[0]*self.cw,key[1]*self.ch,text=char,fill=color,font=self.font); self.items[key]=(item,char,color)
        for key in self.items.keys()-active: self.canvas.delete(self.items.pop(key)[0])
        self.canvas.tag_raise('particles-front')
        grow=smooth(self.t/4); bloom=smooth((self.t-2)/9); top=-2.65+3.85*grow
        pollen_center=np.array([0.,0.,top+1.35*bloom])
        if self.wind_mode: pollen_center=bend_points(pollen_center,self.t)
        pollen_x=pollen_center[0]*c-pollen_center[1]*s
        pollen_y=pollen_center[0]*s+pollen_center[1]*c
        pollen_depth=pollen_y*ct+pollen_center[2]*st
        pollen_vert=pollen_center[2]*ct-pollen_y*st
        pollen_persp=10/(10-pollen_depth)
        self.pollen.update(dt if not self.paused else 0,self.t,
                           w/2+pollen_x*scale*pollen_persp,
                           h/2-pollen_vert*scale*pollen_persp,
                           w,h,self.canvas,self.pollen_enabled,bloom,self.wind_mode)
        self.canvas.tag_raise('pollen')
        if self.menu_visible: self.canvas.tag_raise('menu-overlay')
        self.update_toast(now,w,h)
        self.root.after(40,self.tick)

if __name__=='__main__':
    root=tk.Tk(); Lilium(root); root.mainloop()
