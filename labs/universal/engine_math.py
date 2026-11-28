"""Independent numerical models for the U05–U08 teaching labs. Inputs use SI units unless labeled."""
from collections import Counter
from itertools import product
from math import pi, sqrt


def rounded(values):
    return [round(value, 6) for value in values]


def camera_sample(d):
    """Transform a point by a normalized yaw quaternion; camera looks along +Z."""
    w, y = d['yaw_wy']
    norm = sqrt(w*w + y*y)
    if norm == 0:
        raise ValueError('zero quaternion has no orientation')
    w, y = w / norm, y / norm
    x, height, z = d['local']
    rotated = [(1-2*y*y)*x + 2*w*y*z, height, -2*w*y*x + (1-2*y*y)*z]
    world = [a+b for a,b in zip(rotated,d['offset'])]
    cx, cy, cz = [a-b for a,b in zip(world,d['camera'])]
    if d['near'] <= 0:
        raise ValueError('near plane must be positive')
    uv = rounded([d['f']*cx/cz, d['f']*cy/cz]) if cz >= d['near'] else None
    return {'world': rounded(world), 'uv': uv}


def bezier_sample(d):
    """de Casteljau, with analytic tangent of a cubic of arbitrary dimension."""
    t, points = d['t'], d['points']
    if len(points) != 4 or not 0 <= t <= 1:
        raise ValueError('four control points and a normalized parameter required')
    level = [list(p) for p in points]
    while len(level) > 2:
        level = [[(1-t)*x+t*y for x,y in zip(a,b)] for a,b in zip(level,level[1:])]
    left,right=level
    return {'point': rounded([(1-t)*x+t*y for x,y in zip(left,right)]),
            'tangent':rounded([3*(y-x) for x,y in zip(left,right)])}


def wind_ensemble(d):
    """Exact enumeration of independent equiprobable gusts; ground absorbs downward velocity."""
    n,dt=d['steps'],d['dt']
    if not isinstance(n,int) or not 0<=n<=14 or dt<=0 or d['start']<0:
        raise ValueError('use 0–14 steps, positive dt and a nonnegative starting height')
    heights=[]
    accepted=0
    for gusts in product((-1,1),repeat=n):
        x,v=d['start'],0
        for a in gusts:
            v+=a*dt
            x+=v*dt
            if x<=0 and v<0:
                x,v=0,0
        heights.append(x)
        accepted+=x>=d['target']
    return {'outcomes':len(heights),'pass_probability':round(accepted/len(heights),6),
            'mean_height':round(sum(heights)/len(heights),6)}


def contact_impulse(d):
    """Normal points from a fixed wall into a rigid body. Only frictionless, instantaneous impact."""
    u,w=d['velocity'],d['omega']
    rx,ry=d['arm']; nx,ny=d['normal']
    m,I,e=d['mass'],d['inertia'],d['restitution']
    if m<=0 or I<=0 or not 0<=e<=1 or abs(nx*nx+ny*ny-1)>1e-8:
        raise ValueError('positive mass/inertia, unit normal and restitution in [0,1] required')
    r_cross_n=rx*ny-ry*nx
    vn=u[0]*nx+u[1]*ny+w*r_cross_n
    j=max(0,-(1+e)*vn/(1/m+r_cross_n*r_cross_n/I))
    return {'impulse':round(j,6),'velocity':rounded([u[0]+j*nx/m,u[1]+j*ny/m]),
            'omega':round(w+j*r_cross_n/I,6)}


def sweep(d):
    """Sweep a 1D interval through stationary intervals over normalized time [0,1]."""
    x,r,dx=d['center'],d['radius'],d['travel']
    if r<0 or any(lo>hi for _,lo,hi in d['walls']):
        raise ValueError('invalid interval')
    lo,hi=min(x,x+dx)-r,max(x,x+dx)+r
    hits=[]; candidates=0
    for name,left,right in sorted(d['walls'], key=lambda wall:wall[1]):
        if left>hi: break
        if right<lo: continue
        candidates+=1
        if left-r<=x<=right+r: t=0
        elif dx==0: continue
        else: t=min((left-r-x)/dx,(right+r-x)/dx)
        if 0<=t<=1: hits.append((t,name))
    hits.sort()
    return {'candidates':candidates,'first':hits[0][1] if hits else None,
            'time':round(hits[0][0],6) if hits else None}


def constraint_chain(d):
    """Gauss–Seidel projections for ordered 1D particles, preserving their specified rest offsets."""
    x=list(d['positions']); w=d['inverse_masses']; rest=d['rest']
    if len(x)!=len(w) or len(rest)!=len(x)-1 or any(v<0 for v in w+rest) or d['iterations']<0:
        raise ValueError('invalid chain')
    for _ in range(d['iterations']):
        for i,length in enumerate(rest):
            denom=w[i]+w[i+1]
            if denom:
                error=(x[i+1]-x[i])-length
                x[i]+=w[i]*error/denom
                x[i+1]-=w[i+1]*error/denom
    errors=[abs(x[i+1]-x[i]-r) for i,r in enumerate(rest)]
    return {'positions':rounded(x),'max_residual':round(max(errors,default=0),6)}


