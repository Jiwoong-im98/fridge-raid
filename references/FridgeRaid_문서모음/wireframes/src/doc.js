const fs = require('fs');
const path = require('path');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, ImageRun,
  HeadingLevel, AlignmentType, PageOrientation, PageBreak, BorderStyle, LevelFormat, Footer, PageNumber } = require('docx');

const IMG = process.argv[2];
const OUT = process.argv[3];
const FONT = '맑은 고딕';
const PAGE_W = 14670; // A4 landscape content width (0.75in margins)

const p = (text, opts = {}) => new Paragraph({ spacing: { after: 80 }, ...opts.para, children: [new TextRun({ text, font: FONT, size: opts.size || 20, bold: opts.bold, color: opts.color })] });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t })] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t })] });
const h3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun({ text: t })] });
const bullet = (t) => new Paragraph({ numbering: { reference: 'b', level: 0 }, spacing: { after: 60 }, children: [new TextRun({ text: t, font: FONT, size: 20 })] });
const brk = () => new Paragraph({ children: [new PageBreak()] });

const border = { style: BorderStyle.SINGLE, size: 4, color: 'BFC5CD' };
const borders = { top: border, bottom: border, left: border, right: border };
function cell(text, w, { head = false, fill } = {}) {
  const lines = String(text).split('\n');
  return new TableCell({
    width: { size: w, type: WidthType.DXA }, borders,
    shading: head ? { type: ShadingType.CLEAR, fill: 'F1F3F5', color: 'auto' } : (fill ? { type: ShadingType.CLEAR, fill, color: 'auto' } : undefined),
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: lines.map(l => new Paragraph({ children: [new TextRun({ text: l, font: FONT, size: 18, bold: head })] })),
  });
}
function table(widthsPct, header, rows) {
  const ws = widthsPct.map(x => Math.round(PAGE_W * x / 100));
  ws[ws.length - 1] = PAGE_W - ws.slice(0, -1).reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: PAGE_W, type: WidthType.DXA }, columnWidths: ws,
    rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, ws[i], { head: true })) }),
      ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, ws[i])) }))],
  });
}
function kv(rows) {
  const ws = [2400, PAGE_W - 2400];
  return new Table({ width: { size: PAGE_W, type: WidthType.DXA }, columnWidths: ws,
    rows: rows.map(([k, v]) => new TableRow({ children: [cell(k, ws[0], { head: true }), cell(v, ws[1])] })) });
}
function img(file, maxW, maxH) { // px at 96dpi
  const buf = fs.readFileSync(path.join(IMG, file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const s = Math.min(maxW / w, maxH / h);
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 120 },
    children: [new ImageRun({ type: 'png', data: buf, transformation: { width: Math.round(w * s), height: Math.round(h * s) },
      altText: { title: file, description: file + ' 와이어프레임', name: file } })] });
}
const space = () => new Paragraph({ spacing: { after: 60 }, children: [] });

const CW = [5, 15, 28, 32, 20];
const CH = ['No', '구성 요소', '설명', '이벤트·동작', '연결 API·요구사항'];
const EW = [22, 53, 25];
const EH = ['상황', '화면 처리', '관련'];

