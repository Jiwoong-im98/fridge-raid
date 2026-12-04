const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');
const { applyTheme } = require(process.argv[4] + '/scripts/apply_theme.js');

const IMG = process.argv[2];
const OUT = process.argv[3];

// reuse screen data from the docx generator
const src = fs.readFileSync(path.join(__dirname, 'doc.js'), 'utf8');
const screens = eval(src.slice(src.indexOf('const screens = [') + 'const screens = '.length, src.indexOf('\n];\n', src.indexOf('const screens = [')) + 3));
const S = Object.fromEntries(screens.map(s => [s.id, s]));

const FONT = '맑은 고딕';
const THEME = { name: 'Fridge Recipe Spec', headFontFace: FONT, bodyFontFace: FONT,
  colors: { dk1: '111827', lt1: 'FFFFFF', dk2: '374151', lt2: 'F3F4F6', accent1: 'F97316', accent2: 'E11D48', accent3: '6B7280',
    accent4: 'DC2626', accent5: '1E40AF', accent6: '5B21B6', hlink: '1E40AF', folHlink: '5B21B6' } };

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = '냉장고 레시피 앱 화면정의서 v0.1';
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: 'SPEC', background: { color: 'FFFFFF' },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.3, w: 9.5, h: 0.6, fontSize: 26, bold: true, color: C.text1, margin: 0, valign: 'middle', align: 'left' }, text: '' } },
    { text: { text: '냉장고 레시피 앱 화면정의서 v0.1', options: { x: 0.5, y: 7.12, w: 6, h: 0.28, fontSize: 9, color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.12, w: 0.6, h: 0.3, fontSize: 9, color: C.accent3, align: 'right' } });
pres.defineSlideMaster({ title: 'COVER', background: { color: '111827' },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.8, y: 2.4, w: 11.5, h: 1.2, fontSize: 44, bold: true, color: 'FFFFFF', margin: 0 }, text: '' } },
    { placeholder: { options: { name: 'body', type: 'body', x: 0.8, y: 3.7, w: 11.5, h: 1.2, fontSize: 16, color: 'D1D5DB', margin: 0, valign: 'top' }, text: '' } },
  ] });

const T = { fontFace: FONT, fontSize: 11, color: '111827', valign: 'middle', margin: [3, 5, 3, 5] };
const border = { type: 'solid', pt: 0.75, color: 'D1D5DB' };
const head = (t) => ({ text: t, options: { bold: true, fill: { color: 'F3F4F6' }, border, fontSize: 11 } });
const c = (t, o = {}) => ({ text: t, options: { border, ...o } });
const sub = (slide, text, y = 0.92) => slide.addText(text, { x: 0.5, y, w: 12.3, h: 0.35, fontSize: 12, color: C.accent3, margin: 0, isTextBox: true, objectName: 'subtitle' });

function phones(slide, files, caps, { x = 0.45, y = 1.45, h = 5.0 } = {}) {
  const ws = files.map(f => { const b = fs.readFileSync(path.join(IMG, f)); return h * b.readUInt32BE(16) / b.readUInt32BE(20); });
  const gap = 0.3, pad = 0.25;
  const totalW = ws.reduce((a, b) => a + b, 0) + gap * (files.length - 1) + pad * 2;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: totalW, h: h + 0.6, fill: { color: 'F3F4F6' }, line: { color: 'F3F4F6' }, rectRadius: 0.12, objectName: 'wireframe panel' });
  let cx = x + pad;
  files.forEach((f, i) => {
    slide.addText(caps[i], { x: cx, y: y + 0.08, w: ws[i], h: 0.3, fontSize: 11, bold: true, color: C.text2, align: 'center', margin: 0, isTextBox: true, objectName: 'state caption ' + (i + 1) });
    slide.addImage({ path: path.join(IMG, f), x: cx, y: y + 0.45, w: ws[i], h: h - 0.05, altText: caps[i] + ' 와이어프레임', objectName: 'wireframe ' + f });
    cx += ws[i] + gap;
  });
  return x + totalW;
}

