import { describe, it, expect } from 'vitest';
import { createSSRApp } from 'vue';
import { renderToString } from 'vue/server-renderer';
import Icon from './Icon.vue';
import { IconSearch } from './index.js';

const render = (comp, props) => renderToString(createSSRApp(comp, props));

describe('Icon', () => {
  it('is decorative by default', async () => {
    const html = await render(IconSearch);
    expect(html).toContain('aria-hidden="true"');
    expect(html).not.toContain('role=');
    expect(html).not.toContain('<title');
    expect(html).toContain('stroke="currentColor"');
    expect(html).toContain('stroke-width="1.75"');
    expect(html).toContain('width="24"');
  });

  it('with title becomes an accessible image', async () => {
    const html = await render(IconSearch, { title: 'Search', size: 16 });
    expect(html).toContain('role="img"');
    expect(html).toContain('<title>Search</title>');
    expect(html).not.toContain('aria-hidden');
    expect(html).toContain('width="16"');
  });

  it('base Icon behaves the same', async () => {
    expect(await render(Icon)).toContain('aria-hidden="true"');
  });
});