const screens = [
  { id: 'SCR-01', name: '사진 업로드 (첫 화면)', file: 'SCR-01.png',
    info: [['화면 ID / 화면명', 'SCR-01 / 사진 업로드 (첫 화면)'], ['우선순위', 'P0'], ['목적', '냉장고 사진 1장을 올리고 재료 분석을 시작한다'],
      ['진입 조건', '앱 접속 (첫 화면)'], ['다음 이동', "'재료 분석' → SCR-02(재료 인식 중) → SCR-03"], ['관련 요구사항', 'FR-UPL-01~05, AC-01~02, POL-IMG-01'], ['연결 API', 'API-01 POST /api/analyze']],
    comps: [
      ['1', '서비스 소개', '서비스 소개 한 줄과 보조 문구', '없음', 'PRD 7.1 비고'],
      ['2', '업로드 영역', '드래그 앤 드롭 영역. 허용 형식(JPG·PNG·WEBP)·용량(10MB)·1장 안내', '파일을 놓으면 화면에서 형식·용량을 먼저 검사한다. 통과하면 미리보기(5)로 바뀐다', 'FR-UPL-01, FR-UPL-05'],
      ['3', '선택 버튼', "'앨범에서 선택', '카메라로 촬영' 버튼 2개", '파일 선택창을 연다. 모바일 브라우저는 카메라 촬영(capture=environment)을 연다', 'FR-UPL-01~02'],
      ['4', "'재료 분석' 버튼", '하단 고정 주요 버튼. 사진을 고르기 전에는 비활성', '누르면 SCR-02(재료 인식 중)를 띄우고 API-01로 사진을 보낸다. 성공하면 SCR-03으로 이동한다', 'API-01, FR-COM-01'],
      ['5', '미리보기', "선택한 사진, 파일명·용량, '다시 선택' 링크", "'다시 선택'을 누르면 파일 선택창을 다시 연다", 'FR-UPL-03, AC-01'],
      ['6', '오류 안내', '형식·용량 위반 이유와 허용 기준', '업로드하지 않고 버튼을 비활성으로 유지한다. 새 파일을 고르면 사라진다', 'FR-UPL-05, AC-02'],
    ],
    exc: [
      ['허용 밖 형식', "'올릴 수 없는 사진이에요' + 허용 형식 안내. 업로드하지 않음", 'FR-UPL-05, AC-02'],
      ['10MB 초과', '같은 안내 + 선택한 파일 용량 표시', 'FR-UPL-05, AC-02'],
      ['카메라 권한 거부 (가정)', "'카메라를 쓸 수 없어요. 앨범에서 골라 주세요' 안내", 'FR-UPL-02'],
      ['서버·Ollama 연결 실패', 'SCR-02 오류 상태로 처리', '4.6, API-06'],
    ],
    note: '사진은 로컬 디스크에만 저장하고 외부로 보내지 않는다는 안내를 업로드 영역 아래에 둔다 (POL-IMG-01).' },
  { id: 'SCR-02', name: '진행 상태 (오버레이)', file: 'SCR-02.png',
    info: [['화면 ID / 화면명', 'SCR-02 / 진행 상태'], ['우선순위', 'P0'], ['목적', '인식·추천 요청이 도는 동안 현재 단계와 경과 시간을 보여 주고, 실패하면 복구 방법을 준다'],
      ['진입 조건', "SCR-01 '재료 분석' 또는 SCR-03 '레시피 추천'"], ['다음 이동', '완료 시 SCR-03 / SCR-04로 자동 이동. 취소 시 이전 화면'], ['표시 방식', 'SCR-01·03 위에 겹쳐 표시하는 오버레이 (PRD 제안)'],
      ['관련 요구사항', 'FR-COM-01~02, AC-10~11, D-07'], ['연결 API', 'API-01, API-02 (응답까지 대기), API-04 (상태 복구), API-06 (연결 확인)']],
    comps: [
      ['1', '단계 표시', '사진 업로드 → 재료 인식 → 재료 확인 → 레시피 추천 4단계. 완료·진행 중·실패를 아이콘과 텍스트로 함께 표시', '요청을 보낼 때와 응답을 받을 때 화면이 직접 단계를 바꾼다 (D-07 MVP 방식)', 'FR-COM-01, D-07'],
      ['2', '상태 문구·경과 시간', "'재료를 찾고 있어요' / '레시피를 고르고 있어요' + 경과 시간과 예상 시간", '1초마다 경과 시간을 갱신한다. 60초를 넘기면 요청을 중단하고 오류(4)로 바꾼다', 'FR-COM-01, 4.6'],
      ['3', "'취소' 버튼", '진행 중인 요청 중단', '요청을 중단하고(AbortController) 이전 화면으로 돌아간다. 사진과 재료는 그대로 둔다', 'PRD 7.3'],
      ['4', '오류 안내', '실패한 단계, 원인, 해결 방법', '오류 종류별 문구는 아래 예외 표를 따른다', 'FR-COM-02, 4.6'],
      ['5', "'다시 시도' / '처음으로'", '오류 상태의 버튼 2개', "'다시 시도'는 같은 요청을 다시 보낸다 (사진·재료 유지). '처음으로'는 SCR-01로 간다", 'FR-COM-02, AC-11'],
    ],
    exc: [
      ['비전 모델 JSON 형식 오류', "서버가 1회 재시도한 뒤에도 실패하면 '재료 인식에 실패했어요' + 다시 시도", '4.6, 5.5'],
      ['Ollama 미실행·연결 실패', "'AI 서버에 연결할 수 없어요' + Ollama 실행 방법 안내. 서버는 멈추지 않음", '4.6, AC-10, API-06'],
      ['처리 시간 60초 초과 (가정)', "요청 중단 → '시간이 너무 오래 걸려요' + 다시 시도", '4.6'],
      ['GPU 메모리 부족', "'AI 모델을 불러오지 못했어요' + 다시 시도. 서버는 로그 기록", '4.6, NFR-02'],
      ['진행 중 새로고침', 'API-04로 분석 상태를 다시 읽어 해당 화면으로 복구', 'API-04'],
    ] },
  { id: 'SCR-03', name: '재료 확인·수정 (핵심 화면)', file: 'SCR-03.png',
    info: [['화면 ID / 화면명', 'SCR-03 / 재료 확인·수정'], ['우선순위', 'P0 (기본 양념 토글 P1)'], ['목적', '인식 결과를 바로잡아 추천 정확도를 높인다'],
      ['진입 조건', "재료 인식 완료, 또는 SCR-04 '재료 다시 고르기'"], ['다음 이동', "'레시피 추천' → SCR-02(레시피 추천 중) → SCR-04"], ['검증', "확정 재료 1개 이상일 때만 '레시피 추천' 활성 (AC-05)"],
      ['관련 요구사항', 'FR-ING-02~06, AC-03~05, POL-MATCH-01'], ['연결 API', 'API-05 GET /api/ingredients?q=, API-02 POST /api/recipes/recommend']],
    comps: [
      ['1', '사진 썸네일·요약', '업로드한 사진 썸네일, 인식된 재료 수, 안내 문구', '썸네일을 누르면 사진을 크게 본다 (가정)', 'PRD 7.3 SCR-03'],
      ['2', '재료 칩', '이름 + 수량 + 삭제(×). 신뢰도 0.5 미만은 점선 테두리 + \'확인 필요\' 라벨 (색만으로 구분하지 않음)', '×는 칩 삭제. 칩을 누르면 수정 시트(6)를 연다', 'FR-ING-02~03, AC-03'],
      ['3', '재료 추가 입력', '자동완성 입력창', '입력 300ms 후(가정) API-05를 부른다. 목록에서 고르면 칩을 추가한다. 이미 있는 재료는 추가하지 않는다', 'FR-ING-03, API-05'],
      ['4', '기본 양념 토글 (P1)', '소금·간장·식용유 등을 있다고 볼지 선택. 기본 켜짐', '값을 추천 요청에 함께 보낸다', 'FR-ING-04, POL-MATCH-01'],
      ['5', "'레시피 추천' 버튼", '하단 고정. 확정 재료 수 표시', 'SCR-02(레시피 추천 중)를 띄우고 API-02로 분석 ID, 확정 재료, 양념 토글을 보낸다. 성공하면 SCR-04로 이동', 'FR-ING-06, API-02'],
      ['6', '재료 수정 시트', '이름(자동완성)·수량 입력, 삭제·저장', "저장하면 칩을 바꾸고 '확인 필요' 표시를 없앤다", 'FR-ING-03, AC-04'],
      ['7', '빈 상태 안내', "'재료를 찾지 못했어요' + 원인과 직접 입력 안내", '입력창(8)에 자동으로 포커스를 준다', 'FR-ING-05'],
      ['8', '자동완성 목록', '일치 부분 강조, 비슷한 재료 제안', '항목을 누르면 칩으로 추가한다', 'API-05'],
      ['9', '비활성 버튼', "확정 재료 0개일 때 '재료를 1개 이상 추가해 주세요'", '누를 수 없다', 'AC-05'],
    ],
    exc: [
      ['인식된 재료 0개', '빈 상태(7) + 직접 입력 안내. 흐름은 이어 간다', 'FR-ING-05'],
      ['칩을 모두 삭제', "버튼 비활성(9)으로 바뀜", 'FR-ING-06, AC-05'],
      ['자동완성 결과 없음 (가정)', "'사전에 없는 재료예요' + 입력한 그대로 추가 허용", 'FR-ING-03'],
      ['자동완성 API 실패 (가정)', '목록 없이 입력값 그대로 추가 허용', 'API-05'],
      ['뒤로 가기 (가정)', "'수정한 재료가 사라져요' 확인 후 SCR-01", '-'],
    ] },
  { id: 'SCR-04', name: '추천 결과', file: 'SCR-04.png',
    info: [['화면 ID / 화면명', 'SCR-04 / 추천 결과'], ['우선순위', 'P0 (필터 P1)'], ['목적', '확정 재료로 만들 수 있는 레시피를 일치율 순으로 보여 준다'],
      ['진입 조건', '추천 완료 (API-02 응답)'], ['다음 이동', "카드 선택 → SCR-05, '재료 다시 고르기' → SCR-03"], ['정렬', '일치율 → 부족 재료 수 → 조리 시간 (AC-08). 표시 최소 일치율 50% (D-03 권장안)'],
      ['관련 요구사항', 'FR-REC-01~04, 06~07, AC-06~09, POL-GEN-04'], ['연결 API', 'API-02 응답 데이터, API-03 GET /api/recipes/{id} (상세 이동 시)']],
    comps: [
      ['1', '필터 (P1)', '조리 시간·난이도·인분 칩', '받은 결과를 화면에서 거른다 (재요청 없음, 가정)', 'FR-REC-06'],
      ['2', '추천 카드 (DB)', "요리 이름, 일치율 막대 + %, 조리 시간·난이도·인분, 부족 재료 수와 이름, 'DB' 배지", '카드를 누르면 SCR-05로 이동한다', 'FR-REC-01, 03, AC-08'],
      ['3', '추천 카드 (AI 생성) + 안내', "'AI 생성' 배지 + '검수되지 않았어요' 안내", '카드를 누르면 SCR-05로 이동한다', 'FR-REC-04, POL-GEN-04, AC-09'],
      ['4', "'재료 다시 고르기'", '하단 고정 버튼', '확정 재료를 유지한 채 SCR-03으로 돌아간다', 'FR-REC-07'],
      ['5', '빈 상태', "'추천할 레시피를 찾지 못했어요' + 원인 + '재료 수정하기'", "'재료 수정하기'를 누르면 SCR-03으로 간다", '4.6'],
    ],
    exc: [
      ['DB 0건 + LLM 생성 실패', '빈 상태(5) + 재료 수정 유도', '4.6, FR-REC-07'],
      ['결과 1~2개 (생성 일부 실패, 가정)', "있는 결과만 보여 주고 '더 찾지 못했어요' 문구 추가", 'FR-REC-02'],
      ['필터 결과 0개 (P1)', "'조건에 맞는 레시피가 없어요' + 필터 해제 버튼", 'FR-REC-06'],
    ] },
  { id: 'SCR-05', name: '레시피 상세', file: 'SCR-05.png',
    info: [['화면 ID / 화면명', 'SCR-05 / 레시피 상세'], ['우선순위', 'P0'], ['목적', '레시피를 따라 만들 수 있도록 재료(보유·부족)와 조리 단계를 보여 준다'],
      ['진입 조건', 'SCR-04 카드 선택'], ['다음 이동', "뒤로 / '다른 레시피 보기' → SCR-04"], ['관련 요구사항', 'FR-REC-04~05, POL-GEN-04, 1장 범위(알레르기 판단 안 함)'], ['연결 API', 'API-03 GET /api/recipes/{id}']],
    comps: [
      ['1', '제목·요약', '요리 이름, 출처 배지, 조리 시간·난이도·인분·일치율', '없음', 'FR-REC-05'],
      ['2', 'AI 생성 안내', '검수되지 않았다는 안내. source=ai 레시피에서만 표시', '없음', 'FR-REC-04, POL-GEN-04'],
      ['3', '재료·분량', "재료별 분량과 '✓ 있음 / ✕ 부족 / ✓ 기본 양념' 라벨. 색과 텍스트를 함께 씀", '기본 양념 표시는 SCR-03 토글 값을 따른다', 'FR-REC-05, POL-MATCH-01'],
      ['4', '조리 단계', '번호 목록', '없음', 'FR-REC-05'],
      ['5', '알레르기 주의', '알레르기·식품 안전은 판단하지 않는다는 문구. 항상 표시', '없음', 'PRD 1장'],
      ['6', "'다른 레시피 보기'", '하단 고정 버튼', 'SCR-04로 돌아간다 (결과 유지)', '-'],
    ],
    exc: [
      ['상세 불러오기 실패', "'레시피를 불러오지 못했어요' + 다시 시도", 'API-03'],
      ['레시피 없음 (404)', "'레시피를 찾을 수 없어요' + 결과로 돌아가기", 'API-03'],
    ],
    note: '헤더의 ☆ 즐겨찾기는 P2이며 MVP에서는 숨긴다.' },
  { id: 'SCR-06 · SCR-07', name: '분석 기록 · 즐겨찾기 (P2 스케치)', file: 'SCR-06-07.png',
    info: [['화면 ID / 화면명', 'SCR-06 분석 기록 / SCR-07 즐겨찾기'], ['우선순위', 'P2 (MVP 이후)'], ['진입 조건', "SCR-01 헤더 '기록 · 즐겨찾기', SCR-05 ☆ 저장"],
      ['다음 이동', 'SCR-06 항목 → 그때의 SCR-04 결과, SCR-07 카드 → SCR-05'], ['관련 요구사항', 'FR-COM-04~05, POL-IMG-02(D-05)'], ['연결 API', 'API-07 GET·POST /api/favorites, GET /api/history']],
    comps: [
      ['1', '분석 기록 목록 (SCR-06)', '분석 일시, 사진 썸네일, 재료 수, 추천 수', '항목을 누르면 당시 추천 결과(SCR-04)를 다시 본다', 'FR-COM-04, API-07'],
      ['1', '즐겨찾기 목록 (SCR-07)', '저장한 레시피 카드 (출처 배지, 저장일)', '카드를 누르면 SCR-05로 이동한다', 'FR-COM-05, API-07'],
    ],
    exc: [['기록·즐겨찾기 없음', "빈 이유 + '사진 올리기' 버튼 1개", '7.2 상태 표현'], ['보관 기간 지난 사진 (D-05)', '썸네일 대신 기본 이미지 표시', 'POL-IMG-02']],
    note: 'P2 범위라 요구사항이 확정되면 v0.2에서 상세화한다.' },
];