function lines(t, w, fs = 11) {
  const unit = fs / 72; let n = 0;
  String(t).split('\n').forEach(par => { let width = 0; for (const ch of par) width += /[\u3131-\uD79D]/.test(ch) ? unit * 1.0 : unit * 0.55; n += Math.max(1, Math.ceil(width / (w - 0.16))); });
  return n;
}
function estH(rows, colW, fs = 11) { // rows: array of string arrays
  return rows.reduce((a, r) => a + Math.max(...r.map((t, i) => lines(t, colW[i], fs))) * fs / 72 * 1.25 + 0.1, 0);
}
function compTable(slide, comps, x, y, w) {
  const colW = [0.42, 1.55, w - 0.42 - 1.55 - 1.55, 1.55];
  const rows = [[head('No'), head('구성 요소'), head('설명 · 동작'), head('연결 API · 요구사항')]];
  comps.forEach(([n, name, desc, ev, rel]) => {
    const body = [{ text: desc, options: ev && ev !== '없음' ? { breakLine: true } : {} }];
    if (ev && ev !== '없음') body.push({ text: '→ ' + ev, options: { color: '4B5563' } });
    rows.push([c(n, { fill: { color: 'E11D48' }, color: 'FFFFFF', bold: true, align: 'center' }), c(name, { bold: true }), c(body), c(rel, { fontSize: 10, color: '374151' })]);
  });
  slide.addTable(rows, { x, y, w, colW, ...T, objectName: 'component table' });
  return y + estH([['No','구성 요소','설명 · 동작','연결 API · 요구사항'], ...comps.map(([n, name, desc, ev, rel]) => [n, name, desc + (ev && ev !== '없음' ? '\n→ ' + ev : ''), rel])], colW);
}
function excTable(slide, exc, x, y, w) {
  const colW = [2.1, w - 2.1 - 1.6, 1.6];
  const rows = [[head('예외 · 상태'), head('화면 처리'), head('관련')]];
  exc.forEach(([a, b, r]) => rows.push([c(a, { bold: true }), c(b), c(r, { fontSize: 10, color: '374151' })]));
  slide.addTable(rows, { x, y, w, colW, ...T, objectName: 'exception table' });
}
const label = (slide, t, x, y) => slide.addText(t, { x, y, w: 4, h: 0.3, fontSize: 13, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: 'label ' + t });

function screenSlide({ id, title, subtitle, files, caps, comps, exc, excRows, compY }) {
  const s = pres.addSlide({ masterName: 'SPEC', sectionTitle: '화면별 정의' });
  s.addText(title, { placeholder: 'title' });
  sub(s, subtitle);
  const right = phones(s, files, caps) + 0.35;
  const w = 12.85 - right;
  label(s, '구성 요소', right, 1.45);
  const end = compTable(s, comps, right, 1.8, w);
  if (exc) { const yy = Math.max(end + 0.3, compY || 0); label(s, '예외 · 상태 처리', right, yy); excTable(s, exc, right, yy + 0.35, w); console.log(title, 'exc at', yy.toFixed(2)); }
  return s;
}

const info = (id) => { const m = Object.fromEntries(S[id].info); return m; };
const range = (id, a, b) => S[id].comps.slice(a - 1, b);

// ---------- Cover ----------
pres.addSection({ title: '개요' });
let s = pres.addSlide({ masterName: 'COVER', sectionTitle: '개요' });
s.addText('냉장고 레시피 앱 화면정의서', { placeholder: 'title' });
s.addText([{ text: 'v0.1 · 2026-12-04', options: { breakLine: true } }, { text: '기준 문서: 냉장고 레시피 통합 PRD v0.2 (7장 화면 정의서) · SCR-01~07' }], { placeholder: 'body' });

