# AUX 8.1-beta.1 · 12 de diciembre de 2026

Las primeras cuatro posiciones corresponden a x86_64, i386, AArch64 UEFI y Raspberry Pi 4. En ARM, el SHA-256 de descarga corresponde al archivo XZ y el campo imagen_sha256 a la imagen descomprimida. La fecha y los códigos anteriores se conservan en la bitácora. El campo de arquitectura acepta un modelo de placa. El prefijo de ejemplo `AARCH64.RPI4-AUX-MINIMAL-IMG-NETBOOT-V8.1.BETA.1-E01` identifica arquitectura, distribución, suite, tipo de artefacto, grupo de uso, versión y edición. A continuación figuran la fecha UTC de publicación AAAAMMDD, la emisión y el código de tres caracteres.

El código se calcula aplicando SHA-256 a los 32 bytes del digest original. Se toman los tres primeros caracteres de la representación Base64url del resultado. Si pertenecen a otro digest se añade un sufijo disponible en orden 0–9, A–Z, a–z. La comparación de integridad utiliza siempre el digest completo.

## Catálogo semanal

Miércoles de propuestas, jueves de pruebas, sábado de publicación. Cada corrección urgente tiene fecha y emisión propias. Una propuesta de Gemini y Avatar se revisa en el esquema de catálogo AUX vigente y se conserva junto con su menú original. Ejecutar el plan antes de aplicar.

```sh
./aux catalog import --input /ruta/catalog.json --menu /ruta/menu.ipxe
./aux catalog import --input /ruta/catalog.json --menu /ruta/menu.ipxe --apply
./aux checkstatus --apply
./aux generate --apply
```

Las dos rutas públicas de catalog.json deben coincidir byte a byte con el catálogo de trabajo. En el servidor de root se contrasta con `/root/.config/aux/catalog.json`. Los originales quedan en `propuestas/`. Los datos derivados del inventario figuran en `catalog-view.json`. La copia aceptada de Avatar conserva su contenido en `menu.ipxe`. El menú generado queda en `menu-aux.ipxe`. Si falla un resolver se conserva la versión anterior. Los 69 perfiles de Ei mantienen su procedencia y sus metadatos.

## Bitácora

`./aux bitacora consultar --consulta ID` permite buscar por ID, referencia, URL o digest completo. La opción `--archivo` coteja una copia local. El registro de imágenes exige un manifiesto revisado, un archivo local y una lectura HTTPS coincidentes. Las propuestas por URL registran el digest declarado y dejan la comprobación del contenido pendiente. Los tiempos de mantenimiento y de soporte desconocidos quedan en null.

## Arranque y gestión

X86_64 reutiliza la imagen mínima publicada. I386 usa BIOS. AARCH64 y AARCH64.RPI4 usan UEFI. El archivo de medios detalla el commit de iPXE y el firmware de Pi 4. La prueba en QEMU alcanzó iPXE y DHCP en las tres arquitecturas genéricas. Siguen pendientes el menú remoto, el login y la prueba en placa. Pi 5 requiere una imagen propia.

Para Fedora, usar un instalador Anaconda con inst.stage2 y elegir Xfce en el selector de paquetes. En modo ISO, AUX Assist está preseleccionado. El parámetro --gestion-manifest recibe un JSON con dos entradas, osquery.rpm y osctrl-cli. Cada entrada contiene archivo y sha256. Usar binarios revisados para el destino. El perfil deja osqueryd desactivado. Tras iniciar sesión, «Registrar equipo AUX» solicita servidor, endpoints, certificado y ruta del secreto privado. La activación requiere confirmación explícita. La instalación completa sigue pendiente de prueba.

El presupuesto de la suite es de 32.000.000 bytes de fuentes. Los medios IMG e ISO y la matrioshka se contabilizan aparte. Los self-assamblers continúan en fase experimental.
