# Timestamp: 2026-12-12 | Version: 8.1-beta.1
# Author & Credits: https://www.alawise.es/1-s
"""Expose each minimal boot image even on a mirror with only the suite ZIP."""
from . import VERSION

BASE='https://aux-netboot.workspace-441958.chatgpt.site/downloads/'
MEDIOS=(
    ('aux-minimal-ipxe','x86_64','BIOS y UEFI','ipxe','.img'),
    ('aux-minimal-ipxe-i386','i386','BIOS de 32 bits','i386','.img'),
    ('aux-minimal-ipxe-aarch64','AArch64','UEFI de 64 bits','aarch64','.img.xz'),
    ('aux-minimal-ipxe-rpi4','Raspberry Pi 4','ARM64 · firmware Pi 4','aarch64-rpi4','.img.xz'),
)


def nombre(slug,ext):
    return 'aux-minimal-'+slug+'-'+VERSION+ext


def panel(web):
    # The hosted origin is the fallback. A local mirror must have both files.
    bloques=[]
    for _,rotulo,firmware,slug,ext in MEDIOS:
        nom=nombre(slug,ext)
        local=all((web/'downloads'/(nom+s)).is_file() for s in ('','.sha256'))
        url=('downloads/' if local else BASE)+nom
        bloques.append(f'<div><strong>{rotulo}</strong><small>{firmware}</small>'
                       f'<a href="{url}" download>Descargar {ext}</a>'
                       f'<a href="{url}.sha256">SHA-256</a></div>')
    return """<section id="minimas" aria-label="Arranques mínimos">
<style>
#minimas{background:#f7f7f3;color:#232820;border:1px solid #d4d6cf;border-radius:12px;margin:1.2rem 0;padding:clamp(14px,2vw,24px);text-align:left;font:15px/1.45 system-ui,sans-serif}
#minimas h2{margin:0 0 14px;color:inherit;font:bold 1.35rem/1.2 system-ui,sans-serif;letter-spacing:-.02em}
#minimas .aux-medios{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:10px}
#minimas .aux-medios>div{background:white;border:1px solid #dadcd5;border-radius:8px;padding:14px}
#minimas strong,#minimas small{display:block;color:#242923}
#minimas strong{font-size:1.05rem}
#minimas small{font-size:.85rem;margin:3px 0 12px}
#minimas a{display:inline-block;color:#943800;font:600 14px/1.4 system-ui,sans-serif;text-decoration:underline;text-underline-offset:3px;margin-right:10px}
#minimas a:hover{color:#592400}
#minimas p{color:#41473e;font:14px/1.5 system-ui,sans-serif;margin:12px 0 0}
</style>
<h2>Arranques mínimos · AUX v"""+VERSION+'''</h2><div class="aux-medios">'''+''.join(bloques)+'''</div>
<p>En ARM, comprobar el SHA-256 del archivo .xz antes de descomprimir. Grabar la imagen .img resultante. La variante Raspberry Pi 4 está pendiente de prueba en placa.</p>
</section>'''
