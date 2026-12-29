# Builds the invented sample: messy export -> report workbook. No real data.
import random,csv,datetime as dt,json,sys
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.chart import BarChart,Reference
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
OUT=sys.argv[1]; random.seed(1228)
P={"Large candle":(24,["Large candle","large candle ","Lg Candle","CANDLE LARGE"]),
"Small candle":(12,["Small candle","Sm candle","small  candle","Candle small"]),
"Gift box":(38,["Gift box","GIFT BOX","Giftbox"," Gift box"]),
"Room spray":(15,["Room spray","room spray","Spray (room)"]),
"Wax melts":(9,["Wax melts","wax melt","Wax Melts "])}
C=["Customer %02d"%i for i in range(1,41)]
def fd(d): return random.choice([d.isoformat(),d.strftime("%m/%d/%Y"),f"{d.month}/{d.day}/{d.year}",d.strftime("%d %b %Y")])
def fm(a):
    if a<0: return random.choice([f"-{-a:.2f}",f"(${-a:.2f})"])
    return random.choice([f"{a:.2f}",f"${a:,.2f}",f" {a:.2f} "])
rows=[];truth=defaultdict(float);prod=defaultdict(float);orders=defaultdict(set);n=1000;aside={"Repeat":0,"No date":0,"New product name":0,"No amount":0};ref=defaultdict(float)
base={7:44,8:50,9:47,10:63,11:82,12:0}
for m in range(7,12):
  for _ in range(base[m]):
    n+=1;d=dt.date(2026,m,random.randint(1,30));cu=random.choice(C)
    for pr in random.sample(list(P),random.choice([1,1,1,2])):
      q=random.choice([1,1,1,2,3]);a=q*P[pr][0]
      if random.random()<.04:a=-a
      r=[f"A-{n}",fd(d),random.choice([cu,cu.upper(),cu+" "]),random.choice(P[pr][1]),q,fm(a)]
      x=random.random()
      if x<.012: r[1]="";aside["No date"]+=1
      elif x<.022: r[5]="";aside["No amount"]+=1
      elif x<.032: r[3]="Mystery item";aside["New product name"]+=1
      else:
        truth[m]+=a;prod[m,pr]+=a;orders[m].add(n)
        if a<0:ref[m]+=a
        if random.random()<.04: rows.append(r);aside["Repeat"]+=1
      rows.append(r)
with open(OUT+"/messy_export_INVENTED.csv","w",newline="") as f:
  w=csv.writer(f);w.writerow(["Order","Date","Customer","Item","Qty","Amount"]);w.writerows(rows)
json.dump({"lines":len(rows),"net":truth,"ref":ref,"orders":{k:len(v) for k,v in orders.items()},"prod":{f"{a}|{b}":v for (a,b),v in prod.items()},"aside":aside},open(sys.argv[2],"w"))
N=1501
F="Arial";ink="1F2937";head=PatternFill("solid",fgColor="1F4E5F");soft=PatternFill("solid",fgColor="EAF2F5");yel=PatternFill("solid",fgColor="FFF9C4")
thin=Border(bottom=Side(style="thin",color="D5DEE3"))
wb=Workbook()
R=wb.active;R.title="Report"
H=wb.create_sheet("How to use");X=wb.create_sheet("Export");K=wb.create_sheet("Clean");A=wb.create_sheet("Set aside");M=wb.create_sheet("Names")
def c(ws,a,v=None,b=False,sz=10,col=ink,fill=None,nf=None,al=None,bd=None):
  x=ws[a]
  if v is not None:x.value=v
  x.font=Font(name=F,size=sz,bold=b,color=col)
  if fill:x.fill=fill
  if nf:x.number_format=nf
  if al:x.alignment=Alignment(horizontal=al,vertical="center",wrap_text=(al=="wrap") )if al!="wrap" else Alignment(wrap_text=True,vertical="top")
  if bd:x.border=bd
def hdr(ws,row,vals,cols="ABCDEFGHIJKL"):
  for i,v in enumerate(vals): c(ws,f"{cols[i]}{row}",v,True,10,"FFFFFF",head,al="left" if i==0 else "center")
# Export
hdr(X,1,["Order","Date","Customer","Item","Qty","Amount"])
for i,r in enumerate(rows,2):
  for j,v in enumerate(r): c(X,f"{'ABCDEF'[j]}{i}",v)
for a,w in zip("ABCDEF",(12,16,18,20,8,14)):X.column_dimensions[a].width=w
X.freeze_panes="A2"
# Names
hdr(M,1,["What the export says","What the report says"])
seen=set();i=2
for k,(p,vs) in P.items():
  for v in vs:
    t=" ".join(v.split())
    if t.lower() in seen:continue
    seen.add(t.lower());c(M,f"A{i}",t,col="0000FF");c(M,f"B{i}",k,col="0000FF");i+=1
for j in range(i,61):
  for a in "AB":c(M,f"{a}{j}",col="0000FF",fill=yel if j<i+5 else None)
