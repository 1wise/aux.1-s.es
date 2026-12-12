# Timestamp: 2026-12-12 | Version: 8.1-beta.1
# Author & Credits: https://www.alawise.es/1-s
"""Bind an approved menu to the working catalogue without rewriting the originals."""
import hashlib
import json
import re
from pathlib import Path
from .catalog_v8 import guarda, valida_catalogo
from .common import crea_si_falta


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def menu_bytes(raw):
    if not raw or raw.splitlines()[0]!=b'#!ipxe' or b'\x00' in raw:
        raise ValueError('La propuesta requiere un menú #!ipxe válido.')
    return raw


def importa_pareja(arc, anterior, origen, menu, aplicar):
    raw=Path(origen).read_bytes()
    contenido=menu_bytes(Path(menu).read_bytes())
    propuesta=valida_catalogo(json.loads(raw))
    ids={e['id']:e for e in anterior['entries']}
    nuevos={e['id']:e for e in propuesta['entries']}
    for clave,nuevo in nuevos.items():
        previo=ids.get(clave,{})
        if previo and (clave.startswith('ei-') or clave.startswith('aux-minimal-ipxe')):
            if nuevo!=previo:
                raise ValueError('Revisar los cambios al perfil protegido '+clave)
            continue
        if previo:
            for campo in ('policy','priority','priority_sectors','provenance','proposal_metadata'):
                if campo in previo:nuevo[campo]=previo[campo]
        else:
            nuevo.update(policy='004',priority='0')
        # A crawler cannot approve a new recipe or certify the bytes of a new artifact.
        misma=previo.get('identity')==nuevo['identity']
        nuevo['verification']=previo.get('verification',{}) if misma else {}
        if nuevo.get('recipe') and not misma:
            nuevo['recipe']['approved']=False
    vinculo={'catalog_sha256':digest(raw),'menu_sha256':digest(contenido)}
    cambios=sorted(k for k in nuevos.keys() & ids.keys() if ids[k]!=nuevos[k])
    print(json.dumps({'nuevas':sorted(nuevos.keys()-ids.keys()),'modificadas':cambios,
                      'ausentes_conservadas':sorted(ids.keys()-nuevos.keys()),**vinculo}))
    if not aplicar:return
    for nombre,datos in ((vinculo['catalog_sha256']+'.json',raw),(vinculo['menu_sha256']+'.ipxe',contenido)):
        dst=arc.parent/'propuestas'/nombre
        crea_si_falta(dst,datos)
        if dst.read_bytes()!=datos:raise ValueError('Archivo de propuesta alterado: '+str(dst))
    vigente=valida_catalogo(json.loads(arc.read_bytes())) if arc.exists() else {'schema':'aux-catalog-v8','entries':[]}
    if vigente!=anterior:
        raise ValueError('El catálogo cambió durante la revisión. Repetir la importación.')
    ids.update(nuevos)
    canon=valida_catalogo({**anterior,'metadata':{**anterior.get('metadata',{}),**propuesta.get('metadata',{})},
                          'entries':list(ids.values()),'propuesta_activa':vinculo})
    if canon!=anterior:guarda(arc,canon)


def entrada_publica(cfg):
    arc=Path(getattr(cfg,'catalog_file','') or '')
    if not arc.is_file():return None
    raw=arc.read_bytes()
    cat=json.loads(raw)
    if cat.get('schema')!='aux-catalog-v8':return None
    valida_catalogo(cat)
    avatar=None
    if 'propuesta_activa' in cat:
        for campo,ext in [('catalog_sha256','.json'),('menu_sha256','.ipxe')]:
            sha=cat['propuesta_activa'][campo]
            if not re.fullmatch('[a-f0-9]{64}',sha):raise ValueError('SHA inválido.')
            data=(arc.parent/'propuestas'/(sha+ext)).read_bytes()
            if digest(data)!=sha:raise ValueError('La propuesta difiere de la revisión aceptada.')
            if ext=='.ipxe':avatar=menu_bytes(data)
    return raw,cat,avatar


def inventario_web(raiz):
    vista=Path(raiz)/'catalog-view.json'
    return vista if vista.is_file() else Path(raiz)/'catalog.json'
