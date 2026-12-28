import bpy, math, random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def lin(c): return tuple(((int(c[i:i+2],16)/255)/12.92 if int(c[i:i+2],16)/255<=.04045 else (((int(c[i:i+2],16)/255)+.055)/1.055)**2.4) for i in (0,2,4))+(1,)
M={}
def mat(c,r=.55,sss=0):
    k=(c,r,sss)
    if k not in M:
        m=bpy.data.materials.new(c); m.use_nodes=True
        b=m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value=lin(c); b.inputs['Roughness'].default_value=r
        if sss:
            b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Scale'].default_value=.08
        M[k]=m
    return M[k]
def fin(o,m):
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
    return o
def ball(p,s,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=p,rotation=rot)
    o=bpy.context.object; o.scale=s; return fin(o,m)
def cyl(p,r1,r2,h,m,bev=.04,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=r1,radius2=r2,depth=h,location=p,rotation=rot)
    o=bpy.context.object; fin(o,m)
    md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=4
    return o
def curve(pts,r,m):
    c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=6; c.use_fill_caps=True
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for bp,p in zip(s.bezier_points,pts): bp.co=p; bp.handle_left_type=bp.handle_right_type='AUTO'
    o=bpy.data.objects.new('c',c); S.collection.objects.link(o); c.materials.append(m); return o
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=lin('b4dcff'); bg.inputs['Strength'].default_value=.85
sun=bpy.data.lights.new('s','SUN'); sun.energy=3.2; sun.color=(1,.89,.82); sun.angle=.15
o=bpy.data.objects.new('s',sun); S.collection.objects.link(o); o.rotation_euler=(math.radians(48),0,math.radians(-32))
al=bpy.data.lights.new('a','AREA'); al.energy=70; al.size=3
o=bpy.data.objects.new('a',al); S.collection.objects.link(o); o.location=(3,2.5,4.5); o.rotation_euler=(math.radians(-48),0,math.radians(-50))