M.column_dimensions["A"].width=M.column_dimensions["B"].width=26;M.freeze_panes="A2"
# Clean
hdr(K,1,["Order","Date","Month","Customer","Item","Qty","Amount","Match key","Status","New order","Aside no."])
for r in range(2,N+1):
  d=f"TRIM(Export!B{r})"
  f=[f'=TRIM(Export!A{r})',
  f'=IF(ISNUMBER(Export!B{r}),INT(Export!B{r}),IF({d}="","",IFERROR(IF(MID({d},5,1)="-",DATE(VALUE(LEFT({d},4)),VALUE(MID({d},6,2)),VALUE(MID({d},9,2))),IF(ISNUMBER(FIND("/",{d})),DATE(VALUE(RIGHT({d},4)),VALUE(LEFT({d},FIND("/",{d})-1)),VALUE(MID({d},FIND("/",{d})+1,FIND("/",{d},FIND("/",{d})+1)-FIND("/",{d})-1))),DATE(VALUE(RIGHT({d},4)),(SEARCH(MID({d},FIND(" ",{d})+1,3),"JanFebMarAprMayJunJulAugSepOctNovDec")+2)/3,VALUE(LEFT({d},FIND(" ",{d})-1))))),"")))',
  f'=IF(B{r}="","",DATE(YEAR(B{r}),MONTH(B{r}),1))',
  f'=PROPER(TRIM(Export!C{r}))',
  f'=IF(TRIM(Export!D{r})="","",IFERROR(INDEX(Names!$B$2:$B$60,MATCH(TRIM(Export!D{r}),Names!$A$2:$A$60,0)),""))',
  f'=IF(Export!E{r}="","",Export!E{r})',
  f'=IF(ISNUMBER(Export!F{r}),Export!F{r},IF(TRIM(Export!F{r})="","",IFERROR(IF(LEFT(TRIM(Export!F{r}),1)="(",-1,1)*VALUE(SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(TRIM(Export!F{r}),"$",""),",",""),"(",""),")","")),"")))',
  f'=IF(A{r}&B{r}&G{r}="","",A{r}&"|"&B{r}&"|"&TRIM(Export!D{r})&"|"&F{r}&"|"&G{r})',
  f'=IF(A{r}&Export!B{r}&Export!D{r}&Export!F{r}="","",IF(B{r}="","No date",IF(E{r}="","New product name",IF(G{r}="","No amount",IF(COUNTIF(H$2:H{r},H{r})>1,"Repeat","OK")))))',
  f'=IF(I{r}="OK",IF(COUNTIFS(A$2:A{r},A{r},I$2:I{r},"OK")=1,1,0),0)',
  f'=IF(OR(I{r}="",I{r}="OK"),0,COUNTIFS(I$2:I{r},"?*",I$2:I{r},"<>OK"))']
  for j,v in enumerate(f):
    c(K,f"{'ABCDEFGHIJK'[j]}{r}",v,nf={1:"yyyy-mm-dd",2:"mmm yyyy",6:"#,##0.00;(#,##0.00);-"}.get(j))
for a,w in zip("ABCDEFGHIJK",(11,12,11,16,16,7,12,40,18,10,10)):K.column_dimensions[a].width=w
K.freeze_panes="A2"
# Set aside
c(A,"A1","Lines that need your eyes",True,14);c(A,"A2",'="Not counted in the report: "&Report!$B$24&" lines. This page shows the first 100. Nothing was deleted."')
hdr(A,4,["Row in Export","Why","Order","Date as typed","Item as typed","Amount as typed"])
for r in range(5,105):
  k=r-4
  m=f"MATCH({k},Clean!$K$2:$K${N},0)"
  c(A,f"A{r}",f'=IFERROR({m}+1,"")',al="left")
  for a,s in zip("BCDEF",("Clean!$I","Export!$A","Export!$B","Export!$D","Export!$F")):
    col=s;L=col[-1];sh=col.split("!")[0]
    c(A,f"{a}{r}",f'=IF($A{r}="","",INDEX({sh}!${L}$2:${L}${N},$A{r}-1)&"")')
for a,w in zip("ABCDEF",(15,20,12,16,20,17)):A.column_dimensions[a].width=w
A.freeze_panes="A5"
# Report
R.sheet_view.showGridLines=False
for a,w in zip("ABCDEFG",(24,16,16,16,3,14,14)):R.column_dimensions[a].width=w
c(R,"A1","Monthly sales report",True,18);c(R,"A2","SAMPLE. Harbor Candle Shop is an invented business and every number is invented.",col="6B7280")
c(R,"A4","Pick a month (yellow)",True);c(R,"B4",dt.date(2026,11,1),True,12,"0000FF",yel,"mmm yyyy","center")
dv=DataValidation(type="list",formula1="$F$7:$F$12",allow_blank=False);R.add_data_validation(dv);dv.add("B4")
rng=lambda x:f"Clean!${x}$2:${x}${N}"
hdr(R,6,["","This month","Month before","Change"])
prev="DATE(YEAR($B$4),MONTH($B$4)-1,1)"
def two(row,name,f,nf,b=False):
  c(R,f"A{row}",name,b,bd=thin)
  c(R,f"B{row}",f("$B$4"),True,nf=nf,bd=thin);c(R,f"C{row}",f(prev),nf=nf,bd=thin)
  c(R,f"D{row}",f'=IF(C{row}=0,"n/a",B{row}/C{row}-1)',nf='+0%;-0%;0%',al="right",bd=thin)