const children = [];
children.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun('냉장고 레시피 앱 화면정의서')] }));
children.push(p('v0.1 · 2026-12-04 · 기준 문서: 냉장고 레시피 통합 PRD v0.2 (7장 화면 정의서)', { color: '6B7280' }));
children.push(space());
children.push(kv([
  ['문서 목적', 'PRD v0.2의 화면 정의(SCR-01~07)를 화면별 와이어프레임과 구성 요소, 이벤트·연결 API, 예외 상태로 풀어 3주차 Next.js 화면 구현의 기준으로 쓴다'],
  ['범위', 'P0: SCR-01~05 (상세) · P2: SCR-06~07 (스케치)'],
  ['읽는 법', '와이어프레임의 빨간 번호는 각 화면 "구성 요소" 표의 No와 같다. 와이어프레임은 배치와 동작을 정하는 그림이고, 색·글꼴은 실제 디자인이 아니다'],
  ['표시', "'(가정)'은 PRD에 없어 이 문서에서 정한 내용이다. 5장에서 한꺼번에 확인한다"],
]));

children.push(h1('1. 공통 UI 원칙'));
children.push(table([18, 82], ['항목', '원칙'], [
  ['레이아웃', '모바일 우선, 최대 너비 768px 중앙 정렬. 하단 고정 주요 버튼 1개'],
  ['언어', '한국어. 재료·요리 이름은 한글 표기'],
  ['스타일', 'Tailwind CSS 기본 팔레트, 포인트 색 1개 (와이어프레임은 orange-500 #F97316로 표시)'],
  ['접근성', '버튼·칩은 텍스트 라벨 포함. 색만으로 상태를 구분하지 않는다 (확인 필요·보유·부족은 라벨을 함께 씀)'],
  ['로딩', '현재 단계 문구(재료를 찾고 있어요 / 레시피를 고르고 있어요)와 경과 시간'],
  ['빈 상태', '빈 이유와 다음 행동 1개 (예: 재료를 찾지 못했어요 + 직접 입력)'],
  ['오류', "실패한 단계와 해결 방법, '다시 시도'. 입력한 재료는 지우지 않는다"],
  ['완료', '결과 화면으로 자동 이동'],
]));