def build(who,species,mouth,blink,acc=None,wave=False):
    H=Vector((0,0,2.9))
    rab=species=='r'
    fur={'lulu':'ffb3cd','titou':'9ccdfa','maman':'ffc77a','papa':'9fe0b2','prof':'ddd3f5'}[who]
    skin=mat(fur,.5,.08) if rab else mat('ffbd9a',.45,.15)
    white=mat('fbfaf7',.4); dark=mat('1d100c',.12); iris=mat('5b3216',.15); pink=mat('ff9fb4',.6); lip=mat('b8423f',.4); yellow=mat('ffcc33',.45)
    cloth=mat({'lulu':'ff5c93','titou':'2f8cf0','maman':'9560e8','papa':'2fb56b','prof':'2bb7b0'}[who],.45)
    hair=mat({'lulu':'6a3418','titou':'8a4a1c','maman':'7a3f1c','papa':'33211a','prof':'33211a'}[who],.3)
    for x in (-.28,.28):
        cyl((x,0,.45),.14,.17,.75,mat('2b4a80') if who in ('papa','titou') and not rab else skin)
        if who in ('lulu','maman','prof') and not rab: cyl((x,0,.27),.155,.16,.28,white)
        ball((x,-.1,.13),(.21,.31,.14),skin if rab else mat('d8324f' if who!='papa' else '5a3a25',.25))
    if who in ('papa','titou'):
        cyl((0,0,1.33),.56,.42,1.2,cloth,.2); ball((0,0,1.92),(.46,.36,.24),cloth)
        for x in (-.2,.2): ball((x,-.45,1.72),(.07,.05,.07),yellow)
    else:
        cyl((0,0,1.33),.82,.37,1.25,cloth,.1); ball((0,0,1.93),(.4,.34,.2),cloth)
        for i in range(3): ball((0,-.42-.1*i,1.75-.25*i),(.055,.04,.055),yellow)
    for sx in (-1,1):
        ball((sx*.4,0,1.86),(.2,.2,.18),cloth)
        pts=[(sx*.45,0,1.83),(sx*.88,-.08,1.82),(sx*1.08,-.18,2.25)] if (wave and sx==1) else [(sx*.45,0,1.83),(sx*.74,-.06,1.55),(sx*.86,-.14,1.22)]
        curve(pts,.11,skin); ball((1.1,-.2,2.37) if (wave and sx==1) else (sx*.88,-.15,1.13),(.16,.12,.17),skin)
    if rab: ball((.55,.45,1.0),(.27,.27,.27),white)
    if who=='maman': ball((0,-.05,2.04),(.52,.45,.13),mat('ffd23f',.35))
    if who=='papa':
        cyl((0,-.56,1.58),.01,.13,.5,mat('ff7a2a',.4),.02); ball((0,-.5,1.88),(.11,.08,.07),mat('4fae54',.5))
    ball(H,(1.0,.92,.95),skin)
    def face(x,z,off=0):
        y=-.92*math.sqrt(max(0,1-x*x-(z/.95)**2)); return (x,y-off,H.z+z)
    for sx in (-1,1):
        x=sx*.34
        if blink:
            curve([face(x+d,-.05-.07*(1-(d/.18)**2),.05) for d in (-.18,0,.18)],.035,dark)
        else:
            ball(face(x,-.03,-.035),(.25,.11,.29),white)
            ball(face(x*.97,-.045,.038),(.175,.07,.205),iris)
            ball(face(x*.96,-.05,.082),(.105,.035,.128),dark)
            ball(face(x*.96-.055,.05,.14),(.058,.022,.065),mat('ffffff',.1)); ball(face(x*.96+.05,-.12,.14),(.028,.015,.03),mat('ffffff',.1))
            if who=='maman':
                curve([face(x+sx*.19,.12,.05),face(x+sx*.28,.2,.02)],.022,dark)
        curve([face(x+d,.41-d*d*1.2-sx*d*.3,.03) for d in (-.16,0,.16)],.045 if who=='papa' else .028,mat('c9a58f') if rab else hair)
        ball(face(sx*.55,-.3,-.022),(.17,.04,.11),mat('f29a8c',.6),(0,0,sx*.65))
    if rab:
        for sx in (-1,1): ball((sx*.13,-.88,2.66),(.2,.14,.15),white)
        ball((0,-1.02,2.74),(.1,.07,.075),pink)
        my=-1.0
    else:
        ball(face(0,-.22,0),(.095,.085,.075),skin); my=None
    mz=-.45
    if mouth:
        p=(0,-.93 if rab else face(0,mz,-.01)[1],H.z+mz-.02)
        ball(p,(.17,.07,.14),mat('5a1420',.5)); ball((0,p[1]-.05,p[2]-.06),(.1,.04,.055),mat('ff7a85',.4))
    else:
        off=.09 if rab else .012
        curve([face(x,z,off) for x,z in ((-.2,-.41),(-.1,-.49),(0,-.515),(.1,-.49),(.2,-.41))],.028,lip)
    if rab:
        for sx in (-1,1):
            c=Vector((sx*.52,.05,4.25)); rot=(0,sx*.22,0)
            ball(c,(.27,.17,.82),skin,rot); ball((c.x,c.y-.14,c.z),(.15,.06,.62),pink,rot)
            for dz in (-.3,-.18): curve([(sx*.95,-.55,2.8+dz*.5),(sx*1.35,-.6,2.82+dz*1.3*.6)],.012,mat('b09a8a'))
        if who=='lulu':
            for d in (-1,1): ball((.62+d*.16,-.5,3.68+d*.04),(.19,.1,.13),cloth,(0,-.3,0))
            ball((.62,-.58,3.68),(.09,.09,.09),yellow)
    else:
        for sx in (-1,1): ball((sx*.98,.02,2.82),(.14,.11,.19),skin)
        cap=ball((0,.04,2.96),(1.07,1.03,1.04),hair)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,location=(0,-.95,2.52))
        cut=bpy.context.object; cut.scale=(.98,.9,.98); cut.hide_render=True; cut.data.materials.append(hair)
        md=cap.modifiers.new('cut','BOOLEAN'); md.object=cut; md.operation='DIFFERENCE'; md.solver='EXACT'
        for x,z,rz in ((-.5,.66,.5),(-.17,.74,.35),(.2,.73,-.35),(.52,.63,-.55)):
            ball(face(x,z,-.02),(.32,.14,.17),hair,(0,rz,0))
        if who=='lulu':
            for sx in (-1,1):
                ball((sx*1.22,.12,3.3),(.42,.4,.44),hair); ball((sx*1.38,.12,2.93),(.27,.27,.35),hair,(0,-sx*.3,0))
                b=(sx*.99,-.15,3.48)
                for d in (-1,1): ball((b[0]+d*.15,b[1]-.08,b[2]+d*sx*.09),(.18,.09,.12),yellow,(0,-sx*.55,0))
        elif who=='titou':
            ball((.1,-.45,3.95),(.3,.3,.24),hair,(0,.5,0))
        elif who=='maman':
            ball((0,.2,4.05),(.55,.5,.45),hair)
            for sx in (-1,1):
                ball((sx*.98,.25,2.6),(.34,.34,.75),hair)


    if acc=='scarf':
        bpy.ops.mesh.primitive_torus_add(location=(0,-.02,2.02),major_radius=.47,minor_radius=.12); fin(bpy.context.object,mat('ff4f7b' if who!='lulu' else 'ffd23f',.6))
        ball((.25,-.5,1.75),(.13,.08,.3),mat('ff4f7b' if who!='lulu' else 'ffd23f',.6))
    if acc=='apron':
        ball((0,-.55,1.42),(.4,.2,.55),mat('fbfaf7',.5)); ball((0,-.75,1.35),(.13,.05,.13),mat('ff7aa8',.5))
    if acc=='glasses':
        for sx in (-1,1):
            bpy.ops.mesh.primitive_torus_add(location=(sx*.34,-1.02,2.87),rotation=(math.pi/2,0,0),major_radius=.29,minor_radius=.028); fin(bpy.context.object,mat('6b3f8f',.3))
        curve([(-.06,-1.04,2.9),(.06,-1.04,2.9)],.025,mat('6b3f8f',.3))
    if acc=='hat':
        cyl((0,-.1,4.02),.34,0,.8,mat('ffd23f',.4),.02); ball((0,-.1,4.45),(.11,.11,.11),mat('ff4f7b',.5))

