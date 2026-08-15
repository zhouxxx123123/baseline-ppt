#!/usr/bin/env node
// SPDX-License-Identifier: AGPL-3.0-only
import { pathToFileURL } from 'node:url';
import path from 'node:path';

function parseArgs(argv) {
  const args = { target: null, selector: '[data-slide-id]', viewports: '1600x900,390x844', minFont: 16 };
  for (let i = 0; i < argv.length; i += 1) {
    const value = argv[i];
    if (!args.target && !value.startsWith('--')) args.target = value;
    else if (value === '--selector') args.selector = argv[++i];
    else if (value === '--viewports') args.viewports = argv[++i];
    else if (value === '--min-font') args.minFont = Number(argv[++i]);
    else throw new Error(`Unknown argument: ${value}`);
  }
  if (!args.target) throw new Error('Usage: validate_render.mjs <html-path-or-url> [--viewports 1600x900,390x844]');
  const viewports = args.viewports.split(',').map((item) => {
    const match = item.trim().match(/^(\d+)x(\d+)$/);
    if (!match) throw new Error(`Invalid viewport: ${item}`);
    return { width: Number(match[1]), height: Number(match[2]), label: item.trim() };
  });
  return { ...args, viewports };
}

async function loadPlaywright() {
  try {
    return await import('playwright');
  } catch {
    return null;
  }
}

function targetUrl(target) {
  if (/^https?:\/\//i.test(target) || /^file:/i.test(target)) return target;
  return pathToFileURL(path.resolve(target)).href;
}

async function waitForReady(page) {
  await page.evaluate(async () => {
    if (document.fonts?.ready) await document.fonts.ready;
    const images = [...document.images];
    await Promise.all(images.map((image) => {
      if (image.complete) return Promise.resolve();
      return new Promise((resolve) => {
        image.addEventListener('load', resolve, { once: true });
        image.addEventListener('error', resolve, { once: true });
      });
    }));
  });
  const ready = await page.locator('[data-deck-ready="true"]').count();
  if (!ready) await page.waitForTimeout(100);
}

async function inspect(page, selector, minFont) {
  return page.evaluate(({ selector, minFont }) => {
    const slides = [...document.querySelectorAll(selector)];
    const brokenImages = [...document.images]
      .filter((image) => image.complete && image.naturalWidth === 0)
      .map((image) => image.currentSrc || image.src || image.alt || '(unknown image)');

    const measurements = slides.map((slide, index) => {
      const rect = slide.getBoundingClientRect();
      const children = [...slide.querySelectorAll('*')].filter((node) => {
        const style = getComputedStyle(node);
        const childRect = node.getBoundingClientRect();
        return style.display !== 'none' && style.visibility !== 'hidden' && childRect.width > 0 && childRect.height > 0;
      });
      const outside = children.filter((node) => {
        const child = node.getBoundingClientRect();
        return child.left < rect.left - 1 || child.top < rect.top - 1 || child.right > rect.right + 1 || child.bottom > rect.bottom + 1;
      }).map((node) => node.id || node.getAttribute('data-node-id') || node.tagName.toLowerCase()).slice(0, 20);
      const smallText = children.filter((node) => {
        const text = node.textContent?.trim();
        if (!text) return false;
        const size = Number.parseFloat(getComputedStyle(node).fontSize);
        return Number.isFinite(size) && size < minFont;
      }).map((node) => ({
        node: node.id || node.getAttribute('data-node-id') || node.tagName.toLowerCase(),
        fontSize: Number.parseFloat(getComputedStyle(node).fontSize),
      })).slice(0, 20);
      return {
        id: slide.getAttribute('data-slide-id') || `slide-${index + 1}`,
        layoutId: slide.getAttribute('data-layout'),
        width: Math.round(rect.width),
        height: Math.round(rect.height),
        overflowX: Math.max(0, Math.round(slide.scrollWidth - slide.clientWidth)),
        overflowY: Math.max(0, Math.round(slide.scrollHeight - slide.clientHeight)),
        outside,
        smallText,
      };
    });
    return { measurements, brokenImages };
  }, { selector, minFont });
}

async function main() {
  let args;
  try {
    args = parseArgs(process.argv.slice(2));
  } catch (error) {
    console.error(JSON.stringify({ valid: false, errors: [error.message] }, null, 2));
    return 1;
  }

  const playwright = await loadPlaywright();
  if (!playwright?.chromium) {
    console.log(JSON.stringify({
      valid: false,
      skipped: true,
      status: 'unknown',
      reason: 'Playwright is not available; live-render validation did not run.',
    }, null, 2));
    return 2;
  }

  const browser = await playwright.chromium.launch({ headless: true });
  const results = [];
  const errors = [];
  try {
    for (const viewport of args.viewports) {
      const page = await browser.newPage({ viewport: { width: viewport.width, height: viewport.height } });
      await page.goto(targetUrl(args.target), { waitUntil: 'networkidle' });
      await page.addStyleTag({ content: '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}' });
      await waitForReady(page);
      const result = await inspect(page, args.selector, args.minFont);
      results.push({ viewport: viewport.label, ...result });
      if (!result.measurements.length) errors.push(`${viewport.label}: no slides matched ${args.selector}`);
      if (result.brokenImages.length) errors.push(`${viewport.label}: ${result.brokenImages.length} broken image(s)`);
      for (const slide of result.measurements) {
        if (!slide.width || !slide.height) errors.push(`${viewport.label}/${slide.id}: zero geometry`);
        if (slide.overflowX || slide.overflowY) errors.push(`${viewport.label}/${slide.id}: overflow ${slide.overflowX}px x ${slide.overflowY}px`);
        if (slide.outside.length) errors.push(`${viewport.label}/${slide.id}: ${slide.outside.length} visible node(s) outside bounds`);
        if (slide.smallText.length) errors.push(`${viewport.label}/${slide.id}: ${slide.smallText.length} text node(s) below ${args.minFont}px`);
      }
      await page.close();
    }
  } catch (error) {
    errors.push(error.stack || error.message);
  } finally {
    await browser.close();
  }

  const output = { valid: errors.length === 0, errors, results };
  console.log(JSON.stringify(output, null, 2));
  return output.valid ? 0 : 1;
}

process.exitCode = await main();