children.push(h1('2. 화면 목록'));
children.push(table([9, 15, 7, 18, 21, 15, 15], ['ID', '화면', '우선순위', '진입 조건', '다음 이동', '관련 요구사항', '연결 API'], [
  ['SCR-01', '사진 업로드 (첫 화면)', 'P0', '앱 접속', 'SCR-02 → SCR-03', 'FR-UPL', 'API-01'],
  ['SCR-02', '진행 상태 (오버레이)', 'P0', '분석·추천 시작', 'SCR-03 / SCR-04, 오류 시 다시 시도', 'FR-COM-01~02', 'API-01·02·04·06'],
  ['SCR-03', '재료 확인·수정', 'P0', "인식 완료, '재료 다시 고르기'", 'SCR-02 → SCR-04', 'FR-ING', 'API-05, API-02'],
  ['SCR-04', '추천 결과', 'P0 (필터 P1)', '추천 완료', 'SCR-05, SCR-03', 'FR-REC-01~04, 06~07', 'API-02, API-03'],
  ['SCR-05', '레시피 상세', 'P0', '카드 선택', 'SCR-04', 'FR-REC-05', 'API-03'],
  ['SCR-06', '분석 기록', 'P2', "헤더 '기록'", 'SCR-04 (과거 결과)', 'FR-COM-04', 'API-07'],
  ['SCR-07', '즐겨찾기', 'P2', 'SCR-05 ☆ 저장', 'SCR-05', 'FR-COM-05', 'API-07'],
]));