// ---------- 문서 안내 + 공통 UI 원칙 ----------
s = pres.addSlide({ masterName: 'SPEC', sectionTitle: '개요' });
s.addText('읽는 법과 공통 UI 원칙', { placeholder: 'title' });
sub(s, '화면 1장 = 화면 1개 상태. 왼쪽 와이어프레임의 빨간 번호와 오른쪽 구성 요소 표의 No가 같다');
const cards = [
  ['빨간 번호', '와이어프레임의 구성 요소 번호. 오른쪽 표의 No와 같다'],
  ['주황 버튼', '포인트 색 1개 (Tailwind orange-500). 하단 고정 주요 버튼'],
  ['(가정)', 'PRD에 없어 이 문서에서 정한 내용. 마지막 장에 모아 둠'],
];
cards.forEach(([t, d], i) => {
  const x = 0.5 + i * 4.15;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.5, w: 3.85, h: 1.3, fill: { color: 'F3F4F6' }, line: { color: 'F3F4F6' }, rectRadius: 0.1, objectName: 'legend card ' + (i + 1) });
  if (i === 0) s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 1.72, w: 0.32, h: 0.32, fill: { color: 'E11D48' }, line: { color: 'E11D48' }, objectName: 'marker sample' });
  if (i === 1) s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.25, y: 1.74, w: 0.42, h: 0.28, fill: { color: 'F97316' }, line: { color: 'F97316' }, rectRadius: 0.05, objectName: 'accent sample' });
  s.addText(t, { x: x + (i === 2 ? 0.25 : 0.8), y: 1.7, w: 2.8, h: 0.36, fontSize: 15, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: 'legend title ' + (i + 1) });
  s.addText(d, { x: x + 0.25, y: 2.12, w: 3.4, h: 0.6, fontSize: 12, color: C.text2, margin: 0, valign: 'top', isTextBox: true, objectName: 'legend text ' + (i + 1) });
});
const pr = [['레이아웃', '모바일 우선, 최대 너비 768px 중앙 정렬. 하단 고정 주요 버튼 1개'], ['언어', '한국어. 재료·요리 이름은 한글 표기'],
  ['접근성', '버튼·칩은 텍스트 라벨 포함. 색만으로 상태를 구분하지 않는다 (확인 필요·보유·부족은 라벨을 함께 씀)'],
  ['로딩', '현재 단계 문구(재료를 찾고 있어요 / 레시피를 고르고 있어요)와 경과 시간'], ['빈 상태', '빈 이유와 다음 행동 1개 (예: 재료를 찾지 못했어요 + 직접 입력)'],
  ['오류', "실패한 단계와 해결 방법, '다시 시도'. 입력한 재료는 지우지 않는다"], ['완료', '결과 화면으로 자동 이동']];
s.addTable([[head('항목'), head('원칙')], ...pr.map(([a, b]) => [c(a, { bold: true }), c(b)])], { x: 0.5, y: 3.15, w: 12.3, colW: [1.8, 10.5], ...T, fontSize: 12, objectName: 'ui principles' });

// ---------- 화면 목록 ----------
s = pres.addSlide({ masterName: 'SPEC', sectionTitle: '개요' });
s.addText('화면 목록', { placeholder: 'title' });
sub(s, 'MVP는 SCR-01~05 (P0). SCR-06·07은 P2로 스케치만 둔다');
const list = [['SCR-01', '사진 업로드 (첫 화면)', 'P0', '앱 접속', 'SCR-02 → SCR-03', 'FR-UPL', 'API-01'],
  ['SCR-02', '진행 상태 (오버레이)', 'P0', '분석·추천 시작', 'SCR-03 / SCR-04', 'FR-COM-01~02', 'API-01·02·04·06'],
  ['SCR-03', '재료 확인·수정 ★핵심', 'P0', "인식 완료, '재료 다시 고르기'", 'SCR-02 → SCR-04', 'FR-ING', 'API-05, API-02'],
  ['SCR-04', '추천 결과', 'P0 (필터 P1)', '추천 완료', 'SCR-05, SCR-03', 'FR-REC-01~04, 06~07', 'API-02, API-03'],
  ['SCR-05', '레시피 상세', 'P0', '카드 선택', 'SCR-04', 'FR-REC-05', 'API-03'],
  ['SCR-06', '분석 기록', 'P2', "헤더 '기록'", 'SCR-04 (과거 결과)', 'FR-COM-04', 'API-07'],
  ['SCR-07', '즐겨찾기', 'P2', 'SCR-05 ☆ 저장', 'SCR-05', 'FR-COM-05', 'API-07']];