money='$#,##0;($#,##0);-'
two(7,"Net sales",lambda m:f'=SUMIFS({rng("G")},{rng("C")},{m},{rng("I")},"OK")',money,True)
two(8,"Refunds",lambda m:f'=SUMIFS({rng("G")},{rng("C")},{m},{rng("I")},"OK",{rng("G")},"<0")',money)
two(9,"Orders",lambda m:f'=SUMIFS({rng("J")},{rng("C")},{m})',"#,##0")
c(R,"A10","Average order",bd=thin)
for a in "BC":c(R,f"{a}10",f"=IF({a}9=0,0,{a}7/{a}9)",a=="B",nf='$#,##0.00',bd=thin)
c(R,"D10",'=IF(C10=0,"n/a",B10/C10-1)',nf='+0%;-0%;0%',al="right",bd=thin)
hdr(R,12,["Item","This month","Month before","Change"])
for i,k in enumerate(P):
  two(13+i,k,lambda m,i=i:f'=SUMIFS({rng("G")},{rng("C")},{m},{rng("E")},$A{13+i},{rng("I")},"OK")',money)
c(R,"A18","Total",True)
for a in "BC":c(R,f"{a}18",f"=SUM({a}13:{a}17)",True,nf=money)
c(R,"D18",'=IF(C18=0,"n/a",B18/C18-1)',True,nf='+0%;-0%;0%',al="right")
hdr(R,21,["Can I trust it?",""])
c(R,"A22","Lines in the export");c(R,"B22",f'=COUNTIF({rng("I")},"?*")',nf="#,##0")
c(R,"A23","Lines counted");c(R,"B23",f'=COUNTIF({rng("I")},"OK")',nf="#,##0")
c(R,"A24","Lines set aside");c(R,"B24",f'=COUNTIF({rng("I")},"?*")-COUNTIF({rng("I")},"OK")',nf="#,##0")
c(R,"A25","Items add up to net sales");c(R,"B25",'=IF(ABS(B18-B7)<0.005,"Yes","No: check Names")',True)
c(R,"A26","Room left in the file");c(R,"B26",f'=IF(COUNTA(Export!A2:A3000)>{N-1},"Too many lines: ask for a bigger file","OK")',True)
hdr(R,6,["Month","Net sales"],"FG")
for i in range(6):
  r=7+i
  c(R,f"F{r}",dt.date(2026,7,1) if i==0 else f"=DATE(YEAR(F{r-1}),MONTH(F{r-1})+1,1)",nf="mmm yyyy",al="center",bd=thin,col="0000FF" if i==0 else ink,fill=yel if i==0 else None)
  c(R,f"G{r}",f'=SUMIFS({rng("G")},{rng("C")},F{r},{rng("I")},"OK")',nf=money,bd=thin)
c(R,"F13","First month (yellow) can be changed",sz=8,col="6B7280")
ch=BarChart();ch.type="col";ch.style=10;ch.title="Net sales by month ($)";ch.title.overlay=False;ch.legend=None;ch.roundedCorners=False
ch.add_data(Reference(R,min_col=7,min_row=7,max_row=12));ch.set_categories(Reference(R,min_col=6,min_row=7,max_row=12))
ch.series[0].graphicalProperties.solidFill="2C7A92";ch.gapWidth=60;ch.x_axis.delete=False;ch.y_axis.delete=False;ch.y_axis.number_format='$#,##0';ch.x_axis.number_format="mmm";ch.y_axis.majorGridlines.spPr=None
ch.width=19;ch.height=7;R.add_chart(ch,"A28")
R.page_setup.fitToWidth=1;R.page_setup.fitToHeight=1;R.sheet_properties.pageSetUpPr.fitToPage=True;R.print_area="A1:G43"
# How to
H.column_dimensions["A"].width=95
for i,t in enumerate(["How to use this file","1. Export your sales from your shop system with these six columns, in this order: Order, Date, Customer, Item, Qty, Amount.","2. On the Export page, delete the old lines under the headings and paste the new ones. Do not touch the Clean page.","3. On the Report page, pick the month in the yellow box. Done.","","Yellow boxes are the only things to change. Everything else is a formula.","A new item name shows up on 'Set aside'. Add it on the Names page and it counts from then on.","Example line for Names: 'Lg Candle' on the left, 'Large candle' on the right.","A brand new item also needs its own line in the item table on the Report page.","","Rules this sample uses (in a real job, you decide these):","- Two lines that are the same in every column count once. The second goes to 'Set aside'.","- A minus amount, or an amount in brackets, is a refund and is taken off sales.","- Dates like 11/03/2026 are read month first (US style).","- Lines with no date, no amount or an unknown item are not counted, and are never deleted.","- Room for 1,500 lines.","","All names and numbers in this sample are invented."],1):
  c(H,f"A{i}",t,i in(1,11),14 if i==1 else 10,al="wrap")
wb.save(OUT+"/Sample_Monthly_Report.xlsx")