children.push(brk());
children.push(h1('3. 화면 이동 흐름도'));
children.push(img('flow.png', 940, 480));
children.push(p("굵은 선은 주 흐름, 회색 선은 되돌아가기, 빨간 점선은 오류 흐름, 회색 점선은 P2다. 핵심은 재료 인식과 레시피 추천 사이에서 사용자가 재료를 바로잡는 SCR-03이다. SCR-02 오류에서 '다시 시도'를 누르면 실패한 요청을 다시 보내고, 인식 단계 실패라면 SCR-01의 사진을, 추천 단계 실패라면 SCR-03의 재료를 그대로 쓴다.", { size: 18, color: '4B5563' }));

children.push(brk());
children.push(h1('4. 화면별 정의'));
screens.forEach((s, i) => {
  if (i > 0) children.push(brk());
  children.push(h2(`${s.id} ${s.name}`));
  children.push(img(s.file, s.file === 'SCR-05.png' ? 560 : 900, 540));
  children.push(brk());
  children.push(h3(`${s.id} 화면 정보`));
  children.push(kv(s.info));
  children.push(h3('구성 요소'));
  children.push(table(CW, CH, s.comps));
  children.push(h3('예외·상태 처리'));
  children.push(table(EW, EH, s.exc));
  if (s.note) { children.push(space()); children.push(p('참고 · ' + s.note, { size: 18, color: '4B5563' })); }
});