import os, sys
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets3d'); os.makedirs(A,exist_ok=True)
def camera(loc,target,lens):
    cam=bpy.data.cameras.new('cam'); cam.lens=lens; co=bpy.data.objects.new('cam',cam); S.collection.objects.link(co); S.camera=co
    co.location=loc; co.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return co
S.render.engine='CYCLES'; S.cycles.use_denoising=True; S.view_settings.view_transform='Standard'; S.render.image_settings.color_mode='RGBA'
keep=set(S.collection.objects)
def clear():
    for o in list(S.collection.objects):
        if o not in keep: bpy.data.objects.remove(o)
def shot(name,w,h,samples,transparent=True):
    S.render.resolution_x=w; S.render.resolution_y=h; S.cycles.samples=samples; S.render.film_transparent=transparent
    S.render.filepath=f'{A}/{name}.png'; bpy.ops.render.render(write_still=True)
def characters():
    for who in (sys.modules['__main__'].__dict__.get('WHO') or ('lulu','titou','maman','papa','prof')):
        for acc in (None,'hat','apron','glasses','scarf'):
            for v,mo,bl,wv in (('n',0,0,False),('o',1,0,False),('b',0,1,False),('w',0,0,True),('wo',1,0,True)):
                camera((0,-15,2.7),(0,0,2.55),85); build(who,'r',mo,bl,acc,wv); shot(f'{who}_{acc or "x"}_{v}',480,720,20); clear()

def M_(c,r=.55): return mat(c,r)
def box(p,s,m,bev=.12,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p,rotation=rot); o=bpy.context.object; o.scale=s; o.data.materials.append(m)
    md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=4; return o
def tree(x,y,s):
    cyl((x,y,s*.8),.22*s,.18*s,1.7*s,M_('8a5a35',.8))
    for dx,dz,r in ((0,2.3,1),(-.65,1.9,.7),(.65,1.9,.72)): ball((x+dx*s,y,dz*s),(r*s,r*s,r*s),M_('4fae54',.8))
def cloud(x,y,z):
    for dx,r in ((-1,.75),(0,1.15),(1.1,.8)): ball((x+dx,y,z),(r,r*.6,r*.75),mat('ffffff',1))
