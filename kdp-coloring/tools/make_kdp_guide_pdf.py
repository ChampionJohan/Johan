import sys, os, re
COUNTRY=sys.argv[1] if len(sys.argv)>1 else 'USA'
FRIENDS_TXT='Kapi, Coco, Kimmy, Bana, Jjinny, Rami and Panny' if COUNTRY=='USA' else 'Kapi, Coco, Kimmy, Bana, Jjinny, Rami, Panny and Bechu'
EP=f'/home/user/Johan/kdp-coloring/world/{COUNTRY.lower()}/color_guide/ebook/Kapis_World_Trip_{COUNTRY}_Color_Guide.epub'
MB=round(os.path.getsize(EP)/1048576,1)
DLV=round(MB*0.15,2)
def r70(p,mb=MB): return round(p*0.7-mb*0.15,2)
def r35(p): return round(p*0.35,2)
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
pdfmetrics.registerFont(TTFont('K','/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',subfontIndex=0))
out=f'/home/user/Johan/kdp-coloring/world/{COUNTRY.lower()}/color_guide/ebook/KDP_Upload_Guide_{COUNTRY}_ColorGuide.pdf'
W,H=A4; M=48
c=canvas.Canvas(out,pagesize=A4); c.setTitle(f"KDP 업로드 가이드 — Kapi's World Trip: {COUNTRY} Color Guide")
NAVY=HexColor('#1E4690'); RED=HexColor('#D93C3C'); INK=HexColor('#222222'); GR=HexColor('#666666')
y=H-M
def new():
    global y
    c.showPage(); y=H-M
def wrap(t,size,width):
    lines=[];cur=''
    for ch in t:
        if c.stringWidth(cur+ch,'K',size)>width: lines.append(cur);cur=ch
        else: cur+=ch
    if cur: lines.append(cur)
    return lines
def P(t,size=10.5,color=INK,indent=0,lead=1.55,gap=4):
    global y
    for l in wrap(t,size,W-2*M-indent):
        if y<M+20: new()
        c.setFont('K',size);c.setFillColor(color);c.drawString(M+indent,y,l);y-=size*lead
    y-=gap
def Hd(t):
    global y
    if y<M+80: new()
    y-=6;c.setFillColor(NAVY);c.rect(M,y-4,W-2*M,22,fill=1,stroke=0);c.setFillColor(HexColor('#FFFFFF'));c.setFont('K',13);c.drawString(M+8,y+2,t);y-=30
def B(t,**k): P('- '+t,indent=12,**k)
def T(rows,cols,size=9.5):
    global y
    for r,row in enumerate(rows):
        h=18
        if y<M+30: new()
        x=M
        for i,cell in enumerate(row):
            c.setFillColor(HexColor('#E8EEF8') if r==0 else HexColor('#FFFFFF')); c.setStrokeColor(HexColor('#BBBBBB'))
            c.rect(x,y-h+4,cols[i],h,fill=1,stroke=1); c.setFillColor(INK); c.setFont('K',size); c.drawString(x+4,y-8,cell); x+=cols[i]
        y-=h
    y-=8