children.push(brk());
children.push(h1('5. 이 문서에서 정한 가정과 확인할 점'));
children.push(table([5, 40, 35, 20], ['No', '내용', '이유', '연결'], [
  ['1', 'SCR-02에 4단계(업로드·인식·확인·추천)를 모두 표시', 'PRD는 인식 중·추천 중만 정의. 사용자가 전체 중 어디인지 알 수 있게 함', 'FR-COM-01'],
  ['2', '진행 상태는 화면이 요청 단계를 직접 표시하고 API는 응답까지 대기', 'D-07 권장안(MVP). SSE는 이후 검토', 'D-07 (3주차 전 결정)'],
  ['3', '칩 수정은 바텀 시트 방식', '모바일에서 이름·수량을 한 번에 고치기 쉬움', 'FR-ING-03'],
  ['4', "SCR-02 오류에 '처음으로' 버튼 추가", '다시 시도로 풀리지 않을 때 빠져나갈 길', 'FR-COM-02'],
  ['5', '자동완성 호출은 입력 300ms 후, 사전에 없는 재료도 추가 허용', '로컬 API 호출 횟수를 줄이고 사전 누락을 막음', 'API-05'],
  ['6', '필터(P1)는 받은 결과를 화면에서 거름', '추가 LLM 호출 없이 빠르게 반응', 'FR-REC-06'],
  ['7', '처리 시간 60초 초과 시 화면에서 요청 중단', 'PRD 4.6 가정값을 그대로 사용', '4.6'],
  ['8', "헤더 '기록 · 즐겨찾기'와 ☆ 버튼은 MVP에서 숨김", 'P2 범위', 'FR-COM-04~05'],
]));

const doc = new Document({
  creator: '냉장고 레시피 프로젝트', title: '냉장고 레시피 앱 화면정의서 v0.1',
  styles: {
    default: { document: { run: { font: FONT, size: 20 } } },
    paragraphStyles: [
      { id: 'Title', name: 'Title', basedOn: 'Normal', run: { font: FONT, size: 40, bold: true }, paragraph: { spacing: { before: 0, after: 120 }, keepNext: true } },
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 30, bold: true, color: '111827' }, paragraph: { spacing: { before: 240, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 26, bold: true, color: 'C2410C' }, paragraph: { spacing: { before: 120, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 22, bold: true, color: '374151' }, paragraph: { spacing: { before: 160, after: 80 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [{ reference: 'b', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE }, margin: { top: 1080, bottom: 1080, left: 1080, right: 1080 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: '냉장고 레시피 앱 화면정의서 v0.1 · ', font: FONT, size: 16, color: '9CA3AF' }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: '9CA3AF' })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(OUT, b); console.log('written', OUT); });