def fixed_clock(d):
    """Leave backlog intact. Expose interpolation only while a full tick is not pending."""
    step,cap=d['tick_ms'],d['cap']
    if step<=0 or cap<1 or any(ms<0 for ms in d['frames_ms']):
        raise ValueError('invalid clock configuration')
    debt=0; ticks=[]
    for elapsed in d['frames_ms']:
        debt+=elapsed
        n=min(cap,debt//step)
        debt-=step*n; ticks.append(n)
    return {'ticks':ticks,'backlog_ms':debt,'alpha':round(debt/step,6) if debt<step else None}


def job_waves(d):
    """Preserve declaration order for RAW, WAR and WAW hazards only."""
    jobs=d['jobs']; levels=[]
    for idx,current in enumerate(jobs):
        need=[]
        cr,cw=set(current['r']),set(current['w'])
        for j,earlier in enumerate(jobs[:idx]):
            er,ew=set(earlier['r']),set(earlier['w'])
            if ew & (cr|cw) or er & cw: need.append(levels[j]+1)
        levels.append(max(need,default=0))
    waves=[[] for _ in range(1+max(levels,default=-1))]
    for level,job in zip(levels,jobs): waves[level].append(job['id'])
    return {'waves':waves,'critical_phases':len(waves)}


def reload_scene(d):
    """Two-phase resource resolution for a live scene. Each instance holds one handle."""
    old=d['old']; candidate=d['candidate']; table=set(d['catalog'])
    if any(x not in table for x in old): raise ValueError('initial scene must be valid')
    version=candidate.get('version')
    rows=candidate.get('nodes')
    ok=isinstance(rows,list) and type(version) is int and version in (1,2) and all(isinstance(row,dict) for row in rows)
    ids=[row.get('sprite' if version==1 else 'asset') for row in rows] if ok else []
    ok=ok and all(isinstance(item,str) and item in table for item in ids)
    ids=ids if ok else old
    before,after=Counter(old),Counter(ids)
    return {'committed':ok,'live':sorted(after.elements()),'loaded':sorted(after.keys()-before.keys()),
            'released':sorted(before.keys()-after.keys())}


def raster_attribute(d):
    """Triangle coverage and perspective-correct scalar interpolation at one screen sample."""
    a,b,c=d['xy']; p=d['sample']
    def edge(u,v,z): return (v[0]-u[0])*(z[1]-u[1])-(v[1]-u[1])*(z[0]-u[0])
    area=edge(a,b,c)
    if area==0: return {'state':'degenerate','attribute':None}
    weights=[edge(b,c,p)/area,edge(c,a,p)/area,edge(a,b,p)/area]
    if min(weights)<0: return {'state':'outside','attribute':None}
    if any(w<=0 for w in d['w']): raise ValueError('clip first; input w must be positive')
    inv=[s/w for s,w in zip(weights,d['w'])]
    value=sum(q*v for q,v in zip(inv,d['attribute']))/sum(inv)
    return {'state':'covered','attribute':round(value,6)}


def diffuse_sample(d):
    """Linear radiance for a point light over Lambertian material, followed by display encoding."""
    r,albedo=d['distance'],d['albedo']
    if r<=0 or not 0<=albedo<=1 or d['intensity']<0 or not -1<=d['cosine']<=1:
        raise ValueError('invalid shading inputs')
    visible=not d['blocked']
    radiance=(albedo/pi)*d['intensity']*max(0,d['cosine'])/r**2 if visible else 0
    mapped=radiance/(1+radiance)
    srgb=12.92*mapped if mapped<=0.0031308 else 1.055*mapped**(1/2.4)-0.055
    return {'linear':round(radiance,6),'display_byte':round(255*srgb)}


def lod_budget(d):
    """Sphere versus four side planes of a square 90° frustum, near plane, simplified pixel-error LOD."""
    draws=triangles=culled=0; choices={}
    for thing in d['objects']:
        x,y,z,r=thing['sphere']
        if r<0 or z<=0: raise ValueError('model assumes nonnegative radius and center in front of eye')
        if z+r<d['near'] or z-abs(x)<-sqrt(2)*r or z-abs(y)<-sqrt(2)*r:
            culled+=1; continue
        error=thing['error']*d['focal_px']/z
        high=error>d['upper'] or (error>=d['lower'] and thing['previous']=='high')
        choices[thing['id']]='high' if high else 'low'
        draws+=1; triangles+=thing['tri_high'] if high else thing['tri_low']
    return {'levels':choices,'draws':draws,'triangles':triangles,'culled':culled}


EXPERIMENTS={'U05.01':camera_sample,'U05.02':bezier_sample,'U05.03':wind_ensemble,
             'U06.01':contact_impulse,'U06.02':sweep,'U06.03':constraint_chain,
             'U07.01':fixed_clock,'U07.02':job_waves,'U07.03':reload_scene,
             'U08.01':raster_attribute,'U08.02':diffuse_sample,'U08.03':lod_budget}
