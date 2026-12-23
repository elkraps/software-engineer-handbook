import puppeteer from 'puppeteer';
import {execFileSync} from 'node:child_process';
import {mkdtempSync, readdirSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const dir = mkdtempSync(join(tmpdir(), 'book-preview-'));
const browser = await puppeteer.launch({args: process.env.GITHUB_ACTIONS ? ['--no-sandbox'] : []});
try {
  execFileSync('unzip', ['-q', process.argv[2], '-d', dir]);
  const text = join(dir, 'EPUB', 'text');
  const chapters = readdirSync(text).filter(f => /^ch\d+\.xhtml$/.test(f)).sort();
  const samples = new Map([['overview', chapters[0]]]);
  for (const file of chapters) {
    const html = readFileSync(join(text, file), 'utf8');
    if (!samples.has('code') && html.includes('<pre class="sourceCode')) samples.set('code', file);
    if (!samples.has('diagram') && html.includes('<img')) samples.set('diagram', file);
    if (samples.size === 3) break;
  }
  if (samples.size !== 3) throw Error('Missing EPUB samples');
  const page = await browser.newPage();
  for (const [name, file] of samples) {
    await page.goto(pathToFileURL(join(text, file)).href);
    for (const width of [340, 760]) {
      await page.setViewport({width, height:800});
      for (const theme of ['light','dark']) {
        await page.emulateMediaFeatures([{name:'prefers-color-scheme', value:theme}]);
        const clip = await page.evaluate(sample => {
          const root = document.documentElement;
          const section = document.querySelector('section');
          if (!section || section.offsetWidth < root.clientWidth * .8 ||
              getComputedStyle(section).backgroundColor !== 'rgba(0, 0, 0, 0)' ||
              root.scrollWidth > root.clientWidth + 1 ||
              [...document.querySelectorAll('section, pre, td, th')].some(e =>
                e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2))
            throw Error('Overflow or cover styling in chapter');
          const target = sample === 'overview'
            ? [...document.querySelectorAll('h2,h3,h4,h5,h6')].find(h => h.textContent.includes('Ресурсы')) ?? document.querySelector('table')
            : document.querySelector(sample === 'code' ? 'pre.sourceCode' : 'img');
          if (sample === 'diagram' && !target.naturalWidth) throw Error('Broken diagram');
          const y = Math.max(0, Math.floor(target.getBoundingClientRect().top) - (sample === 'overview' ? 420 : 75));
          return {x:0, y, width:root.clientWidth, height:Math.min(800,root.scrollHeight-y)};
        }, name);
        await page.screenshot({path:join(process.argv[3], name+'-'+width+'-'+theme+'.png'), clip});
      }
    }
  }
} finally {
  await browser.close();
  rmSync(dir, {recursive:true, force:true});
}
