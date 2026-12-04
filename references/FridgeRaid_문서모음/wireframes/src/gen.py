import subprocess, pathlib, sys

OUT = pathlib.Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'WenQuanYi Zen Hei',sans-serif;background:#F3F4F6;color:#111827;padding:28px 32px}
.title{font-size:22px;font-weight:700;margin-bottom:4px}
.sub{font-size:13px;color:#6B7280;margin-bottom:20px}
.row{display:flex;gap:40px;align-items:flex-start}
.col{display:flex;flex-direction:column;align-items:center;gap:10px}
.cap{font-size:14px;font-weight:700;color:#374151;background:#fff;border:1px solid #D1D5DB;border-radius:14px;padding:4px 14px}
.phone{position:relative;width:360px;height:740px;background:#fff;border:2px solid #374151;border-radius:30px;overflow:hidden;display:flex;flex-direction:column}
.phone.tall{height:1180px}
.status{height:26px;font-size:11px;color:#6B7280;display:flex;justify-content:space-between;padding:6px 22px 0}
.hdr{height:50px;display:flex;align-items:center;justify-content:space-between;padding:0 16px;border-bottom:1px solid #E5E7EB;font-weight:700;font-size:16px}
.hdr .ic{font-size:13px;color:#6B7280;font-weight:400}
.body{flex:1;padding:16px 16px 16px 32px;display:flex;flex-direction:column;gap:12px;overflow:hidden}
.foot{padding:12px 16px 22px 32px;border-top:1px solid #E5E7EB}
.btn{height:50px;border-radius:12px;background:#F97316;color:#fff;font-weight:700;font-size:16px;display:flex;align-items:center;justify-content:center}
.btn.off{background:#D1D5DB;color:#6B7280}
.btn.ghost{background:#fff;color:#374151;border:1.5px solid #9CA3AF}
.btn.sm{height:40px;font-size:14px}
.muted{color:#6B7280;font-size:12px}
.t13{font-size:13px}.t15{font-size:15px}.b{font-weight:700}
.img{background:#E5E7EB;border:1px solid #9CA3AF;position:relative;overflow:hidden;border-radius:10px}
.img:before,.img:after{content:'';position:absolute;left:50%;top:50%;width:150%;height:1px;background:#9CA3AF}
.img:before{transform:translate(-50%,-50%) rotate(var(--a,30deg))}
.img:after{transform:translate(-50%,-50%) rotate(calc(-1 * var(--a,30deg)))}
.drop{border:2px dashed #9CA3AF;border-radius:14px;height:250px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;background:#F9FAFB}
.cam{width:56px;height:44px;border:2px solid #6B7280;border-radius:8px;position:relative}
.cam:after{content:'';position:absolute;width:18px;height:18px;border:2px solid #6B7280;border-radius:50%;left:17px;top:11px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{border:1.5px solid #9CA3AF;border-radius:18px;padding:6px 10px;font-size:13px;display:flex;gap:6px;align-items:center;background:#fff}
.chip .x{color:#6B7280;font-weight:700}
.chip.low{border-style:dashed;border-color:#F59E0B;background:#FFFBEB}
.tag{font-size:10px;border-radius:6px;padding:1px 5px;background:#FEF3C7;color:#92400E;font-weight:700}
.tag.ai{background:#EDE9FE;color:#5B21B6}
.tag.db{background:#DBEAFE;color:#1E40AF}
.tag.miss{background:#FEE2E2;color:#991B1B}
.tag.have{background:#DCFCE7;color:#166534}
.input{height:44px;border:1.5px solid #9CA3AF;border-radius:10px;padding:0 12px;display:flex;align-items:center;font-size:13px;color:#9CA3AF}
.input.focus{border-color:#F97316;color:#111827}
.dd{border:1px solid #D1D5DB;border-radius:10px;margin-top:-8px;box-shadow:0 4px 10px rgba(0,0,0,.08);background:#fff}
.dd div{padding:9px 12px;font-size:13px;border-bottom:1px solid #F3F4F6}
.toggle{display:flex;justify-content:space-between;align-items:center;font-size:13px;padding:10px 12px;border:1px solid #E5E7EB;border-radius:10px}
.sw{width:40px;height:22px;border-radius:11px;background:#F97316;position:relative}
.sw:after{content:'';position:absolute;right:3px;top:3px;width:16px;height:16px;border-radius:50%;background:#fff}
.card{border:1.5px solid #D1D5DB;border-radius:12px;padding:10px;display:flex;gap:10px;background:#fff}
.card .img{width:76px;height:76px;flex:none}
.bar{height:6px;background:#E5E7EB;border-radius:3px;overflow:hidden}
.bar i{display:block;height:100%;background:#F97316}
.fchips{display:flex;gap:6px}
.fchip{font-size:12px;border:1px solid #9CA3AF;border-radius:14px;padding:4px 10px}
.fchip.on{background:#111827;color:#fff;border-color:#111827}
.note{font-size:12px;background:#F5F3FF;border:1px solid #DDD6FE;border-radius:8px;padding:8px 10px;color:#4C1D95}
.warn{font-size:12px;background:#F9FAFB;border:1px solid #E5E7EB;border-radius:8px;padding:8px 10px;color:#4B5563}
.err{font-size:13px;background:#FEF2F2;border:1px solid #FECACA;border-radius:10px;padding:10px 12px;color:#991B1B}
.dim{position:absolute;inset:0;background:rgba(17,24,39,.55);display:flex;align-items:center;justify-content:center;padding:20px}
.modal{background:#fff;border-radius:16px;padding:20px 20px 20px 34px;width:100%;display:flex;flex-direction:column;gap:14px;align-items:stretch}
.steps{display:flex;flex-direction:column;gap:8px}
.st{display:flex;gap:10px;align-items:center;font-size:14px}
.dot{width:22px;height:22px;border-radius:50%;border:2px solid #D1D5DB;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#9CA3AF}
.dot.done{background:#111827;border-color:#111827;color:#fff}
.dot.cur{border-color:#F97316;color:#F97316}
.dot.fail{background:#DC2626;border-color:#DC2626;color:#fff}
.spin{width:44px;height:44px;border-radius:50%;border:5px solid #E5E7EB;border-top-color:#F97316;align-self:center}
.li{display:flex;justify-content:space-between;align-items:center;font-size:13px;padding:7px 0;border-bottom:1px solid #F3F4F6}
.stp{display:flex;gap:10px;font-size:13px;line-height:1.45}
.stp b{flex:none;width:22px;height:22px;border-radius:50%;background:#111827;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center}
.sheet{position:absolute;left:0;right:0;bottom:0;background:#fff;border-radius:18px 18px 0 0;padding:18px 16px 24px 34px;display:flex;flex-direction:column;gap:12px}
.grab{width:40px;height:4px;border-radius:2px;background:#D1D5DB;align-self:center}
.m{position:absolute;width:22px;height:22px;border-radius:50%;background:#E11D48;color:#fff;font-size:12px;font-weight:700;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 2px #fff;z-index:9}
.rel{position:relative}
.legend{margin-top:16px;font-size:12px;color:#6B7280;display:flex;gap:18px;align-items:center}
.legend span{display:inline-flex;gap:6px;align-items:center}
"""

def M(n, top=0, left=0, gap=None):
    if gap is None:
        gap = 0 if top == 4 else 12
    return f'<div style="position:relative;height:0;margin-bottom:-{gap}px"><div class="m" style="top:2px;left:-27px">{n}</div></div>'

def phone(inner, tall=False):
    return f'<div class="phone{" tall" if tall else ""}"><div class="status"><span>9:41</span><span>●●● ▮</span></div>{inner}</div>'

PH=[]
def col(cap, ph):
    PH.append(ph)
    return f'<div class="col"><div class="cap">{cap}</div>{ph}</div>'

LEGEND = '<div class="legend"><span><i class="m" style="position:static;display:inline-flex">n</i> 화면정의서 구성 요소 번호</span><span><i style="display:inline-block;width:18px;height:12px;background:#F97316;border-radius:3px"></i> 포인트 색(주요 버튼)</span><span>와이어프레임 · 실제 디자인 아님</span></div>'

def page(name, title, sub, cols, w, h):
    for i, ph in enumerate(PH):
        tall = 'phone tall' in ph
        sw, sh = 372, (1192 if tall else 752)
        sh_html = f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body style="width:{sw}px;height:{sh}px;padding:6px;background:#F3F4F6">{ph}</body></html>'
        sp = OUT / f"{name}_{i+1}.html"; sp.write_text(sh_html, encoding="utf-8")
        subprocess.run(["google-chrome","--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars","--force-device-scale-factor=2",f"--window-size={sw},{sh}",f"--screenshot={OUT / (name + '_' + str(i+1) + '.png')}",sp.as_uri()],check=True,capture_output=True)
    PH.clear()
    html = f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body style="width:{w}px;height:{h}px"><div class="title">{title}</div><div class="sub">{sub}</div><div class="row">{"".join(cols)}</div>{LEGEND}</body></html>'
    p = OUT / f"{name}.html"
    p.write_text(html, encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size={w},{h}", f"--screenshot={OUT / (name + '.png')}",
                    p.as_uri()], check=True, capture_output=True)

HDR1 = '<div class="hdr"><span>🥕 냉장고 레시피</span><span class="ic">기록 · 즐겨찾기</span></div>'

# ---------- SCR-01 ----------
s1a = phone(HDR1 + f'''<div class="body rel">
{M(1,6,6)}<div><div class="t15 b">냉장고 사진 한 장이면 충분해요</div><div class="muted" style="margin-top:4px">사진 속 재료를 찾아 지금 만들 수 있는 요리를 추천해 드려요.</div></div>
{M(2,78,6)}<div class="drop"><div class="cam"></div><div class="t13 b">사진을 끌어다 놓거나 선택하세요</div><div class="muted">JPG · PNG · WEBP, 10MB 이하 · 1장</div></div>
{M(3,350,6)}<div style="display:flex;gap:8px"><div class="btn ghost sm" style="flex:1">앨범에서 선택</div><div class="btn ghost sm" style="flex:1">카메라로 촬영</div></div>
<div class="muted">사진은 이 컴퓨터에만 저장되고 외부로 보내지 않아요.</div>
</div><div class="foot rel">{M(4,4,6)}<div class="btn off">재료 분석</div></div>''')
s1b = phone(HDR1 + f'''<div class="body rel">
<div><div class="t15 b">냉장고 사진 한 장이면 충분해요</div><div class="muted" style="margin-top:4px">사진 속 재료를 찾아 지금 만들 수 있는 요리를 추천해 드려요.</div></div>
{M(5,78,6)}<div class="img" style="height:300px;--a:40deg"></div>
<div style="display:flex;justify-content:space-between;align-items:center"><span class="muted">fridge_1204.jpg · 3.2MB</span><span class="t13 b" style="text-decoration:underline">다시 선택</span></div>
</div><div class="foot"><div class="btn">재료 분석</div></div>''')
s1c = phone(HDR1 + f'''<div class="body rel">
<div><div class="t15 b">냉장고 사진 한 장이면 충분해요</div><div class="muted" style="margin-top:4px">사진 속 재료를 찾아 지금 만들 수 있는 요리를 추천해 드려요.</div></div>
<div class="drop" style="border-color:#FCA5A5"><div class="cam"></div><div class="t13 b">사진을 끌어다 놓거나 선택하세요</div><div class="muted">JPG · PNG · WEBP, 10MB 이하 · 1장</div></div>
{M(6,338,6)}<div class="err"><b>올릴 수 없는 사진이에요</b><br>10MB 이하의 JPG·PNG·WEBP 사진만 올릴 수 있어요. (선택한 파일: 14.8MB)</div>
<div style="display:flex;gap:8px"><div class="btn ghost sm" style="flex:1">앨범에서 선택</div><div class="btn ghost sm" style="flex:1">카메라로 촬영</div></div>
</div><div class="foot"><div class="btn off">재료 분석</div></div>''')
page("SCR-01", "SCR-01 사진 업로드 (첫 화면)", "P0 · 진입: 앱 접속 · 다음: SCR-02(인식중) → SCR-03",
     [col("① 기본", s1a), col("② 미리보기", s1b), col("③ 형식·용량 오류", s1c)], 1240, 960)

# ---------- SCR-02 ----------
behind = '<div class="hdr"><span>🥕 냉장고 레시피</span><span class="ic">기록 · 즐겨찾기</span></div><div class="body"><div class="img" style="height:300px;--a:40deg"></div></div>'
def overlay(steps, mid, bottom, marks=("","","")):
    return phone(behind + f'<div class="dim"><div class="modal rel">{marks[0]}<div class="steps">{steps}</div>{marks[1]}{mid}{marks[2]}{bottom}</div></div>')
def st(cls, num, label, right=""):
    return f'<div class="st"><div class="dot {cls}">{num}</div><span style="flex:1">{label}</span><span class="muted">{right}</span></div>'
s2a = overlay(st("done","✓","사진 업로드","완료")+st("cur","2","재료 인식","진행 중")+st("","3","재료 확인")+st("","4","레시피 추천"),
    '<div class="spin"></div>'+M(2,gap=14)+'<div style="text-align:center"><div class="t15 b">재료를 찾고 있어요</div><div class="muted" style="margin-top:4px">12초 지났어요 · 보통 30초 안에 끝나요 '+'</div></div>',
    '<div class="btn ghost sm">취소</div>', (M(1,gap=14),'',M(3,gap=14)))
s2b = overlay(st("done","✓","사진 업로드","완료")+st("done","✓","재료 인식","완료")+st("done","✓","재료 확인","8개")+st("cur","4","레시피 추천","진행 중"),
    '<div class="spin"></div><div style="text-align:center"><div class="t15 b">레시피를 고르고 있어요</div><div class="muted" style="margin-top:4px">8초 지났어요 · DB에서 찾고 부족하면 AI가 만들어요</div></div>',
    '<div class="btn ghost sm">취소</div>')
s2c = overlay(st("done","✓","사진 업로드","완료")+st("fail","!","재료 인식","실패")+st("","3","재료 확인")+st("","4","레시피 추천"),
    '<div class="err"><b>AI 서버에 연결할 수 없어요</b><br>Ollama가 실행 중인지 확인한 뒤 다시 시도해 주세요. 올린 사진은 그대로 있어요.</div>',
    '<div class="btn sm">다시 시도</div><div class="btn ghost sm">처음으로</div>', ('',M(4,gap=14),M(5,gap=14)))
page("SCR-02", "SCR-02 진행 상태 (오버레이)", "P0 · SCR-01·03 위에 겹쳐 표시 · 완료 시 SCR-03 / SCR-04로 자동 이동",
     [col("① 재료 인식 중", s2a), col("② 레시피 추천 중", s2b), col("③ 오류", s2c)], 1240, 960)

# ---------- SCR-03 ----------
HDR3 = '<div class="hdr"><span>‹ 재료 확인</span><span class="ic">3 / 4 단계</span></div>'
chips = ''.join(f'<div class="chip">{n} <span class="muted">{q}</span> <span class="x">×</span></div>' for n,q in [("달걀","6개"),("양파","2개"),("대파","1단"),("두부","1모"),("우유","1팩"),("김치","")])
chips += '<div class="chip low">애호박? <span class="tag">확인 필요</span> <span class="x">×</span></div><div class="chip low">버섯? <span class="tag">확인 필요</span> <span class="x">×</span></div>'
s3a = phone(HDR3 + f'''<div class="body rel">
{M(1,6,6)}<div style="display:flex;gap:10px;align-items:center"><div class="img" style="width:64px;height:64px;flex:none"></div><div><div class="t15 b">재료 8개를 찾았어요</div><div class="muted">틀린 재료는 고치고, 빠진 재료는 추가해 주세요.</div></div></div>
{M(2,92,6)}<div class="chips">{chips}</div>
<div class="muted">점선 칩은 인식이 확실하지 않은 재료예요. 눌러서 확인해 주세요.</div>
{M(3,262,6)}<div class="input">＋ 재료 추가 (예: 감자)</div>
{M(4,320,6)}<div class="toggle"><span>기본 양념은 있다고 보기<br><span class="muted">소금·간장·식용유·설탕 등 (P1)</span></span><div class="sw"></div></div>
</div><div class="foot rel">{M(5,4,6)}<div class="btn">레시피 추천 (재료 8개)</div></div>''')
s3b = phone(HDR3 + f'''<div class="body rel">
<div style="display:flex;gap:10px;align-items:center"><div class="img" style="width:64px;height:64px;flex:none"></div><div><div class="t15 b">재료 8개를 찾았어요</div><div class="muted">틀린 재료는 고치고, 빠진 재료는 추가해 주세요.</div></div></div>
<div class="chips">{chips}</div>
</div>
<div class="dim" style="align-items:flex-end;padding:0"></div>
<div class="sheet">{M(6,8,8)}<div class="grab"></div><div class="t15 b">재료 수정</div>
<div class="muted">이름</div><div class="input focus">애호박</div>
<div class="muted">수량 (선택)</div><div class="input focus">1개</div>
<div style="display:flex;gap:8px"><div class="btn ghost sm" style="flex:1;color:#B91C1C;border-color:#FCA5A5">삭제</div><div class="btn sm" style="flex:2">저장</div></div></div>''')
s3c = phone(HDR3 + f'''<div class="body rel">
{M(7,6,6)}<div class="warn" style="text-align:center;padding:16px"><div class="t15 b" style="color:#111827">재료를 찾지 못했어요</div><div style="margin-top:4px">사진이 어둡거나 재료가 가려졌을 수 있어요.<br>아래에서 재료를 직접 입력해 주세요.</div></div>
{M(8,122,6)}<div class="input focus">감ㅈ|</div>
<div class="dd"><div><b>감자</b></div><div><b>감</b>자전분</div><div>고<b>구마</b> (비슷한 재료)</div></div>
<div class="chips"><div class="chip">대파 <span class="x">×</span></div></div>
<div class="muted">사진 다시 찍기 ›</div>
</div><div class="foot rel">{M(9,4,6)}<div class="btn off">재료를 1개 이상 추가해 주세요</div></div>''')
page("SCR-03", "SCR-03 재료 확인·수정 (핵심 화면)", "P0 · 진입: 재료 인식 완료 또는 SCR-04 '재료 다시 고르기' · 다음: SCR-02(추천중) → SCR-04",
     [col("① 기본 (인식 결과)", s3a), col("② 칩 눌러 수정", s3b), col("③ 빈 상태 · 자동완성", s3c)], 1240, 960)

# ---------- SCR-04 ----------
HDR4 = '<div class="hdr"><span>‹ 추천 레시피</span><span class="ic">재료 8개 기준</span></div>'
def card(title, badge, pct, meta, miss):
    b = '<span class="tag ai">AI 생성</span>' if badge=="ai" else '<span class="tag db">DB</span>'
    return f'''<div class="card"><div class="img"></div><div style="flex:1;display:flex;flex-direction:column;gap:5px">
<div style="display:flex;justify-content:space-between"><span class="t15 b">{title}</span>{b}</div>
<div style="display:flex;gap:8px;align-items:center"><div class="bar" style="flex:1"><i style="width:{pct}%"></i></div><span class="t13 b">{pct}%</span></div>
<div class="muted">{meta}</div><div class="t13">{miss}</div></div></div>'''
s4a = phone(HDR4 + f'''<div class="body rel">
{M(1,6,6)}<div class="fchips"><span class="fchip on">30분 이내</span><span class="fchip">난이도 ▾</span><span class="fchip">인분 ▾</span><span class="muted" style="margin-left:auto">P1</span></div>
<div class="muted">일치율 → 부족 재료 수 → 조리 시간 순</div>
{M(2,72,6)}{card("달걀말이","db",100,"15분 · 쉬움 · 2인분",'<span class="tag have">부족 재료 0개</span>')}
{card("양파 달걀볶음","db",83,"20분 · 쉬움 · 2인분",'<span class="tag miss">부족 재료 1개</span> <span class="muted">굴소스</span>')}
{M(3,292,6)}{card("두부 김치 덮밥","ai",100,"25분 · 보통 · 1인분",'<span class="tag have">부족 재료 0개</span>')}
<div class="note" style="margin-top:-4px">AI가 만든 레시피예요. 검수되지 않았으니 참고용으로 봐 주세요.</div>
</div><div class="foot rel">{M(4,4,6)}<div class="btn ghost">‹ 재료 다시 고르기</div></div>''')
s4b = phone(HDR4 + f'''<div class="body rel" style="justify-content:center;align-items:stretch">
{M(5,190,6)}<div class="warn" style="text-align:center;padding:22px 14px"><div class="t15 b" style="color:#111827">추천할 레시피를 찾지 못했어요</div><div style="margin-top:6px">재료가 너무 적거나 AI 생성에 실패했어요.<br>재료를 더 추가하거나 고쳐서 다시 추천받아 보세요.</div></div>
</div><div class="foot"><div class="btn">재료 수정하기</div></div>''')
page("SCR-04", "SCR-04 추천 결과", "P0 (필터 P1) · 진입: 추천 완료 · 다음: 카드 선택 → SCR-05, '재료 다시 고르기' → SCR-03",
     [col("① 기본 (DB 2 + AI 1)", s4a), col("② 빈 상태", s4b)], 840, 960)

# ---------- SCR-05 ----------
ings = ''.join(f'<div class="li"><span>{n} <span class="muted">{q}</span></span><span class="tag {c}">{t}</span></div>' for n,q,c,t in
    [("달걀","3개","have","✓ 있음"),("양파","1/2개","have","✓ 있음"),("대파","1/3대","have","✓ 있음"),("굴소스","1큰술","miss","✕ 부족"),("간장","1작은술","have","✓ 기본 양념")])
steps = ''.join(f'<div class="stp"><b>{i}</b><span>{s}</span></div>' for i,s in enumerate(
    ["양파는 채 썰고 대파는 송송 썬다.","달걀에 소금 한 꼬집을 넣고 푼다.","팬에 기름을 두르고 양파를 2분 볶는다.","달걀물을 붓고 반쯤 익으면 젓가락으로 섞는다.","굴소스와 간장으로 간하고 대파를 올린다."],1))
s5 = phone('<div class="hdr"><span>‹ 추천 결과</span><span class="ic">☆ 즐겨찾기 (P2)</span></div>' + f'''<div class="body rel">
<div class="img" style="height:180px;flex:none"></div>
{M(1,204,6)}<div><div style="display:flex;gap:6px;align-items:center"><span class="t15 b" style="font-size:18px">양파 달걀볶음</span><span class="tag db">DB</span></div>
<div class="muted" style="margin-top:4px">20분 · 쉬움 · 2인분 · 일치율 83%</div></div>
{M(2,266,6)}<div class="note"><b>AI 생성 레시피일 때만 표시</b> · AI가 만든 레시피예요. 검수되지 않았으니 분량·조리 시간을 확인하며 만들어 주세요.</div>
{M(3,330,6)}<div><div class="t15 b" style="margin-bottom:4px">재료 <span class="muted">보유 4 · 부족 1</span></div>{ings}</div>
{M(4,560,6)}<div style="display:flex;flex-direction:column;gap:8px"><div class="t15 b">만드는 법</div>{steps}</div>
{M(5,848,6)}<div class="warn">알레르기·식품 안전은 판단하지 않아요. 재료의 알레르기 성분과 신선도는 직접 확인해 주세요.</div>
</div><div class="foot rel">{M(6,4,6)}<div class="btn ghost">‹ 다른 레시피 보기</div></div>''', tall=True)
s5side = f'''<div style="width:330px;display:flex;flex-direction:column;gap:12px;padding-top:40px">
<div class="cap" style="align-self:flex-start">표시 규칙</div>
<div class="warn" style="font-size:13px;line-height:1.6;background:#fff">
<b>보유/부족 구분</b><br>색 + 텍스트 라벨(✓ 있음 / ✕ 부족)을 함께 쓴다. 색만으로 구분하지 않는다.<br><br>
<b>기본 양념</b><br>SCR-03 토글이 켜져 있으면 '✓ 기본 양념'으로 표시, 꺼져 있으면 '✕ 부족'.<br><br>
<b>AI 생성 안내</b><br>source=ai 레시피에서만 ②를 노출한다.<br><br>
<b>알레르기 주의</b><br>모든 레시피 하단에 항상 노출한다.<br><br>
<b>즐겨찾기(☆)</b><br>P2. MVP에서는 숨긴다.</div></div>'''
page("SCR-05", "SCR-05 레시피 상세", "P0 · 진입: SCR-04 카드 선택 · 다음: 뒤로 → SCR-04 · 전체 스크롤 화면",
     [col("① 전체 스크롤", s5), s5side], 840, 1390)

# ---------- SCR-06 / 07 ----------
hist = ''.join(f'''<div class="card"><div class="img" style="width:60px;height:60px"></div><div style="flex:1"><div class="t13 b">{d}</div><div class="muted">재료 {n}개 · 추천 {r}개</div><div class="muted">{ing}</div></div><span class="muted" style="align-self:center">›</span></div>'''
    for d,n,r,ing in [("12월 4일 오후 1:40",8,3,"달걀, 양파, 대파 외 5"),("12월 2일 오후 7:12",5,3,"두부, 김치, 돼지고기 외 2"),("11월 28일 오후 6:30",3,2,"감자, 양파, 당근")])
s6 = phone('<div class="hdr"><span>‹ 분석 기록</span><span class="ic">P2</span></div>' + f'''<div class="body rel">{M(1,6,6)}{hist}<div class="muted">사진은 30일 뒤 자동 삭제돼요 (D-05 권장안).</div></div>''')
fav = ''.join(card(t,b,p,m,x) for t,b,p,m,x in [("달걀말이","db",100,"15분 · 쉬움","저장 12월 4일"),("두부 김치 덮밥","ai",100,"25분 · 보통","저장 12월 2일")])
s7 = phone('<div class="hdr"><span>‹ 즐겨찾기</span><span class="ic">P2</span></div>' + f'''<div class="body rel">{M(1,6,6)}{fav}<div class="muted">카드를 누르면 SCR-05 레시피 상세로 이동해요. 일치율은 저장 당시 기준이에요.</div></div>''')
page("SCR-06-07", "SCR-06 분석 기록 · SCR-07 즐겨찾기 (P2 스케치)", "MVP 이후 · 헤더의 '기록 · 즐겨찾기'에서 진입",
     [col("SCR-06 분석 기록", s6), col("SCR-07 즐겨찾기", s7)], 840, 960)
print("done")
