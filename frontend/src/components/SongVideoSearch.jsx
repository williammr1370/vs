import React, { useState } from 'react';
import { youtubeService } from '../services/youtubeService';
import './SongVideoSearch.css';

const counts = new Intl.NumberFormat('es-EC');
const dates = new Intl.DateTimeFormat('es-EC', { dateStyle: 'medium', timeZone: 'UTC' });
const displayCount = (value) => value == null ? 'No disponible' : counts.format(value);

export default function SongVideoSearch() {
  const [artist, setArtist] = useState('');
  const [song, setSong] = useState('');
  const [state, setState] = useState({ kind: 'idle' });

  async function submit(event) {
    event.preventDefault();
    const a = artist.trim();
    const s = song.trim();
    if (!a || !s || state.kind === 'loading') return;
    setState({ kind: 'loading' });
    try {
      const { data } = await youtubeService.searchSongVideos(a, s);
      setState({ kind: 'done', artist: a, song: s, videos: data.videos });
    } catch (error) {
      const detail = error.response?.data?.detail;
      setState({
        kind: 'error',
        message: typeof detail === 'string' ? detail : 'No se pudo consultar YouTube. Intenta de nuevo.',
      });
    }
  }

  const query = encodeURIComponent([artist.trim(), song.trim()].join(' '));
  const otherSources = [
    ['Spotify', 'https://open.spotify.com/search/' + query],
    ['Apple Music Ecuador', 'https://music.apple.com/ec/search?term=' + query],
    ['SoundCloud', 'https://soundcloud.com/search/sounds?q=' + query],
    ['TikTok', 'https://www.tiktok.com/search?q=' + query],
  ];

  return (
    <section className="song-search" aria-labelledby="song-search-heading">
      <h2 id="song-search-heading">Buscar videos de una canción</h2>
      <p>Consulta métricas públicas de YouTube por video. No son cifras de Ecuador ni evidencia de emisiones radiales.</p>
      <form className="song-search-form" onSubmit={submit}>
        <label>Artista
          <input value={artist} onChange={(event) => setArtist(event.target.value)} maxLength={120} required />
        </label>
        <label>Título de la canción
          <input value={song} onChange={(event) => setSong(event.target.value)} maxLength={120} required />
        </label>
        <button type="submit" disabled={state.kind === 'loading' || !artist.trim() || !song.trim()}>
          {state.kind === 'loading' ? 'Buscando…' : 'Buscar en YouTube'}
        </button>
      </form>
      <div role="status" aria-live="polite">
        {state.kind === 'loading' && <p>Consultando YouTube…</p>}
        {state.kind === 'done' && (
          <p>{state.videos.length
            ? <>{state.videos.length} posibles coincidencias para <strong>{state.artist} / {state.song}</strong>. Verifica el canal y la versión antes de reportarlas.</>
            : <>No encontramos videos para <strong>{state.artist} / {state.song}</strong>. Prueba otra variante del nombre.</>}
          </p>
        )}
      </div>
      {state.kind === 'error' && <p role="alert">{state.message}</p>}
      {state.kind === 'done' && state.videos.length > 0 && (
        <ul className="song-search-results">
          {state.videos.map((video) => {
            const id = encodeURIComponent(video.video_id);
            const published = video.published_at ? new Date(video.published_at) : null;
            return (
              <li key={video.video_id}>
                <img src={'https://i.ytimg.com/vi/' + id + '/mqdefault.jpg'} alt="" loading="lazy" />
                <div>
                  <a href={'https://www.youtube.com/watch?v=' + id} target="_blank" rel="noopener noreferrer">
                    {video.title}
                  </a>
                  <p>{video.channel}{published && !Number.isNaN(published.valueOf()) ? ' · ' + dates.format(published) : ''}</p>
                  <dl>
                    <div><dt>Vistas</dt><dd>{displayCount(video.views)}</dd></div>
                    <div><dt>Me gusta</dt><dd>{displayCount(video.likes)}</dd></div>
                    <div><dt>Comentarios</dt><dd>{displayCount(video.comments)}</dd></div>
                  </dl>
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {artist.trim() && song.trim() && (
        <aside className="song-search-sources" aria-label="Otras plataformas">
          <h3>Comprobar en otras plataformas</h3>
          <p>Estas búsquedas abren cada plataforma; no importan ni estiman sus cifras.</p>
          <ul>
            {otherSources.map(([name, href]) => (
              <li key={name}><a href={href} target="_blank" rel="noopener noreferrer">{name}</a></li>
            ))}
          </ul>
        </aside>
      )}
    </section>
  );
}
