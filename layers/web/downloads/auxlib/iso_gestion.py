# Timestamp: 2026-12-12 | Version: 8.1-beta.1
# Author & Credits: https://www.alawise.es/1-s
"""Prepare only reviewed local agent binaries. Enrollment requires an interactive login."""
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
from .common import suma, crea_si_falta, ejecuta


def prepara(manifiesto,destino=None):
    if not manifiesto:raise ValueError('Falta --gestion-manifest para osquery.rpm y osctrl-cli.')
    arc=Path(manifiesto).resolve(strict=True)
    archivos=json.loads(arc.read_bytes())
    if set(archivos)!={'osquery.rpm','osctrl-cli'}:
        raise ValueError('Se requieren osquery.rpm y osctrl-cli.')
    filas=[]
    for nombre,r in archivos.items():
        pth=(arc.parent/r['archivo']).resolve(strict=True)
        sha=r['sha256']
        if not pth.is_relative_to(arc.parent) or not pth.is_file() or suma(pth)!=sha:
            raise ValueError('Ruta o SHA-256 incorrecto: '+nombre)
        if destino:
            destino.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(pth,destino/nombre)
            if suma(destino/nombre)!=sha:raise ValueError('Copia incorrecta: '+nombre)
        filas.append(sha+'  '+nombre)
    if destino:(destino/'SHA256SUMS').write_text('\n'.join(filas)+'\n')


def fedora_grub(txt):
    patron=r'(?m)^([ \t]*(?:linuxefi|linux|linux16|append)\s+[^\n]*\binst\.stage2=[^\n]*)$'
    if not re.search(patron,txt):
        raise ValueError('Usar instalador Anaconda con inst.stage2. Seleccionar Xfce desde el perfil.')
    def activa(m):
        if 'inst.ks=' in m[1]:raise ValueError('El instalador ya tiene un Kickstart.')
        return m[1]+' inst.ks=cdrom:/aux/profile/installed.ks'
    return re.sub(patron,activa,txt)


def registrar():
    from .observe import prepara_enrolamiento
    if not sys.stdin.isatty() or os.geteuid()!=0 or not Path('/etc/aux/permite-registro-local').is_file():
        raise ValueError('Usar Registrar equipo AUX desde la sesión local de la imagen.')
    if subprocess.run(['systemctl','is-active','--quiet','osqueryd']).returncode==0:
        raise ValueError('El agente ya está activo. Revisar el registro en el hub elegido.')
    host=input('Host TLS de osctrl: ').strip()
    endpoints=input('Archivo JSON de endpoints: ').strip()
    ca=Path(input('Certificado CA: ').strip())
    secreto=Path(input('Ruta al archivo privado de enrolamiento: ').strip())
    for arc in (ca,secreto):
        meta=arc.lstat()
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid or arc.resolve()!=arc or meta.st_mode&0o022:
            raise ValueError('CA y secreto deben pertenecer a root y tener rutas absolutas protegidas.')
    if stat.S_IMODE(secreto.stat().st_mode)!=0o600:
        raise ValueError('El archivo privado requiere modo 0600.')
    plan=prepara_enrolamiento(host,endpoints,ca,secreto)
    conf=Path('/etc/aux/registro/osquery.flags')
    unidad=Path('/etc/systemd/system/osqueryd.service.d/50-aux.conf')
    binario=Path('/opt/osquery/bin/osqueryd')
    if not binario.is_file():raise ValueError('Falta el agente osqueryd.')
    flags=('\n'.join(plan['flags'])+'\n').encode()
    ini=f'[Service]\nExecStart=\nExecStart={binario} --flagfile={conf}\n'.encode()
    comandos=(['systemctl','daemon-reload'],['systemctl','enable','--now','osqueryd.service'])
    print('Activar agente para '+host)
    for cmd in comandos:ejecuta(cmd,False)
    if input('Escribir REGISTRAR para activar: ')!='REGISTRAR':return
    for pth,datos in ((conf,flags),(unidad,ini)):
        crea_si_falta(pth,datos)
        if pth.is_symlink() or pth.read_bytes()!=datos:raise ValueError('Conflicto de configuración: '+str(pth))
    for cmd in comandos:ejecuta(cmd,True)
    print('Agente activado. Confirmar el alta en el hub.')
