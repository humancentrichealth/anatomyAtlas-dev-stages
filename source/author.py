# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Wave 67 chronological reference. Adapted from the verified Wave 62 embryonic author and Wave 66 packaging."""
from collections import defaultdict, deque, Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import atan2, cos, exp, hypot, pi, sin, sqrt
from pathlib import Path
from struct import unpack_from
from time import sleep
import ast
import io
import json
import os
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
SYNTH=Path(r"C:\github\synth\target-prod\debug\synth.exe")
SYNTH_SHA="8f482ddbda9bf10644d927b88e6f6a25159f6f4ace2f8bcd087a06382a177e04"
ASSET_IRI="urn:qualia:anatomy:medical-atlas:development:stages:human-carnegie-cs01-cs23-and-fetal-ga09-ga40-chronological-morphometric-reference-series-skl2:r2"
SLUG=ASSET_IRI.split(":")[-2]
JOB="DEV-STAGES"
PRODUCER="w67-p6-dev-stages-chronology"
RUN=os.environ.get("CHRONOLOGY_CANDIDATE","canonical")
RIGHTS="Copyright (c) 2026 Timothy Charles Holborn"
LICENSE="CC BY-NC-ND 4.0"
LICENSE_IRI="https://creativecommons.org/licenses/by-nc-nd/4.0/"
HEADER=f"# {RIGHTS}\n# {LICENSE} {LICENSE_IRI}\n"
NS="https://schema.qualiadb.org/medical-atlas#"
VAULT_FMA=Path("C:/github/ontology/biomedical/FMA/fma.q42")
VAULT_UBERON=Path("C:/github/ontology/biomedical/uberon/uberon.q42")
PRODUCTION=HERE.parents[1]
W62=PRODUCTION/"anatomy-wave62"
W66=PRODUCTION/"anatomy-wave66"
EMBRYO=W62/"embryo-cs14-cs23-r2"/"canonical"
EARLY=W66/"embryo-cs01-cs06-r2"/"canonical"
FETAL=W62/"fetal-early-organs-r2"/"canonical"
GROWTH=W62/"dev-growth-allometry-r1"/"canonical"
REFERENCE_AUTHOR=EMBRYO.parent/"author.py"
REFERENCE_SOURCE=EMBRYO/"export/authoring/repair-neural56-lateral-refine.vibe"
FRAGMENTS=("developmental-neural-axis-reference-lumen","developmental-visceral-coelomic-reference-lumen")
CAVITIES=[ASSET_IRI+"#"+v for v in FRAGMENTS]
WALL=ASSET_IRI+"#cs23-reference-envelope"
SOMITE_WALL=ASSET_IRI+"#cs12-paraxial-segmentation-tissue"
STAGE_SAG="midsagittal-crown-rump-chronology"
STAGE_COR="coronal-coelomic-partition"
STAGE_AX="axial-somite-to-vertebral-scale"
COEL_CORONAL=(0,0,1,.00190)
OBLIQUE=(0,sin(pi/9),cos(pi/9),-.00174)
AXIAL=(0,1,0,-.00015)
EARLY_LOFT_SOURCE=W62/"embryo-cs14-cs23-r2"/"author.py"
FETAL_LOFT_SOURCE=W62/"dev-growth-allometry-r1"/"author.py"
PF_PRIMARY="https://pubmed.ncbi.nlm.nih.gov/20185898/"
PF_WINDOWS_SOURCE="https://embryology.med.unsw.edu.au/embryology/index.php?title=Carnegie_stage_table"
GA_CRL_SOURCE="https://ora.ox.ac.uk/bookmarks/uuid%3A3ea7bbc1-2487-43b0-9694-144c493d05d7"
GA_FL_SOURCE="https://intergrowth21.ndog.ox.ac.uk/fetal/Content/PDF/Fetal/INTERGROWTH-21st_Femur_Length_Standards.pdf"
GA_GROWTH_STUDY="https://pubmed.ncbi.nlm.nih.gov/25209488/"
REFERENCES=(
    (VAULT_FMA,"http://purl.org/sig/ont/fma/fma63919","Fetus"),
    (VAULT_FMA,"http://purl.org/sig/ont/fma/fma7565","Thoracic cavity"),
    (VAULT_UBERON,"http://purl.obolibrary.org/obo/UBERON_0002224","thoracic cavity"),
    (VAULT_UBERON,"http://purl.obolibrary.org/obo/UBERON_0013411","cranial cavity"),
)
def heartbeat():
    folder = HERE / RUN
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"heartbeat.txt").write_text(HEADER+datetime.now(timezone.utc).isoformat()+"\n",encoding="utf-8")

def package_dir():
    return HERE/RUN

def assemble_vibe(name, keys):
    parts = ",".join(f'{{key: "{key}", mesh: {key}}}' for key in keys)
    return f'let {name} = capability.invoke("hypermedia.manifold.sweep_assembly_profile", {{title: "{name}", parts: [{parts}]}});'

def compile_mesh(variable, mesh, entity):
    return f'let {variable} = capability.invoke("hypermedia.manifold.compile_10d", {{mesh: {mesh}, entity_iri: "{ASSET_IRI}#{entity}"}});'

def file_bank(rows, entries):
    return "\n".join(rows) + "\nlet mut asset = {files: [\n" + ",\n".join(
        f'{{key: "{key}", resource: {handle}}}' for key,handle in entries.items()
    ) + "\n]};\n"

def preflight(vibe):
    forbidden = r'seal_leaf_assembly_10d|compile_vertebrate_anatomy_10d|import_mesh|fovea_cutter|op\s*:\s*"union"|scale\s*:\s*\[\s*-1'
    if re.search(forbidden,vibe) or re.search(r'anatomy-wave67-[^/"]*\.q42',vibe):
        raise ValueError("Generated Vibe failed native operation and locality preflight")

def run_native_source(folder,vibe):
    write_text(folder/"source.vibe",vibe)
    preflight((folder/"source.vibe").read_text(encoding="utf-8"))
    hmc = folder/"source-leaf.hmc"
    if not hmc.exists():
        native(folder,["produce","--profile","files","--quality-profile","production16",
            "--source",folder/"source.vibe","--out",hmc,"--export-dir",folder/"export"],
            folder/"produce.log")
    return folder/"export"

def sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()

def pin(path, expected=None):
    actual = sha(path)
    if expected and actual != expected:
        raise SystemExit(f"digest mismatch {path}\n expected {expected}\n actual   {actual}")
    return {"path": Path(path).as_posix(), "sha256": actual, "bytes": Path(path).stat().st_size}

