# 57 Channels

Panel de analítica de canales y tendencias de video.

## Resumen de cambios · 14 de diciembre de 2026

- **Buscar videos:** nueva pestaña para buscar por artista y título de la canción. Muestra hasta 15 resultados de YouTube, con enlace, canal y fecha de publicación. [PR #1](https://github.com/williammr1370/vs/pull/1)
- **Métricas por video:** vistas, Me gusta y comentarios, cuando YouTube los publica. Si falta un dato, se muestra «No disponible», no cero. Son métricas globales de YouTube. [PR #3](https://github.com/williammr1370/vs/pull/3)
- **Otras plataformas:** se añadieron enlaces de búsqueda a Spotify, Apple Music, SoundCloud y TikTok. La pestaña no muestra métricas de esas plataformas ni mide emisiones de radio.
- **Despliegue:** se añadió al backend el controlador de PostgreSQL que faltaba para arrancar en Render. Se verificó en [producción](https://57channels.bmat.info/) que la búsqueda de «Juan Fernando Velasco» y «Chao Lola» devuelve resultados. [PR #2](https://github.com/williammr1370/vs/pull/2)

## Piloto de monitoreo de publicidad (Perú)

En la pestaña **Monitoreo de publicidad**, registra manualmente la marca, la pieza, la fecha, la plataforma, la fuente y, cuando corresponda, el dispositivo. El enlace de evidencia y las notas son opcionales. Puedes editar registros, filtrarlos por marca, plataforma o fuente y exportar la selección a CSV.

Distingue entre biblioteca pública, observación en una muestra y reporte de una cuenta autorizada. Un registro no equivale a impresiones, alcance ni inversión. No hay recolección automática ni conexión con cuentas publicitarias.

El historial vive en el almacenamiento local del navegador y del dominio que estás usando. No se sincroniza con otros dispositivos o colaboradores; si borras los datos del sitio perderás el historial. Exporta el CSV para conservar una copia. No uses esta versión para guardar datos confidenciales. Un registro compartido requerirá autenticación y almacenamiento en el servidor.
