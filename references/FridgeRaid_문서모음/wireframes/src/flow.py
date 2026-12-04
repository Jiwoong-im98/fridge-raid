import subprocess, pathlib, sys
OUT = pathlib.Path(sys.argv[1])
W, H = 1640, 820
BW, BH = 190, 100
# id: (x, y, title, sub, kind)
N = {
 "s1": (40, 300, "SCR-01", "사진 업로드", "p0"),
 "s2a": (310, 300, "SCR-02", "진행 상태 · 재료 인식 중", "ov"),
 "s3": (580, 300, "SCR-03", "재료 확인·수정", "core"),
 "s2b": (850, 300, "SCR-02", "진행 상태 · 레시피 추천 중", "ov"),
 "s4": (1120, 300, "SCR-04", "추천 결과", "p0"),
 "s5": (1390, 300, "SCR-05", "레시피 상세", "p0"),
 "err": (580, 540, "SCR-02 오류", "실패 단계 + 다시 시도", "err"),
 "s6": (40, 620, "SCR-06", "분석 기록 (P2)", "p2"),
 "s7": (1390, 620, "SCR-07", "즐겨찾기 (P2)", "p2"),
}
style = {"p0": "#fff;border:2px solid #374151", "core": "#FFF7ED;border:2.5px solid #F97316",
         "ov": "#F3F4F6;border:2px dashed #6B7280", "err": "#FEF2F2;border:2px solid #DC2626",
         "p2": "#fff;border:2px dashed #9CA3AF;color:#6B7280"}
def c(k, side):
    x, y, *_ = N[k]
    return {"l": (x, y + BH/2), "r": (x + BW, y + BH/2), "t": (x + BW/2, y), "b": (x + BW/2, y + BH)}[side]
paths = []
def edge(a, sa, b, sb, label, color="#111827", dash=False, bend=0, lx=0, ly=0):
    (x1, y1), (x2, y2) = c(a, sa), c(b, sb)
    if bend:
        mx, my = (x1 + x2)/2, min(y1, y2) + bend if bend < 0 else max(y1, y2) + bend
        d = f"M{x1},{y1} C{x1},{my} {x2},{my} {x2},{y2}"
        tx, ty = (x1 + x2)/2, my + (12 if bend > 0 else -2) * (0.75)
    else:
        d = f"M{x1},{y1} L{x2},{y2}"
        tx, ty = (x1 + x2)/2, (y1 + y2)/2 - 10
    da = ' stroke-dasharray="7 5"' if dash else ''
    m = "r" if color == "#111827" else ("g" if color == "#6B7280" else "e")
    paths.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2"{da} marker-end="url(#{m})"/>')
    paths.append(f'<text x="{tx+lx}" y="{ty+ly}" text-anchor="middle" fill="{color}" font-size="12.5" paint-order="stroke" stroke="#F9FAFB" stroke-width="5">{label}</text>')

edge("s1","r","s2a","l","'재료 분석'")
edge("s2a","r","s3","l","완료 시 자동")
edge("s3","r","s2b","l","'레시피 추천'")
edge("s2b","r","s4","l","완료 시 자동")
edge("s4","r","s5","l","카드 선택")
edge("s5","t","s4","t","뒤로 · '다른 레시피 보기'", color="#6B7280", bend=-90)
edge("s4","t","s3","t","'재료 다시 고르기' · 빈 결과 '재료 수정하기'", color="#6B7280", bend=-150)
edge("s2a","t","s1","t","취소", color="#6B7280", bend=-70)
edge("s2b","t","s3","t","취소", color="#6B7280", bend=-70)
edge("s2a","b","err","l","실패 (60초 초과·연결 오류)", color="#DC2626", dash=True, lx=-40, ly=10)
edge("s2b","b","err","r","실패", color="#DC2626", dash=True, lx=30, ly=10)
edge("err","t","s3","b","'다시 시도' (재료 유지)", color="#DC2626", lx=0, ly=0)
edge("s1","b","s6","t","헤더 '기록'", color="#6B7280", dash=True)
edge("s5","b","s7","t","☆ 저장", color="#6B7280", dash=True)

boxes = "".join(f'<div style="position:absolute;left:{x}px;top:{y}px;width:{BW}px;height:{BH}px;background:{style[k]};border-radius:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px"><div style="font-size:17px;font-weight:700">{t}</div><div style="font-size:13px;color:#4B5563;text-align:center;padding:0 8px">{s}</div></div>' for _,(x,y,t,s,k) in N.items())
marker = lambda i, col: f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>'
svg = f'<svg width="{W}" height="{H}" style="position:absolute;left:0;top:0"><defs>{marker("r","#111827")}{marker("g","#6B7280")}{marker("e","#DC2626")}</defs>{"".join(paths)}</svg>'
legend = '''<div style="position:absolute;left:330px;top:770px;font-size:13px;color:#374151;display:flex;gap:22px;align-items:center">
<span>━ 주 흐름</span><span style="color:#6B7280">━ 되돌아가기</span><span style="color:#DC2626">┅ 오류 흐름</span><span style="color:#6B7280">┅ P2 (MVP 이후, SCR-06에서 과거 결과 SCR-04 다시 보기)</span>
<span style="border:2.5px solid #F97316;background:#FFF7ED;padding:2px 8px;border-radius:6px">핵심 화면</span><span style="border:2px dashed #6B7280;padding:2px 8px;border-radius:6px">오버레이</span></div>'''
html = f'''<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;width:{W}px;height:{H}px;background:#F9FAFB;font-family:'WenQuanYi Zen Hei',sans-serif;position:relative;color:#111827">
<div style="position:absolute;left:40px;top:28px"><div style="font-size:24px;font-weight:700">화면 이동 흐름도</div><div style="font-size:14px;color:#6B7280;margin-top:6px">사진 업로드 → 재료 인식 → 재료 확인·수정 → 레시피 추천 → 결과 → 상세 · 핵심은 인식과 추천 사이의 사용자 확인(SCR-03)</div></div>
{svg}{boxes}{legend}</body></html>'''
p = OUT / "flow.html"; p.write_text(html, encoding="utf-8")
subprocess.run(["google-chrome","--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars","--force-device-scale-factor=2",f"--window-size={W},{H}",f"--screenshot={OUT/'flow.png'}",p.as_uri()],check=True,capture_output=True)
