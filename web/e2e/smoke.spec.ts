import { expect, test } from '@playwright/test'

// The Part 6 smoke test: ask a question, get an answer with at least one citation, open it.
// E2E_QUESTION picks the question (default: the first example the server offers; in replay
// mode those are the recorded smoke-eval questions).

test('ask a question, see a cited answer, open a citation', async ({ page }) => {
  const key = process.env.E2E_API_KEY
  await page.goto(key ? `/?key=${encodeURIComponent(key)}` : '/')
  await expect(page.getByRole('link', { name: /Footnote/ })).toBeVisible()

  const question = process.env.E2E_QUESTION
  if (question) {
    await page.getByLabel('Question').fill(question)
    await page.getByRole('button', { name: 'Ask', exact: true }).click()
  } else {
    await page.getByTestId('example').first().click()
  }

  // live progress, then the answer
  await expect(page.getByTestId('agent-steps').locator('li').first()).toBeVisible({ timeout: 60_000 })
  const answer = page.getByTestId('answer-text')
  await expect(answer).toBeVisible({ timeout: 200_000 })
  const footnotes = page.getByTestId('footnote')
  expect(await footnotes.count()).toBeGreaterThanOrEqual(1)
  await expect(page.getByTestId('source-row').first()).toBeVisible()

  // open the first footnote: a side panel with its source
  await footnotes.first().click()
  const panel = page.getByRole('dialog', { name: /Source 1/ })
  await expect(panel).toBeVisible()
  await expect(panel.getByRole('link', { name: /sec\.gov/ }).first()).toHaveAttribute('href', /^https:\/\/www\.sec\.gov\//)

  // a filing passage, if the answer cites one: the exact text, highlighted and verified
  const rows = page.getByTestId('source-row')
  const n = await rows.count()
  let passages = 0
  for (let i = 0; i < n; i++) {
    const label = (await rows.nth(i).innerText()).trim()
    if (label.includes('XBRL') || label.includes('computed')) continue
    await page.getByRole('button', { name: 'Close source' }).click()
    await rows.nth(i).click()
    const p = page.getByRole('dialog', { name: new RegExp(`Source ${i + 1}`) })
    await expect(p.getByTestId('cited-passage').locator('mark.cite')).not.toBeEmpty()
    await expect(p.getByText('Exact text verified')).toBeVisible()
    passages++
    break
  }
  // E2E_EXPECT_PASSAGE=1 (CI): the question must cite filing text, so the check above ran
  if (process.env.E2E_EXPECT_PASSAGE) expect(passages).toBe(1)
})
