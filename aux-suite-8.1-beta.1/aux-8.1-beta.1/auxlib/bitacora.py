# Timestamp: 2026-12-12 | Version: 8.1-beta.1
# Author & Credits: https://www.alawise.es/1-s
"""Append verified publications. Keep declared origin digests separate from readbacks."""
import argparse
import base64
import datetime
import fcntl
import hashlib
import json
from pathlib import Path
import re
import string
import urllib.request
from .common import DIR_APP,guarda_json,suma
from .catalog_v8 import valida_catalogo,url_publica


def codigo(sha,filas):
    corto=base64.urlsafe_b64encode(hashlib.sha256(bytes.fromhex(sha)).digest()).decode()[:3]
    usados={}
    for fila in filas:
        cod=fila.get('codigo_sha')
        if cod and fila.get('sha256')==sha:return cod
        if cod:usados[cod]=fila['sha256']
    for sufijo in ['',*string.digits,*string.ascii_uppercase,*string.ascii_lowercase]:
        if corto+sufijo not in usados:return corto+sufijo
    raise ValueError('Agotadas las variantes de este código SHA.')


def origenes(cat):
    for ent in cat['entries']:
        yield dict(id=ent['id'],modalidad='referencia_de_origen',url_origen=ent['original_url'],
                   version=ent['release'],arquitectura=ent['architecture'],distribucion=ent['family'],
                   procedencia=ent.get('provenance'),tipo=ent['artifact_type'],sha256_declarado=ent.get('sha256'),
                   fuente_checksum=ent.get('checksum_source'),sha256=None,integridad='pendiente')


def registra(archivo,nuevos,fecha,url,sha,emision=1):
    archivo.parent.mkdir(exist_ok=True,parents=True)
    with archivo.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        fuente=archivo if archivo.exists() else DIR_APP/'bitacora.json'
        filas=json.loads(fuente.read_bytes())
        def clave(r):
            return r['id'],r['fuente_publicacion'],r['publicado_en'],r.get('emision',1)
        prev={clave(r):r for r in filas}
        refs={r.get('referencia') or r.get('referencia_9_1'):r['sha256'] for r in filas if r.get('referencia') or r.get('referencia_9_1')}
        for r in nuevos:
            r.update(publicado_en=fecha.isoformat(),fuente_publicacion=url,emision=emision,
                     sha256_publicacion=sha,mantenimiento_segundos=None,soporte_hasta=None,prueba_arranque=None)
            if r.get('prefijo'):
                cod=codigo(r['sha256'],filas)
                ref=f"{r['prefijo']}-{fecha:%Y%m%d}-{emision:02d}-{cod}"
                if ref in refs and refs[ref]!=r['sha256']:raise ValueError('Emisión en conflicto.')
                r.update(referencia=ref,codigo_sha=cod)
                refs[ref]=r['sha256']
            if clave(r) in prev:
                if prev[clave(r)]!=r:raise ValueError('Conflicto con una publicación anterior.')
                continue
            filas.append(r)
            prev[clave(r)]=r
        guarda_json(archivo,filas)
        return len(filas)


def main(argv=None):
    par=argparse.ArgumentParser(description=__doc__)
    par.add_argument('tipo',choices=['catalogo','imagen','consultar'])
    par.add_argument('--registro',type=Path,default=DIR_APP/'bitacora.json')
    par.add_argument('--archivo',type=Path)
    par.add_argument('--consulta',help='ID, referencia, SHA completo o URL')
    par.add_argument('--url')
    par.add_argument('--publicado-en')
    par.add_argument('--sha256')
    par.add_argument('--prefijo',help='ARQ-DIST-SUITE-TIPO-GRUPOS-VERSION-EDICION')
    par.add_argument('--emision',type=int,default=1)
    par.add_argument('--apply',action='store_true')
    args=par.parse_args(argv)
    if args.tipo=='consultar':
        if not args.consulta:par.error('Falta --consulta')
        filas=json.loads(args.registro.read_bytes())
        campos=('id','url_imagen','url_origen','fuente_publicacion','referencia','referencia_9_1','sha256','sha256_declarado')
        res=[r for r in filas if any(r.get(k)==args.consulta for k in campos)]
        if args.archivo:
            sha=suma(args.archivo)
            for r in res:
                r['coincide_local']=sha==(r.get('sha256') or r.get('sha256_declarado'))
        print(json.dumps(res,ensure_ascii=False,indent=2))
        return 0 if res and any(r.get('coincide_local',True) for r in res) else 1
    if not all((args.url,args.publicado_en,args.archivo,args.sha256)):par.error('Faltan URL, fecha, archivo o SHA-256.')
    url_publica(args.url)
    fecha=datetime.datetime.fromisoformat(args.publicado_en)
    if fecha.tzinfo is None or fecha>datetime.datetime.now(datetime.timezone.utc) or args.emision<1 or not args.url.startswith('https://'):
        raise ValueError('Se requieren una publicación efectiva con zona, una emisión positiva y HTTPS.')
    fecha=fecha.astimezone(datetime.timezone.utc)
    sha=suma(args.archivo)
    if sha!=args.sha256:raise ValueError('El SHA-256 local difiere del manifiesto.')
    if args.tipo=='imagen':
        if not re.fullmatch(r'[A-Z0-9_.]+(?:-[A-Z0-9_.]+){6}',args.prefijo or ''):raise ValueError('Se requieren siete campos del prefijo.')
        filas=[dict(id=args.archivo.name,sha256=sha,bytes=args.archivo.stat().st_size,prefijo=args.prefijo,
                    integridad='sha256_comprobado',modalidad='imagen_publicada')]
    else:
        raw=args.archivo.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('El catálogo cambió.')
        filas=list(origenes(valida_catalogo(json.loads(raw))))
    print('Plan de bitácora',len(filas),'SHA-256 local',sha)
    if not args.apply:return 0
    with urllib.request.urlopen(args.url,timeout=35) as rsp:
        if rsp.status!=200 or not rsp.url.startswith('https://') or hashlib.file_digest(rsp,'sha256').hexdigest()!=sha:
            raise ValueError('El contenido publicado difiere del manifiesto.')
    print('Registros',registra(args.registro,filas,fecha,args.url,sha,args.emision))
    return 0