def write_text(path, text, overwrite=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        prior = path.read_text(encoding="utf-8")
        if prior != text and not overwrite:
            raise SystemExit(f"refusing to overwrite differing {path}")
        if prior == text:
            return pin(path)
    path.write_text(text, encoding="utf-8", newline="\n")
    return pin(path)

def write_json(path, doc, overwrite=False):
    return write_text(path, json.dumps(doc, indent=2, ensure_ascii=False) + "\n", overwrite=overwrite)

def fmt(value):
    text = f"{value:.9f}".rstrip("0").rstrip(".")
    if text == "-0":
        return "0"
    return text

def vibe_sections(rings):
    rows = []
    for ring_pts in rings:
        body = ",".join("[" + ",".join(fmt(axis) for axis in point) + "]" for point in ring_pts)
        rows.append("[" + body + "]")
    return ",\n".join(rows)

def loft_invoke(name, sections, interpolation="cubic"):
    return f"""let {name} = capability.invoke("hypermedia.manifold.loft", {{
    sections: [
{sections}
    ],
    interpolation: "{interpolation}",
    samples: 2,
    caps: true
}});"""

def identity_from_10d(path):
    data = Path(path).read_bytes()
    if data[:6] != b"10d\0\2\0":
        raise SystemExit(f"not a v2 10d: {path}")
    table, count = unpack_from("<II", data, 56)
    sections = {}
    for j in range(count):
        row = table + 24 * j
        kind = data[row]
        offset, size = unpack_from("<II", data, row + 4)
        sections[kind] = data[offset : offset + size]
    mid = sections.get(15, b"")
    fields = {}
    for j in range(112, len(mid), 48):
        kind = unpack_from("<H", mid, j + 8)[0]
        section = unpack_from("<I", mid, j + 20)[0]
        offset, size = unpack_from("<QQ", mid, j + 28)
        fields.setdefault(kind, []).append(sections.get(section, b"")[offset : offset + size])
    holo = fields.get(0x306, [b""])[0]
    sdfb = fields.get(0x307, [b""])[0]
    cbld = fields.get(0x305, [b""])[0]
    mesh = sections.get(1, b"")
    mesh_vertices = unpack_from("<I", mesh, 4)[0] if len(mesh) >= 12 else 0
    mesh_triangles = unpack_from("<I", mesh, 8)[0] if len(mesh) >= 12 else 0
    blob = data
    return {
        "sha256": sha256(data).hexdigest(),
        "archetype_entity_id": mid[16:32].hex() if len(mid) >= 32 else None,
        "bytes": len(data),
        "typed": {f"0x{kind:03x}": len(payloads) for kind, payloads in sorted(fields.items())},
        "section_types": {f"0x{kind:02x}": len(payload) for kind, payload in sorted(sections.items())},
        "has_sdfb": 0x307 in fields or 24 in sections,
        "has_holo": 0x306 in fields and holo[:4] == b"HOLO",
        "has_cbld": 0x305 in fields,
        "has_aref": 0x301 in fields,
        "has_iovr": 0x302 in fields,
        "has_inst": 0x303 in fields,
        "has_skl2": 0x10 in sections,
        "holo_magic": holo[:4].decode("ascii", errors="replace") if holo else None,
        "sdfb_magic": sdfb[:4].decode("ascii", errors="replace") if sdfb else (
            sections.get(24, b"")[:4].decode("ascii", errors="replace") if 24 in sections else None
        ),
        "cbld_magic": cbld[:4].decode("ascii", errors="replace") if cbld else None,
        "inline_mesh": 1 in sections,
        "mesh_vertex_count": mesh_vertices,
        "mesh_triangle_count": mesh_triangles,
    }

def gpu_busy(text):
    lowered = (text or "").lower()
    return any(
        token in lowered
        for token in (
            "gpu busy",
            "gpu is busy",
            "device busy",
            "resource busy",
            "slot busy",
            "in use by another",
            "vk_error_device_lost",
            "vk_not_ready",
            "failed to create device",
            "queue is busy",
        )
    )

def native(cwd, args, log=None, timeout=3600, check=True, gpu=False):
    heartbeat()
    if sha(SYNTH) != SYNTH_SHA:
        raise SystemExit("synth.exe digest is not 0.0.41.21")
    env = os.environ.copy()
    env["SYNTH_INPUT_ROOT"] = r"C:\github"
    env["SYNTH_OUTPUT_ROOT"] = str(HERE)
    command = [str(SYNTH), *map(str, args)]
    delays = (0, 12, 30) if gpu else (0,)
    last = None
    for attempt, delay in enumerate(delays):
        heartbeat()
        if delay:
            sleep(delay)
        if log is None:
            result = subprocess.run(
                command, cwd=cwd, env=env, timeout=timeout, capture_output=True, encoding="utf-8"
            )
            text = (result.stdout or "") + "\n" + (result.stderr or "")
        else:
            log.parent.mkdir(parents=True, exist_ok=True)
            mode = "wb" if attempt == 0 else "ab"
            with log.open(mode) as handle:
                if attempt:
                    handle.write(f"\n--- GPU retry after {delay}s ---\n".encode("utf-8"))
                result = subprocess.run(
                    command, cwd=cwd, env=env, timeout=timeout, stdout=handle, stderr=subprocess.STDOUT
                )
            text = log.read_text(encoding="utf-8", errors="replace") if result.returncode else ""
        last = result
        if result.returncode == 0:
            return result
        if not gpu or not gpu_busy(text) or attempt == len(delays) - 1:
            if check:
                raise subprocess.CalledProcessError(result.returncode, command, output=text)
            return result
    return last

def read_label(vault, iri, label):
    query = ("SELECT ?p ?label WHERE { "
             f"<{iri}> ?p ?label }}")
    result = native(HERE,["sparql","--vault",vault,"--query",query,"--format","json","--limit",180])
    bindings = json.loads(result.stdout).get("bindings",[])
    labels = [str(row["?label"]).removesuffix("@en") for row in bindings
              if str(row.get("?p","")).endswith(("#label","preferred_name","hasExactSynonym"))]
    if label.casefold() not in {x.casefold() for x in labels}:
        raise ValueError(f"Missing {label} at {iri}: {labels}")
    return {"vault":pin(vault),"iri":iri,"requiredLabel":label,"returnedLabels":labels}

def rdf_header():
    return HEADER + f"""@prefix a: <{NS}> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix fma: <http://purl.org/sig/ont/fma/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
"""

def sparql_read(folder,vault,query):
    native_result = native(folder,["sparql","--vault",vault,"--query",query,"--format","json","--limit",1000])
    result = json.loads(native_result.stdout)
    return result.get("bindings",[])

def read_cbor(stream):
    # QBDL v1 writes a definite-length CBOR footer.
    def take(count):
        data = stream.read(count)
        if len(data) != count:
            raise ValueError("Truncated CBOR footer")
        return data

    header = take(1)[0]
    kind, extra = divmod(header, 32)
    if extra >= 28:
        raise ValueError("Unsupported CBOR header")
    value = extra if extra < 24 else int.from_bytes(take(1 << (extra - 24)), "big")
    if kind == 0:
        return value
    if kind == 1:
        return -1 - value
    if kind == 2:
        return take(value)
    if kind == 3:
        return take(value).decode("utf-8")
    if kind == 4:
        return [read_cbor(stream) for _ in range(value)]
    if kind == 5:
        return {read_cbor(stream): read_cbor(stream) for _ in range(value)}
    if kind == 7 and extra in (20, 21, 22):
        return {20: False, 21: True, 22: None}[extra]
    raise ValueError("Unsupported CBOR type in package index")

def verify_hmc_members(bundle, export, names):
    """Verify native bundle contents against their indexed and exported bytes."""
    verified = {}
    with bundle.open("rb") as stream:
        header = stream.read(64)
        version, flags, count, start, size, total = unpack_from("<HHIQQQ", header, 4)
        if header[:4] != b"QBDL" or version != 1 or total != bundle.stat().st_size or start+size != total:
            raise RuntimeError(f"Invalid QBDL bundle structure: {bundle}")
        stream.seek(start)
        index = io.BytesIO(stream.read(size))
        rows = read_cbor(index)
        entries = {row["key"]:row for row in rows}
        if count != len(entries) or index.tell() != size:
            raise RuntimeError(f"Invalid QBDL member index: {bundle}")
        for name in names:
            key = "outputs/" + name
            row = entries[key]
            offset,length = row["offset"],row["length"]
            if offset < 64 or offset%(4096 if flags & 1 else 64) or offset+length > start:
                raise RuntimeError(f"Invalid QBDL member extent: {key}")
            stream.seek(offset)
            data = stream.read(length)
            digest = sha256(data).hexdigest()
            if digest != bytes(row["sha256"]).hex() or digest != sha(export/name):
                raise RuntimeError(f"QBDL member digest mismatch: {key}")
            verified[key] = digest
    return verified

def mesh_sections(path):
    """Read canonical quantized vertices and the native index buffer."""
    data = path.read_bytes()
    table, count = unpack_from("<II",data,56)
    start, length = next(
        unpack_from("<II", data, table+24*i+4) for i in range(count)
        if data[table+24*i] == 1
    )
    mesh = data[start:start+length]
    flags, verts, tris = unpack_from("<H2xII",mesh,0)
    positions = [unpack_from("<3H",mesh,40+6*i) for i in range(verts)]
    face_format = "<3H" if flags & 1 else "<3I"
    width = 6 if flags & 1 else 12
    faces = [unpack_from(face_format,mesh,40+6*verts+width*j) for j in range(tris)]
    mins = unpack_from("<3f",mesh,12)
    maxs = unpack_from("<3f",mesh,24)
    return positions, faces, mins, maxs

def reopen_overlay():
    heartbeat()
    folder = package_dir()
    hmc = folder / f"{SLUG}.hmc"
    strict = folder / "strict" / f"{SLUG}.hmc"
    export = folder / "strict" / "export"
    present = folder / "strict" / f"{SLUG}.html"
    strict.parent.mkdir(exist_ok=True)
    if not strict.exists():
        if export.exists() or present.exists():
            raise SystemExit(f"create-only refuse {strict} or {export} or {present}")
        native(
            folder,
            ["produce", "--reopen", hmc, "--out", strict, "--export-dir", export, "--present", present],
            folder / f"{RUN}-reopen.log",
            timeout=1800,
            gpu=True,
        )
    return sha(hmc) == sha(strict), strict

def preview_overlay():
    heartbeat()
    folder = package_dir()
    out = folder / "preview"
    leaf = folder / "export" / f"{SLUG}.10d"
    if out.exists():
        return out
    native(
        folder,
        [
            "preview",
            "--asset",
            leaf,
            "--out",
            out,
            "--hmc",
            folder / f"{SLUG}.hmc",
            "--asset-key",
            f"outputs/{SLUG}.10d",
        ],
        folder / f"{RUN}-preview.log",
        timeout=900,
        gpu=True,
    )
    return out

def verify_overlay():
    folder = package_dir()
    log = folder / f"{RUN}-verify.log"
    native(folder, ["verify-outputs", folder / "export"], log, timeout=180, check=False)
    return log

def validate_overlay(leaf):
    folder=package_dir()
    _,_,lower,upper=mesh_sections(leaf)
    extent=upper[1]-lower[1]
    data,shapes=folder/"element.n3",folder/"element.shacl.ttl"
    manifest=folder/"manifest.q42.yaml"
    strata=dict(re.findall(r"^  (L[0-6]): (.+)$",manifest.read_text(encoding="utf-8"),re.M))
    leaf_ref={"source_id":ASSET_IRI,"kind":"q42_assertion"}
    rig=section_bytes(leaf,0x10)
    joints=unpack_from("<H",rig,8)[0]
    def unknown(name,reason,unit):
        return {"name":name,"value":{"status":"unknown","reason":reason},
                "qudt_unit":f"http://qudt.org/vocab/unit/{unit}","claim_basis":"Unknown"}
    fields=[
        {"name":"height_or_length_m","value":extent,"qudt_unit":"http://qudt.org/vocab/unit/M",
         "claim_basis":"Derived","references":[leaf_ref]},
        unknown("body_mass_kg","No donor mass is attributed to the illustrative composite.","KiloGM"),
        unknown("cortical_bmd_g_cm3","No embryonic or fetal bone density is assigned.","GM-PER-CentiM3"),
        {"name":"kinematic_solver_regime","value":{"encoded":0,"joints":joints},
         "claim_basis":"Derived","references":[leaf_ref]},
        {"name":"joint_swing_twist_limits","value":{"depotRegistrationLimitsRad":list(unpack_from("<4f",rig,32+64+16)),
         "scope":"Static modeled registration and teaching limits"},"qudt_unit":"http://qudt.org/vocab/unit/RAD",
         "claim_basis":"ModelAssumption","references":[leaf_ref]},
        {"name":"musculotendon_actuation_pathways","value":{"status":"inapplicable","reason":"Temporal registration and visual pose demonstration.",
         "encodedPathways":unpack_from("<H",rig,14)[0]},"claim_basis":"Described","references":[leaf_ref]},
        {"name":"multiscale_strata_l0_l6","value":strata,"claim_basis":"Derived","references":[leaf_ref]},
    ]
    ledger=folder/"model-parameter-ledger.json"
    write_json(ledger,{"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
                       "subjectClass":"HumanAnatomy","heightScope":"Measured native superior–inferior composite extent",
                       "bindings":[pin(p) for p in (leaf,data,shapes,manifest)],"fields":fields})
    arguments={"subject_class":"HumanAnatomy","asset_10d_path":str(leaf),"fields":fields,
               "data_ttl":data.read_text(encoding="utf-8"),"shapes_ttl":shapes.read_text(encoding="utf-8")}
    messages=[
        {"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"developmental-chronology-author","version":"1"}}},
        {"jsonrpc":"2.0","method":"notifications/initialized"},
        {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"synth_validate_model","arguments":arguments}},
    ]
    pin(SYNTH,SYNTH_SHA)
    env=dict(os.environ,SYNTH_INPUT_ROOT=r"C:\github",SYNTH_OUTPUT_ROOT=str(HERE))
    result=subprocess.run([str(SYNTH),"mcp"],cwd=HERE,env=env,input="\n".join(map(json.dumps,messages))+"\n",
                          capture_output=True,encoding="utf-8",timeout=180,check=True)
    row=next(item for line in result.stdout.splitlines() if line.startswith("{")
             if (item:=json.loads(line)).get("id")==2)
    response=row["result"]
    content=response.get("structuredContent") or json.loads(response["content"][0]["text"])
    receipt=folder/"native-model-validation.json"
    write_json(receipt,{"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
                        "parameterLedger":pin(ledger),"nativeValidation":content})
    assert content["status"]=="pass" and content["populated_required"]==7 and content["shacl_extension_validation"]["conforms"],content["qudt_and_citation_violations"]
    return receipt

def mesh_surface(path):
    quantized,faces,lo,hi = mesh_sections(path)
    points = [tuple(a+(b-a)*q/65535 for q,a,b in zip(p,lo,hi)) for p in quantized]
    return [tuple(points[i] for i in tri) for tri in faces]

def topology_probe(path, expected_negative=0, expected_positive=1):
    vertices,faces,lo,hi = mesh_sections(path)
    counts = Counter()
    signs = Counter()
    adjacent = defaultdict(set)
    degenerate = 0
    for f in faces:
        triangle = [vertices[i] for i in f]
        if len(set(triangle))<3:
            degenerate += 1
            continue
        for a,b in zip(triangle,triangle[1:]+triangle[:1]):
            edge = tuple(sorted((a,b)))
            counts[edge] += 1
            signs[edge] += 1 if a<b else -1
            adjacent[a].add(b)
            adjacent[b].add(a)
    unseen = set(adjacent)
    components = []
    lookup = {}
    while unseen:
        root = unseen.pop()
        stack = [root]
        component = [root]
        index = len(components)
        lookup[root] = index
        while stack:
            point=stack.pop()
            fresh = adjacent[point]&unseen
            stack.extend(fresh)
            component.extend(fresh)
            lookup.update((p,index) for p in fresh)
            unseen.difference_update(fresh)
        bounds = [[lo[a]+(hi[a]-lo[a])*func(q[a] for q in component)/65535 for a in range(3)]
                  for func in (min,max)]
        components.append({"vertices":len(component),"boundsM":bounds,"signedVolumeMm3":0.0,
                           "openEdges":0,"nonmanifoldEdges":0,"windingDefects":0})
    for (a,b),count in counts.items():
        comp = components[lookup[a]]
        comp["openEdges"] += count==1
        comp["nonmanifoldEdges"] += count>2
        comp["windingDefects"] += signs[(a,b)]!=0
    for a,b,c in mesh_surface(path):
        q = tuple(round((v-u)*65535/(w-u)) for v,u,w in zip(a,lo,hi))
        cross = (b[1]*c[2]-b[2]*c[1], b[2]*c[0]-b[0]*c[2], b[0]*c[1]-b[1]*c[0])
        components[lookup[q]]["signedVolumeMm3"] += 1e9*sum(x*y for x,y in zip(a,cross))/6
    negative = sum(c["signedVolumeMm3"]<0 for c in components)
    strict = len(components)==expected_positive+expected_negative and negative==expected_negative and degenerate==0 and all(
        not(c["openEdges"] or c["nonmanifoldEdges"] or c["windingDefects"]) for c in components)
    return {"triangles":len(faces),"degenerateTriangles":degenerate,"components":components,
            "negativeComponents":negative,"pass":strict}

def section_bytes(path, want):
    data = path.read_bytes()
    table,count = unpack_from("<II",data,56)
    for i in range(count):
        row = table+24*i
        if data[row]==want:
            pos,size=unpack_from("<II",data,row+4)
            return data[pos:pos+size]
    raise ValueError(f"Missing 10D section {want}")

def licensed(**payload):
    return {"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,**payload}

def signed_grid(path):
    raw = path.read_bytes()
    version,encoding,count = unpack_from("<HBxI",raw,4)
    assert raw[:4]==b"SDFB" and version in (2,3) and encoding==1
    origin=unpack_from("<3f",raw,12)
    coarse=unpack_from("<3f",raw,24)
    scale=unpack_from("<f",raw,36)[0]
    coarse_size=tuple(n*8 for n in unpack_from("<3I",raw,40))
    records=defaultdict(dict)
    stride=(len(raw)-64)//count
    for i in range(count):
        start=64+i*stride
        x,y,z,level=unpack_from("<IIIB",raw,start)
        records[level].update({(x*8+j%8,y*8+j//8%8,z*8+j//64):value*scale
                               for j,value in enumerate(unpack_from("<512h",raw,start+64))})
    top=max(records)
    factor=2**top
    spacing=tuple(v/factor for v in coarse)
    dimensions=tuple((n-1)*factor+1 for n in coarse_size)
    @lru_cache(maxsize=65536)
    def distance(cell,level=top):
        exact=records[level].get(cell)
        if exact is not None:
            return exact
        if level==0:
            return 32767*scale
        weights=[((p//2,1),) if p%2==0 else ((p//2,.5),(p//2+1,.5)) for p in cell]
        return sum(wx*wy*wz*distance((x,y,z),level-1) for (x,wx),(y,wy),(z,wz) in product(*weights))
    return origin,spacing,dimensions,top,distance

def field_link(path,center,excision=False):
    origin,spacing,dimensions,top,distance=signed_grid(path)
    seed=tuple(round((p-o)/d) for p,o,d in zip(center,origin,spacing))
    sample=distance(seed)
    result={"field":pin(path),"fieldRefinementLevel":top,"gridSpacingM":spacing,"gridDimensions":dimensions,
            "nearestVoxel":seed,"nearestVoxelCenterM":[o+d*s for o,d,s in zip(origin,spacing,seed)],"signedDistanceM":sample}
    if not excision:
        assert sample<0,result
        return result
    assert sample>0,result
    neighbors=tuple(d for mask in product((0,1),repeat=3) if any(mask) for d in (mask,tuple(-v for v in mask)))
    visited={seed}
    queue=deque([seed])
    boundary=[]
    while queue:
        cell=queue.popleft()
        if any(i<=0 or i>=n-1 for i,n in zip(cell,dimensions)):
            boundary.append(cell)
            break
        for offset in neighbors:
            p=tuple(a+b for a,b in zip(cell,offset))
            if p not in visited and distance(p)>0:
                queue.append(p)
                visited.add(p)
    assert not boundary,(path,seed,boundary)
    result.update({"positiveComponentVoxelCount":len(visited),"exteriorConnected":False,"incidentNeighborEdges":len(neighbors),
                   "minimumPositiveDistanceM":min(distance(cell) for cell in visited)})
    return result

def volume_sum(path,positive=1,negative=0):
    state=topology_probe(path,expected_positive=positive,expected_negative=negative)
    assert state["pass"],state
    return sum(row["signedVolumeMm3"] for row in state["components"]),state

def cut_contours(surface, plane):
    """Measure closed cavity contours in the native triangle surface."""
    pivot = max(range(3), key=lambda axis: abs(plane[axis]))
    axes = [axis for axis in range(3) if axis != pivot]
    graph = defaultdict(set)
    for triangle in surface:
        values = [sum(p[i]*plane[i] for i in range(3)) + plane[3] for p in triangle]
        hits = set()
        for i in range(3):
            j = (i + 1) % 3
            if (values[i] < 0) == (values[j] < 0):
                continue
            t = values[i] / (values[i] - values[j])
            hits.add(tuple(round((triangle[i][axis] + t*(triangle[j][axis] - triangle[i][axis])) * 1e8)
                           for axis in axes))
        if len(hits) == 2:
            first, second = hits
            graph[first].add(second)
            graph[second].add(first)
    remaining = set(graph)
    loops = []
    open_vertices = sum(len(neighbors) != 2 for neighbors in graph.values())
    while remaining:
        first = min(remaining)
        stack, component = [first], {first}
        while stack:
            point = stack.pop()
            unseen = graph[point] - component
            component.update(unseen)
            stack.extend(unseen)
        remaining.difference_update(component)
        if len(component) < 3 or any(len(graph[point]) != 2 for point in component):
            continue
        points, visited = [first], {first}
        previous, point = first, min(graph[first])
        while point not in visited:
            points.append(point)
            visited.add(point)
            following, = graph[point] - {previous}
            previous, point = point, following
        if point != first or visited != component:
            raise ValueError("Closed mesh section failed to trace a simple polygon")
        pairs = list(zip(points, points[1:] + points[:1]))
        moments = [(a[0]*b[1]-a[1]*b[0], a, b) for a, b in pairs]
        twice_area = sum(c for c, _, _ in moments)
        if abs(twice_area) < 1:
            continue
        xyz = [0.0, 0.0, 0.0]
        for k, axis in enumerate(axes):
            xyz[axis] = sum(c*(a[k]+b[k]) for c, a, b in moments) * 1e-8 / (3*twice_area)
        xyz[pivot] = -(plane[3] + sum(plane[axis]*xyz[axis] for axis in axes)) / plane[pivot]
        area = abs(twice_area) * 0.5 * 1e-10 / abs(plane[pivot])
        loops.append((points, {"centroidM": xyz, "areaMm2": area}))

    def contains(polygon, point):
        x, y = point
        inside = False
        for p, q in zip(polygon, polygon[1:] + polygon[:1]):
            if (p[1] > y) != (q[1] > y):
                inside ^= x < p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
        return inside

    cavities = [meta for polygon, meta in loops
                if sum(contains(outer, polygon[0]) for outer, other in loops
                       if other["areaMm2"] > meta["areaMm2"]) % 2]
    return {"openVertices": open_vertices, "wallAndCavityContourCount": len(loops), "cavities": cavities,
            "outer": [meta for _,meta in loops if meta not in cavities],
            "pathsMm": [[(u/100000,v/100000) for u,v in path] for path,_ in loops]}

# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
def reference_sculpt():
    text=REFERENCE_SOURCE.read_text(encoding="utf-8")
    assert text.count("let sealed =")==1
    return text.split("let sealed =",1)[0]

def section_vibe(name,source,plane):
    return (f'let {name} = capability.invoke("hypermedia.manifold.configure_interactive_cutaway", '
            f'{{source: {source}, plane_abcd: [{",".join(map(fmt,plane))}]}});')

def seal(name,mesh,wall,lumen,resolution,refine=None):
    refinement="" if refine is None else f", refinement_bounds: {json.dumps(refine,separators=(',',':'))}"
    return (f'let {name} = capability.invoke("hypermedia.manifold.seal_sdf_brick_10d", '
            f'{{mesh:{mesh}, entity_iri:"{ASSET_IRI}",wall_iri:"{wall}",lumen_iri:"{lumen}",'
            f'resolution:{resolution},padding:0.003,narrow_band_voxels:4.0{refinement}}});')

def rig():
    children=(
        ("chronology",65535),("carnegie-postfertilization-track",0),
        ("clinical-lmp-gestational-track",0),("cs23-reference-envelope",1),
        (FRAGMENTS[0],3),(FRAGMENTS[1],3),("same-topology-fetal-interpolation",2),
    )
    joints=[]
    for label,parent in children:
        prefix=f"parent: {parent}," if parent!=65535 else ""
        joints.append(f'''{{iri:"{ASSET_IRI}#{label}",{prefix} swing_twist_rad:[0,0,0,0],
            solver_regime:0,cortical_bmd_mg_cm3:0,trabecular_bv_tv:0,bone_length_m:0.025,
            segment_mass_kg:0,epistemic_tier:6,observation_method:0,confidence_q8:170,
            flags:0,provenance_assertion_idx:0}}''')
    return ('let rigged = capability.invoke("hypermedia.kinetics.compile_skl2_rig", '
            '{source:sealed.asset, joints:['+",".join(joints)+']});')

def reference_run(cut):
    rows=[reference_sculpt()]
    if cut=="probe":
        rows.extend([compile_mesh("unrigged","wall_mesh","cs23-reference-envelope"),
                     compile_mesh("neural_cast","neural","cs23-neural-axis-cast"),
                     compile_mesh("coelomic_cast","coelom","cs23-pericardial-coelomic-cast")])
        entries={"cs23-reference-envelope.10d":"unrigged","cs23-neural-axis-cast.10d":"neural_cast",
                 "cs23-pericardial-coelomic-cast.10d":"coelomic_cast"}
    elif cut=="neural":
        rows.extend([seal("sealed","wall_mesh",WALL,CAVITIES[0],56,((0,.0045,-.006),(.0085,.017,.0035))),
                     section_vibe("sagittal","sealed.asset",(1,0,0,0)),rig()])
        entries={f"{SLUG}.10d":"rigged.container_10d",f"{SLUG}.sdfb":"sealed.field",
                 "pre-rig-primary.10d":"sealed.asset",f"cut-sources/{FRAGMENTS[0]}.10d":"sealed.asset",
                 f"cut-sources/{FRAGMENTS[0]}.sdfb":"sealed.field",f"sections/{STAGE_SAG}.json":"sagittal.descriptor"}
    else:
        refine=((-0.0065,.0045,-.011),(.007,.048,.016))
        rows.extend([seal("sealed","wall_mesh",WALL,CAVITIES[1],48,refine),
                     section_vibe("coronal","sealed.asset",OBLIQUE)])
        entries={f"cut-sources/{FRAGMENTS[1]}.10d":"sealed.asset",
                 f"cut-sources/{FRAGMENTS[1]}.sdfb":"sealed.field",
                 f"sections/{STAGE_COR}-oblique-cs23.json":"coronal.descriptor"}
    return file_bank(rows,entries),entries

def stage_run(task):
    folder=package_dir()/"native"/task
    vibe,entries=reference_run(task)
    return run_native_source(folder,vibe),entries
# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from geometry import (CS,GEST_FL,MEASUREMENT_BOUNDS,early_crl,fetal_parameters,
                      stage_body,femur_profiles,early_body,axial_neural,primitive_vertebral_witness)

def difference(variable,outer,inner):
    return (f'let {variable} = capability.invoke("hypermedia.manifold.boolean_3d", '
            f'{{op:"difference", a:{outer}, b:{inner}}});')

def stage_vibe(mode):
    rows=[HEADER.replace("# ","// "), 'requires [capability("capability.invoke")];']
    entries={}
    if mode=="middle":
        for stage in range(7,14):
            body=early_body(stage)
            rows.append(loft_invoke(f"shape_{stage}",vibe_sections(body)))
            rows.append(compile_mesh(f"leaf_{stage}",f"shape_{stage}",f"cs{stage:02d}-morphology"))
            entries[f"stages/cs{stage:02d}.10d"]=f"leaf_{stage}"
    elif mode=="interpolation":
        for key,week in (("ga14p5",14.5),("ga24p5",24.5),("ga38p5",38.5)):
            mesh="model_"+key
            rows.append(loft_invoke(mesh,vibe_sections(stage_body(week))))
            rows.append(compile_mesh("leaf_"+key,mesh,key+"-mode-sample"))
            entries[f"interpolation/{key}.10d"]="leaf_"+key
    elif mode in ("axial","axial-local","axial-reduced"):
        body=early_body(12)
        needle=axial_neural()
        refinement=((-.005,-.002,-.005),(.005,.002,.002))
        if mode=="axial-local":
            # Retain the original central rings unmodified. Cap only at the tracked regional crop margins.
            body=body[20:49]
            needle=[[(x,y*.55,z) for x,y,z in ring] for ring in needle]
        if mode=="axial-reduced":
            body=[ring[::2] for ring in body[22:47:2]]
            needle=[[(x,y*.43,z) for x,y,z in ring[::2]] for ring in needle]
            refinement=((-0.0018,-.00065,-.0035),(.0018,.0008,-.00065))
        rows += [loft_invoke("embryo",vibe_sections(body)),
                 loft_invoke("neural",vibe_sections(needle)),
                 difference("wall_mesh","embryo","neural"),
                 compile_mesh("wall_witness","wall_mesh","cs12-paraxial-structure"),
                 compile_mesh("neural_witness","neural","cs12-neural-channel-cast"),
                 seal("sealed","wall_mesh",SOMITE_WALL,CAVITIES[0],48,refinement),
                 section_vibe("axial","sealed.asset",AXIAL)]
        entries={"cut-sources/cs12-axial-segmentation.10d":"sealed.asset",
                 "cut-sources/cs12-axial-segmentation.sdfb":"sealed.field",
                 "dissection/cs12-paraxial-structure.10d":"wall_witness",
                 "dissection/cs12-neural-channel-cast.10d":"neural_witness",
                 f"sections/{STAGE_AX}.json":"axial.descriptor"}
        anatomy=primitive_vertebral_witness()
        rows.extend(loft_invoke(key,vibe_sections(rings)) for key,rings in anatomy.items())
        rows += [assemble_vibe("vertebral",anatomy),compile_mesh("vertebral_leaf","vertebral.mesh","vertebral-cartilage-comparison")]
        entries["dissection/fetal-vertebral-cartilage-comparison.10d"]="vertebral_leaf"
        for key in ("centrum_2","left_neural_arch_2","right_neural_arch_2"):
            rows.append(compile_mesh("leaf_"+key,key,"teaching-"+key.replace("_","-")))
            entries[f"dissection/{key.replace('_','-')}.10d"]="leaf_"+key
    else:
        lo,hi=map(int,mode.split("-"))
        for week in range(lo,hi+1):
            rows.append(loft_invoke(f"shape_{week}",vibe_sections(stage_body(week))))
            rows.append(compile_mesh(f"leaf_{week}",f"shape_{week}",f"ga{week:02d}-allometric-reference"))
            entries[f"stages/ga{week:02d}.10d"]=f"leaf_{week}"
            if week>=14:
                rows.append(loft_invoke(f"femur_{week}",vibe_sections(femur_profiles(week))))
                rows.append(compile_mesh(f"femur_leaf_{week}",f"femur_{week}",f"ga{week:02d}-femoral-diaphysis"))
                entries[f"biometry/ga{week:02d}-femoral-diaphysis.10d"]=f"femur_leaf_{week}"
    return file_bank(rows,entries),entries

def build_stages(mode):
    folder=package_dir()/"native"/mode
    vibe,entries=stage_vibe(mode)
    return run_native_source(folder,vibe),entries
# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/

AXIAL_MODE=os.environ.get("CHRONOLOGY_AXIAL_SOURCE","axial")
MODES=("middle",AXIAL_MODE,"9-13","14-22","23-31","32-40","interpolation")
EARLY_LEAVES=(
    "cs01-zygote","cs02-compact-morula","cs03-free-blastocyst","cs04-attaching-blastocyst",
    "cs05-bilaminar-disc","cs06-chorionic-vesicle",
)
HEAD_TABLE="https://intergrowth21.com/sites/default/files/2023-01/grow_fetal-ct_hc_table.pdf"
ABDOMEN_TABLE="https://intergrowth21.com/sites/default/files/2023-01/grow_fetal-ct_ac_table.pdf"
ORIGINS=(
    (EARLY,"CS01–CS06 cleavage and implantation"),
    (EMBRYO,"CS14–CS23 body, eyes, arch relief, limbs, osteochondral controls and registered internal cuts"),
    (FETAL,"GA12/GA14/GA16 native regional visceral and metanephric morphology"),
    (GROWTH,"GA14/GA24/GA38 calibrated cranial and thoracoabdominal allometry"),
)

def indexed_reference_sources():
    sources={}
    for i,stem in enumerate(EARLY_LEAVES,1):
        sources[f"stages/cs{i:02d}.10d"]=EARLY/"export/stages"/f"{stem}.10d"
    for i in range(14,23):
        folder=EMBRYO/"export/stages"/f"cs{i:02d}"
        sources[f"stages/cs{i:02d}.10d"]=folder/"body.10d"
        for leaf in sorted(folder.glob("*.10d")):
            if leaf.stem in ("body","heart","left-hand","right-upper-limb","right-lower-limb"):
                sources[f"observed-references/cs{i:02d}/{leaf.name}"]=leaf
    sources["stages/cs23.10d"]=package_dir()/"native/probe/export/cs23-reference-envelope.10d"
    for leaf in sorted((EMBRYO/"export/stages/cs23").glob("*.10d")):
        sources[f"observed-references/cs23/{leaf.name}"]=leaf
    for i in (12,14,16):
        folder=FETAL/"export/stages"/f"ga{i:02d}"
        sources[f"observed-references/ga{i:02d}-viscera.10d"]=folder/"anatomy.10d"
        for leaf in sorted(folder.glob("*cast.10d")):
            sources[f"observed-references/ga{i:02d}-{leaf.name}"]=leaf
    for i in (14,24,38):
        folder=GROWTH/"export"/f"ga{i:02d}"
        match=(list((GROWTH/"export").glob("human-prenatal-allometric-*.10d")) if i==24
               else list(folder.glob(f"human-prenatal-allometric-*-ga{i:02d}.10d")))
        assert len(match)==1,folder
        sources[f"observed-references/ga{i:02d}-allometry.10d"]=match[0]
    return sources

def chrono_sources():
    retained=indexed_reference_sources()
    result={**retained}
    for stage in range(7,14):
        key=f"stages/cs{stage:02d}.10d"
        result[key]=package_dir()/"native/middle/export"/key
    for bounds in ((9,13),(14,22),(23,31),(32,40)):
        for i in range(bounds[0],bounds[1]+1):
            name=f"stages/ga{i:02d}.10d"
            result[name]=package_dir()/"native"/f"{bounds[0]}-{bounds[1]}"/"export"/name
            if i>=14:
                key=f"biometry/ga{i:02d}-femoral-diaphysis.10d"
                result[key]=package_dir()/"native"/f"{bounds[0]}-{bounds[1]}"/"export"/key
    return result

def chronology_rows():
    evidence=chrono_sources()
    rows=[]
    for i,(lo,hi,label) in enumerate(CS,1):
        key=f"cs{i:02d}"
        path=evidence[f"stages/{key}.10d"]
        physical_basis=("retained sealed staged geometry" if i<=6 or 14<=i<=22 else
                        "source-informed native chronology witness" if i<=13 else
                        "exact registered CS23 envelope derived from sealed source Vibe")
        rows.append({"stage":key,"track":"Carnegie","stageNumber":i,"estimatedPFDays":[lo,hi],
                     "timingBasis":"Approximate postovulatory reference interval used as a proxy for PF, independent of stage assignment.",
                     "drivenByMorphology":True,"landmark":label,"geometryBasis":physical_basis,
                     "memberKey":f"outputs/stages/{key}.10d","geometry":pin(path),
                     "geometryScaleScope":"Source teaching frame retained. Later Carnegie frame uses an enlarged relative model, not specimen morphometry."})
    for i in range(9,41):
        key=f"ga{i:02d}"
        path=evidence[f"stages/{key}.10d"]
        geometry_basis=("Biometry-scaled stage analogue from neighboring published Carnegie morphology"
                        if i<14 else "Illustrative allometric native reconstruction")
        row={"stage":key,"track":"LMP","gestationalWeeks":i,"gestationalDays":i*7,
             "timingBasis":"Exact study week (W+0), on obstetric LMP axis.",
             "nominalPFDayForAxisComparison":i*7-14,
             "cooccurringCarnegieWindows":[f"cs{j:02d}" for j,(lo,hi,_) in enumerate(CS,1) if lo<=i*7-14<=hi],
             "geometryBasis":geometry_basis,"memberKey":f"outputs/stages/{key}.10d","geometry":pin(path)}
        if i in (9,10):
            row["phase"]="Late embryonic and embryonic–fetal transition overlap"
        elif i<14:
            row["phase"]="First trimester clinical size reference"
        else:
            row["phase"]="Fetal ultrasound biometry reference"
        if i<14:
            row["biometry"]={"kind":"Mean crown-rump length","mm":early_crl(i),"source":GA_CRL_SOURCE}
            row["shapeAnalogue"]=f"cs{min(23,20+i-9):02d}"
        else:
            fl=f"biometry/{key}-femoral-diaphysis.10d"
            row["biometry"]={"kind":"Median femoral diaphysis length","mm":GEST_FL[i],"source":GA_FL_SOURCE,
                            "witness":pin(evidence[fl]),"witnessMemberKey":f"outputs/{fl}"}
            row["allometricProfileParameters"]=fetal_parameters(i)
        if i in (12,14,16):
            row["morphologyCompanion"]=f"outputs/observed-references/{key}-viscera.10d"
        rows.append(row)
    return rows

def confirm_identity():
    pin(SYNTH,SYNTH_SHA)
    refs=(*REFERENCES,
          (VAULT_FMA,"http://purl.org/sig/ont/fma/fma296970","Embryo"),
          (VAULT_UBERON,"http://purl.obolibrary.org/obo/UBERON_0000922","embryo"))
    return [read_label(*entry) for entry in refs]

def subject(name):
    return f"<{ASSET_IRI}#{name}>"

def lexical(val):
    return json.dumps(val,ensure_ascii=False)

SECTION_MAP = (
    (STAGE_SAG,STAGE_SAG,(1,0,0,0),0,FRAGMENTS[0],0),
    (STAGE_COR+"-oblique-cs23",STAGE_COR,OBLIQUE,20,FRAGMENTS[1],1),
    (STAGE_AX,STAGE_AX,AXIAL,0,"cs12-axial-segmentation",0),
)
CORONAL_REASON=("The matched cardinal section intersects distinct cranial neural and pericardial coelomic contours. "
                "The 20-degree CS23 oblique section isolates the coelomic contour.")

def overlay_n3():
    iri=f"<{ASSET_IRI}>"
    c0,c1=(f"<{value}>" for value in CAVITIES)
    s=subject
    rows=[rdf_header(),"@prefix prov: <http://www.w3.org/ns/prov#> .",
          f'{iri} a a:HumanAnatomy ; a:atlasJob "{JOB}" ;'
          f' a:hasTrack {s("carnegie-postfertilization-track")}, {s("clinical-lmp-gestational-track")} ;'
          f' a:hasNamedLumen {c0}, {c1} ; dct:rights "{RIGHTS}" ; dct:license <{LICENSE_IRI}> .',
          f'{s("carnegie-postfertilization-track")} a a:CarnegieMorphologyTrack ; a:stageCount 23 ;'
          f' prov:wasDerivedFrom <{PF_PRIMARY}>, <{PF_WINDOWS_SOURCE}> ;'
          ' a:datingScope "Approximate postovulatory windows as PF proxies, independent of morphological classification" .',
          f'{s("clinical-lmp-gestational-track")} a a:ClinicalLMPTrack ; a:stageCount 32 ;'
          ' a:comparisonOffsetDays 14 ; a:datingScope "Exact clinical gestational week bins. Nominal 14-day shift is for axis comparison only." ;'
          f' prov:wasDerivedFrom <{GA_CRL_SOURCE}>, <{GA_FL_SOURCE}>, <{GA_GROWTH_STUDY}> .',
          f'{c0} a a:DevelopmentalNeuralAxisReferenceLumen ; a:representsDistinctStageWitness {s("cs12")}, {s("cs23")} .',
          f'{c1} a a:DevelopmentalCoelomicReferenceLumen ; a:partOf {s("cs23")} ; skos:closeMatch <{REFERENCES[1][1]}> .',
          f'{s("same-topology-fetal-interpolation")} a a:ModeledContinuousAllometricInterpolation ;'
          ' a:lowerGestationalWeek 14 ; a:upperGestationalWeek 40 ;'
          ' a:interpolationPolicy "Piecewise linear parameter interpolation over a stable native ring topology, with measured intermediate geometry." ;'
          ' a:clinicalMeasuredLongitudinalMorph false .']
    for row in chronology_rows():
        code=row["stage"]
        node=s(code)
        binding=f'a:stageCode "{code}" ; a:memberKey "{row["memberKey"]}" ; a:geometrySha256 "{row["geometry"]["sha256"]}" ;'
        label=f'a:geometryBasis {lexical(row["geometryBasis"])} ; a:timingBasis {lexical(row["timingBasis"])}'
        if row["track"]=="Carnegie":
            lo,hi=row["estimatedPFDays"]
            rows.append(f'{node} a a:CarnegieMorphologyAnchor ; {binding} {label} ;'
                        f' a:track {s("carnegie-postfertilization-track")} ; a:stageNumber {row["stageNumber"]} ;'
                        f' a:estimatedPFDayMin {lo} ; a:estimatedPFDayMax {hi} ;'
                        f' a:morphologicalLandmark {lexical(row["landmark"])} ; a:stageAssignedByMorphology true .')
        else:
            biom=row["biometry"]
            statement=(f'{node} a a:ClinicalGestationalBiometryAnchor ; {binding} {label} ;'
                       f' a:track {s("clinical-lmp-gestational-track")} ; a:exactGestationalWeek {row["gestationalWeeks"]} ;'
                       f' a:exactGestationalDay {row["gestationalDays"]} ; a:nominalPFComparisonDay {row["nominalPFDayForAxisComparison"]} ;'
                       f' a:agePhase {lexical(row["phase"])} ; a:biometryMetric {lexical(biom["kind"])} ;'
                       f' a:biometryMillimetres {biom["mm"]:.6f} ; prov:wasDerivedFrom <{biom["source"]}>')
            for match in row["cooccurringCarnegieWindows"]:
                statement+=f' ; a:coincidesNominallyWith {s(match)}'
            if "morphologyCompanion" in row:
                statement+=f' ; a:morphologyCompanionMember "{row["morphologyCompanion"]}"'
            if "shapeAnalogue" in row:
                statement+=f' ; a:modeledShapeAnalogue {s(row["shapeAnalogue"])}'
            if "witnessMemberKey" in biom:
                statement+=f' ; a:femoralDiaphysisMember "{biom["witnessMemberKey"]}"'
            rows.append(statement+" .")
    for n,week in (("ga14p5",14.5),("ga24p5",24.5),("ga38p5",38.5)):
        rows.append(f'{s(n)} a a:NativeInterpolatedWitness ; a:partOf {s("same-topology-fetal-interpolation")} ;'
                    f' a:modeledGestationalWeek {week} ; a:memberKey "outputs/interpolation/{n}.10d" .')
    for name,roster,plane,angle,source,cavity in SECTION_MAP:
        asset=f"cs{12 if name==STAGE_AX else 23}"
        rows.append(f'{s("section-"+name)} a a:ChronologyCutaway ; a:sectionKey "{name}" ; a:rosterSection "{roster}" ;'
                    f' a:belongsToStage {s(asset)} ; a:plane "{",".join(map(fmt,plane))}" ;'
                    f' a:angleDegrees {angle} ; a:planeOffsetM {fmt(plane[3])} ; a:sectionLumen <{CAVITIES[cavity]}> ;'
                    f' a:sourceKey "outputs/cut-sources/{source}.10d" .')
    rows.append(f'{s("section-"+STAGE_COR)} a a:ExactDualContourControl ; a:sectionKey "{STAGE_COR}" ;'
                f' a:plane "{",".join(map(fmt,COEL_CORONAL))}" ; a:angleDegrees 0 ; a:planeOffsetM {fmt(COEL_CORONAL[3])} ;'
                f' a:technicalCompanion {s("section-"+STAGE_COR+"-oblique-cs23")} ; a:selectionReason "{CORONAL_REASON}" .')
    return "\n".join(rows)+"\n"

def overlay_shacl():
    rows=[rdf_header(),"@prefix sh: <http://www.w3.org/ns/shacl#> .",
          f'a:ChronologyShape a sh:NodeShape ; sh:targetNode <{ASSET_IRI}> ; sh:property a:ChronologyTracks, a:NamedLumens .',
          'a:ChronologyTracks sh:path a:hasTrack ; sh:minCount 2 ; sh:maxCount 2 ; sh:nodeKind sh:IRI .',
          'a:NamedLumens sh:path a:hasNamedLumen ; sh:minCount 2 ; sh:maxCount 2 ; sh:nodeKind sh:IRI .']
    for cls,prefix,attributes in (("CarnegieMorphologyAnchor","Carnegie",("estimatedPFDayMin","estimatedPFDayMax","geometrySha256")),
                                  ("ClinicalGestationalBiometryAnchor","Gestational",("exactGestationalDay","biometryMillimetres","geometrySha256"))):
        names=[f"a:{prefix}{p}" for p in attributes]
        rows.append(f'a:{prefix}Shape a sh:NodeShape ; sh:targetClass a:{cls} ; sh:property {", ".join(names)} .')
        rows.extend(f'{shape} sh:path a:{p} ; sh:minCount 1 ; sh:maxCount 1 .' for shape,p in zip(names,attributes))
    return "\n".join(rows)+"\n"

def overlay_shex():
    return HEADER+f"""PREFIX a: <{NS}>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
<CarnegieAnchor> {{ a:stageCode xsd:string ; a:geometrySha256 xsd:string ; a:estimatedPFDayMin xsd:integer ; a:estimatedPFDayMax xsd:integer }}
<GestationalAnchor> {{ a:stageCode xsd:string ; a:geometrySha256 xsd:string ; a:exactGestationalDay xsd:integer ; a:biometryMillimetres xsd:decimal }}
"""
# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/

def overlay_rules():
    return rdf_header()+"""@prefix log: <http://www.w3.org/2000/10/swap/log#> .
{ ?anchor a:track ?track . ?track a:stageCount ?count . } => { ?anchor a:stageFamilySize ?count . } .
{ ?section a:belongsToStage ?stage . ?stage a:track ?track . } => { ?section a:stageTrack ?track . } .
{ ?interpolant a:partOf ?series . ?series a:clinicalMeasuredLongitudinalMorph false . } =>
{ ?interpolant a:modeledWitness true . } .
"""

def overlay_authorship():
    return rdf_header()+f"""<{ASSET_IRI}> dct:creator <https://www.linkedin.com/in/ubiquitous/> ;
    dct:rights "{RIGHTS}" ; dct:license <{LICENSE_IRI}> ;
    a:rightsBasis "Human dignity, moral and material interests of the author under UDHR Article 27(2) and ICESCR Article 15(1)(c)." .
"""

def overlay_manifest():
    sections=[]
    for name,roster,plane,angle,source,cavity in SECTION_MAP:
        sections += [f"  - key: {name}",f"    rosterSection: {roster}",f"    plane: [{','.join(map(fmt,plane))}]",
                     f"    angleDegrees: {angle}",f"    offsetM: {fmt(plane[3])}",
                     f'    pick: "{CAVITIES[cavity]}"',f"    source: outputs/cut-sources/{source}.10d",
                     f"    stage: {'CS12' if name==STAGE_AX else 'CS23'}"]
    return HEADER+f"""schema: yaml-ld-q42/v2
assetId: "{ASSET_IRI}"
asset_id: "{ASSET_IRI}"
jobId: {JOB}
type: HumanAnatomy
status: engineering-candidate
qualityProfile: production16
frame:
  axes: [anatomical-left, cranial, ventral]
  unit: metre
  canonicalGeometry: enlarged CS23 local teaching frame
  axialCompanion: independent CS12 local teaching frame on the distinct stage anchor
asset:
  geometry: {SLUG}.10d
  field: {SLUG}.sdfb
hmc:
  geometry: outputs/{SLUG}.10d
  field: outputs/{SLUG}.sdfb
  stageMeshes: outputs/stages
  shaftBiometryWitnesses: outputs/biometry
  regionMorphology: outputs/observed-references
  modelInterpolants: outputs/interpolation
  sourceAndStageBinding: outputs/review/chronology-binding.json
  semantics: outputs/semantics/{SLUG}.q42
clocks:
  carnegie: 23 morphological stages with approximate postovulatory reference windows recorded as PF proxies
  gestational: 32 exact clinical LMP-based week anchors from GA09+0 through GA40+0
  alignment: Nominal 14-day offset for reference axis comparison only
  earlyOverlap: GA09–10 overlaps late Carnegie morphology and the developmental transition
sections:
{chr(10).join(sections)}
exactControl:
  key: {STAGE_COR}
  plane: [{','.join(map(fmt,COEL_CORONAL))}]
  companion: {STAGE_COR}-oblique-cs23
  reason: {CORONAL_REASON}
strata:
  L0: Stage-specific signed-distance volume witnesses
  L1: Static SKL2 registrations and bounded staged shape interpolation
  L2: Envelope and cavity development represented by distinct source geometries
  L3: Outside scope
  L4: Morphological stages and reference tissue strata
  L5: Outside scope
  L6: L6QuantumPhysics
  L6QuantumPhysics: Outside scope
rights:
  copyright: {RIGHTS}
  license: {LICENSE}
  licenseIri: {LICENSE_IRI}
"""

def overlay_species():
    return HEADER+f"""
# Human developmental chronology and morphometric references

Twenty-three Carnegie morphology anchors run from fertilization through the end of the embryonic period. Their approximate postovulatory windows are used as postfertilization reference proxies. The independently ordered clinical series runs from GA09+0 through GA40+0 on the obstetric LMP clock. A nominal 14-day shift provides reference alignment without inferring a pregnancy's actual fertilization day. GA09 and GA10 overlap late Carnegie entries and the embryonic–fetal boundary. Stage assignment needs the documented morphological criteria.

The exact sagittal section displays the neural vesicle contour in the enlarged CS23 reference. The exact coronal control demonstrates that two different closed contours share that plane. The selected 20-degree oblique section isolates the pericardial recess. The exact axial source is an enlarged CS12 teaching model through the paired paraxial relief and neural canal. A separate regional fetal cartilage witness shows a centrum and bilateral neural arches. They illustrate different stages, with no claimed anatomical correspondence of one axial plane through the whole developmental series.

The early clinical references use population mean first-trimester crown-rump length. Each early clinical anchor names the anatomical shape analogue used for rescaling and its separate nominal age overlap. These are independent bindings. The later series seals separate femoral diaphyseal witnesses at published median lengths and regional head and torso shapes at a modeled longitudinal scale. Femoral length applies to the shaft only. The source models use an external body profile or a regional anatomical subset with separate evidence. Parameter interpolation is continuous only in the same-topology GA14–40 control family. Three fractional-week native witnesses demonstrate its measurable behavior. Carnegie topological events remain discrete. Individual diagnosis, biological motion and actual skeletal loading fall outside this candidate.

- [O’Rahilly and Müller, morphological staging and its limitations]({PF_PRIMARY})
- [UNSW Carnegie reference windows and morphology]({PF_WINDOWS_SOURCE})
- [INTERGROWTH-21st first-trimester CRL equations]({GA_CRL_SOURCE})
- [INTERGROWTH-21st serial fetal biometry study]({GA_GROWTH_STUDY})
- [INTERGROWTH-21st exact-week femoral diaphysis centiles]({GA_FL_SOURCE})
"""

def plane_metrics():
    folder=package_dir()
    target=folder/"native/probe/export/cs23-reference-envelope.10d"
    triangles=mesh_surface(target)
    planes={"midsagittal":(1,0,0,0),"coronal-control":COEL_CORONAL,"isolated-oblique":OBLIQUE,
            "nearby-anterior":(0,0,1,.001),"nearby-posterior":(0,0,1,.0025),"nearby-farther":(0,0,1,.0034)}
    out={key:{"plane":plane,**cut_contours(triangles,plane)} for key,plane in planes.items()}
    for key,row in out.items():
        expected=1 if key in ("midsagittal","isolated-oblique") else 2
        assert row["openVertices"]==0 and len(row["cavities"])==expected,(key,row["openVertices"],row["cavities"])
    return out

def stage_morphometry():
    source=chrono_sources()
    rows=[]
    for label,value in (("ga14p5",14.5),("ga24p5",24.5),("ga38p5",38.5)):
        path=package_dir()/"native/interpolation/export/interpolation"/f"{label}.10d"
        v,faces,lo,hi=mesh_sections(path)
        topology=topology_probe(path)
        assert topology["pass"],(path,topology)
        lo_week=int(value)
        hi_week=lo_week+1
        endpoints=[source[f"stages/ga{w:02d}.10d"] for w in (lo_week,hi_week)]
        sample_y=hi[1]-lo[1]
        end_y=[upper[1]-lower[1] for _,_,lower,upper in [mesh_sections(p) for p in endpoints]]
        assert abs(sample_y-sum(end_y)/2)<.00005, (label,sample_y,end_y)
        ratios=[]
        for w,path_ep in zip((lo_week,hi_week),endpoints):
            p,triangles,low,high=mesh_sections(path_ep)
            assert len(p)==len(v) and len(triangles)==len(faces),(value,w)
            ratios.append((high[0]-low[0],high[2]-low[2]))
        rows.append({"modeledWeek":value,"witness":pin(path),"endpoints":[pin(p) for p in endpoints],
                     "matchedTopologyIndexedCounts":[len(v),len(faces)],"sampleEnvelopeAxialLengthM":sample_y,
                     "endPointEnvelopeAxialLengthsM":end_y,"axialMidpointResidualM":sample_y-sum(end_y)/2,
                     "sampleTransverseAndAPExtentsM":[hi[0]-lo[0],hi[2]-lo[2]],
                     "endPointTransverseAndAPExtentsM":ratios})
    sizes=[]
    for i in range(9,41):
        key=f"ga{i:02d}"
        is_early=i<14
        source_key=f"stages/{key}.10d" if is_early else f"biometry/{key}-femoral-diaphysis.10d"
        path=source[source_key]
        _,_,low,high=mesh_sections(path)
        actual=(high[1]-low[1])*1000
        target=early_crl(i) if is_early else GEST_FL[i]
        assert abs(actual-target)<.45,(i,actual,target)
        sizes.append({"tag":key,"physicalWitness":pin(path),
                      "metric":"Modeled crown-to-rump projection" if is_early else "Native femoral diaphyseal witness",
                      "actualMm":actual,"referenceMm":target,"absoluteDifferenceMm":abs(actual-target)})
    return {"interpolatedSameTopology":rows,"calibration":sizes}

def comparison_svg():
    from html import escape
    stage_sources=chrono_sources()
    marks=[]
    for i,row in enumerate(chronology_rows()):
        key=row["stage"]
        leaf=stage_sources[f"stages/{key}.10d"]
        mark=cut_contours(mesh_surface(leaf),(1,0,0,.00000003))
        loops=mark["pathsMm"]
        if not loops:
            raw=mesh_surface(leaf)
            loops=[[(p[1]*1000,p[2]*1000) for p in tri] for tri in raw[::7]]
        all_points=[p for path in loops for p in path]
        x0,x1=min(x for x,y in all_points),max(x for x,y in all_points)
        y0,y1=min(y for x,y in all_points),max(y for x,y in all_points)
        factor=min(113/max(x1-x0,.001),45/max(y1-y0,.001))
        left=32+(i%8)*144
        top=65+(i//8)*98
        marks.append(f'<rect x="{left}" y="{top}" width="134" height="88" rx="5" fill="#fbf8f2" stroke="#d7c7b6"/>')
        marks.append(f'<text x="{left+9}" y="{top+19}" font-size="13" font-weight="bold">{escape(key.upper())}</text>')
        shape=[]
        for polygon in loops:
            coords=" ".join(f"{left+12+(x-x0)*factor:.2f},{top+72-(y-y0)*factor:.2f}" for x,y in polygon)
            shape.append("M"+coords+"Z")
        ink="#bb7b51" if key.startswith("cs") else "#447f82"
        marks.append(f'<path d="{" ".join(shape)}" fill="{ink}" fill-rule="evenodd" stroke="#263333" stroke-width=".55"/>')
    svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="770" viewBox="0 0 1200 770" font-family="Arial,sans-serif" fill="#243235">
<title>Developmental reference stages</title>
<desc>{RIGHTS}. {LICENSE} {LICENSE_IRI}. Each native outline is individually normalized for reading. Carnegie morphological track and gestational LMP track overlap.</desc>
<rect width="1200" height="770" fill="#eee9e0"/>
<text x="32" y="28" font-size="22" font-weight="bold">Carnegie morphology and clinical gestational references</text>
<text x="32" y="48" font-size="13">Individual display scales · Apricot, Carnegie morphology · Teal, clinical LMP · GA09–10 overlaps late Carnegie</text>
{chr(10).join(marks)}
</svg>
"""
    path=package_dir()/"chronological-stage-plate.svg"
    write_text(path,svg)
    return path

def prepare_overlay(ontology):
    folder=package_dir()
    docs={"element.n3":overlay_n3(),"element.shacl.ttl":overlay_shacl(),"element.shex":overlay_shex(),
          "partonomy-rules.n3":overlay_rules(),"authorship.n3":overlay_authorship(),
          "rights/authorship.n3":overlay_authorship(),"manifest.q42.yaml":overlay_manifest(),"species.md":overlay_species()}
    for name,source in docs.items():
        write_text(folder/name,source)
    references={member:pin(path) for member,path in indexed_reference_sources().items()}
    retained_bundle_records=[{"provenancePurpose":purpose,"bundle":pin(next(folder.glob("*.hmc")))}
                             for folder,purpose in ORIGINS]
    write_json(folder/"chronology-binding.json",licensed(ageTracks=chronology_rows(),sourceOntologyLabels=ontology,
        retainedSources=references,retainedSourceBundles=retained_bundle_records,
        referenceSource=pin(REFERENCE_SOURCE),referenceAuthor=pin(REFERENCE_AUTHOR),
        measuredStageInterpolation=stage_morphometry()))
    write_json(folder/"exact-coronal-control.json",licensed(
        controlRole="Unselected analytical plane through two anatomical contours",
        decision=CORONAL_REASON,exactAndSelectedPlaneMeasurements=plane_metrics(),
        source=pin(folder/"native/probe/export/cs23-reference-envelope.10d")))
    comparison_svg()
    p=lambda key:f"<{NS}{key}>"
    queries={
        "stages":f"SELECT ?code ?member ?sha WHERE {{ ?e {p('stageCode')} ?code . ?e {p('memberKey')} ?member . ?e {p('geometrySha256')} ?sha . }}",
        "sections":f"SELECT ?key ?lumen ?plane WHERE {{ ?e {p('sectionKey')} ?key . ?e {p('sectionLumen')} ?lumen . ?e {p('plane')} ?plane . }}",
        "overlap":f"SELECT ?code ?match WHERE {{ ?e {p('stageCode')} ?code . ?e {p('coincidesNominallyWith')} ?match . }}",
    }
    results=[]
    for stem in ("element",SLUG):
        vault=folder/f"{stem}.q42"
        if not vault.exists():
            native(folder,["compile","--source",folder/"element.n3","--out",vault,"--format","n3"],
                   folder/f"{stem}-compile.log")
        readback={key:sparql_read(folder,vault,sparql) for key,sparql in queries.items()}
        assert {(r["?code"],r["?member"],r["?sha"]) for r in readback["stages"]}=={
            (row["stage"],row["memberKey"],row["geometry"]["sha256"]) for row in chronology_rows()}
        assert {(r["?key"],r["?lumen"].strip("<>")) for r in readback["sections"]}=={(key,CAVITIES[cavity]) for key,_,_,_,_,cavity in SECTION_MAP}
        assert {"ga09","ga10"}<={r["?code"] for r in readback["overlap"]}
        readback={key:sorted(value,key=lambda record:json.dumps(record,sort_keys=True)) for key,value in readback.items()}
        results.append({"vault":pin(vault),"readback":readback})
    assert results[0]["readback"]==results[1]["readback"]
    write_json(folder/"semantic-parity.json",licensed(parity=True,queries=queries,graphs=results))
# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/

AUTHOR_DOCUMENTS=(
    ("element.n3","n3","semantics/element.n3"),("element.q42","q42","semantics/element.q42"),
    (f"{SLUG}.q42","q42",f"semantics/{SLUG}.q42"),("element.shacl.ttl","ttl","semantics/element.shacl.ttl"),
    ("element.shex","shex","semantics/element.shex"),("partonomy-rules.n3","n3","semantics/partonomy-rules.n3"),
    ("rights/authorship.n3","n3","rights/authorship.n3"),("manifest.q42.yaml","yaml","manifest.q42.yaml"),
    ("species.md","md","species.md"),("chronological-stage-plate.svg","svg","review/chronological-stage-plate.svg"),
    ("chronology-binding.json","json","review/chronology-binding.json"),
    ("exact-coronal-control.json","json","review/exact-coronal-control.json"),
    ("registered-section-figure.svg","svg","review/registered-section-figure.svg"),
)

def source_bindings():
    folder=package_dir()
    files={key:(kind,folder/name) for name,kind,key in AUTHOR_DOCUMENTS}
    files.update({key:("10d",path) for key,path in indexed_reference_sources().items()})
    for mode in ("probe","neural","coelom",*MODES):
        if mode in ("probe","neural","coelom"):
            _,entries=reference_run(mode)
        else:
            _,entries=stage_vibe(mode)
        native_dir=folder/"native"/mode
        files[f"authoring/{mode}.vibe"]=("vibe",native_dir/"source.vibe")
        for name in entries:
            key=f"dissection/{name}" if mode=="probe" else name
            files[key]=(Path(name).suffix[1:],native_dir/"export"/name)
    return files

def produce_overlay():
    folder=package_dir()
    bundle=folder/f"{SLUG}.hmc"
    leaf=folder/"export"/f"{SLUG}.10d"
    field=leaf.with_suffix(".sdfb")
    if bundle.exists():
        return identity_from_10d(leaf),leaf,field,bundle
    files=source_bindings()
    members=[]
    args=["produce","--profile","files","--quality-profile","production16","--source",folder/"repack.vibe",
          "--out",bundle,"--export-dir",folder/"export","--present",folder/f"{SLUG}.html"]
    for i,(key,(kind,path)) in enumerate(files.items()):
        label=f"retained-{i:03d}"
        members.append(f'{{key:"{key}",kind:"{kind}",input:"{label}"}}')
        submitted=path.relative_to(folder) if path.is_relative_to(folder) else path
        args += ["--input",label,kind,submitted]
    document=HEADER.replace("# ","// ")+"let mut asset = {files: [\n"+",\n".join(members)+"\n]};\n"
    preflight(document)
    write_text(folder/"repack.vibe",document)
    native(folder,args,folder/"repack.log",gpu=True)
    return identity_from_10d(leaf),leaf,field,bundle

def cavity_iri_gate(leaf):
    export=leaf.parent
    lexicon=section_bytes(leaf,8)
    included={iri:iri.encode() in lexicon for iri in CAVITIES}
    evaluated=[]
    for name,roster,plane,angle,stem,i in SECTION_MAP:
        source=export/"cut-sources"/f"{stem}.10d"
        descriptor=export/"sections"/f"{name}.json"
        native_doc=json.loads(descriptor.read_text(encoding="utf-8"))
        picks=[p for p in native_doc["pick_groups"] if p["surface_region"]==2]
        shape=cut_contours(mesh_surface(source),plane)
        assert not shape["openVertices"] and len(shape["cavities"])==1,(name,shape["openVertices"],shape["cavities"])
        checked=(native_doc["source_sha256"]==sha(source) and
                 all(abs(x-y)<1e-9 for x,y in zip(plane,native_doc["plane_abcd"])) and
                 native_doc["cut_wall_triangles"]>=200 and native_doc["lumen_triangles"]>=350 and
                 len(picks)==1 and picks[0]["iri"]==CAVITIES[i])
        evaluated.append({"key":name,"rosterSection":roster,"stage":"CS12" if name==STAGE_AX else "CS23",
                          "plane_abcd":plane,"angleDegrees":angle,"offsetM":plane[3],
                          "matchedSource":pin(source),"descriptor":pin(descriptor),"normalCompared":True,
                          "sourceShaBound":native_doc["source_sha256"]==sha(source),
                          "wall_triangles":native_doc["cut_wall_triangles"],"lumen_triangles":native_doc["lumen_triangles"],
                          "picks":picks,"actualCavityContours":shape["cavities"],"pass":checked})
    return {"pass":all(included.values()) and all(value["pass"] for value in evaluated),
            "primary10dFullIris":included,"sections":evaluated,
            "exactCoronalControl":{"plane":COEL_CORONAL,"unselected":True,"reason":CORONAL_REASON}}

def verify_skl2(leaf):
    payload=section_bytes(leaf,0x10)
    parents=(65535,0,0,1,3,3,2)
    ids=("chronology","carnegie-postfertilization-track","clinical-lmp-gestational-track","cs23-reference-envelope",
         FRAGMENTS[0],FRAGMENTS[1],"same-topology-fetal-interpolation")
    assert payload[:4]==b"SKL2" and unpack_from("<HxxH",payload,4)==(2,len(ids))
    result=[]
    for i,(target,name) in enumerate(zip(parents,ids)):
        iri=ASSET_IRI+"#"+name
        encoded,parent=unpack_from("<QH",payload,32+i*64)
        hashed=0xcbf29ce484222325
        for byte in iri.encode():
            hashed=((hashed^byte)*0x100000001b3)&((1<<64)-1)
        hashed &= (1<<60)-1
        assert (encoded,parent)==(hashed,target)
        result.append({"iri":iri,"parentIndex":parent,"hash":f"{encoded:016x}"})
    return result

def native_field_evidence(leaf,sections):
    native=[]
    for row in sections:
        m=Path(row["matchedSource"]["path"])
        p=tuple(row["actualCavityContours"][0]["centroidM"])
        field=m.with_suffix(".sdfb")
        assert field.read_bytes()==section_bytes(m,0x18)
        native.append({"section":row["key"],"boundedSelectedNativeCavity":field_link(field,p,True)})
    return native

def supplementary_review(bundle,folder):
    keys=("stages/cs01.10d","stages/cs12.10d","stages/ga09.10d","stages/ga24.10d","stages/ga40.10d",
          "dissection/cs12-paraxial-structure.10d","dissection/fetal-vertebral-cartilage-comparison.10d")
    results=[]
    for key in keys:
        target=folder/"supplementary-preview"/Path(key).stem
        if not target.exists():
            native(folder,["preview","--asset",folder/"export"/key,"--out",target],
                   folder/"supplementary-preview"/f"{Path(key).stem}.log",gpu=True)
        results.extend(target.glob("*-view-assumed.png"))
    assert len(results)==3*len(keys),results
    return results

def section_figure():
    from html import escape
    root=package_dir()/"native"
    cs23=root/"probe/export/cs23-reference-envelope.10d"
    axial=root/MODES[1]/"export/cut-sources/cs12-axial-segmentation.10d"
    vertebra=root/MODES[1]/"export/dissection/fetal-vertebral-cartilage-comparison.10d"
    panels=(
        ("CS23 · exact sagittal neural axis",cs23,(1,0,0,0),("#537d9c",)),
        ("CS23 · exact coronal control, both contours",cs23,COEL_CORONAL,("#537d9c","#c9865e")),
        ("CS23 · selected 20-degree coelomic section",cs23,OBLIQUE,("#c9865e",)),
        ("CS12 · exact axial neural canal",axial,AXIAL,("#537d9c",)),
        ("Fetal regional comparison · centrum and neural arches",vertebra,AXIAL,()),
    )
    elements=[]
    for i,(title,mesh,plane,inks) in enumerate(panels):
        x,y=28+(i%3)*442,55+(i//3)*325
        elements.append(f'<rect x="{x}" y="{y}" rx="5" width="420" height="301" fill="#fbf8f0" stroke="#cebeab"/>')
        elements.append(f'<text x="{x+12}" y="{y+24}" font-size="14" font-weight="bold">{escape(title)}</text>')
        paths=cut_contours(mesh_surface(mesh),plane)["pathsMm"]
        coords=[point for path in paths for point in path]
        x0,x1=min(a for a,b in coords),max(a for a,b in coords)
        y0,y1=min(b for a,b in coords),max(b for a,b in coords)
        factor=min(393/max(x1-x0,.1),202/max(y1-y0,.1))
        signed=lambda p:abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1])))
        shapes=sorted(paths,key=signed,reverse=True)
        colors=["#e5cda5"]*len(shapes)
        if inks:
            assign=sorted(shapes[1:],key=lambda path:sum(k[1] for k in path)/len(path),reverse=True)
            for path,ink in zip(assign,inks):
                colors[shapes.index(path)]=ink
        for path,color in zip(shapes,colors):
            points=" ".join(f"{x+12+(a-x0)*factor:.3f},{y+251-(b-y0)*factor:.3f}" for a,b in path)
            elements.append(f'<path d="M{points}Z" fill="{color}" stroke="#423a35" stroke-width="1.2"/>')
        length=5 if i>=3 else 10
        elements.append(f'<path d="M{x+12} {y+272} h{factor*length:.2f}" stroke="#343638" stroke-width="2"/>')
        elements.append(f'<text x="{x+12}" y="{y+288}" font-size="11">{length} mm model-local</text>')
    elements.append('<text x="918" y="420" font-size="14" font-weight="bold">Blue · neural lumen</text>')
    elements.append('<text x="918" y="444" font-size="14" font-weight="bold">Ochre · pericardial coelom</text>')
    elements.append('<text x="918" y="479" font-size="13">Each panel uses its own stage scale.</text>')
    write_text(package_dir()/"registered-section-figure.svg",
        f"""<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="725" viewBox="0 0 1360 725" font-family="Arial,sans-serif" fill="#2d3438">
<title>Registered developmental section comparison</title>
<desc>{RIGHTS}. {LICENSE} {LICENSE_IRI}. Native exact section contours and selected oblique view.</desc>
<rect width="1360" height="725" fill="#eee8dd"/>
<text x="28" y="33" font-size="23" font-weight="bold">Crown–rump, coelomic and axial morphology witnesses</text>
{chr(10).join(elements)}
</svg>
""")

def write_handoff(meta,leaf,field,bundle,strict,preview,receipt,gate,supplements):
    folder=package_dir()
    files=[Path(__file__),HERE/"geometry.py",leaf,field,bundle,strict,receipt,
           folder/"semantic-parity.json",folder/"hmc-member-sha256.json",
           folder/"native-model-validation.json",folder/"model-parameter-ledger.json",
           folder/"canonical-verify.log",folder/"canonical-reopen.log",folder/"canonical-preview.log",
           REFERENCE_SOURCE,REFERENCE_AUTHOR,FETAL_LOFT_SOURCE]
    files.extend(folder/name for name,_,_ in AUTHOR_DOCUMENTS)
    files.extend(path for path in (folder/"export").rglob("*") if path.is_file())
    files.extend(pin_row["path"] for pin_row in (pin(path) for path in indexed_reference_sources().values()))
    files.extend(next(path.glob("*.hmc")) for path,_ in ORIGINS)
    files.extend((folder/"native"/mode/"source.vibe") for mode in ("probe","neural","coelom",*MODES))
    files.extend(preview.glob("*-view-assumed.png"))
    files.extend(supplements)
    paths=[pin(Path(path).resolve()) for path in dict.fromkeys(str(path) for path in files)]
    observations=[
        "All 23 Carnegie stage codes resolve to native geometry, directly retained for CS01–06 and CS14–22, re-sealed on the verified CS23 geometry, and explicitly modeled for CS07–13. Those age intervals approximate postovulatory developmental windows and carry their own basis.",
        "All 32 clinical GA anchors are exact-week LMP references. GA09–10 overlaps late Carnegie intervals. No anatomy is declared fetal at GA09 by that obstetric date alone. Fetal matching retains native regional GA12/14/16 and allometric GA14/24/38 leaves.",
        "First-trimester mean CRL and 14–40-week median femoral diaphysis length have independent study bases and native scale checks. GA14–40 includes intermediate modeled witnesses at 14.5, 24.5 and 38.5 weeks in a fixed topology; individual growth, dynamic articulation and elapsed-time morphology remain outside scope.",
        "Crown-rump sagittal and coelomic oblique cuts are in the enlarged verified CS23 local frame. The exact cardinal coelomic control shows two incompatible contours. The exact CS12 axial section has paraxial segmentation relief and a closed neural canal in its own stage frame, paired with an independent vertebral-cartilage study.",
        "Primary native previews preserve the original enlarged CS23 geometry with visible faceting. The retained assets have independent morphology frame and scale; the chronological plate normalizes each outline. Live Optical click-through remains open.",
    ]
    write_json(HERE/"producer-handoff.json",licensed(job=JOB,assetId=ASSET_IRI,producer=PRODUCER,
        candidateRun=RUN,memberKey=f"outputs/{SLUG}.10d",reopenMatch=True,identity=meta,
        observations=observations,sections=gate["sections"],cavityIriGate=gate,artifacts=paths))

def main():
    folder=package_dir()
    for cut in ("probe","neural","coelom"):
        stage_run(cut)
    for mode in MODES:
        build_stages(mode)
    prepare_overlay(confirm_identity())
    section_figure()
    identity,leaf,field,bundle=produce_overlay()
    assert identity["mesh_triangle_count"]>=4500
    assert all(identity[k] for k in ("has_holo","has_sdfb","has_cbld","has_skl2")) and not identity["has_aref"]
    match,strict=reopen_overlay()
    assert match
    preview=preview_overlay()
    log=verify_overlay()
    native_verification=json.loads(log.read_text(encoding="utf-8"))
    assert native_verification["overall_technical_status"]=="pass"
    validated=validate_overlay(leaf)
    gate=cavity_iri_gate(leaf)
    assert gate["pass"],gate
    native_field=native_field_evidence(leaf,gate["sections"])
    rig=verify_skl2(leaf)
    members=source_bindings()
    selected=[key for key,(kind,_) in members.items() if kind in ("10d","sdfb","q42","json")]
    replay=verify_hmc_members(strict,folder/"strict"/"export",selected)
    original=verify_hmc_members(bundle,folder/"export",selected)
    assert replay==original
    assert all(sha(folder/"export"/name)==sha(src) for name,(kind,src) in members.items() if kind=="10d")
    write_json(folder/"hmc-member-sha256.json",licensed(original=original,replayed=replay,
                 bundle=pin(bundle),strict=pin(strict),pass_=True))
    cut_files=[leaf,leaf.parent/"pre-rig-primary.10d",*(leaf.parent/"cut-sources"/f"{frag}.10d" for frag in FRAGMENTS),
               leaf.parent/"dissection/cs23-reference-envelope.10d"]
    hashes={p.name:sha256(section_bytes(p,1)).hexdigest() for p in cut_files}
    assert len(set(hashes.values()))==1,hashes
    topology=topology_probe(leaf,expected_negative=2)
    axial_topology=topology_probe(leaf.parent/"cut-sources/cs12-axial-segmentation.10d",expected_negative=1)
    assert topology["pass"] and axial_topology["pass"],(topology,axial_topology)
    extra=supplementary_review(bundle,folder)
    receipt=folder/"verification.json"
    write_json(receipt,licensed(identity=identity,sections=gate,canonicalTopology=topology,
        axialStageTopology=axial_topology,fieldProof=native_field,matchedCS23InlineGeometrySha256=hashes,
        strictReopen=match,temporalSKL2Children=rig,selectedSourcePlaneMetrics=plane_metrics(),
        sectionAndStageGraphParity=pin(folder/"semantic-parity.json"),nativeModelValidation=pin(validated),
        signedIsoContourReview="Separate requested stage frames indicated. Direct Optical runtime click-through remains open.",
        stageCount=len(chronology_rows()),temporalMorphometry=stage_morphometry()))
    if RUN=="canonical":
        write_handoff(identity,leaf,field,bundle,strict,preview,receipt,gate,extra)

if __name__=="__main__":
    main()
