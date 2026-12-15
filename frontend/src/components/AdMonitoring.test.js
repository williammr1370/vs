import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { Simulate } from 'react-dom/test-utils';
import AdMonitoring, { makeCsv, storageKey } from './AdMonitoring';

let node;
let root;
function mount() {
  root = createRoot(node);
  act(() => root.render(<AdMonitoring />));
}
function change(selector, value) {
  const input = node.querySelector(selector);
  act(() => {
    input.value = value;
    Simulate.change(input);
  });
}
function submit() {
  act(() => Simulate.submit(node.querySelector('form')));
}
beforeEach(() => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  window.localStorage.clear();
  node = document.createElement('div');
  document.body.append(node);
});
afterEach(() => {
  act(() => root.unmount());
  node.remove();
  delete global.IS_REACT_ACT_ENVIRONMENT;
});

test('records a library finding, restores it after remount, and filters it by source', () => {
  mount();
  change('[name="brand"]', 'Marca de prueba');
  change('[name="creative"]', 'Campaña verano');
  change('[name="url"]', 'https://example.com/anuncio');
  submit();
  expect(node.querySelector('li').textContent).toContain('Marca de prueba');
  expect(JSON.parse(window.localStorage.getItem(storageKey))[0].source).toBe('Biblioteca pública');
  act(() => root.unmount());
  mount();
  expect(node.querySelector('li a').href).toBe('https://example.com/anuncio');
  change('.ad-pilot-filters label:nth-child(3) select', 'Observado en una muestra');
  expect(node.querySelector('li')).toBeNull();
  expect(node.textContent).toContain('0 de 1 registros');
});

test('requires device for sample observations and does not accept executable evidence links', () => {
  mount();
  change('[name="brand"]', 'Marca');
  change('[name="creative"]', 'Pieza');
  change('[name="source"]', 'Observado en una muestra');
  submit();
  expect(window.localStorage.getItem(storageKey)).toBeNull();
  change('[name="device"]', 'TV conectada');
  change('[name="url"]', 'javascript:alert(1)');
  submit();
  expect(node.querySelector('[role="alert"]')).not.toBeNull();
  expect(window.localStorage.getItem(storageKey)).toBeNull();
  change('[name="url"]', '');
  submit();
  expect(JSON.parse(window.localStorage.getItem(storageKey))[0].device).toBe('TV conectada');
});

test('keeps unreadable local data intact', () => {
  window.localStorage.setItem(storageKey, '{broken');
  mount();
  expect(node.querySelector('button[type="submit"]').disabled).toBe(true);
  expect(window.localStorage.getItem(storageKey)).toBe('{broken');
});

test('escapes cells and neutralizes spreadsheet formulas', () => {
  const csv = makeCsv([{ date: '2026-12-14', brand: '=1+2', platform: 'YouTube', source: 'Biblioteca pública',
    device: 'No aplica', creative: 'A "B", C', url: '', notes: '' }]);
  expect(csv).toContain('"\'=1+2"');
  expect(csv).toContain('"A ""B"", C"');
});