s.addTable([['ID', '화면', '우선순위', '진입 조건', '다음 이동', '관련 요구사항', '연결 API'].map(head),
  ...list.map(r => r.map((v, i) => c(v, i === 0 ? { bold: true, color: r[2].startsWith('P2') ? '6B7280' : 'C2410C' } : (r[2].startsWith('P2') ? { color: '6B7280' } : {}))))],
  { x: 0.5, y: 1.5, w: 12.3, colW: [1.0, 2.3, 1.3, 2.4, 1.9, 1.9, 1.5], ...T, fontSize: 13, rowH: 0.55, objectName: 'screen list' });

// ---------- 흐름도 ----------
s = pres.addSlide({ masterName: 'SPEC', sectionTitle: '개요' });
s.addText('화면 이동 흐름도', { placeholder: 'title' });
sub(s, "핵심은 재료 인식과 레시피 추천 사이에서 사용자가 재료를 바로잡는 SCR-03. 오류 후 '다시 시도'는 사진·재료를 그대로 쓴다");
s.addImage({ path: path.join(IMG, 'flow.png'), x: 0.75, y: 1.4, w: 11.8, h: 5.9, altText: '화면 이동 흐름도', objectName: 'flow diagram' });

// ---------- 화면별 ----------
pres.addSection({ title: '화면별 정의' });
const subOf = (id) => { const m = info(id); return `${m['우선순위']} · 진입: ${m['진입 조건']} · 다음: ${m['다음 이동']}`; };

screenSlide({ id: 'SCR-01', title: 'SCR-01 사진 업로드 · 기본', subtitle: subOf('SCR-01'), files: ['SCR-01_1.png'], caps: ['기본'], comps: range('SCR-01', 1, 4) });
screenSlide({ id: 'SCR-01', title: 'SCR-01 사진 업로드 · 미리보기와 오류', subtitle: '연결 API: API-01 POST /api/analyze · 관련: FR-UPL-01~05, AC-01~02, POL-IMG-01', files: ['SCR-01_2.png', 'SCR-01_3.png'], caps: ['미리보기', '형식·용량 오류'], comps: range('SCR-01', 5, 6), exc: S['SCR-01'].exc });
screenSlide({ id: 'SCR-02', title: 'SCR-02 진행 상태 · 인식 중과 추천 중', subtitle: subOf('SCR-02') + ' · SCR-01·03 위에 겹쳐 표시', files: ['SCR-02_1.png', 'SCR-02_2.png'], caps: ['재료 인식 중', '레시피 추천 중'], comps: range('SCR-02', 1, 3) });
screenSlide({ id: 'SCR-02', title: 'SCR-02 진행 상태 · 오류', subtitle: '연결 API: API-01·02 (응답까지 대기), API-04 (상태 복구), API-06 (연결 확인) · 관련: FR-COM-01~02, AC-10~11, D-07', files: ['SCR-02_3.png'], caps: ['오류'], comps: range('SCR-02', 4, 5), exc: S['SCR-02'].exc });
screenSlide({ id: 'SCR-03', title: 'SCR-03 재료 확인·수정 · 기본', subtitle: subOf('SCR-03'), files: ['SCR-03_1.png'], caps: ['기본 (인식 결과)'], comps: range('SCR-03', 1, 5) });
screenSlide({ id: 'SCR-03', title: 'SCR-03 재료 확인·수정 · 수정과 빈 상태', subtitle: '연결 API: API-05 GET /api/ingredients?q=, API-02 POST /api/recipes/recommend · 관련: FR-ING-02~06, AC-03~05', files: ['SCR-03_2.png', 'SCR-03_3.png'], caps: ['칩 눌러 수정', '빈 상태 · 자동완성'], comps: range('SCR-03', 6, 9) });
// SCR-03 exceptions on own slide with the main wireframe for context
(() => {
  const sl = pres.addSlide({ masterName: 'SPEC', sectionTitle: '화면별 정의' });
  sl.addText('SCR-03 재료 확인·수정 · 예외와 상태', { placeholder: 'title' });
  sub(sl, '재료가 0개가 되면 추천을 막고, 사전에 없는 재료도 추가할 수 있게 한다');
  const right = phones(sl, ['SCR-03_3.png'], ['빈 상태']) + 0.35;
  label(sl, '예외 · 상태 처리', right, 1.45);
  excTable(sl, S['SCR-03'].exc, right, 1.8, 12.85 - right);
})();
screenSlide({ id: 'SCR-04', title: 'SCR-04 추천 결과 · 기본', subtitle: subOf('SCR-04') + ' · 정렬: 일치율 → 부족 재료 수 → 조리 시간', files: ['SCR-04_1.png'], caps: ['기본 (DB 2 + AI 1)'], comps: range('SCR-04', 1, 4) });
screenSlide({ id: 'SCR-04', title: 'SCR-04 추천 결과 · 빈 상태', subtitle: '연결 API: API-02 응답, API-03 GET /api/recipes/{id} · 관련: FR-REC-01~04, 06~07, AC-06~09 · 표시 최소 일치율 50% (D-03 권장안)', files: ['SCR-04_2.png'], caps: ['빈 상태'], comps: range('SCR-04', 5, 5), exc: S['SCR-04'].exc });
screenSlide({ id: 'SCR-05', title: 'SCR-05 레시피 상세', subtitle: subOf('SCR-05') + ' · API-03 GET /api/recipes/{id}', files: ['SCR-05_1.png'], caps: ['전체 스크롤'], comps: S['SCR-05'].comps, exc: S['SCR-05'].exc });
screenSlide({ id: 'SCR-06 · SCR-07', title: 'SCR-06 분석 기록 · SCR-07 즐겨찾기 (P2)', subtitle: "P2 스케치 · 진입: 헤더 '기록 · 즐겨찾기', SCR-05 ☆ 저장 · API-07", files: ['SCR-06-07_1.png', 'SCR-06-07_2.png'], caps: ['SCR-06 분석 기록', 'SCR-07 즐겨찾기'], comps: S['SCR-06 · SCR-07'].comps, exc: S['SCR-06 · SCR-07'].exc });

