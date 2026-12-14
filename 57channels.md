57 Channels — Resumen Ejecutivo del Proyecto
1. Visión General
57 Channels es una plataforma de análisis y monitoreo de métricas para creadores de contenido en múltiples plataformas de video y streaming (YouTube, Kick, Twitch, Instagram y TikTok). El objetivo principal es proporcionar un dashboard unificado e inteligente que permita comparar el rendimiento, engagement y crecimiento de canales en diferentes ecosistemas.

2. Estado Actual (v0.2)
La versión actual del proyecto está completamente funcional y desplegada en producción.

Componente	Tecnología	Estado
Frontend	React	✅ Desplegado en Vercel
Backend	FastAPI (Python)	✅ Desplegado en Render
Base de datos	PostgreSQL (Neon)	✅ Desplegado
Integración YouTube	YouTube Data API v3	✅ Funcional
Monitoreo de canales	Agregar/eliminar por URL	✅ Funcional
Lista de videos	Métricas: views, likes, comments	✅ Funcional
Clasificación de contenido	Short, Live, Premiere, Video	✅ Funcional
País de origen	Bandera + nombre del país	✅ Funcional
Tendencias YouTube	Tabla por país/categoría	✅ Funcional
Eliminación de canales	Desde el frontend	✅ Funcional
3. Stack Tecnológico
Capa	Tecnología	Plataforma de despliegue
Frontend	React + CSS	Vercel
Backend	FastAPI (Python)	Render
Base de datos	PostgreSQL	Neon (serverless)
Tareas programadas	APScheduler	Integrado en backend
Futuro (async)	Celery + Redis	Para tareas pesadas
4. Hoja de Ruta
4.1. v0.3 — Integración de Kick (En curso)
Tarea	Estado	Prioridad
Modelos unificados (Channel, Content, DailyStats)	✅ Completado	Alta
Cliente Kick API	✅ Completado	Alta
Endpoints Kick (agregar, videos, live)	✅ Completado	Alta
Scheduler automático (APScheduler)	✅ Completado	Alta
Dashboard comparativo básico	🔄 En progreso	Media
Objetivo: Permitir el monitoreo de streamers de Kick junto con los canales de YouTube, con actualización automática cada 30 minutos.

4.2. v0.31 — Integración de Twitch
Tarea	Prioridad	Detalle
Cliente Twitch (OAuth)	🔴 Alta	Implementar autenticación App Access Token
Endpoints Twitch	🔴 Alta	Obtener canales, streams, VODs
Sincronización con scheduler	🟡 Media	Unir al ciclo de actualización automática
Métricas específicas	🟡 Media	Peak viewers, average viewers, game/category
Dashboard comparativo	🟡 Media	Comparar YouTube vs Kick vs Twitch
Objetivo: Incorporar la plataforma de streaming más grande del mercado, permitiendo comparativas entre las tres plataformas.

4.3. v0.4 — Análisis y Comparativas
Tarea	Prioridad	Detalle
Métricas de Engagement	🔴 Alta	Tasa de interacción (likes+comments/views)
Comparativa entre plataformas	🔴 Alta	Gráficos comparativos YouTube vs Kick vs Twitch
Ranking de crecimiento	🟡 Media	Streamers con mayor crecimiento de seguidores
Análisis por juego/categoría	🟡 Media	¿Qué juegos atraen más audiencia?
Alertas	🟢 Baja	Notificaciones cuando un streamer sube contenido
Exportar reportes	🟢 Baja	Generar PDF/CSV con datos de un período
Objetivo: Convertir 57 Channels en una herramienta de análisis avanzado, no solo de monitoreo.

4.4. v0.5 — Instagram + TikTok
Tarea	Prioridad	Detalle
Instagram Graph API	🟡 Media	OAuth + métricas de Reels/Posts
TikTok Business API	🟢 Baja	Proceso de revisión complejo
Dashboard unificado	🟡 Media	Comparar todas las plataformas
Objetivo: Cubrir el ecosistema completo de contenido en video, incluyendo formatos cortos.

