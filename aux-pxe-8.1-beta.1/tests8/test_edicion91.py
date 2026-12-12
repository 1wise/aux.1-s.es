# Timestamp: 2026-12-12 | Version: 8.1-beta.1
# Author & Credits: https://www.alawise.es/1-s
"""Regression coverage for immutable proposals and full hash checks."""
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from auxlib import bitacora, catalog_v8, edition
from auxlib.iso_gestion import fedora_grub, prepara


class Edicion(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.cat=self.dir/'catalog.json'
        self.ent={'id':'minimo','policy':'004','family':'aux','release':'8.1',
                  'kind':'usb','architecture':'i386','original_url':'https://example.org/aux.img'}
        catalog_v8.guarda(self.cat,{'entries':[self.ent]})

    def test_destino_publico(self):
        from auxlib.catalog_audit import destino_publico
        self.assertEqual(destino_publico('https://example.org/aux.img?sig=fixture#url'), 'https://example.org/aux.img')

    def test_pareja(self):
        origen=self.dir/'crawler.json'
        menu=self.dir/'avatar.ipxe'
        menu.write_bytes(b'#!ipxe\r\necho Avatar\r\n')
        nuevo=dict(self.ent,id='otro',verification={'uefi_boot':'passed'})
        origen.write_text(json.dumps({'schema':catalog_v8.SCHEMA,'entries':[nuevo]}))
        def aplica():
            edition.importa_pareja(self.cat,catalog_v8.carga(self.cat),origen,menu,True)
        aplica()
        primero=self.cat.read_bytes()
        aplica()
        self.assertEqual(primero,self.cat.read_bytes())
        raw,cat,recibido=edition.entrada_publica(SimpleNamespace(catalog_file=self.cat))
        self.assertEqual((primero,menu.read_bytes()),(raw,recibido))
        self.assertEqual([e['id'] for e in cat['entries']],['minimo','otro'])
        self.assertNotEqual(cat['entries'][1]['verification'].get('uefi_boot'),'passed')
        (self.dir/'propuestas'/(edition.digest(menu.read_bytes())+'.ipxe')).write_bytes(b'#!ipxe\nexit\n')
        with self.assertRaises(ValueError):
            edition.entrada_publica(SimpleNamespace(catalog_file=self.cat))

    def test_lectura(self):
        arc=self.dir/'minimo.img'
        arc.write_bytes(b'AUX')
        registro=self.dir/'bitacora.json'
        registro.write_text('[]')
        url='https://example.org/minimo.img'
        args=['imagen','--registro',str(registro),'--archivo',str(arc),'--sha256',edition.digest(b'AUX'),
              '--url',url,'--publicado-en','2026-12-11T00:00:00Z','--prefijo','I386-AUX-MINIMAL-IMG-NETBOOT-V8.1-E01','--apply']
        def respuesta(datos):
            rsp=io.BytesIO(datos)
            rsp.status=200
            rsp.url=url
            return rsp
        with patch('urllib.request.urlopen',return_value=respuesta(b'error')),self.assertRaises(ValueError):
            bitacora.main(args)
        self.assertEqual(json.loads(registro.read_text()),[])
        for _ in range(2):
            with patch('urllib.request.urlopen',return_value=respuesta(b'AUX')):
                bitacora.main(args)
        filas=json.loads(registro.read_text())
        self.assertEqual(len(filas),1)
        self.assertEqual(filas[0]['sha256'],edition.digest(b'AUX'))

    def test_colision(self):
        sha=edition.digest(b'AUX')
        codigo=bitacora.codigo(sha,[])
        self.assertEqual(bitacora.codigo(sha,[{'sha256':'0'*64,'codigo_sha':codigo}]),codigo+'0')

    def test_instalador(self):
        self.assertIn('inst.ks=cdrom:',fedora_grub('linux /vmlinuz inst.stage2=LABEL=FEDORA\n'))
        with self.assertRaises(ValueError):fedora_grub('linux /vmlinuz rd.live.image\n')
        datos={}
        for n in ('osquery.rpm','osctrl-cli'):
            (self.dir/n).write_text(n)
            datos[n]={'archivo':n,'sha256':edition.digest(n.encode())}
        arc=self.dir/'gestion.json'
        arc.write_text(json.dumps(datos))
        prepara(arc,self.dir/'out')
        self.assertTrue((self.dir/'out/SHA256SUMS').is_file())
        (self.dir/'osctrl-cli').write_text('changed')
        with self.assertRaises(ValueError):prepara(arc)