// ---------- 가정 ----------
pres.addSection({ title: '확인할 점' });
s = pres.addSlide({ masterName: 'SPEC', sectionTitle: '확인할 점' });
s.addText('이 문서에서 정한 가정과 확인할 점', { placeholder: 'title' });
sub(s, 'PRD v0.2에 없어서 와이어프레임을 그리며 정한 내용. 바꿀 항목이 있으면 v0.2에 반영한다');
const asm = [
  ['1', 'SCR-02에 4단계(업로드·인식·확인·추천)를 모두 표시', 'PRD는 인식 중·추천 중만 정의. 전체 중 어디인지 알 수 있게 함', 'FR-COM-01'],
  ['2', '화면이 요청 단계를 직접 표시하고 API는 응답까지 대기', 'D-07 권장안(MVP). SSE는 이후 검토', 'D-07 (3주차 전)'],
  ['3', '칩 수정은 바텀 시트 방식', '모바일에서 이름·수량을 한 번에 고치기 쉬움', 'FR-ING-03'],
  ['4', "SCR-02 오류에 '처음으로' 버튼 추가", '다시 시도로 풀리지 않을 때 빠져나갈 길', 'FR-COM-02'],
  ['5', '자동완성은 입력 300ms 후 호출, 사전에 없는 재료도 추가 허용', '로컬 API 호출을 줄이고 사전 누락을 막음', 'API-05'],
  ['6', '필터(P1)는 받은 결과를 화면에서 거름', '추가 LLM 호출 없이 빠르게 반응', 'FR-REC-06'],
  ['7', '처리 시간 60초 초과 시 화면에서 요청 중단', 'PRD 4.6 가정값을 그대로 사용', '4.6'],
  ['8', "헤더 '기록 · 즐겨찾기'와 ☆ 버튼은 MVP에서 숨김", 'P2 범위', 'FR-COM-04~05'],
];
s.addTable([[head('No'), head('정한 내용'), head('이유'), head('연결')], ...asm.map(([n, a, b, r]) => [c(n, { fill: { color: 'F97316' }, color: 'FFFFFF', bold: true, align: 'center' }), c(a, { bold: true }), c(b), c(r)])],
  { x: 0.5, y: 1.5, w: 12.3, colW: [0.5, 5.0, 5.0, 1.8], ...T, fontSize: 12, rowH: 0.52, objectName: 'assumptions' });

pres.writeFile({ fileName: OUT }).then(async () => { await applyTheme(OUT, THEME); console.log('ok'); });
