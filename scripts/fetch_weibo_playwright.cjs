#!/usr/bin/env node
const fs = require("fs");
const os = require("os");
const path = require("path");
const { chromium } = require("playwright");

const ROOT = "/Users/mac/Desktop/luckin";
const CHROME_BINARY = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const CHROME_USER_DATA = "/Users/mac/Library/Application Support/Google/Chrome";

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i += 1) {
    const part = argv[i];
    if (!part.startsWith("--")) continue;
    const key = part.slice(2);
    const next = argv[i + 1];
    if (!next || next.startsWith("--")) {
      args[key] = true;
      continue;
    }
    args[key] = next;
    i += 1;
  }
  return args;
}

function loadQueries(args) {
  if (args["queries-file"]) {
    return fs
      .readFileSync(args["queries-file"], "utf8")
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter(Boolean);
  }
  if (args.queries) {
    return args.queries
      .split("||")
      .map((line) => line.trim())
      .filter(Boolean);
  }
  return [args.query || "瑞幸 多邻国"];
}

function parseCookieString(cookieString) {
  return cookieString
    .split(";")
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const idx = part.indexOf("=");
      if (idx === -1) return null;
      return { name: part.slice(0, idx), value: part.slice(idx + 1) };
    })
    .filter(Boolean);
}

function cookieObjects(cookieString) {
  const base = parseCookieString(cookieString);
  const domains = [".weibo.com", ".weibo.cn", "m.weibo.cn"];
  const cookies = [];
  for (const item of base) {
    for (const domain of domains) {
      cookies.push({
        name: item.name,
        value: item.value,
        domain,
        path: "/",
        httpOnly: false,
        secure: true,
      });
    }
  }
  return cookies;
}

function stripHtml(text) {
  return String(text || "")
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/\s+/g, " ")
    .trim();
}

function flattenCards(query, pageNum, cards) {
  const rows = [];
  for (const card of cards || []) {
    const groups = card.card_group || [card];
    for (const entry of groups) {
      const mblog = entry.mblog;
      if (!mblog) continue;
      rows.push({
        platform: "weibo",
        keyword: query,
        page: String(pageNum),
        post_id: String(mblog.id || ""),
        bid: String(mblog.bid || ""),
        created_at: String(mblog.created_at || ""),
        text: stripHtml(mblog.text || ""),
        attitudes_count: String(mblog.attitudes_count || ""),
        comments_count: String(mblog.comments_count || ""),
        reposts_count: String(mblog.reposts_count || ""),
        source: stripHtml(mblog.source || ""),
        user_id: String((mblog.user && mblog.user.id) || ""),
        user_screen_name: String((mblog.user && mblog.user.screen_name) || ""),
        link: mblog.bid ? `https://m.weibo.cn/detail/${mblog.bid}` : "",
      });
    }
  }
  return rows;
}

function writeCsv(rows, outputPath) {
  const headers = [
    "platform",
    "keyword",
    "page",
    "post_id",
    "bid",
    "created_at",
    "text",
    "attitudes_count",
    "comments_count",
    "reposts_count",
    "source",
    "user_id",
    "user_screen_name",
    "link",
  ];
  const escape = (value) => {
    const text = String(value ?? "");
    if (/[",\n]/.test(text)) return `"${text.replace(/"/g, '""')}"`;
    return text;
  };
  const lines = [headers.join(",")];
  for (const row of rows) {
    lines.push(headers.map((header) => escape(row[header])).join(","));
  }
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  fs.writeFileSync(outputPath, "\ufeff" + lines.join("\n"), "utf8");
}

function ensureProfileCopy(profileName) {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "weibo-chrome-"));
  const sourceProfile = path.join(CHROME_USER_DATA, profileName);
  const targetProfile = path.join(tempRoot, profileName);
  const sourceLocalState = path.join(CHROME_USER_DATA, "Local State");
  if (fs.existsSync(sourceLocalState)) {
    fs.copyFileSync(sourceLocalState, path.join(tempRoot, "Local State"));
  }
  if (fs.existsSync(sourceProfile)) {
    fs.cpSync(sourceProfile, targetProfile, { recursive: true });
  }
  return tempRoot;
}

async function main() {
  const args = parseArgs(process.argv);
  const queries = loadQueries(args);
  const pages = Number(args.pages || "2");
  const profile = args.profile || "Default";
  const output = args.output || path.join(ROOT, "data/raw/weibo/weibo_search_results.csv");
  const useProfileCopy = !args["no-profile-copy"];
  const cookieString = process.env.WEIBO_COOKIE || "";
  if (!cookieString) {
    throw new Error("Missing WEIBO_COOKIE");
  }

  let context;
  if (useProfileCopy) {
    const userDataDir = ensureProfileCopy(profile);
    context = await chromium.launchPersistentContext(userDataDir, {
      headless: true,
      executablePath: CHROME_BINARY,
      viewport: { width: 1440, height: 960 },
      args: ["--disable-blink-features=AutomationControlled"],
    });
  } else {
    const browser = await chromium.launch({
      headless: true,
      executablePath: CHROME_BINARY,
      args: ["--disable-blink-features=AutomationControlled"],
    });
    context = await browser.newContext({
      viewport: { width: 1440, height: 960 },
      userAgent:
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
    });
  }

  try {
    await context.addCookies(cookieObjects(cookieString));
    const page = await context.newPage();
    await page.goto("https://m.weibo.cn/", { waitUntil: "domcontentloaded", timeout: 45000 });
    await page.waitForTimeout(3000);

    const allRows = [];
    for (const query of queries) {
      for (let pageNum = 1; pageNum <= pages; pageNum += 1) {
        const apiUrl = `https://m.weibo.cn/api/container/getIndex?containerid=${encodeURIComponent(
          `100103type=1&q=${query}`
        )}&page_type=searchall&page=${pageNum}`;
        const payload = await page.evaluate(async (url) => {
          const res = await fetch(url, {
            credentials: "include",
            headers: {
              "X-Requested-With": "XMLHttpRequest",
            },
          });
          return await res.text();
        }, apiUrl);

        let parsed;
        try {
          parsed = JSON.parse(payload);
        } catch (error) {
          parsed = { ok: -999, raw: payload.slice(0, 1000) };
        }

        if (parsed.ok !== 1) {
          console.log(
            JSON.stringify({ query, page: pageNum, ok: parsed.ok, url: parsed.url || "", raw: parsed.raw || "" })
          );
          break;
        }

        const rows = flattenCards(query, pageNum, parsed.data.cards || []);
        allRows.push(...rows);
        writeCsv(allRows, output);
        console.log(`progress query=${query} page=${pageNum} rows=${allRows.length}`);
        await page.waitForTimeout(2500);
      }
    }

    writeCsv(allRows, output);
    console.log(`output=${output}`);
    console.log(`rows=${allRows.length}`);
  } finally {
    await context.close();
  }
}

main().catch((error) => {
  console.error(error && error.stack ? error.stack : String(error));
  process.exit(1);
});
