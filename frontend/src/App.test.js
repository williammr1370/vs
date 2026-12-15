import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { Simulate } from 'react-dom/test-utils';
import App from './App';
import { youtubeService } from './services/youtubeService';

jest.mock('./components/ChannelAnalytics', () => () => null);
jest.mock('./components/TrendingChart', () => () => null);
jest.mock('./services/youtubeService', () => ({
  youtubeService: { searchSongVideos: jest.fn() },
}));

let container;
let root;
beforeEach(() => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  container = document.createElement('div');
  document.body.append(container);
  root = createRoot(container);
  youtubeService.searchSongVideos.mockReset();
  act(() => root.render(<App />));
});
afterEach(() => {
  act(() => root.unmount());
  container.remove();
  delete global.IS_REACT_ACT_ENVIRONMENT;
});

test('opens the new tab and displays public results without inventing counts', async () => {
  const tab = [...container.querySelectorAll('nav button')].find((b) => b.textContent === 'Buscar videos');
  const section = container.querySelector('.song-search');
  expect(section.parentElement.hidden).toBe(true);
  act(() => tab.click());
  expect(section.parentElement.hidden).toBe(false);
  expect(youtubeService.searchSongVideos).not.toHaveBeenCalled();

  const [artist, song] = section.querySelectorAll('input');
  act(() => {
    artist.value = ' Artista ';
    Simulate.change(artist);
    song.value = 'Canción';
    Simulate.change(song);
  });
  youtubeService.searchSongVideos.mockResolvedValue({data: {videos: [{
    video_id: 'AAAAAAAAAAA', title: 'Video oficial', channel: 'Canal',
    views: 0, likes: null, comments: 2,
  }]}});
  await act(async () => Simulate.submit(section.querySelector('form')));

  expect(youtubeService.searchSongVideos).toHaveBeenCalledWith('Artista', 'Canción');
  const result = section.querySelector('.song-search-results li');
  expect(result.querySelector('a').href).toBe('https://www.youtube.com/watch?v=AAAAAAAAAAA');
  expect([...result.querySelectorAll('dd')].map((node) => node.textContent)).toEqual(['0', 'No disponible', '2']);
  expect(section.textContent).toContain('Son métricas globales de YouTube.');
});

test('opens the advertising pilot independently of the video search', () => {
  const tab = [...container.querySelectorAll('nav button')]
    .find((button) => button.textContent.trim() === 'Monitoreo de publicidad');
  act(() => tab.click());
  expect(tab.getAttribute('aria-pressed')).toBe('true');
  expect(container.querySelector('#ad-pilot-heading').textContent).toBe('Monitoreo de publicidad');
  expect(container.querySelector('.song-search').parentElement.hidden).toBe(true);
  expect(youtubeService.searchSongVideos).not.toHaveBeenCalled();
});
