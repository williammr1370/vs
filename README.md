# 57 Channels

Panel de analítica de canales y tendencias de video.

## Resumen de cambios · 14 de diciembre de 2026

- **Buscar videos:** nueva pestaña para buscar por artista y título de la canción. Muestra hasta 15 resultados de YouTube, con enlace, canal y fecha de publicación. [PR #1](https://github.com/williammr1370/vs/pull/1)
- **Métricas por video:** vistas, Me gusta y comentarios, cuando YouTube los publica. Si falta un dato, se muestra «No disponible», no cero. Son métricas globales de YouTube. [PR #3](https://github.com/williammr1370/vs/pull/3)
- **Otras plataformas:** se añadieron enlaces de búsqueda a Spotify, Apple Music, SoundCloud y TikTok. La pestaña no muestra métricas de esas plataformas ni mide emisiones de radio.
- **Despliegue:** se añadió al backend el controlador de PostgreSQL que faltaba para arrancar en Render. Se verificó en [producción](https://57channels.bmat.info/) que la búsqueda de «Juan Fernando Velasco» y «Chao Lola» devuelve resultados. [PR #2](https://github.com/williammr1370/vs/pull/2)
