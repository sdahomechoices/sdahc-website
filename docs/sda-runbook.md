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
* SDA_SHAREPOINT con un objeto JSON con las claves tenant, client, drive y folder. Son los identificadores de Entra, de la aplicación, de la biblioteca y de la carpeta Supplement P. No incluyas claves privadas, contraseñas ni tokens. La identidad federada de GitHub para main requiere Files.SelectedOperations.Selected y una autorización write sobre esa carpeta. Revalidá el subject con el endpoint actions/oidc/customization/sub del repo si cambia la configuración de GitHub.
* RESEND_API_KEY_2, SDA_FROM de un dominio verificado y SDA_TO del destinatario. Revisá también las notificaciones de fallos de Actions por si falla el correo.

## Si se detiene

* Salida 2 significa revisión pendiente. Mirá data/sda/review.md y los originales del manifiesto. Confirmá fechas, unidades, notas y celdas. Revisá también conclusiones y referencias históricas del informe 2026. No uses el total de P.9 como prueba de financiación. No asignes proveedores a septiembre desde P.3 con fecha incompatible.
* Para aceptar una variación confirmada, en una rama agregá en data/sda/reviews.json una clave con el SHA-256 completo cuyo valor sea un objeto con alerts (lista exacta del histórico) y reason (justificación documentada). Reprocesá y revisá el diff mediante PR. Las alertas aceptadas siguen visibles. Aceptar la alerta de P.3 deja proveedores sin dato. Las validaciones estructurales y de sumas no admiten excepciones en reviews.json.
* Salida 1 indica error. Verificá primero la página de suplementos, el formato y el índice de hojas. Si cambió la estructura, versioná el mapeo y agregá una prueba antes de procesar. Ante una revisión de NDIA conservá el original anterior, registrá el manifiesto histórico y verificá la nueva versión en una rama antes de reemplazar el registro activo. Volvé a comparar los trimestres posteriores.
* Si falla el archivo privado, el envío o la creación del PR, verificá permisos, expiración y los logs de Actions. No copies secretos en los logs. Un PR abierto para el mismo corte evita duplicados. Cerrado sin fusionar, revisá la rama remota antes de reintentar.
* Ante un fallo posterior al despliegue, revertí el PR por otro PR y comprobá la vista previa. Tras publicar, aplicá el procedimiento IndexNow del repo.

## Alcance

Los datos actuales alimentan el mapa, fichas estatales, tablas de estadísticas y snapshot, listings, Dataset y llms.txt. La narrativa del informe original, su metodología, comparaciones antiguas y el PDF conservan su período. El diccionario está en data/sda/README.md. El histórico de revisión incluye cortes retenidos que no se deben citar como cifras publicadas.

## Revisión humana y LinkedIn

El cambio de junio y septiembre se autorizó por hash en reviews.json a la espera de aclaraciones de la NDIA. En P.2 se tolera hasta AUD 1 de diferencia absoluta entre suma estatal y total nacional y se registra el residuo. Una diferencia mayor detiene el proceso. Las demás alertas futuras siguen activas.

1. Abrí Actions > SDA quarterly data > Run workflow y probá main con dry_run marcado. El modo de prueba no abre PR. Para una corrida normal se necesitan los secretos indicados arriba.
2. Cuando llegue un nuevo PR, revisá data/sda/review.md, la vista previa y los checks. Aceptá solo excepciones justificadas en reviews.json. El merge publica la web por Vercel.
3. Después de comprobar la fecha pública, abrí data/sda/linkedin/AAAA-MM-DD. Para cada tema copiá el texto en inglés australiano con iconos del archivo .txt. Seleccioná la página correcta en LinkedIn y publicá o programá. La creación de borradores es por plantilla, sin credenciales de LinkedIn.
4. Para regenerar una campaña corregida, ejecutá python scripts/sda/social.py. Los .txt se regeneran desde los datos aprobados.

## Dónde revisar

En GitHub, abrí Actions > SDA quarterly data > la última ejecución > Summary. La sección Configuration indica si cada secreto está presente. Un valor true confirma presencia, pero no prueba permisos, caducidad ni entrega. El diagnóstico también funciona en dry_run. No imprime valores de secretos.

El email de una nueva propuesta incluye un enlace al PR. Revisá el resumen, Files changed y la vista previa de Vercel. El botón Squash and merge en GitHub autoriza la publicación web. Una alerta de fallo enlaza a la ejecución para investigar. Si el servicio de correo no está disponible, consultá Actions directamente.

Guardá como favorito [LinkedIn](https://github.com/sdahomechoices/sdahc-website/tree/main/data/sda/linkedin). El índice de textos se actualiza con cada merge. El repositorio es público. No incluyas material confidencial.

Para el envío trimestral usá únicamente RESEND_API_KEY_2. Conservá la clave de la web por separado. Cuando ambos secretos de la app estén disponibles, el diagnóstico manual con dry_run solicita un token temporal limitado al repositorio para comprobar la instalación y los permisos. No crea PR ni envía correo. Si falta alguno, esa prueba se omite. Comprobá tanto Configuration como el resultado del paso Authenticate GitHub App.


## SharePoint

La carpeta de cada trimestre contiene un ZIP original, el registro JSON y una copia de consulta XLSX. SharePoint puede modificar metadatos de Office. Para reproducir el hash extraé el XLSX del ZIP y compará su SHA-256 con el registro. No sobrescribas archivos. La corrida verifica el ZIP y el JSON descargándolos de nuevo y bloquea la propuesta si difieren. Un hash nuevo crea otra versión con nombre distinto.

El diagnóstico manual con dry_run verifica el archivo existente sin escribir cuando hay configuración y no hay novedades. Si faltan permisos, comprobá la credencial federada de main, el consentimiento de la aplicación y la asignación de carpeta. En una corrida sin novedades y sin configuración se muestra una advertencia. Un trimestre nuevo requiere el archivo verificado antes de abrir el PR.