def flowers(seed,n=34):
    random.seed(seed)
    for _ in range(n):
        x=random.uniform(-5,5); y=random.uniform(-1.6,5)
        if abs(x)<2.2 and y<1: continue
        c=random.choice(['ff7aa8','ffffff','b58cf5','ff9d4d'])
        cyl((x,y,.14),.025,.02,.3,M_('3f8f3a'),.005)
        for i in range(6): ball((x+math.cos(i*1.047)*.09,y+math.sin(i*1.047)*.09,.32),(.08,.08,.035),M_(c))
        ball((x,y,.34),(.06,.06,.05),M_('ffcc33'))
def ground(c): ball((0,0,-30),(60,60,30),M_(c,.85))
def garden():
    ground('7cbf5a'); flowers(4)
    for a in ((-4.2,6,1.3),(4.6,7,1.6),(7.5,11,2),(-7.5,12,2.2),(1.8,14,1.7)): tree(*a)
    for a in ((-5,16,5.6),(4,18,6.6)): cloud(*a)
    for i,c in enumerate(['ff5a5a','ff9d3d','ffd83d','6fd35a','4fb4ff','8d6fe0']): curve([(-9+i*.45,20,0),(0,20,9-i*.45),(9-i*.45,20,0)],.23,mat(c,.7))
    box((-4.6,9,1.1),(2.6,2,2.2),M_('ffd9a0')); cyl((-4.6,9,2.95),2.2,0,1.6,M_('ff6b5a',.4),.1); ball((6.2,14,6.8),(1,1,1),M_('ffd83d',.5))
def beach():
    ground('f5d58e'); box((0,30,.02),(90,40,.1),M_('2f9fe0',.15),.02)
    for x in range(-12,13,2): ball((x,9.9,.05),(1.2,.3,.12),mat('ffffff',1))
    for px,s in ((-5.2,1),(5.6,1.15)):
        curve([(px,6,0),(px+.3,6,2*s),(px+.1,6,3.6*s)],.2,M_('9c6b3f'))
        for a in range(6):
            an=a*1.047; ball((px+.1+math.cos(an)*.9,6+math.sin(an)*.5,3.7*s+math.sin(an)*.1),(1,.3,.16),M_('3fae4a'),(0,.35*math.cos(an),an*.3))
    ball((6,20,7),(1.1,1.1,1.1),M_('ffd83d',.5)); cloud(-5,18,6.5); cloud(2,22,7.5)
    for x,y,c in ((-3.6,.8,'ff7aa8'),(3.8,1.4,'ffffff'),(-2.8,3,'ffb37a')): ball((x,y,.08),(.22,.18,.1),M_(c))
def room(wall,floor):
    box((0,0,-.55),(40,40,1),M_(floor,.6),.02); box((0,6.5,6),(40,1,14),M_(wall,.85),.02); box((0,5.98,.15),(40,.1,.3),M_('ffffff'),.03)
    ball((0,.6,-.02),(3.8,2.2,.05),M_('ff9fc0',.9))
def window(x,z,sky):
    box((x,5.95,z),(2.6,.15,2.2),M_('ffffff'),.08); box((x,5.88,z),(2.3,.1,1.9),M_(sky,.3),.02)
    box((x,5.8,z),(.1,.1,1.9),M_('ffffff'),.02); box((x,5.8,z),(2.3,.1,.1),M_('ffffff'),.02)
def living():
    room('ffd3e2','d9a870'); window(-3.3,3.4,'9fd8ff')
    box((3.3,4.8,.55),(3.2,1.3,.8),M_('ff6f91'),.3); box((3.3,5.45,1.4),(3.2,.5,1.3),M_('ff6f91'),.3)
    for dx in (-1.7,1.7): box((3.3+dx,4.8,.85),(.55,1.4,1.1),M_('e8557a'),.27)
    cyl((-5,4.5,1.1),.08,.08,2.2,M_('8a5a35')); cyl((-5,4.5,2.5),.75,.4,.8,M_('ffd23f'))
    box((.3,5.9,3.8),(1.5,.1,1.1),M_('ffffff'),.05); box((.3,5.82,3.8),(1.25,.08,.85),M_('7fe0c8'),.02)
