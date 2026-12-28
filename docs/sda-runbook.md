# Actualización trimestral SDA

Desde la raíz, con Python 3.12 y Node 22, instalá las dependencias y ejecutá el flujo.

```sh
python -m pip install -r scripts/sda/requirements.txt
python scripts/sda/update.py
python -m unittest discover scripts/sda
npm ci
npm run build
python scripts/sda/check_build.py
npm run test:reports -- --dist dist/client
```

El build requiere LISTINGS_MEDIA_BASE_URL del sitio. Para repetir sin red usá --offline con los XLSX en data/sda/raw/<sha256>.xlsx. Los originales quedan excluidos de Git. El adaptador de XML Strict trabaja sobre una copia en memoria. La serie empieza en marzo de 2026 y acepta XLSX. Los XLSB anteriores requieren otro adaptador.

## Activación

Después de aprobar y fusionar el PR, ejecutá SDA quarterly data en Actions con dry_run activo sobre main. El calendario es domingo 22:17 UTC, lunes en Australia. Cada corrida queda en Actions con resumen y logs según la retención del repo. La ejecución manual de prueba no envía email, archiva ni abre PR.

Configurá en GitHub Actions Secrets antes de activar la corrida real:

* SDA_APP_ID y SDA_APP_PRIVATE_KEY de una GitHub App limitada a este repo con Contents y Pull requests en escritura. Su token temporal permite disparar CI sin aprobar ni fusionar.
* SDA_ARCHIVE_SAS con URL HTTPS de un contenedor Azure Blob privado y SAS de creación. Cada objeto usa su hash y se escribe condicionalmente. Verificá expiración, retención e identidad del contenedor. El manifiesto guarda la fecha y la URL de cada original.
* RESEND_API_KEY, SDA_FROM de un dominio verificado y SDA_TO del destinatario. Revisá también las notificaciones de fallos de Actions por si falla el correo.

## Si se detiene

* Salida 2 significa revisión pendiente. Mirá data/sda/review.md y los originales del manifiesto. Confirmá fechas, unidades, notas y celdas. Revisá también conclusiones y referencias históricas del informe 2026. No uses el total de P.9 como prueba de financiación. No asignes proveedores a septiembre desde P.3 con fecha incompatible.
* Para aceptar una variación confirmada, en una rama agregá en data/sda/reviews.json una clave con el SHA-256 completo cuyo valor sea un objeto con alerts (lista exacta del histórico) y reason (justificación documentada). Reprocesá y revisá el diff mediante PR. Las alertas aceptadas siguen visibles. Aceptar la alerta de P.3 deja proveedores sin dato. Las validaciones estructurales y de sumas no admiten excepciones en reviews.json.
* Salida 1 indica error. Verificá primero la página de suplementos, el formato y el índice de hojas. Si cambió la estructura, versioná el mapeo y agregá una prueba antes de procesar. Ante una revisión de NDIA conservá el original anterior, registrá el manifiesto histórico y verificá la nueva versión en una rama antes de reemplazar el registro activo. Volvé a comparar los trimestres posteriores.
* Si falla el archivo privado, el envío o la creación del PR, verificá permisos, expiración y los logs de Actions. No copies secretos en los logs. Un PR abierto para el mismo corte evita duplicados. Cerrado sin fusionar, revisá la rama remota antes de reintentar.
* Ante un fallo posterior al despliegue, revertí el PR por otro PR y comprobá la vista previa. Tras publicar, aplicá el procedimiento IndexNow del repo.

## Alcance

Los datos actuales alimentan el mapa, fichas estatales, tablas de estadísticas y snapshot, listings, Dataset y llms.txt. La narrativa del informe original, su metodología, comparaciones antiguas y el PDF conservan su período. El diccionario está en data/sda/README.md. El histórico de revisión incluye cortes retenidos que no se deben citar como cifras publicadas.
