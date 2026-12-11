# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Referenced profile controls and stage-specific native witnesses."""
import ast
from math import atan2, cos, dist, exp, hypot, pi, sin, sqrt
from pathlib import Path
HERE=Path(__file__).resolve().parent
W62=HERE.parents[1]/"anatomy-wave62"

# Approximate visual-reference windows in postovulatory days, used as a chronological proxy for PF.
# Sourced to the UNSW Carnegie reference table. The labels describe morphology, independent of age.
CS=(
    (0,1,"Single-cell fertilized conceptus"),(2,3,"Cleavage and compact morula"),
    (4,5,"Free blastocyst with inner cell mass"),(5,6,"Apposition and beginning attachment"),
    (7,12,"Implantation and bilaminar disc"),(13,15,"Primitive streak and extraembryonic mesoderm"),
    (15,17,"Trilaminar disc with notochordal process"),(17,19,"Primitive pit and axial process"),
    (19,21,"Neural folds, head fold and first paired somites"),(22,23,"Beginning neural fusion and ventral cardiac prominence"),
    (23,26,"Rostral neuropore closure and curved embryo"),(26,30,"Caudal neuropore closure and paired somites"),
    (28,32,"Pharyngeal relief and emerging limb buds"),(31,35,"Optic cup and upper/lower limb buds"),
    (35,38,"Hand plate and nasal pit"),(37,42,"Foot plate and early auricular formations"),
    (42,44,"Hand digital rays"),(44,48,"Regional cartilage and toe-ray development"),
    (48,51,"Trunk straightening and developing knee interzone"),(51,53,"Upper limb elbow flexion"),
    (53,54,"Repositioned hands and feet"),(54,56,"Eyelid and external auricular form"),
    (56,60,"Rounded head, distinct limbs and a regressed external tail"),
)
GEST_FL=dict(zip(range(14,41),(
    13.11,16.33,19.47,22.54,25.53,28.45,31.29,34.06,36.74,39.36,41.89,44.35,46.74,
    49.05,51.28,53.43,55.51,57.52,59.45,61.30,63.07,64.77,66.40,67.95,69.42,70.81,72.13,
)))
MEASUREMENT_BOUNDS={
    14:(97.9,80.6,.060,.034,.86,1.21,.72,.0065),
    24:(219.1,191.2,.131,.064,.91,1.24,.78,.0110),
    38:(328.1,331.6,.224,.097,.95,1.20,.87,.0130),
    40:(333.9,349.8,.234,.099,.95,1.20,.87,.0130),
}

def clone_profiles(path,consts,functions,add_values=None):
    code=path.read_text(encoding="utf-8")
    module=ast.parse(code)
    keep=[]
    for node in module.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in consts for t in node.targets):
            keep.append(node)
        elif isinstance(node,ast.FunctionDef) and node.name in functions:
            keep.append(node)
    env={"cos":cos,"sin":sin,"pi":pi,"sqrt":sqrt,"dist":dist,"exp":exp,"hypot":hypot,"atan2":atan2}
    env.update(add_values or {})
    exec(compile(ast.Module(keep,type_ignores=[]),str(path),"exec"),env)
    return env

EMBRYO_PROFILES=clone_profiles(W62/"embryo-cs14-cs23-r2"/"author.py",{"SCALE","STAGES","BODY"},
    {"scaled_ring","angle_dist","pulse","frame","sagittal_loft","body_rings"})
FETAL_PROFILES=clone_profiles(W62/"dev-growth-allometry-r1"/"author.py",{"N","TRUNK","HEAD"},
    {"ellipse_radii","outline","radii","ring","stage_rings"},
    {"TETRA_RUN":False})

def early_crl(week):
    days=week*7
    return -50.6562+.815118*days+.00535302*days**2

def fetal_parameters(week):
    keys=list(MEASUREMENT_BOUNDS)
    for left,right in zip(keys,keys[1:]):
        if left<=week<=right:
            t=(week-left)/(right-left)
            return tuple(a+(b-a)*t for a,b in zip(MEASUREMENT_BOUNDS[left],MEASUREMENT_BOUNDS[right]))
    raise ValueError(week)

