const fs = require('fs');
const path = require('path');

function puppeteerModule() {
  try { return require('puppeteer-core'); }
  catch (e) {
    if (process.env.KOUBO_NODE_MODULES) {
      return require(path.join(process.env.KOUBO_NODE_MODULES, 'puppeteer-core'));
    }
    throw e;
  }
}

(async () => {
  const puppeteer = puppeteerModule();
  const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await puppeteer.launch({
    executablePath: spec.chrome, headless: true,
    args: ['--disable-gpu', '--allow-file-access-from-files', '--hide-scrollbars']
      .concat(process.getuid && process.getuid() === 0 ? ['--no-sandbox'] : [])
  });
  try {
    const page = await browser.newPage();
    await page.setViewport({width: 1080, height: 1920, deviceScaleFactor: 1});
    const cdp = await page.target().createCDPSession();
    await cdp.send('DOM.enable');
    await cdp.send('CSS.enable');
    const used = {};
    const failures = [];
    for (const item of spec.items) {
      await page.goto('file://' + encodeURI(item.html), {waitUntil: 'load'});
      await page.evaluate(async () => { await document.fonts.ready; });
      const {root} = await cdp.send('DOM.getDocument');
      const {nodeIds} = await cdp.send('DOM.querySelectorAll', {nodeId: root.nodeId, selector: '.line,.chip,span'});
      for (const nodeId of nodeIds) {
        const {fonts} = await cdp.send('CSS.getPlatformFontsForNode', {nodeId});
        for (const f of fonts) {
          used[f.familyName] = (used[f.familyName] || 0) + f.glyphCount;
          if (!['MiSans', 'Geist'].includes(f.familyName)) failures.push({page: item.name, font: f.familyName});
        }
      }
      await page.screenshot({path: item.png, omitBackground: true});
    }
    fs.writeFileSync(process.argv[3], JSON.stringify({pages: spec.items.length, used, failures}, null, 2));
    if (failures.length) throw new Error('Font fallback detected');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