c.setFillColor(NAVY);c.rect(0,H-90,W,90,fill=1,stroke=0)
c.setFillColor(HexColor('#FFD650'));c.setFont('K',22);c.drawString(M,H-48,'Amazon KDP 이북 업로드 가이드')
c.setFillColor(HexColor('#FFFFFF'));c.setFont('K',12);c.drawString(M,H-72,f"Kapi's World Trip: {COUNTRY} Color Guide  |  고정 레이아웃 EPUB 55쪽")
y=H-120
Hd('0. 결론 (먼저 읽으세요)')
B(f'올릴 파일은 2개입니다: Kapis_World_Trip_{COUNTRY}_Color_Guide.epub(본문+표지 포함), cover.jpg(1600×2560 표지).')
B(f'가장 중요한 주의: 파일이 {MB}MB라 70% 로열티를 고르면 전송비가 약 ${DLV}(= {MB}MB × $0.15)이 빠집니다. $4.99에서 70% 선택 시 1부당 약 ${r70(4.99)}, 35% 선택 시 약 ${r35(4.99)}입니다. $4.99 이상이면 70%가, $2.99 근처면 35%가 유리합니다(아래 3장).')
B('그림이 AI로 만들어졌으므로 KDP의 "AI 생성 콘텐츠" 질문에 반드시 "예"로 답해야 합니다.')
B('이 환경에서는 Kindle Previewer·EPUBCheck를 실행하지 못했습니다. 업로드 전에 Kindle Previewer로 한 번 열어 보세요(아래 1장).')
Hd('1. 업로드 전 준비')
B('Kindle Previewer 설치(무료, Amazon 제공)로 EPUB을 열어 55쪽이 모두 세로·잘림 없이 나오는지 확인합니다. 오류가 나면 알려 주시면 고쳐서 다시 만듭니다.')
B('KDP 계정(kdp.amazon.com)에 세금·은행 정보가 입력되어 있어야 합니다.')
B('색칠책(인쇄본)과 별도 상품으로 등록합니다. 같은 내용을 중복 등록하지 않았는지 확인합니다(이 이북은 색 참고서이며 색칠책 본문과 다른 책입니다).')
Hd('2. 등록 단계 (KDP → 책장 → +만들기 → Kindle eBook)')
P('① Kindle eBook 상세 정보',11,NAVY)
T([['항목','입력값'],['언어','English'],['책 제목',"Kapi's World Trip"],['부제',f'{COUNTRY} Color Guide: Full-Color Companion to the Coloring Book'],['저자 / 출판사','Kapi\'s World Trip (필명 사용 가능)'],['연령','8–14세'],['AI 생성 콘텐츠','예 — 이미지(그림·표지): AI 생성']],[120,W-2*M-120])
P('설명(Description) 예시:',10,GR)
P(f"See exactly which colors to use on every page of Kapi's World Trip: {COUNTRY}. All 50 scenes are shown in full color, with color swatches and names, plus a color chart for {FRIENDS_TXT}. A companion to the coloring book - not a coloring book itself. Ages 8-14.",10,INK,12)
P(f'키워드 7개(각 50자 이하): coloring book color guide / capybara coloring / kids travel coloring / {COUNTRY} coloring pages / color reference for kids / cute animal coloring / companion coloring book',10,INK,12)
P('카테고리는 KDP 화면의 목록에서 어린이(Children\'s) 쪽 색칠·활동 관련 항목을 최대 3개 고릅니다. 카테고리 이름은 KDP가 수시로 바꾸므로 화면에서 직접 확인하세요.',10,INK,12)
P('② Kindle eBook 콘텐츠',11,NAVY)
B('DRM: 선택 사항입니다(한 번 정하면 바꿀 수 없으니 신중히 결정).')
B(f'원고 업로드: Kapis_World_Trip_{COUNTRY}_Color_Guide.epub.')
B('표지 업로드: cover.jpg(1600×2560, JPG). EPUB 안에도 같은 표지가 들어 있습니다.')
B('미리보기: 업로드 후 KDP "Launch Previewer"에서 55쪽을 모두 넘겨 보고 이상이 없을 때만 저장합니다.')
B('ISBN은 이북에는 필요 없습니다(ASIN 자동 부여).')
P('③ Kindle eBook 가격 책정',11,NAVY)
B('KDP Select(독점 90일)는 선택 사항입니다. 처음엔 해제해도 됩니다.')
B('판매 지역: 모든 지역. 아래 3장의 로열티 선택을 확인합니다.')
B('"출판" 클릭 → 심사는 보통 72시간 이내입니다.')
if y<400: new()
Hd('3. 가격과 로열티 (전송비 계산)')
P('KDP 안내에 따르면 70% 옵션의 로열티는 "세금 제외 정가의 70%에서 전송비를 뺀 금액"이며, Amazon.com의 전송비는 MB당 $0.15입니다. 전송비는 Amazon이 변환한 파일 크기 기준이라 실제 값은 달라질 수 있습니다. 2026-07-07부터 70% 가격 구간은 $2.99–$12.99로 확대되었습니다.')
T([['정가',f'70% 옵션 ({MB}MB)','35% 옵션 (전송비 없음)','70% 옵션 (파일 6MB로 축소 시)']]+[[f'${p}',f'약 ${r70(p)}',f'약 ${r35(p)}',f'약 ${r70(p,6)}'] for p in (2.99,4.99,6.99)],[60,150,150,W-2*M-360],9)
P('※ 위 금액은 단순 계산(정가×비율 - '+str(MB)+'MB×$0.15, 세금 제외, 변환 크기 = 업로드 크기로 가정)이며 KDP 화면의 로열티 계산기가 최종입니다. 가장 확실한 방법은 이미지를 줄이는 것입니다: 이 파일은 이미 그림을 1008px·품질 70으로 줄여 만든 버전입니다(원본 22MB → 약 9MB).',9.5,GR)
Hd('4. 업로드 체크리스트')
for t in ['Kindle Previewer에서 55쪽 모두 정상(표지·친구 색상표 2쪽·장면 50쪽·마지막 쪽)','제목·부제·설명에 타 브랜드명·상표 없음(캐릭터는 자체 창작)','AI 생성 콘텐츠 = 예로 체크','색칠책과 중복 등록 아님(색 참고서)','가격: 파일 크기 대비 로열티 옵션(35%/70%) 계산 확인','미리보기에서 표지가 새 표지(COLOR GUIDE)인지 확인']:
    B('□ '+t)
Hd('5. 출처')
P('KDP 도움말: eBook 로열티·전송비 https://kdp.amazon.com/help/topic/G200634500 , 가격 안내 https://kdp.amazon.com/help/topic/A29FL26OKE7R7B , AI 콘텐츠 정책 https://kdp.amazon.com/help/topic/G200672390 . 고정 레이아웃 EPUB 규격과 표지 권장 크기는 이번 검색에서 확인하지 못해, 업로드 화면의 안내와 Kindle Previewer 결과를 기준으로 하세요.',9.5,GR)
c.save();print(out)
