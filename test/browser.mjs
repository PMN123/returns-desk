// Optional offline browser checks. Playwright is the only test dependency.
import { createRequire } from "node:module";
import assert from "node:assert/strict";

const { chromium } = createRequire(import.meta.url)("playwright");
const browser = await chromium.launch({headless:true, args:["--disable-gpu","--renderer-process-limit=1"]});
try {
  const errors = [];
  const url = new URL("../index.html",import.meta.url).href;
  const page = await browser.newPage({offline:true,serviceWorkers:"block"});
  page.setDefaultTimeout(3000);
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",req=>{if(req.url()!==url) errors.push("unexpected request")});
  await page.goto(url);
  const byId = id=>page.locator("#"+id);
  console.log(await page.title(), (await byId("scores").innerText()).replaceAll("\n"," / "));
  const model = JSON.parse(await byId("data").textContent());
  assert.equal(await byId("solution").isVisible(),false);
  for(const width of [1200,390,320]){
    await page.setViewportSize({width,height:860});
    const layout=await page.evaluate(()=>({
      overflow:document.documentElement.scrollWidth-innerWidth,
      tableOverflow:[...document.querySelectorAll(".scroll")].map(el=>el.scrollWidth-el.clientWidth),
      minButton:Math.min(...[...document.querySelectorAll("button")].map(el=>el.offsetHeight))
    }));
    console.log(width, layout);
    assert.equal(layout.overflow,0);
    assert(layout.minButton>=40);
    assert(layout.tableOverflow.every(n=>n===0));
  }
  await page.setViewportSize({width:390,height:844});
  for (const [j,c] of model.examples.entries()){
    await byId("example").selectOption(String(j));
    assert.equal(await byId("solution").isHidden(),true);
    await byId("reveal").click();
    assert.equal(await byId("note").innerText(),c.note);
    for(const [i,s] of model.scores.entries()){
      await page.getByRole("button",{name:s.wait+" minutes",exact:true}).click();
      const actual=await page.evaluate(()=>({
        counts:[...document.querySelectorAll("#counts p")].map(el=>Number(el.textContent.match(/· (\d+)/)[1])),
        ledger:[...document.querySelectorAll("#events tr")].filter(tr=>tr.cells[0].textContent.startsWith("v")).length,
        rows:[...document.querySelectorAll("#scores tr")].map(r=>[...r.cells].slice(1).map(el=>Number(el.textContent))),
        pressed:document.querySelector("[aria-pressed=true]").textContent
      }));
      assert.deepEqual(actual.counts,c.counts[i]);
      assert.equal(actual.ledger,c.deliveries.filter(x=>x[2]<=s.wait).length);
      assert.deepEqual(actual.rows,s.results.map(r=>[r.exact,r.wrong,r.extra,r.missed,r.sent]));
      assert.equal(actual.pressed,String(s.wait));
    }
    await byId("reveal").click();
    assert.equal(await byId("solution").isHidden(),true);
  }
  assert.deepEqual(errors,[]);
  console.log("All 42 case and wait combinations passed, no external requests.");
} finally {
  await browser.close();
}