def kitchen():
    room('cdeedb','e9c79b'); window(-3.6,3.6,'9fd8ff')
    box((2.3,5.2,.8),(6,1.3,1.6),M_('d69a62'),.1); box((2.3,5.15,1.68),(6.2,1.45,.16),M_('fff0d8'),.06)
    for i in range(4): box((.1+i*1.45,4.52,.75),(1.2,.08,1.15),M_('c98852'),.04); ball((.1+i*1.45,4.45,1.05),(.08,.06,.08),M_('ffe2a8'))
    box((2.4,5.7,3.3),(4.2,.6,.14),M_('c98f5e'),.04)
    for i,c in enumerate(['f4a8b8','ffd36e','a5d8f3','b7e2a0']): cyl((1+i*.9,5.6,3.75),.3,.3,.7,M_(c,.3),.06)
    box((-6,4.9,1.8),(1.6,1.4,3.6),M_('eef2f6',.3),.2)
def bedroom():
    room('8d86d8','b98a62'); window(-.3,3.7,'1b2a6b'); ball((.25,5.75,4.15),(.32,.08,.32),mat('fff3b0',1))
    for x,z in ((-1,4.3),(-.7,3.2),(.6,3.3),(-.2,4.45)): ball((x,5.78,z),(.05,.02,.05),mat('ffffff',1))
    box((4,4.4,.55),(3.4,2,.6),M_('8a5a35'),.15); box((4,4.35,.98),(3.2,1.9,.36),M_('ffffff'),.17); box((3.5,4.3,1.1),(2.2,1.95,.3),M_('6aa8ff'),.14)
    ball((5.1,4.2,1.35),(.55,.5,.22),M_('fff6e8')); box((5.75,4.4,1.1),(.25,2.1,2.2),M_('8a5a35'),.1)
    for p,r in (((-4.6,4.6,.6),.55),((-4.6,4.5,1.4),.42),((-4.95,4.5,1.78),.16),((-4.25,4.5,1.78),.16)): ball(p,(r,r,r),M_('c98a4b',.8))
def classroom():
    room('d8efdd','d9b38a'); window(-4.4,3.5,'9fd8ff')
    box((.4,5.9,3.4),(5,.2,2.8),M_('c9904f'),.08); box((.4,5.76,3.4),(4.6,.1,2.4),M_('2f5b45',.9),.02)
    box((4.8,5.1,1.2),(2,1,2.4),M_('c98f5e'),.1)
    for i,c in enumerate(['f58fae','6ec1f2','ffd36e']): box((4.8,4.58,.55+i*.7),(1.7,.08,.5),M_(c),.04)
def backgrounds():
    for name,fn in (('garden',garden),('beach',beach),('living',living),('kitchen',kitchen),('bedroom',bedroom),('classroom',classroom)):
        co=camera((0,-11,3),(0,0,2.3),45); co.data.dof.use_dof=True; co.data.dof.focus_distance=11; co.data.dof.aperture_fstop=.5
        fn(); shot('bg_'+name,1280,720,32,False); clear()
