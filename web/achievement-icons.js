import { el, icon } from './elements.js';

const validIconPattern = /^[A-Za-z0-9_-]{1,128}\.(?:jpg|jpeg|png|webp)$/;
const iconCache = new Map();

function sanitizeIconMap(payload) {
  const result = Object.create(null);
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return result;
  for (const [apiName, filename] of Object.entries(payload)) {
    if (typeof filename === 'string' && validIconPattern.test(filename)) {
      result[apiName] = filename;
    }
  }
  return result;
}

export async function loadAchievementIcons(appId) {
  if (!/^\d+$/.test(appId)) return Object.create(null);
  if (iconCache.has(appId)) return iconCache.get(appId);
  const pending = (async () => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const url = new URL(`./achievement-icons/${encodeURIComponent(appId)}.json`, document.baseURI);
      const response = await fetch(url, { cache: 'no-cache', signal: controller.signal });
      if (!response.ok) {
        if (response.status !== 404) iconCache.delete(appId);
        return Object.create(null);
      }
      return sanitizeIconMap(await response.json());
    } catch {
      iconCache.delete(appId);
      return Object.create(null);
    } finally {
      clearTimeout(timeout);
    }
  })();
  iconCache.set(appId, pending);
  return pending;
}

export function achievementIcon(appId, iconFile) {
  const node = el('span', { className: 'achievement-icon', 'aria-hidden': 'true' }, icon('trophy'));
  if (!/^\d+$/.test(appId) || typeof iconFile !== 'string' || !validIconPattern.test(iconFile)) {
    return node;
  }
  const encodedApp = encodeURIComponent(appId);
  const encodedFile = encodeURIComponent(iconFile);
  const sources = [
    `https://shared.akamai.steamstatic.com/community_assets/images/apps/${encodedApp}/${encodedFile}`,
    `https://cdn.akamai.steamstatic.com/steamcommunity/public/images/apps/${encodedApp}/${encodedFile}`,
  ];
  let sourceIndex = 0;
  const image = el('img', {
    alt: '', loading: 'lazy', decoding: 'async', referrerpolicy: 'no-referrer', width: 56, height: 56,
    onerror: () => {
      if (++sourceIndex < sources.length) image.src = sources[sourceIndex];
      else image.remove();
    },
  });
  image.src = sources[0];
  node.append(image);
  return node;
}
