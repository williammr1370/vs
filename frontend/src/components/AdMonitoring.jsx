import React, { useState } from 'react';
import './AdMonitoring.css';

export const storageKey = '57channels.ad-monitor.v1';
const google = 'https://adstransparency.google.com/?region=PE';
const meta = 'https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=PE';
const platforms = ['YouTube', 'Facebook', 'Instagram', 'Pluto TV', 'Otro VOD', 'Otro'];
const sources = ['Biblioteca pública', 'Observado en una muestra', 'Reporte de una cuenta autorizada'];
const devices = ['Web', 'Móvil', 'TV conectada', 'No aplica'];
const columns = [
  ['date', 'Fecha en Perú'], ['brand', 'Marca'], ['platform', 'Plataforma'],
  ['source', 'Fuente'], ['device', 'Dispositivo'], ['creative', 'Pieza o campaña'],
  ['url', 'Enlace de evidencia'], ['notes', 'Notas'],
];

function todayInPeru() {
  const parts = new Intl.DateTimeFormat('en', {
    timeZone: 'America/Lima', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(new Date()).reduce((result, part) => ({ ...result, [part.type]: part.value }), {});
  return [parts.year, parts.month, parts.day].join('-');
}

function blankForm() {
  return { date: todayInPeru(), brand: '', platform: platforms[0], source: sources[0],
    device: devices[3], creative: '', url: '', notes: '' };
}

function safeUrl(value) {
  if (!value) return '';
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url.href : '';
  } catch {
    return '';
  }
}

function initialRecords() {
  try {
    const saved = window.localStorage.getItem(storageKey);
    if (saved === null) return { records: [], unavailable: false };
    const parsed = JSON.parse(saved);
    if (!Array.isArray(parsed) || parsed.some((row) => !row ||
      typeof row.id !== 'string' || columns.some(([key]) => typeof row[key] !== 'string'))) {
      return { records: [], unavailable: true };
    }
    return { records: parsed, unavailable: false };
  } catch {
    return { records: [], unavailable: true };
  }
}

function csvCell(value) {
  // Keep data entered by users from being interpreted as Excel formulas.
  const safe = /^[\s\uFEFF]*[=+@-]|^[\t\r\n]/.test(value) ? "'" + value : value;
  return '"' + safe.replace(/"/g, '""') + '"';
}

export function makeCsv(records) {
  const rows = [columns.map(([, label]) => label), ...records.map((record) =>
    columns.map(([key]) => record[key]))];
  return '\uFEFF' + rows.map((row) => row.map(csvCell).join(',')).join('\r\n');
}

export default function AdMonitoring() {
  const [saved, setSaved] = useState(initialRecords);
  const [form, setForm] = useState(blankForm);
  const [platformFilter, setPlatformFilter] = useState('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [brandFilter, setBrandFilter] = useState('');
  const [editing, setEditing] = useState(null);
  const [message, setMessage] = useState(null);
  const matches = saved.records
    .filter((row) => (!platformFilter || row.platform === platformFilter) &&
      (!sourceFilter || row.source === sourceFilter) &&
      row.brand.toLocaleLowerCase('es-PE').includes(brandFilter.trim().toLocaleLowerCase('es-PE')))
    .sort((a, b) => b.date.localeCompare(a.date));

  function field(event) {
    const { name, value } = event.target;
    setForm((previous) => ({ ...previous, [name]: value }));
  }

  function reset() {
    setEditing(null);
    setForm(blankForm());
  }

  function persist(records) {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(records));
      setSaved({ records, unavailable: false });
      return true;
    } catch {
      setMessage({ error: true, text: 'No se pudo guardar. Revisa el almacenamiento de este navegador.' });
      return false;
    }
  }

  function submit(event) {
    event.preventDefault();
    if (saved.unavailable) return;
    const record = Object.fromEntries(columns.map(([key]) => [key, form[key].trim()]));
    const url = safeUrl(record.url);
    if (!record.brand || !record.creative || !record.date ||
        (record.source === sources[1] && record.device === devices[3]) ||
        (record.url && !url)) {
      setMessage({ error: true, text: 'Completa la marca, la pieza y la fecha. Si observaste el anuncio, elige el dispositivo. Usa un enlace HTTP o HTTPS sin credenciales.' });
      return;
    }
    record.url = url;
    const id = editing || (window.crypto?.randomUUID?.() ?? String(Date.now()) + '-' + Math.random());
    const records = editing
      ? saved.records.map((row) => row.id === id ? { ...record, id } : row)
      : [{ ...record, id }, ...saved.records];
    if (persist(records)) {
      setMessage({ error: false, text: editing ? 'Registro actualizado.' : 'Anuncio guardado en este navegador.' });
      reset();
    }
  }

  function exportCsv() {
    const url = URL.createObjectURL(new Blob([makeCsv(matches)], { type: 'text/csv;charset=utf-8;' }));
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = '57-channels-publicidad-peru.csv';
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <section className="ad-pilot" aria-labelledby="ad-pilot-heading">
      <span className="ad-pilot-tag">Piloto manual · Perú</span>
      <h2 id="ad-pilot-heading">Monitoreo de publicidad</h2>
      <p>Registra anuncios encontrados en bibliotecas públicas, observados en una muestra o reportados por una cuenta autorizada. Estos registros no estiman impresiones ni alcance.</p>
      <p className="ad-pilot-notice">Los registros se guardan solo en este navegador. No se comparten ni se sincronizan. Exporta el CSV para conservar una copia y no adjuntes datos confidenciales.</p>
      <div className="ad-pilot-links">
        <a href={google} target="_blank" rel="noopener noreferrer">Google: anuncios en Perú</a>
        <a href={meta} target="_blank" rel="noopener noreferrer">Meta: anuncios activos en Perú</a>
      </div>
      {saved.unavailable && <p role="alert">No se puede leer el historial local. El guardado está deshabilitado para no sobrescribirlo.</p>}
      <form className="ad-pilot-form" onSubmit={submit} aria-label="Registro de anuncio">
        <label>Fecha en Perú<input name="date" type="date" required value={form.date} onChange={field} /></label>
        <label>Marca<input name="brand" maxLength={100} required value={form.brand} onChange={field} /></label>
        <label>Plataforma<select name="platform" aria-label="Plataforma" value={form.platform} onChange={field}>{platforms.map((item) => <option key={item}>{item}</option>)}</select></label>
        <label>Fuente<select name="source" aria-label="Fuente" value={form.source} onChange={field}>{sources.map((item) => <option key={item}>{item}</option>)}</select></label>
        <label>Dispositivo<select name="device" aria-label="Dispositivo" value={form.device} onChange={field}>{devices.map((item) => <option key={item}>{item}</option>)}</select></label>
        <label>Pieza o campaña<input name="creative" maxLength={180} required value={form.creative} onChange={field} /></label>
        <label>Enlace de evidencia (opcional)<input name="url" type="url" maxLength={1500} value={form.url} onChange={field} /></label>
        <label>Notas (opcional)<input name="notes" maxLength={500} value={form.notes} onChange={field} /></label>
        <div className="ad-pilot-actions">
          <button type="submit" disabled={saved.unavailable}>{editing ? 'Guardar cambios' : 'Guardar anuncio'}</button>
          {editing && <button type="button" onClick={reset}>Cancelar edición</button>}
        </div>
      </form>
      {message && <p role={message.error ? 'alert' : 'status'}>{message.text}</p>}
      <h3>Registros del piloto</h3>
      <div className="ad-pilot-filters">
        <label>Filtrar marca<input value={brandFilter} onChange={(event) => setBrandFilter(event.target.value)} /></label>
        <label>Filtrar plataforma<select aria-label="Filtrar plataforma" value={platformFilter} onChange={(event) => setPlatformFilter(event.target.value)}><option value="">Todas</option>{platforms.map((item) => <option key={item}>{item}</option>)}</select></label>
        <label>Filtrar fuente<select aria-label="Filtrar fuente" value={sourceFilter} onChange={(event) => setSourceFilter(event.target.value)}><option value="">Todas</option>{sources.map((item) => <option key={item}>{item}</option>)}</select></label>
        <button type="button" disabled={!matches.length} onClick={exportCsv}>Exportar resultados a CSV</button>
      </div>
      <p aria-live="polite">{matches.length} de {saved.records.length} registros</p>
      {matches.length > 0 && (
        <ul className="ad-pilot-records">
          {matches.map((row) => (
            <li key={row.id}>
              <strong>{row.brand} · {row.creative}</strong>
              <p>{row.date} · {row.platform} · {row.source}{row.device !== devices[3] && ' · ' + row.device}</p>
              {row.notes && <p>{row.notes}</p>}
              <div className="ad-pilot-actions">
                {safeUrl(row.url) && <a href={safeUrl(row.url)} target="_blank" rel="noopener noreferrer">Ver evidencia</a>}
                <button type="button" onClick={() => { setForm(row); setEditing(row.id); setMessage(null); document.querySelector('.ad-pilot input[name="brand"]')?.focus(); }}>Editar</button>
                <button type="button" onClick={() => {
                  if (window.confirm('¿Eliminar este registro del navegador?') &&
                      persist(saved.records.filter((record) => record.id !== row.id))) {
                    if (editing === row.id) reset();
                    setMessage({ error: false, text: 'Registro eliminado.' });
                  }
                }}>Eliminar</button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