def stage_body(week):
    if week<14:
        source_stage=min(23,20+(week-9))
        sections=EMBRYO_PROFILES["body_rings"](source_stage)
        y=list(p[1] for ring in sections for p in ring)
        scale=.001*early_crl(week)/(max(y)-min(y))
        return [[(x*scale,(y-minimum)*scale,z*scale) for x,y,z in ring] for ring in sections for minimum in [min(y)]]
    env=FETAL_PROFILES
    env["STAGES"]={week:fetal_parameters(week)}
    return env["stage_rings"](week)[0]

def femur_profiles(week):
    length=GEST_FL[week]/1000
    r=.077*length
    return [[(r*k*cos(a),length*t,r*k*sin(a)) for a in (i*2*pi/32 for i in range(32))]
            for t,k in ((0,.72),(.045,1.29),(.13,1.14),(.28,.93),(.48,.81),
                        (.65,.89),(.81,1.05),(.92,1.28),(.975,1.09),(1,.72))]

def early_section_shape(stage,t):
    p=(stage-7)/6
    ellipse=sqrt(max(.007,1-t*t))
    growth=(.07+.94*p)
    width=(1.25+4.4*growth)*ellipse*(1+.27*exp(-((t-.48)/.31)**2))
    zc=(p**1.8)*(3.4*t*t-1.0*t)
    depth=(.52+3.4*growth)*ellipse*(1+.32*exp(-((t-.44)/.30)**2))
    return width,zc,depth

def early_body(stage):
    p=(stage-7)/6
    length=5.7+13.3*p
    pairs=(0,0,2,8,16,25,30)[stage-7]
    rings=[]
    for j in range(69):
        t=-.989+1.978*j/68
        width,zc,depth=early_section_shape(stage,t)
        points=[]
        for i in range(56):
            a=2*pi*i/56
            x=cos(a)*width
            s=sin(a)
            dorsal=max(0,-s)
            para=exp(-((abs(cos(a))-.50)/.18)**2)
            periodic=max(0,cos(pi*pairs*(t+.85)/.95))**2 if -.86<t<.24 and pairs else 0
            somites=(.13+.62*p)*periodic*dorsal*para
            fold=(.35+.6*p)*dorsal**4*para*exp(-((t-.35)/.52)**2)
            groove=(1-p)*.65*dorsal**12*exp(-((t-.1)/.65)**2)
            node=.25*(1-p)*exp(-((t+.34)/.22)**2)*dorsal**18
            heart=(p**2)*1.4*max(0,s)**7*exp(-((t-.19)/.30)**2)
            limb=max(0,p-.80)*4*abs(cos(a))**10*(exp(-((t-.10)/.12)**2)+exp(-((t+.42)/.12)**2))
            points.append(((x+limb*cos(a))*.001,length*t*.001,
                           (zc+s*depth-somites-fold+groove-node+heart)*.001))
        rings.append(points)
    return rings

def axial_neural():
    # Continuous trunk canal below paired paraxial ridges in the enlarged CS12 witness.
    stations=(-.49,-.38,-.27,-.15,-.05,.08,.19,.30,.43,.49)
    length=5.7+13.3*5/6
    output=[]
    for i,t in enumerate(stations):
        width,center,radius=early_section_shape(12,t)
        fall=.34 if i in (0,len(stations)-1) else .78 if i in (1,len(stations)-2) else 1
        zc=center-.56*radius
        output.append([(fall*.92*cos(a)*.001,length*t*.001,(zc+fall*.72*sin(a))*.001)
                       for a in (j*2*pi/36 for j in range(36))])
    return output

def primitive_vertebral_witness():
    # Developmental reference for centrum and bilateral neural-arch cartilage before coalescence.
    result={}
    for i,y in enumerate((-9,-4.5,0,4.5,9)):
        for name,x,z,rx,rz in (("centrum",0,1.4,2.7,1.8),
                               ("left-neural-arch",2.8,-1.45,1.31,1.05),
                               ("right-neural-arch",-2.8,-1.45,1.31,1.05)):
            result[f"{name.replace('-','_')}_{i}"]=[
                [((x+k*rx*cos(a))*.001,(y+t)*.001,(z+k*rz*sin(a))*.001)
                 for a in (j*2*pi/36 for j in range(36))]
                for t,k in ((-1.8,.53),(-1.45,.84),(-.55,1),(.52,1),(1.47,.84),(1.8,.51))]
    return result
