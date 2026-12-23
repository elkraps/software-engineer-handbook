import puppeteer from 'puppeteer';
import {readFileSync, existsSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

const browser = await puppeteer.launch({args: process.env.GITHUB_ACTIONS ? ['--no-sandbox'] : []});
try {
  const page = await browser.newPage();
  await page.setViewport({width: 1400, height: 900, deviceScaleFactor: 1.5});
  await page.addScriptTag({path: decodeURIComponent(new URL('./node_modules/mermaid/dist/mermaid.min.js', import.meta.url).pathname)});
  await page.evaluate(() => window.mermaid.initialize({startOnLoad:false, securityLevel:'strict'}));
  const diagrams = JSON.parse(readFileSync('diagrams.json'));
  for (const [file, source] of Object.entries(diagrams)) {
    if (existsSync(file)) continue;
    try {
      await page.evaluate(async text => {
        document.body.innerHTML = (await window.mermaid.render('chart', text)).svg;
        const svg = document.querySelector('svg');
        svg.style.maxWidth = 'none';
        svg.style.width = Math.min(1380, svg.viewBox.baseVal.width) + 'px';
        await document.fonts.ready;
      }, source);
      await (await page.$('svg')).screenshot({path:file});
    } catch (error) {
      console.error(file, source);
      throw error;
    }
  }
  if (process.argv[2]) {
    await page.goto(pathToFileURL(resolve('book.html')).href, {timeout:120000});
    await page.addStyleTag({content:'@media screen {section {width:142mm;} }'});
    await (await page.$('section')).screenshot({path:'cover.png'});
    await page.pdf({path:process.argv[2], format:'A4', printBackground:true, outline:true,
      timeout:300000, displayHeaderFooter:true, headerTemplate:'<span></span>',
      footerTemplate:'<div style="width:100%;text-align:center;font-size:9px;color:#577086">Software Engineer Handbook · <span class="pageNumber"></span></div>',
      margin:{top:'16mm', bottom:'18mm', left:'16mm', right:'16mm'}});
  }
} finally {
  await browser.close();
}