def prop(name):
    z=0
    if name=='ball':
        ball((0,0,0),(1,1,1),M_('ff5c7a',.3))
        for a,c in ((0,'ffffff'),(1.05,'ffd23f'),(-1.05,'4fb4ff')): ball((math.sin(a)*.25,-.05,0),(.22,.99,.99),M_(c,.3),(0,0,a*.5))
    if name=='flower':
        cyl((0,0,-.6),.08,.08,1.4,M_('3f8f3a'))
        for i in range(6): ball((math.cos(i*1.047)*.42,0,.3+math.sin(i*1.047)*.42),(.33,.14,.33),M_('ff7aa8'))
        ball((0,-.15,.3),(.3,.2,.3),M_('ffd23f'))
    if name=='bird':
        ball((0,0,0),(.85,.6,.65),M_('4fb4ff')); ball((.6,-.05,.45),(.48,.42,.45),M_('4fb4ff')); ball((0,-.15,-.15),(.62,.5,.42),M_('cfeaff'))
        cyl((1.18,-.1,.4),.17,0,.38,M_('ffb020'),.01,(0,math.pi/2,0))
        ball((.75,-.45,.6),(.09,.06,.11),M_('1d100c',.1)); ball((.72,-.51,.65),(.03,.02,.035),mat('ffffff',.1))
        ball((-.2,-.55,.1),(.52,.16,.3),M_('2a8fe0'),(0,.35,0)); ball((-.95,0,.15),(.45,.25,.14),M_('2a8fe0'),(0,.4,0))
    if name=='butterfly':
        for s in (-1,1): ball((s*.55,0,.25),(.55,.1,.6),M_('ff9d4d'),(0,s*.5,0)); ball((s*.42,0,-.5),(.4,.1,.42),M_('ff7aa8'),(0,-s*.5,0))
        ball((0,-.1,0),(.11,.15,.8),M_('5a3a2a'))
    if name=='sandcastle':
        box((0,0,-.45),(2,1,.7),M_('e8c47a',.9),.08)
        for x in (-.75,.75): cyl((x,0,.2),.34,.3,.8,M_('e8c47a',.9)); cyl((x,0,.82),.4,0,.45,M_('d9a95c',.9))
        cyl((0,0,.35),.42,.38,1,M_('efd08c',.9)); curve([(0,0,.8),(0,0,1.45)],.035,M_('8a6a3b')); box((.2,0,1.33),(.38,.05,.22),M_('f2557a'),.01)
    if name=='crab':
        ball((0,0,0),(.85,.55,.5),M_('f2653f',.35))
        for s in (-1,1):
            ball((s*1.05,-.15,.35),(.32,.22,.3),M_('f2653f',.35)); curve([(s*.6,0,0),(s*1.0,-.1,.25)],.09,M_('f2653f'))
            ball((s*.28,-.35,.55),(.17,.14,.2),M_('ffffff')); ball((s*.28,-.48,.55),(.08,.05,.1),M_('1d100c',.1))
            for j in range(3): curve([(s*(.45+j*.14),0,-.25),(s*(.75+j*.16),-.05,-.65)],.06,M_('d9522e'))
    if name=='shell':
        ball((0,0,-.1),(1.1,.7,.22),M_('ffb6cf',.35))
        for i in range(-3,4): curve([(0,.35,.05),(i*.3,-.45,.14)],.06,M_('ffd9e6',.3))
    if name=='fish':
        ball((0,0,0),(.9,.45,.6),M_('ffb020',.3)); ball((-1.05,0,0),(.35,.12,.55),M_('ff8a00',.3)); ball((.45,-.4,.15),(.13,.08,.14),M_('1d100c',.1)); ball((.42,-.47,.2),(.04,.03,.045),mat('ffffff',.1))
    if name.startswith('balloon'):
        c=['ff5c7a','4fb4ff','ffc23f','5fd07a'][int(name[-1])]
        ball((0,0,.45),(.72,.72,.9),M_(c,.15)); cyl((0,0,-.48),.13,0,.2,M_(c,.2)); curve([(0,0,-.55),(-.12,0,-1.1),(.08,0,-1.6)],.015,M_('8a7a6a'))
    if name=='book':
        for i,c in enumerate(['4fb4ff','ff7aa8','ffd23f']): box((0,0,-.5+i*.4),(2-.15*i,1.2,.34),M_(c),.07,(0,0,.12*i))
    if name=='umbrella':
        curve([(0,0,-1.3),(0,0,.9)],.06,M_('9c6b3f'))
        ball((0,0,.55),(1.35,1.35,.55),M_('f2557a'))
        for a in range(4): ball((math.cos(a*1.57)*.55,math.sin(a*1.57)*.55,.74),(.45,.45,.34),M_('ffffff'))
PROPS=['ball','flower','bird','butterfly','sandcastle','crab','shell','fish','balloon0','balloon1','balloon2','balloon3','book','umbrella']
def props():
    for n in PROPS:
        camera((0,-12,2.2),(0,0,0),135); prop(n); shot('p_'+n,320,320,20); clear()
if __name__=='__main__':
    import sys
    args=sys.argv[1:] or ['backgrounds','props','characters']
    for k in args:
        if k.startswith('only='): globals()['WHO']=k[5:].split(',')
        else: globals()[k]()
