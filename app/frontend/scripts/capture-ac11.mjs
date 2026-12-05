// 05-frontend 화면 캡처. 백엔드·Ollama·next dev(3000) 가 켜져 있어야 한다. 사진은 커밋하지 않는다.
// 헤드리스 Chrome + CDP(내장 WebSocket)로 화면을 진행하며 캡처한다.
// usage: node shots.mjs <chrome.exe> <photo.jpg> <outDir>
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";

const [chrome, photo, outDir] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const BASE = "http://localhost:3000";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

const port = 9333;
const proc = spawn(chrome, [
  "--headless=new", `--remote-debugging-port=${port}`, "--no-first-run", "--disable-gpu",
  `--user-data-dir=${join(tmpdir(), "fr-cdp-profile")}`, "--lang=ko-KR", "about:blank",
], { stdio: "ignore" });

let target;
for (let i = 0; i < 40 && !target; i++) {
  await sleep(250);
  try {
    const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
    target = list.find((t) => t.type === "page");
  } catch {}
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0;
const pending = new Map();
ws.onmessage = (m) => {
  const d = JSON.parse(m.data);
  if (d.id && pending.has(d.id)) {
    const { res, rej } = pending.get(d.id);
    pending.delete(d.id);
    if (d.error) rej(new Error(JSON.stringify(d.error)));
    else res(d.result);
  }
};
const send = (method, params = {}) =>
  new Promise((res, rej) => {
    const i = ++id;
    pending.set(i, { res, rej });
    ws.send(JSON.stringify({ id: i, method, params }));
  });

const evaluate = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? "eval failed");
  return r.result.value;
};
const waitFor = async (expr, timeout = 15000, label = expr) => {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    if (await evaluate(`!!(${expr})`).catch(() => false)) return Date.now() - t0;
    await sleep(250);
  }
  throw new Error(`timeout: ${label}`);
};
const shot = async (name, full = false) => {
  if (full) {
    const h = await evaluate("document.documentElement.scrollHeight");
    await send("Emulation.setDeviceMetricsOverride", { width: 390, height: Math.max(844, h), deviceScaleFactor: 2, mobile: true });
    await sleep(400);
  }
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  if (full) await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
  writeFileSync(join(outDir, `${name}.png`), Buffer.from(data, "base64"));
  log("shot", name);
};
const clickText = (text, sel = "button,a") =>
  evaluate(`(() => { const el = [...document.querySelectorAll(${JSON.stringify(sel)})].find(e => e.textContent.trim().includes(${JSON.stringify(text)})); if (!el) throw new Error("no element: ${text}"); el.click(); return true; })()`);
const goto = async (url) => {
  await send("Page.navigate", { url });
  await waitFor("document.readyState === 'complete'");
  await sleep(800);
};
const setFile = async (path) => {
  const { root } = await send("DOM.getDocument", {});
  const { nodeId } = await send("DOM.querySelector", { nodeId: root.nodeId, selector: 'input[aria-label="앨범에서 사진 선택"]' });
  await send("DOM.setFileInputFiles", { nodeId, files: [path] });
  await sleep(500);
};
const typeInto = async (selector, text) => {
  await evaluate(`document.querySelector(${JSON.stringify(selector)}).focus()`);
  await send("Input.insertText", { text });
};
const key = (k) =>
  send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code: k, windowsVirtualKeyCode: k === "Enter" ? 13 : 27 }).then(() =>
    send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code: k }),
  );

// Fetch 가로채기: urlPattern 에 맞는 요청에 정해진 응답을 돌려준다
const mocks = [];
ws.addEventListener("message", async (m) => {
  const d = JSON.parse(m.data);
  if (d.method !== "Fetch.requestPaused") return;
  const { requestId, request } = d.params;
  const mk = mocks.find((x) => request.url.includes(x.part) && request.method !== "OPTIONS");
  if (!mk) return send("Fetch.continueRequest", { requestId });
  if (mk.delay) await sleep(mk.delay);
  await send("Fetch.fulfillRequest", {
    requestId, responseCode: mk.status,
    responseHeaders: [{ name: "Content-Type", value: "application/json" }, { name: "Access-Control-Allow-Origin", value: "*" }],
    body: Buffer.from(JSON.stringify(typeof mk.body === "function" ? mk.body(request) : mk.body)).toString("base64"),
  });
});
const mock = async (part, status, body, delay = 0) => {
  mocks.splice(0, mocks.length, { part, status, body, delay });
  await send("Fetch.enable", { patterns: [{ urlPattern: "*/api/*" }] });
};
const unmock = async () => { mocks.length = 0; await send("Fetch.disable"); };

const timings = {};
try {
  await send("Page.enable");
  await send("DOM.enable");
  await send("Network.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });

  // AC-11: 재료 수정 → 추천 오류(ERR-07) → 다시 시도 → 수정한 재료 기준 결과
  await goto(BASE + "/");
  await setFile(photo);
  await clickText("재료 분석");
  await waitFor(`location.pathname.startsWith("/analyses/") && document.body.innerText.includes("레시피 추천")`, 80000, "SCR-03");
  await sleep(500);
  await evaluate(`document.querySelector('button[aria-label$=" 삭제"]').click()`);
  await typeInto('input[aria-label="재료 추가"]', "두부");
  await sleep(800);
  await key("Enter");
  await sleep(400);
  const before = await evaluate(`[...document.querySelectorAll('[aria-label="재료 목록"] li')].map(li => li.innerText.replace(/[×\s]+/g," ").trim())`);
  timings.before = before;
  await mock("/api/recipes/recommend", 503, { error: { code: "ERR-07", message: "GPU 메모리가 부족해요", step: "recommend" } }, 1500);
  await clickText("레시피 추천");
  await waitFor(`document.body.innerText.includes("다시 시도")`, 20000, "error overlay");
  await shot("02-error-recommend-gpu");
  await unmock();
  const t0 = Date.now();
  await clickText("다시 시도");
  await waitFor(`location.pathname.endsWith("/results")`, 90000, "results");
  timings.retryRecommendMs = Date.now() - t0;
  await sleep(500);
  timings.basis = await evaluate(`document.querySelector("header").innerText`);
  await shot("04-results-after-retry");
  await evaluate(`[...document.querySelectorAll("button")].find(b => b.innerText.includes("재료 다시 고르기")).click()`);
  await waitFor(`document.body.innerText.includes("레시피 추천 (")`, 10000, "back");
  await sleep(500);
  timings.after = await evaluate(`[...document.querySelectorAll('[aria-label="재료 목록"] li')].map(li => li.innerText.replace(/[×\s]+/g," ").trim())`);
  timings.same = JSON.stringify(timings.before) === JSON.stringify(timings.after);
} catch (e) {
  log("FAIL", e.message);
  await shot("zz-failure").catch(() => {});
  process.exitCode = 1;
} finally {
  writeFileSync(join(outDir, "..", "run-log-ac11.json"), JSON.stringify(timings, null, 2));
  console.log(JSON.stringify(timings, null, 2));
  ws.close();
  proc.kill();
}
