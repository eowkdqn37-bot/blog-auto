import json
blogs={
 "5060":dict(C="#1b2a4a",C2="#2c5d94",A="#f2c14e",SOFT="#eef2f8",cfg=dict(
   badge="50·60대 생활 정보",title="연금·지원금·건강, 꼭 챙길 것만 쉽게",desc="공식 발표 자료를 기준으로 금액과 신청 방법을 계산해 정리합니다.",ph="예: 기초연금, 노인일자리, 건강검진",latest=8,hidePosts=True,
   order=[3,2,1,0],
   cats=[dict(name="연금·노후",tok="연금노후",sub="기초연금·국민연금·노후 자금",g="linear-gradient(135deg,#1b2a4a,#2c5d94)",kw=["연금","노후","경제전망","금리"]),
         dict(name="지원금·복지",tok="지원금복지",sub="노인일자리·바우처·지원사업",g="linear-gradient(135deg,#7a4b12,#c98a2b)",kw=["일자리","바우처","장려금","지원","돌봄","실업급여","복지","귀농"]),
         dict(name="건강·의료",tok="건강의료",sub="건강검진·예방접종·건강보험",g="linear-gradient(135deg,#145a54,#2a9488)",kw=["건강","독감","검진","예방접종","한랭","요양","병원","질환","혈당"]),
         dict(name="세금·절세",tok="세금절세",sub="연말정산·공제·환급",g="linear-gradient(135deg,#5a2d6e,#9150a8)",kw=["연말정산","공제","세액","세금","환급","증여","상속"])])),
 "shop":dict(C="#164236",C2="#24785a",A="#ff9a3c",SOFT="#eef7f2",cfg=dict(
   badge="가격으로 비교하는 살림 연구소",title="부모님 선물부터 생필품까지, 단위 가격으로 비교",desc="1롤당·1ml당·1시간당 가격과 공공 시험 결과로 고르기 쉽게 정리합니다.",ph="예: 핫팩, 화장지, 효도 선물",latest=8,hidePosts=True,
   order=[1,2,0],
   cats=[dict(name="효도템·건강",tok="효도템건강",sub="부모님 건강·생활 도우미",g="linear-gradient(135deg,#164236,#24785a)",kw=["부모님","효도","방한화","미끄럼","실버","안마","혈압","보청기"]),
         dict(name="생활 생필품",tok="생활생필품",sub="화장지·세제·보습 단위가격",g="linear-gradient(135deg,#1d4f73,#3a86b8)",kw=["화장지","로션","보습","세제","생수","물티슈","단열"]),
         dict(name="계절템",tok="계절템모음",sub="겨울 난방·선물·시즌 용품",g="linear-gradient(135deg,#9a3b12,#e2772f)",kw=["크리스마스","핫팩","히터","온풍기","전기요","매트","내복","발열","트리","축제","선물"])])),
}
t=open('template.html').read()
for k,b in blogs.items():
    s=t
    for key in ["C","C2","A","SOFT"]: s=s.replace("%%"+key+"%%",b[key])
    s=s.replace("%%CFG%%",json.dumps(b["cfg"],ensure_ascii=False))
    open(f"home-{k}.html","w").write(s)
print("ok")
