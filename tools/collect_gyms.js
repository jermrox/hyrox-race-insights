const { chromium } = require('playwright');
const fs = require('fs');
const CENTERS = [["Charlotte",35.2271,-80.8431],["Raleigh",35.7796,-78.6382],["Durham",35.994,-78.8986],["Greensboro",36.0726,-79.792],["Winston-Salem",36.0999,-80.2442],["Wilmington",34.2104,-77.8868],["Asheville",35.5951,-82.5515],["Fayetteville",35.0527,-78.8784],["Greenville",35.6127,-77.3664],["Hickory",35.7332,-81.3412],["Concord",35.4088,-80.5795],["Cary",35.7915,-78.7811],["Chapel Hill",35.9132,-79.0558],["Jacksonville",34.7541,-77.4302],["Boone",36.2168,-81.6746],["Huntersville",35.4107,-80.8429],["Gastonia",35.2621,-81.1873],["Wake Forest",35.9799,-78.5097]];
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const gyms = new Map();
  let last = null;
  p.on('response', async r => { if (r.url().includes('onefiit') && r.url().includes('/gyms/map')) { try { last = JSON.parse(await r.text()); } catch {} } });
  for (const [label, lat, lng] of CENTERS) {
    last = null;
    await p.goto(`https://hyrox-training-finder.hyrox.com/gyms?lat=${lat}&lng=${lng}&label=${encodeURIComponent(label)}`, { waitUntil: 'networkidle', timeout: 60000 });
    await p.waitForTimeout(1500);
    const n = last?.gyms?.length ?? 0;
    for (const g of last?.gyms ?? []) { delete g.images; gyms.set(g.hyroxEntityId, g); }
    console.log(label, n, 'total', gyms.size);
    await p.waitForTimeout(1500);
  }
  const nc = [...gyms.values()].filter(g => g.address?.country === 'US');
  console.log('details for', nc.length); fs.writeFileSync('nc_list.json', JSON.stringify(nc));
  let detail = null;
  p.removeAllListeners('response');
  p.on('response', async r => { if (/\/hyrox365\/v1\/gyms\/HGY_[A-Za-z0-9]+(\?|$)/.test(r.url())) { try { detail = JSON.parse(await r.text()); } catch {} } });
  const out = [];
  for (const g of nc) {
    detail = null;
    try { await p.goto(`https://hyrox-training-finder.hyrox.com/gym/${g.hyroxEntityId}`, { waitUntil: 'networkidle', timeout: 45000 }); await p.waitForTimeout(800); } catch (e) {}
    const d = detail?.gym || detail || {};
    delete d.images;
    out.push({ ...g, detail: d, pageUrl: p.url() });
    if (out.length % 10 === 0) { console.log('detail', out.length); fs.writeFileSync('nc_gyms.json', JSON.stringify(out)); }
    await p.waitForTimeout(700);
  }
  fs.writeFileSync('nc_gyms.json', JSON.stringify(out, null, 1));
  console.log('done', out.length);
  await b.close();
})();
