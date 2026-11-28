import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightThemeObsidian from 'starlight-theme-obsidian';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';

export default defineConfig({
  site: 'https://f1uxionf1uent.github.io',
  base: '/overgrowth-development-lab',
  markdown: {
    remarkPlugins: [remarkMath],
    rehypePlugins: [rehypeKatex],
  },
  integrations: [
    starlight({
      title: 'Overgrowth Development Lab',
      defaultLocale: 'root',
      locales: {
        root: {
          label: 'فارسی',
          lang: 'fa',
          dir: 'rtl',
        },
      },
      plugins: [starlightThemeObsidian()],
      customCss: ['./src/styles/persian-reading.css'],
      head: [
        {
          tag: 'link',
          attrs: {
            rel: 'stylesheet',
            href: 'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Vazirmatn:wght@400;500;600;700;800&display=swap',
          },
        },
        {
          tag: 'link',
          attrs: {
            rel: 'stylesheet',
            href: 'https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css',
          },
        },
        {
          tag: 'script',
          content: `
            document.addEventListener('DOMContentLoaded', () => {
              document.querySelectorAll('.odl-checklist').forEach((box) => {
                const key = 'odl_chk_' + box.dataset.lessonKey;
                let saved = {};
                try { saved = JSON.parse(localStorage.getItem(key) || '{}'); } catch {}
                box.querySelectorAll('input[type="checkbox"]').forEach((cb) => {
                  const step = cb.dataset.step;
                  cb.checked = !!saved[step];
                  cb.addEventListener('change', () => {
                    saved[step] = cb.checked;
                    localStorage.setItem(key, JSON.stringify(saved));
                  });
                });
              });
            });
          `,
        },
      ],
      social: [
        { icon: 'github', label: 'GitHub', href: 'https://github.com/F1uxionF1uent/overgrowth-development-lab' },
      ],
      sidebar: [
        { label: 'دوره یکپارچه (شروع از صفر)', autogenerate: { directory: 'course' } },
        { label: 'کارت‌های مفهوم (واژه‌نامه اتمی)', collapsed: true, autogenerate: { directory: 'knowledge/concepts' } },
        { label: 'شروع و دید کلی', collapsed: true, autogenerate: { directory: 'start' } },
        { label: 'طراحی بازی و جهان‌سازی', collapsed: true, autogenerate: { directory: 'design' } },
        { label: 'معماری و مهندسی موتور', collapsed: true, autogenerate: { directory: 'engineering' } },
        { label: 'آزمایشگاه‌ها و Manim', collapsed: true, autogenerate: { directory: 'labs' } },
        { label: 'پژوهش و گراف دانش', collapsed: true, autogenerate: { directory: 'research' } },
        { label: 'ممیزی و گزارش‌ها', collapsed: true, autogenerate: { directory: 'audit' } },
        { label: 'آرشیو مسیر جامع (U01–U24)', collapsed: true, autogenerate: { directory: 'universal' } },
        { label: 'آرشیو مسیر کاربردی (C01–C12)', collapsed: true, autogenerate: { directory: 'applied' } },
      ],
    }),
  ],
});
