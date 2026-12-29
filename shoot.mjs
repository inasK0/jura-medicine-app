// Saves every frame on the canvas as a picture in screens/. Run: npx playwright install chromium && node shoot.mjs
import { mkdirSync } from 'node:fs'
import { chromium } from 'playwright'

const only = process.argv.slice(2)
mkdirSync('screens', { recursive: true })
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL })
const page = await browser.newPage({ viewport: { width: 2820, height: 1400 }, deviceScaleFactor: 2 })
await page.goto(new URL('index.html', import.meta.url).href, { waitUntil: 'networkidle' })
await page.evaluate(() => document.fonts.ready)
for (const frame of await page.locator('[data-frame]').all()) {
  const name = await frame.getAttribute('data-frame')
  if (only.length && !only.includes(name)) continue
  await frame.screenshot({ path: `screens/${name}.png` })
  const spill = await frame.evaluate((f) => f.scrollHeight - f.clientHeight)
  console.log(name, spill > 1 ? `content is ${spill}px too tall` : 'ok')
}
await browser.close()
