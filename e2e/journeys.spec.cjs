const { test, expect } = require('@playwright/test')
const path = require('node:path')

for (const width of [1366, 390]) {
  test(
    'Persian discovery, authentication, plans, saved, travelogue and booking ' + width,
    async ({ page }) => {
      const issues = []
      page.on('pageerror', (e) => issues.push(e.name))
      page.on('console', (m) => {
        if (m.type() !== 'error') return
        const source = m.location().url.split('?')[0].split('/').pop()
        // Only record diagnostic text from this isolated browser with synthetic accounts.
        issues.push(
          source +
            ': ' +
            m
              .text()
              .split('\n')[0]
              .slice(0, 200)
              .replace(/[A-Za-z0-9_-]{24,}/g, '[redacted]'),
        )
      })
      page.on('response', (r) => {
        if (r.status() >= 400) issues.push(r.status() + ' ' + new URL(r.url()).pathname)
      })
      await page.setViewportSize({ width, height: 844 })
      await page.goto('/')
      await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
      await expect(page.locator('main h1').first()).toBeVisible()
      async function checkLayout(name) {
        await page.evaluate(() => document.fonts.ready)
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
          width + 1,
        )
        await page.screenshot({ path: path.resolve(__dirname, '../.private/' + name + width + '.png') })
      }
      await page.waitForLoadState('networkidle')
      await checkLayout('home')
      await page.goto('/places')
      await expect(page.locator('main').getByText('باغ نارنج', { exact: true }).first()).toBeVisible()
      await checkLayout('places')
      await page.goto('/dashboard')
      await page.locator('[name=username]').fill('tester')
      await page.locator('[name=password]').fill(process.env.E2E_PASSWORD)
      await page.locator('form').getByRole('button', { name: 'ورود', exact: true }).click()
      await expect(page).toHaveURL(/dashboard$/)
      await page.goto('/plans/new')
      await page.locator('[name=title]').fill('گردش عصر ' + width)
      await page.locator('fieldset').nth(0).locator('.options button').first().click()
      await page.locator('fieldset').nth(1).locator('.options button').nth(1).click()
      await page.getByRole('button', { name: 'انتقال به بالا' }).last().click()
      await page.getByRole('button', { name: 'ذخیرهٔ برنامه' }).click()
      await expect(page).toHaveURL(/plans\/\d+$/)
      await expect(page.locator('.itinerary li').first()).toContainText('خانهٔ هنر')
      await page.locator('main .favorite button').click()
      await expect(page.locator('main .favorite button')).toHaveAttribute('aria-pressed', 'true')
      await page.goto('/saved')
      await expect(page.locator('main')).toContainText('گردش عصر ' + width)
      await page.goto('/travelogues/new?location=1')
      await page.locator('[name=title]').fill('بهار در باغ')
      await page.locator('[name=body]').fill('مسیر پیاده‌روی بسیار دلنشینی داشت.')
      await page.locator('[name=experience_date]').fill('2025-03-26')
      await page.locator('[name=rating]').selectOption('5')
      await page.getByRole('button', { name: 'ذخیرهٔ سفرنامه' }).click()
      await expect(page).toHaveURL(/travelogues\/\d+$/)
      await page.goto('/book?location=1')
      await page.locator('.slot').first().click()
      await page.locator('[name=guests]').fill('2')
      await checkLayout('checkout')
      await page.getByRole('button', { name: 'ثبت رزرو' }).click()
      await expect(page).toHaveURL(/reservations\/\d+$/)
      await page.locator('[name=status]').selectOption('CANCELLED')
      page.once('dialog', (d) => d.accept())
      await page.getByRole('button', { name: 'ثبت تغییر وضعیت' }).click()
      await expect(page.locator('main .CANCELLED').first()).toBeVisible()
      await page.goto('/notifications')
      await expect(page.locator('main')).toContainText('وضعیت رزرو')
      await page.getByRole('button', { name: 'خواندن همه' }).click()
      await expect(page.locator('main .unread')).toHaveCount(0)
      await page.goto('/create-event?location=1')
      await page.locator('[name=title]').fill('دورهمی ' + width)
      await page.locator('[name=date]').fill(new Date(Date.now() + 604800000).toISOString().slice(0, 10))
      await page.locator('[name=time]').fill('15:00')
      await page.locator('[name=budget]').fill('0')
      await page.getByRole('button', { name: 'ذخیرهٔ رویداد' }).click()
      await expect(page).toHaveURL(/events\/\d+$/)
      await page.getByRole('button', { name: 'اعلام حضور' }).click()
      await expect(page.getByRole('button', { name: 'حضور ثبت شد' })).toBeDisabled()
      await page.locator('[name=score]').selectOption('4')
      await page.locator('[name=comment]').fill('نظر آزمایشی')
      await page.getByRole('button', { name: 'ثبت نظر' }).click()
      await expect(page.locator('article').getByText('نظر آزمایشی')).toBeVisible()
      await page.getByRole('button', { name: 'خروج' }).click()
      await expect(page).toHaveURL(/\/$/)
      await page.goto('/business')
      await page.locator('[name=username]').fill('manager')
      await page.locator('[name=password]').fill(process.env.E2E_PASSWORD)
      await page.locator('form').getByRole('button', { name: 'ورود', exact: true }).click()
      await page.getByRole('link', { name: 'ثبت مکان', exact: true }).click()
      await page.locator('[name=name]').fill('مکان تازه ' + width)
      await page.locator('[name=city]').fill('تهران')
      await page.locator('[name=category]').selectOption({ index: 1 })
      await page.locator('[name=address]').fill('کوچهٔ آزمون')
      await page.getByRole('button', { name: 'ذخیرهٔ مکان' }).click()
      await expect(page.locator('main .PENDING').first()).toBeVisible()
      await checkLayout('business')
      await page.goto('/business/reservations')
      await expect(page.getByRole('region', { name: 'تقویم هفتگی' })).toBeVisible()
      await page.getByRole('button', { name: 'هفتهٔ بعد' }).click()
      await expect(page.locator('.week [aria-pressed=true]')).toHaveCount(1)
      await checkLayout('calendar')
      expect(
        await page.evaluate(() => Object.keys(localStorage).some((k) => k.includes('token'))),
      ).toBeFalsy()
      expect(issues).toEqual([])
    },
  )
}