5. Desafíos Técnicos Identificados
Desafío	Descripción	Solución Propuesta
Límites de API	YouTube: 10,000 unidades/día	Optimizar llamadas, caché, scheduler
Autenticación OAuth	Twitch, Kick (algunas rutas)	Implementar refresh tokens
Datos asíncronos	Muchas plataformas = muchas llamadas	Celery + Redis (v0.5)
Normalización de datos	Cada plataforma tiene métricas diferentes	Modelo unificado + mapeadores
Actualización en tiempo real	Datos stale entre actualizaciones	Scheduler cada 30 minutos
Escalabilidad	Más usuarios = más llamadas a APIs	Caché + límites por usuario
6. Preguntas para Brainstorming
#	Pregunta
1	¿Qué métricas consideras más valiosas para un streamer o creador de contenido?
2	¿Qué plataforma debería ser la prioridad después de Twitch?
3	¿Qué funcionalidad te gustaría añadir que no esté en la hoja de ruta?
4	¿Cómo ves la monetización del proyecto?
5	¿Qué tipo de análisis te parece más interesante: engagement, crecimiento, o rendimiento por contenido?
6	¿Deberíamos priorizar la automatización (más datos) o la experiencia de usuario (mejores visualizaciones)?
7. Estructura del Código (Backend)
text
backend/app/
├── main.py                 # FastAPI + CORS + Scheduler
├── models.py               # Modelos SQLAlchemy (unificados)
├── database.py             # Conexión a PostgreSQL
├── crud.py                 # Operaciones CRUD multiplataforma
├── config.py               # Variables de entorno
├── scheduler.py            # Tareas programadas (APScheduler)
│
├── youtube_api.py          # Cliente YouTube
├── kick_api.py             # Cliente Kick (v0.3)
├── twitch_api.py           # Cliente Twitch (v0.31)
│
└── routers/
    ├── videos.py           # Endpoints YouTube
    ├── kick.py             # Endpoints Kick
    ├── twitch.py           # Endpoints Twitch
    └── analytics.py        # Endpoints comparativos
8. Modelo de Datos Unificado
El modelo está diseñado para ser extensible y soportar cualquier plataforma futura.

Tablas Principales
Tabla	Descripción
channels	Información de canales/streamers (multiplataforma)
contents	Contenido: videos, streams, clips, reels, posts
daily_stats	Estadísticas diarias por canal y contenido
Campos Clave
Campo	Descripción
platform	youtube, kick, twitch, instagram, tiktok
platform_id	ID único en la plataforma origen
content_type	video, short, live, vod, reel, post
status	live, offline, upcoming, archived
9. Recursos y Enlaces
Recurso	Enlace
Repositorio	github.com/tu-usuario/vs-metrics
YouTube Data API	developers.google.com/youtube/v3
Kick API	https://kick.com/api/v2
Twitch API	dev.twitch.tv/docs/api
Documentación	docs/README.md
10. Próxima Reunión
Tema	Responsable	Estado
Priorización de v0.31 (Twitch)		Pendiente
Diseño del dashboard comparativo		Pendiente
Estrategia de caché y límites de API		Pendiente
División de tareas		Pendiente
📌 Nota final: Este documento resume el estado actual del proyecto y la hoja de ruta definida. Está abierto a discusión y ajustes durante el brainstorming con el equipo.

57 Channels v0.3 — Elaborado el 14 de abril de 2026

## Búsqueda de videos por canción

La pestaña **Buscar videos** consulta YouTube por artista y título. Muestra hasta 15 posibles coincidencias con enlace, canal, fecha de publicación y acumulados públicos de vistas, me gusta y comentarios. Un dato no publicado se distingue de cero. Las cifras no representan oyentes únicos, reproducciones en Ecuador ni emisiones de radio; tampoco se suman entre videos. Verificar la versión y el canal antes de citar un resultado.

El servidor reutiliza `YOUTUBE_API_KEY`. La búsqueda se ejecuta al enviar el formulario, se consulta el detalle en un solo lote y se guardan resultados por 15 minutos. Hay un tope de 40 consultas nuevas por proceso en 24 horas; no sustituye el límite del proyecto de Google ni un límite compartido entre réplicas. Los enlaces a otras plataformas no consultan sus APIs ni reportan sus cifras.
