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

  // SCR-09 시작 화면: 처음 열 때만 로고, 1.6초 안에 사라지고, 같은 탭에서 다시 열면 안 뜬다
  await send("Page.navigate", { url: BASE + "/" });
  await waitFor(`!!document.getElementById("splash")`, 15000, "splash");
  await sleep(700);
  await shot("00-splash");
  const tSplash = Date.now();
  await waitFor(`!document.getElementById("splash")`, 5000, "splash gone");
  timings.splashGoneMs = Date.now() - tSplash + 700;
  await goto(BASE + "/");
  timings.splashSkippedOnReload = await evaluate(`document.documentElement.classList.contains("no-splash") && (!document.getElementById("splash") || getComputedStyle(document.getElementById("splash")).display === "none")`);
  if (!timings.splashSkippedOnReload) throw new Error("splash shown again on reload");

  // SCR-01
  await shot("01-upload-empty");
  const bad = join(tmpdir(), "not-image.txt");
  writeFileSync(bad, "not an image");
  await setFile(bad);
  await shot("01-upload-error-type");
  await setFile(photo);
  await shot("01-upload-preview");

  // SCR-02 오류: 분석 요청을 막아서 연결 실패를 재현
  await mock("/api/analyze", 503, { error: { code: "ERR-04", message: "AI 서버에 연결할 수 없어요", step: "recognize" } }, 1500);
  await clickText("재료 분석");
  await waitFor(`document.body.innerText.includes("다시 시도")`);
  await shot("02-error-ollama");
  await unmock();
  await send("Network.setBlockedURLs", { urls: ["*/api/analyze*"] });
  await clickText("다시 시도");
  await waitFor(`document.body.innerText.includes("백엔드 서버")`);
  await shot("02-error-network");
  await send("Network.setBlockedURLs", { urls: [] });
  await clickText("처음으로");
  await setFile(photo);

  // SCR-02 취소 → SCR-01 사진 유지
  await clickText("재료 분석");
  await sleep(1500);
  await clickText("취소");
  await sleep(500);
  timings.cancelKeepsPhoto = await evaluate(`!!document.querySelector('img[alt="선택한 사진 미리보기"]')`);
  log("cancel keeps photo:", timings.cancelKeepsPhoto);

  // SCR-02 인식 → SCR-03
  let t0 = Date.now();
  await clickText("재료 분석");
  await sleep(2500);
  await shot("02-recognizing");
  await waitFor(`location.pathname.startsWith("/analyses/") && document.body.innerText.includes("레시피 추천")`, 80000, "SCR-03");
  timings.analyzeMs = Date.now() - t0;
  await sleep(500);
  const analysisPath = await evaluate("location.pathname");
  await shot("03-confirm");
  timings.chips = await evaluate(`[...document.querySelectorAll('[aria-label="재료 목록"] li')].map(li => li.innerText.replace(/\\s+/g," ").trim())`);
  log("chips", timings.chips);

  // 칩 수정 시트
  await evaluate(`document.querySelector('[aria-label="재료 목록"] li button').click()`);
  await sleep(500);
  await shot("03-edit-sheet");
  await evaluate(`(() => { const i = document.querySelector('input[aria-label="재료 이름"]'); i.select(); })()`);
  await send("Input.insertText", { text: "대파" });
  await sleep(900);
  await shot("03-edit-sheet-typing");
  await key("Escape");
  await sleep(300);

  // 자동완성 (300ms 디바운스)
  await typeInto('input[aria-label="재료 추가"]', "감자");
  await sleep(1200);
  await shot("03-autocomplete");
  timings.autocomplete = await evaluate(`[...document.querySelectorAll('[role="listbox"] li')].map(l => l.innerText.trim())`);
  await clickText("감자", '[role="listbox"] button').catch(() => clickText("감", '[role="listbox"] button'));
  await sleep(300);

  // SCR-02 추천 → SCR-04
  t0 = Date.now();
  await clickText("레시피 추천");
  // 08 이후 DB 결과는 0.5초 만에 와서 이 자리에서는 진행 화면을 못 찍는다. 02-recommending 은 끝에서 응답을 늦춰 찍는다
  await waitFor(`location.pathname.endsWith("/results") && document.body.innerText.includes("재료 다시 고르기")`, 90000, "SCR-04");
  timings.recommendMs = Date.now() - t0;
  await sleep(500);
  await shot("04-results");

  // FR-REC-06 필터: 받은 결과를 화면에서 거른다 (재요청 없음). 끝나면 전부 '전체'로 되돌린다
  const pick = (group, label) => evaluate(`[...document.querySelectorAll('[role="group"][aria-label="${group}"] button')].find(b => b.textContent.trim() === "${label}").click()`);
  const metas = () => evaluate(`[...document.querySelectorAll('ol > li article')].map(a => a.innerText.match(/(\\d+)분 · (쉬움|보통|어려움) · (\\d+)인분/)?.slice(1)).filter(Boolean)`);
  const all = await metas();
  await pick("조리 시간", "20분 이하");
  await sleep(300);
  const under20 = await metas();
  if (under20.some(([t]) => Number(t) > 20)) throw new Error("filter time: " + JSON.stringify(under20));
  await shot("04-results-filtered");
  await pick("난이도", "보통");
  await sleep(300);
  const normal = await metas();
  if (normal.some(([t, d]) => Number(t) > 20 || d !== "보통")) throw new Error("filter level: " + JSON.stringify(normal));
  timings.filterCounts = { all: all.length, under20: under20.length, under20Normal: normal.length, expected: all.filter(([t, d]) => Number(t) <= 20 && d === "보통").length };
  if (normal.length !== timings.filterCounts.expected) throw new Error("filter count: " + JSON.stringify(timings.filterCounts));
  await pick("인분", "2인분 이상");
  await pick("난이도", "어려움");
  await sleep(300);
  timings.filterEmpty = await evaluate(`document.body.innerText.includes("조건에 맞는 레시피가 없어요")`);
  if (timings.filterEmpty) {
    await shot("04-results-filter-empty");
    await clickText("필터 해제");
  } else {
    for (const g of ["조리 시간", "난이도", "인분"]) await pick(g, "전체");
  }
  await sleep(300);
  if ((await metas()).length !== all.length) throw new Error("filter reset");
  await shot("04-results-full", true);

  // 새로고침 복구 (sessionStorage 를 지워서 API-04 로만 복구)
  await evaluate("sessionStorage.clear()");
  await send("Page.reload");
  await waitFor(`document.body.innerText.includes("재료 다시 고르기")`, 20000, "recover");
  await sleep(500);
  // 시작 화면은 첫 화면(/)에서만 — 결과 주소로 바로 열면 가리지 않아야 한다 (08)
  timings.splashHiddenOnDeepLink = await evaluate(`!document.getElementById("splash") || getComputedStyle(document.getElementById("splash")).display === "none"`);
  if (!timings.splashHiddenOnDeepLink) throw new Error("splash covers results on deep link");
  await shot("04-results-recovered-api04");

  // SCR-04 카드 펼치기 (08): 이름을 누르면 조리 방법이 그 자리에서 나온다
  await evaluate(`document.querySelector('ol > li button[aria-expanded]').click()`);
  await waitFor(`!!document.querySelector('ol > li [id$="-steps"] ol li')`, 15000, "SCR-04 steps");
  await sleep(400);
  await shot("04-results-expanded");
  timings.expandedSteps = await evaluate(`document.querySelectorAll('ol > li [id$="-steps"] ol li').length`);
  // 다시 누르면 접힌다
  await evaluate(`document.querySelector('ol > li button[aria-expanded]').click()`);
  timings.collapsed = await evaluate(`!document.querySelector('ol > li [id$="-steps"]')`);
  await evaluate(`document.querySelector('ol > li button[aria-expanded]').click()`);
  await waitFor(`!!document.querySelector('ol > li [id$="-steps"] a')`, 5000, "SCR-04 reopen");

  // SCR-05
  const cardLack = await evaluate(`(() => { const t = document.querySelector('ol > li').innerText; const m = t.match(/부족 재료 (\\d+)개/); return m ? +m[1] : 0; })()`);
  await evaluate(`document.querySelector('ol > li [id$="-steps"] a').click()`);
  await waitFor(`document.body.innerText.includes("만드는 법")`, 15000, "SCR-05");
  await sleep(500);
  await shot("05-detail");
  await shot("05-detail-full", true);
  // 상세의 '부족' 수는 결과 카드의 부족 재료 수(필수 재료만)와 같아야 한다. 선택 재료는 '없어도 돼요' (08)
  timings.detailLack = await evaluate(`(() => { const m = document.body.innerText.match(/부족 (\\d+)/); return m ? +m[1] : -1; })()`);
  if (timings.detailLack !== cardLack) throw new Error(`detail lack ${timings.detailLack} != card ${cardLack}`);
  timings.detailLabels = await evaluate(`[...document.querySelectorAll('article ul li')].map(l => l.innerText.replace(/\\s+/g," ").trim())`);

  // AI 레시피 상세(있으면)
  await goto(BASE + analysisPath + "/results");
  const aiIdx = await evaluate(`[...document.querySelectorAll('ol > li')].findIndex(li => li.innerText.includes("AI 생성"))`);
  if (aiIdx >= 0) {
    await evaluate(`document.querySelectorAll('ol > li')[${aiIdx}].querySelector('button[aria-expanded]').click()`);
    await waitFor(`!!document.querySelectorAll('ol > li')[${aiIdx}].querySelector('[id$="-steps"] a')`, 15000, "SCR-04 ai open");
    await evaluate(`document.querySelectorAll('ol > li')[${aiIdx}].querySelector('[id$="-steps"] a').click()`);
    await waitFor(`document.body.innerText.includes("만드는 법")`, 15000, "SCR-05 ai");
    await sleep(500);
    await shot("05-detail-ai-full", true);
  }

  // 칩 연달아 삭제 → 0개 (버튼 비활성)
  await goto(BASE + analysisPath);
  await evaluate(`[...document.querySelectorAll('button[aria-label$=" 삭제"]')].forEach(b => b.click())`);
  await sleep(500);
  timings.chipsAfterDeleteAll = await evaluate(`document.querySelectorAll('[aria-label="재료 목록"] li').length`);
  await shot("03-all-deleted");

  // SCR-04 빈 상태 (가로챈 응답)
  await typeInto('input[aria-label="재료 추가"]', "계란");
  await sleep(500);
  await key("Enter");
  await sleep(300);
  await mock("/api/recipes/recommend", 200, () => ({ analysis_id: analysisPath.split("/")[2], status: "completed", recommendations: [], generated_count: 0, shortfall: 3, empty_reason: "no_match", elapsed_ms: 1000 }), 1000);
  await clickText("레시피 추천");
  await waitFor(`location.pathname.endsWith("/results") && document.body.innerText.includes("찾지 못했어요")`, 20000, "empty result");
  await sleep(500);
  await shot("04-results-empty");
  await unmock();

  // SCR-03 인식 0개 (가로챈 응답) → 빈 상태 + 자동완성 입력
  await goto(BASE + "/");
  await setFile(photo);
  await mock("/api/analyze", 200, { analysis_id: analysisPath.split("/")[2], status: "awaiting_confirmation", ingredients: [], unregistered: ["jar"], model_version: "qwen2.5vl:3b", prompt_version: "recognize_v3", elapsed_ms: 3000 }, 500);
  await clickText("재료 분석");
  await waitFor(`document.body.innerText.includes("재료를 찾지 못했어요")`, 20000, "empty recognition");
  await unmock();
  await sleep(500);
  await shot("03-empty-recognition");

  // SCR-03 '확인 필요' 칩 (가로챈 응답: 신뢰도 0.5 미만 2개)
  await goto(BASE + "/");
  await setFile(photo);
  const ing = (name, quantity, confidence) => ({ name, ingredient_id: null, quantity, confidence, low_confidence: confidence < 0.5 });
  await mock("/api/analyze", 200, { analysis_id: analysisPath.split("/")[2], status: "awaiting_confirmation",
    ingredients: [ing("계란", "6개", 0.9), ing("양파", "2개", 0.8), ing("대파", "1단", 0.8), ing("두부", "1모", 0.7), ing("우유", "1팩", 0.9), ing("김치", "", 0.6), ing("애호박", "", 0.4), ing("버섯", "", 0.3)],
    unregistered: [], model_version: "qwen2.5vl:3b", prompt_version: "recognize_v3", elapsed_ms: 3000 }, 500);
  await clickText("재료 분석");
  await waitFor(`document.body.innerText.includes("확인 필요")`, 20000, "low confidence");
  await unmock();
  await sleep(500);
  await shot("03-needs-check");

  // SCR-08 레시피 둘러보기 (08): 첫 화면 링크 → 분류 탭 → 검색 → 카드 → 상세(사진) → 돌아오면 분류·검색 유지
  await goto(BASE + "/");
  await clickText("레시피 둘러보기", "a");
  await waitFor(`location.pathname === "/recipes" && document.querySelectorAll('main ul li a').length > 0`, 20000, "SCR-08");
  await sleep(1500);
  await shot("08-browse");
  timings.browseTabs = await evaluate(`[...document.querySelectorAll('nav[aria-label="분류"] button')].map(b => b.innerText.replace(/\s+/g," "))`);
  await clickText("국&찌개");
  await waitFor(`location.search.includes("c=") && [...document.querySelectorAll('main ul li a')].every(a => a.innerText.includes("국&찌개"))`, 20000, "SCR-08 tab");
  await typeInto('input[aria-label="레시피 검색"]', "두부");
  await waitFor(`location.search.includes("q=")`, 10000, "SCR-08 search");
  await sleep(1500);
  await shot("08-browse-soup-tofu");
  timings.browseSoupTofu = await evaluate(`document.querySelectorAll('main ul li a').length`);
  await evaluate(`document.querySelector('main ul li a').click()`);
  await waitFor(`document.body.innerText.includes("만드는 법")`, 15000, "SCR-08 detail");
  await sleep(2000);
  await shot("08-detail");
  await shot("08-detail-full", true);
  // 둘러보기 상세는 분석이 없으니 보유 표시(기본 양념 포함)가 하나도 없어야 한다 (08)
  timings.browseDetailMarks = await evaluate(`/기본 양념|✓ 있음|✕ 부족|없어도 돼요/.test(document.querySelector("main ul").innerText)`);
  if (timings.browseDetailMarks) throw new Error("browse detail shows ownership marks");
  timings.detailPhotos = await evaluate(`[...document.querySelectorAll('main img')].filter(i => i.complete && i.naturalWidth > 0).length`);
  await clickText("다른 레시피 둘러보기");
  await waitFor(`location.pathname === "/recipes" && location.search.includes("q=")`, 10000, "SCR-08 back");
  timings.browseKeptFilter = await evaluate(`decodeURIComponent(location.search)`);

  // 08: 저장된 레시피 먼저 → AI 부족분은 결과 화면에서 이어서 (사과·배: DB 1개 = 배 깍두기. 인식만 가로채고 추천은 실제 서버)
  await goto(BASE + "/");
  await setFile(photo);
  await mock("/api/analyze", 200, { analysis_id: analysisPath.split("/")[2], status: "awaiting_confirmation",
    ingredients: [ing("사과", "", 0.9), ing("배", "", 0.9)], unregistered: [], model_version: "qwen2.5vl:3b", prompt_version: "recognize_v3", elapsed_ms: 3000 }, 500);
  await clickText("재료 분석");
  await waitFor(`document.body.innerText.includes("사과")`, 20000, "fruit chips");
  await unmock();
  const tDb = Date.now();
  await clickText("레시피 추천");
  await waitFor(`location.pathname.endsWith("/results")`, 30000, "db-first results");
  timings.dbFirstMs = Date.now() - tDb;
  await waitFor(`document.body.innerText.includes("더 만들고 있어요")`, 5000, "generating card");
  await sleep(2500);
  await shot("04-results-generating");
  timings.cardsWhileGenerating = await evaluate(`document.querySelectorAll('ol > li article').length`);
  await waitFor(`!document.body.innerText.includes("더 만들고 있어요")`, 120000, "generation done");
  timings.allResultsMs = Date.now() - tDb;
  await sleep(800);
  await shot("04-results-generated");
  timings.cardsAfterGeneration = await evaluate(`document.querySelectorAll('ol > li article').length`);

  // SCR-02 '레시피를 고르는 중': 응답을 5초 늦춰 진행 화면을 찍는다
  await goto(BASE + (await evaluate(`location.pathname.replace("/results", "")`)));
  await waitFor(`document.body.innerText.includes("레시피 추천")`, 10000, "confirm again");
  await mock("/api/recipes/recommend", 200, () => ({ analysis_id: analysisPath.split("/")[2], status: "completed", recommendations: [], generated_count: 0, shortfall: 3, empty_reason: "no_match", elapsed_ms: 5000 }), 5000);
  await clickText("레시피 추천");
  await waitFor(`document.body.innerText.includes("레시피를 고르고 있어요")`, 5000, "recommending overlay");
  await sleep(1500);
  await shot("02-recommending");
  await waitFor(`location.pathname.endsWith("/results")`, 20000, "after delayed recommend");
  await unmock();

} catch (e) {
  log("FAIL", e.message);
  await shot("zz-failure").catch(() => {});
  process.exitCode = 1;
} finally {
  writeFileSync(join(outDir, "..", "run-log.json"), JSON.stringify(timings, null, 2));
  console.log(JSON.stringify(timings, null, 2));
  ws.close();
  proc.kill();
}
