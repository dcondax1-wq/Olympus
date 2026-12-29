import json,sys
from openpyxl import load_workbook
t=json.load(open(sys.argv[2]));w=load_workbook(sys.argv[1],data_only=True);R=w["Report"]
bad=0
def eq(n,a,b):
  global bad
  if abs((a or 0)-b)>.005:bad+=1;print("DIFF",n,a,b)
for i in range(6):eq(f"m{i+7}",R[f"G{7+i}"].value,t["net"].get(str(i+7),0))
for col,m in(("B","11"),("C","10")):
  eq("ref",R[col+"8"].value,t["ref"].get(m,0));eq("ord",R[col+"9"].value,t["orders"][m])
  for r in range(13,18):eq(R[f"A{r}"].value,R[f"{col}{r}"].value,t["prod"].get(m+"|"+R[f"A{r}"].value,0))
eq("lines",R["B22"].value,t["lines"]);eq("aside",R["B24"].value,sum(t["aside"].values()))
from collections import Counter
print(Counter(x.value for x in w["Clean"]["I"][1:] if x.value),t["aside"],"bad",bad)
for r in R.iter_rows(min_row=4,max_row=26,values_only=True):print(r)
for r in list(w["Set aside"].iter_rows(min_row=4,max_row=8,values_only=True)):print(r)
