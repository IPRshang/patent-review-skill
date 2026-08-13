#!/usr/bin/env node
/**
 * ipms_downloader.js — IPMS 专利管理系统案件文档批量下载器（通用版）
 *
 * 用途：登录 IPMS，按案件号在「案件管理」中定位案件，进入详情→文档页，
 *       批量下载该案全部版本文档到本地目录，供 IPR 离线审阅。
 *
 * 安全：账号密码仅通过命令行参数 / 环境变量传入，绝不写死在脚本里。
 *       不使用任何已保存的会话 cookies 文件。
 *
 * 用法：
 *   node ipms_downloader.js --user 2317473 --password 'xxxx' --case UP202600152CN --out ./downloads
 *   node ipms_downloader.js   # 不带参数则交互式询问（或读 IPMS_USER/IPMS_PASS 环境变量）
 *
 * 依赖：npm i playwright  （需本地 Chromium：npx playwright install chromium）
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const readline = require('readline');

// ---------- 可配置项（如贵司 IPMS 域名/路由变更，改这里） ----------
const CONFIG = {
  BASE: 'https://ipms.leadintelligent.com',
  LOGIN: 'https://ipms.leadintelligent.com/innoe-web/login?loginType=1',
  CASE_SEARCH: 'https://ipms.leadintelligent.com/innoe-web/patent/case-search',
  // 详情页路由前缀（案件号后从页面解析出数字 id）
  DETAIL_PREFIX: '/innoe-web/patent/cn-detail/',
  TAB_TEXT: '文档',            // 详情页内文档标签文字
  DOWNLOAD_TEXT_RE: /下载/,     // 触发下载的按钮/菜单文字正则
};
// ---------------------------------------------------------------------

function ask(q) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  return new Promise(r => rl.question(q, a => { rl.close(); r(a.trim()); }));
}
async function parseArgs() {
  const a = process.argv.slice(2);
  const o = {};
  for (let i = 0; i < a.length; i++) {
    if (a[i] === '--user') o.user = a[++i];
    else if (a[i] === '--password') o.password = a[++i];
    else if (a[i] === '--case') o.caseNo = a[++i];
    else if (a[i] === '--out') o.out = a[++i];
  }
  o.user = o.user || process.env.IPMS_USER;
  o.password = o.password || process.env.IPMS_PASS;
  o.out = o.out || './ipms_downloads';
  return o;
}

(async () => {
  const o = await parseArgs();
  if (!o.user) o.user = await ask('IPMS 账号: ');
  if (!o.password) o.password = await ask('IPMS 密码: ');
  if (!o.caseNo) o.caseNo = await ask('案件号(如 UP202600152CN): ');
  const outDir = path.resolve(o.out, o.caseNo);
  fs.mkdirSync(outDir, { recursive: true });

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const downloaded = new Set();

  page.on('download', async (download) => {
    const sug = download.suggestedFilename();
    let fname = sug || `file_${downloaded.size + 1}`;
    // 避免重名覆盖（同一文档在页面可能有多个触发点）
    const base = path.join(outDir, fname);
    let final = base, k = 1;
    while (fs.existsSync(final)) { final = base.replace(/(\.[^.]+)?$/, `_${k++}$1`); }
    await download.saveAs(final);
    downloaded.add(final);
    console.log('  ✓ 下载:', path.basename(final));
  });

  try {
    // 1) 登录
    console.log('[1/5] 登录 IPMS ...');
    await page.goto(CONFIG.LOGIN, { waitUntil: 'networkidle', timeout: 60000 });
    // 通用登录框：尝试常见 id/name/placeholder
    const userSel = await page.$('#txtUserID, #username, input[name="username"], input[placeholder*="账号"], input[placeholder*="用户名"]');
    const passSel = await page.$('#txtPassword, #password, input[name="password"], input[type="password"]');
    if (!userSel || !passSel) throw new Error('未找到登录输入框，可能页面改版，请检查 CONFIG。');
    await userSel.fill(o.user);
    await passSel.fill(o.password);
    // 提交：回车或点击登录按钮
    await Promise.any([
      page.click('button:has-text("登录"), input[type="submit"], .login-btn, #btnLogin'),
      page.keyboard.press('Enter'),
    ]).catch(() => {});
    await page.waitForURL('**/innoe-web/**', { timeout: 30000 }).catch(() => {});
    console.log('     登录后 URL:', page.url());

    // 2) 进入案件管理并搜索
    console.log('[2/5] 进入案件管理并搜索', o.caseNo, '...');
    await page.goto(CONFIG.CASE_SEARCH, { waitUntil: 'networkidle', timeout: 60000 });
    const searchInput = await page.$('input[placeholder*="案件"], input[placeholder*="搜索"], input[placeholder*="案号"], .el-input__inner');
    if (searchInput) { await searchInput.fill(o.caseNo); await page.keyboard.press('Enter'); }
    await page.waitForTimeout(2000);

    // 3) 定位案件行并打开详情
    console.log('[3/5] 定位案件详情 ...');
    const detailUrl = await page.evaluate((caseNo, prefix) => {
      const rows = Array.from(document.querySelectorAll('tr, .el-table__row'));
      for (const r of rows) {
        if (r.textContent && r.textContent.includes(caseNo)) {
          const a = r.querySelector(`a[href*="${prefix.replace('/innoe-web/patent/cn-detail/', '')}"]`)
                || r.querySelector('a[href*="cn-detail"]');
          if (a && a.href) return a.href;
          // 退而求其次：点击行首/查看按钮
          const btn = r.querySelector('a, button, [role="button"]');
          if (btn) { btn.click(); return '__clicked__'; }
        }
      }
      return null;
    }, o.caseNo, CONFIG.DETAIL_PREFIX);

    let targetUrl = detailUrl;
    if (detailUrl === '__clicked__') {
      await page.waitForTimeout(2500);
      targetUrl = page.url();
    }
    if (!targetUrl || !/cn-detail/.test(targetUrl)) {
      throw new Error('未从案件列表解析出详情链接，请人工确认案件号或列表结构。');
    }
    await page.goto(targetUrl, { waitUntil: 'networkidle', timeout: 60000 });

    // 4) 点击「文档」标签（SPA 需等挂载）
    console.log('[4/5] 打开文档标签页 ...');
    await page.waitForSelector('.el-tabs__item', { timeout: 30000 });
    const tab = await page.$('.el-tabs__item');
    // 精确点击「文档」标签
    const clicked = await page.evaluate((txt) => {
      const els = Array.from(document.querySelectorAll('.el-tabs__item'));
      const t = els.find(e => e.textContent.trim() === txt || e.textContent.includes(txt));
      if (t) { t.click(); return true; }
      return false;
    }, CONFIG.TAB_TEXT);
    if (!clicked) console.log('     警告：未找到精确「文档」标签，尝试点击首个标签');
    await page.waitForTimeout(2500);

    // 5) 逐个触发下载
    console.log('[5/5] 触发全部下载 ...');
    const triggers = await page.$$('*');
    let fired = 0;
    for (const el of triggers) {
      const txt = (await el.innerText().catch(() => '')) || '';
      if (CONFIG.DOWNLOAD_TEXT_RE.test(txt) && txt.trim().length < 20) {
        try { await el.click({ timeout: 1500, force: true }); fired++; } catch (_) {}
        await page.waitForTimeout(400);
      }
    }
    // 兜底：再尝试一次常见「下载主版本」菜单
    await page.evaluate(() => {
      document.querySelectorAll('*').forEach(e => {
        if (/下载主版本|下载/.test(e.textContent || '') && e.textContent.trim().length < 20) {
          try { e.click(); } catch (_) {}
        }
      });
    });
    await page.waitForTimeout(5000);

    console.log(`\n完成：共触发下载 ${fired} 次，成功保存 ${downloaded.size} 个文件到：`);
    console.log('  ', outDir);
    if (downloaded.size === 0) {
      console.log('⚠ 未捕获到下载，可能下载触发方式变化，请检查页面并人工下载。');
    }
  } catch (e) {
    console.error('错误:', e.message);
    console.error('（脚本为通用骨架，如遇站点改版，请据页面结构调整 CONFIG 与选择器）');
  } finally {
    await browser.close();
  }
})();
