// Records the README demo: ask, watch the steps, read the answer, open a filing citation.
// cd web && node scripts/record_demo.mjs <base url> <out dir> "<question>"
// Then make the GIF with ffmpeg (see docs/DEPLOY.md, "Demo GIF").
import { chromium } from '@playwright/test'

const [base, out, question] = process.argv.slice(2)
const b = await chromium.launch()
const ctx = await b.newContext({ viewport: { width: 1280, height: 760 }, recordVideo: { dir: out, size: { width: 1280, height: 760 } } })
const p = await ctx.newPage()
await p.goto(base)
await p.waitForTimeout(1200)
await p.getByLabel('Question').click()
await p.keyboard.type(question, { delay: 18 })
await p.waitForTimeout(500)
await p.getByRole('button', { name: 'Ask', exact: true }).click()
await p.getByTestId('answer-text').waitFor({ timeout: 240000 })
await p.waitForTimeout(2500)
await p.mouse.wheel(0, 380)
await p.waitForTimeout(2000)
const rows = p.getByTestId('source-row')
const n = await rows.count()
let opened = false
for (let i = 0; i < n && !opened; i++) {
  const t = await rows.nth(i).innerText()
  if (!t.includes('XBRL') && !t.includes('computed')) {
    await rows.nth(i).scrollIntoViewIfNeeded()
    await p.waitForTimeout(600)
    await rows.nth(i).click()
    opened = true
  }
}
await p.waitForTimeout(4500)
await p.keyboard.press('Escape')
for (let i = 0; i < n; i++) {
  const t = await rows.nth(i).innerText()
  if (t.includes('computed')) {
    await rows.nth(i).click()
    await p.waitForTimeout(3500)
    await p.keyboard.press('Escape')
    break
  }
}
await p.waitForTimeout(800)
const v = p.video()
await ctx.close()
console.log(await v.path())
await b.close()
