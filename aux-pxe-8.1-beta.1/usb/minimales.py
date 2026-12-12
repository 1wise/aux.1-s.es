#!/usr/bin/env python3
# Timestamp: 2026-12-12 | Version: 8.1-beta.1
# Author & Credits: https://www.alawise.es/1-s
"""Build candidates offline from pinned inputs in a new directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import struct
import subprocess
import tempfile
import zipfile

USB=Path(__file__).resolve().parent
INFO=json.loads((USB/'build-info.json').read_bytes())
PI_SHA='ca9973e2a7a546b3df871cfb7382e656829114b6dfa424f40dc67cc90a217d88'
PI_URL='https://github.com/pftf/RPi4/releases/download/v1.53/RPi4_UEFI_Firmware_v1.53.zip'


def suma(pth):
    with pth.open('rb') as flujo:
        return hashlib.file_digest(flujo,'sha256').hexdigest()


def ejecuta(*args):
    cmd=list(map(str,args))
    print(shlex.join(cmd),flush=True)
    subprocess.run(cmd,check=True)


def fat32(img,fuente,tmp):
    # Both firmware paths require a FAT partition and a removable UEFI boot path.
    cab=bytearray(512)
    struct.pack_into('<B3sB3sII',cab,446,128,b'\xfe\xff\xff',12,b'\xfe\xff\xff',2048,161792)
    cab[510:]=b'\x55\xaa'
    with img.open('xb') as f:
        f.write(cab)
        f.truncate(83886080)
    vol=str(img)+'@@1048576'
    ejecuta('mformat','-i',vol,'-F','-T','161792','-H','2048','-v','AUXBOOT','::')
    ejecuta('mcopy','-i',vol,'-s',*sorted(fuente.iterdir()),'::/')
    for p in fuente.rglob('*'):
        if p.is_file():
            ejecuta('mcopy','-o','-i',vol,'::/'+p.relative_to(fuente).as_posix(),tmp/'copia')
            if suma(tmp/'copia')!=suma(p):
                raise ValueError('Lectura FAT distinta: '+p.name)


def main():
    par=argparse.ArgumentParser(description=__doc__)
    for arg in ('ipxe','pi-firmware','output'):
        par.add_argument('--'+arg,type=Path,required=True)
    cfg=par.parse_args()
    if suma(cfg.pi_firmware)!=PI_SHA or suma(USB/'aux-ipxe-usb.img')!=INFO['sha256']:
        raise ValueError('Firmware o mínima x86 con SHA-256 distinto.')
    if cfg.output.exists():
        raise ValueError('Destino ya existente.')
    with tempfile.TemporaryDirectory(dir=cfg.output.parent) as nombre:
        tmp=Path(nombre).resolve()
        src=tmp/'ipxe'
        ejecuta('git','clone','-q','--no-local','--no-checkout',cfg.ipxe.resolve(),src)
        ejecuta('git','-C',src,'checkout','-q','--detach',INFO['source_commit'])
        out=tmp/'imagenes'
        out.mkdir()
        boot=tmp/'bootstrap.ipxe'
        boot.write_bytes((USB/'bootstrap.ipxe').read_bytes().replace(b'BIOS or x86_64 UEFI',b'AUX v8.1-beta.1'))
        for target,opts in [('bin-i386-pcbios/ipxe.usb',[]),('bin-arm64-efi/ipxe.efi',['CROSS_COMPILE=aarch64-linux-gnu-'])]:
            if os.environ.get('HOST_CFLAGS'):
                opts.append('HOST_CFLAGS='+os.environ['HOST_CFLAGS'])
            ejecuta('make','-C',src/'src','-j4','-s',target,*opts,'EMBED='+str(boot))
        shutil.copyfile(src/'src/bin-i386-pcbios/ipxe.usb',out/'aux-minimal-I386.img')
        shutil.copyfile(USB/'aux-ipxe-usb.img',out/'aux-minimal-X86_64.img')
        fat=tmp/'fat'
        efi=fat/'EFI/BOOT/BOOTAA64.EFI'
        efi.parent.mkdir(parents=True)
        shutil.copyfile(src/'src/bin-arm64-efi/ipxe.efi',efi)
        fat32(out/'aux-minimal-AARCH64.img',fat,tmp)
        with zipfile.ZipFile(cfg.pi_firmware) as z:
            z.extractall(fat)
        fat32(out/'aux-minimal-AARCH64.RPI4.img',fat,tmp)
        filas=[dict(archivo=p.name,bytes=p.stat().st_size,sha256=suma(p),arranque='pendiente') for p in sorted(out.glob('*.img'))]
        meta=dict(version='8.1-beta.1',ipxe_commit=INFO['source_commit'],pi4_firmware=PI_URL,pi4_firmware_sha256=PI_SHA,imagenes=filas)
        (out/'CANDIDATAS.json').write_text(json.dumps(meta,indent=2)+'\n')
        out.rename(cfg.output)


if __name__=='__main__':
    main()
