"""A made-up busy week (12-28 to 01-03) for the planner tests. Nothing in it is his."""
import json
W=["2026-12-28","2026-12-29","2026-12-30","2026-12-31","2027-01-01","2027-01-02","2027-01-03"]
T=[
 dict(id="t1",text="Send the Harbor Dental proposal",due=W[0],prio=1,est=45,created=1,tags=["web"],goal="g2",project="p1"),
 dict(id="t2",text="Call mom",due=W[0],time="17:30",est=20,created=2),
 dict(id="t3",text="Build the gym demo homepage",due=W[1],prio=1,est=120,energy="high",created=3,project="p1"),
 dict(id="t4",text="Groceries",status="today",est=40,energy="low",created=4),
 dict(id="t5",text="Renew car insurance",due="2026-12-26",prio=2,est=30,created=5),
 dict(id="t6",text="Book the dentist",status="inbox",created=6),
 dict(id="t7",text="Read 20 pages",due=W[0],est=30,created=7,energy="low"),
 dict(id="t8",text="Check the keep-alive trades went in",due=W[0],time="10:15",est=10,created=8,prio=2),
 dict(id="t9",text="Write 5 follow-up messages",due=W[2],est=50,prio=2,created=9,goal="g2"),
 dict(id="t10",text="Year-end money review",due=W[3],est=60,prio=2,created=10,goal="g3"),
 dict(id="t11",text="Set January targets",due=W[4],est=45,created=11,goal="g1"),
 dict(id="t12",text="Clean the car",due=W[5],est=45,created=12),
 dict(id="t13",text="Learn invoice basics",status="someday",created=13),
 dict(id="t14",text="Old idea: podcast",status="someday",created=14),
 dict(id="t15",text="Paid the phone bill",done=True,doneAt=1798300000000,created=15)]
E=[]
for i,d in enumerate(W):
  if i in (0,2,3): E.append(dict(id=f"w{i}",title="Work shift",cal="work",day=d,start="09:00",end="13:00",repeat="none"))
E+=[dict(id="e1",title="Gym",cal="fitness",day=W[0],start="07:00",end="08:00",repeat="weekdays"),
 dict(id="e2",title="Site call: Harbor Dental",cal="business",day=W[0],start="15:00",end="15:30",repeat="none",loc="Zoom"),
 dict(id="e3",title="Dinner with Sam",cal="personal",day=W[2],start="19:00",end="21:00",repeat="none"),
 dict(id="e4",title="New Year's Eve",cal="personal",day=W[3],start="20:00",end="23:59",repeat="none"),
 dict(id="e5",title="Plan the week",cal="focus",day=W[6],start="18:00",end="18:45",repeat="weekly")]
G=[dict(id="g1",title="$5,000 a month from websites",level="year",deadline="2027-12-31",metric="number",target="5000",now=0),
 dict(id="g2",title="First 5 website clients",level="quarter",parent="g1",deadline="2027-03-31"),
 dict(id="g3",title="Save $3,000",level="quarter",deadline="2027-03-31"),
 dict(id="g4",title="Send 10 proposals",level="month",parent="g2",deadline="2027-01-31"),
 dict(id="g5",title="3 proposals out",level="week",parent="g4",deadline=W[6])]
H=[dict(id=f"h{i}",name=n,created="2026-12-01") for i,n in enumerate(["Gym","Read","Water","No phone in bed"])]
import datetime as D
L={}
for i in range(26):
  d=(D.date(2026,12,2)+D.timedelta(i)).isoformat()
  L[d]={f"h{j}":1 for j in range(4) if (i*7+j*3)%5>j%3}
ST=dict(events=E,goals=G,habits=H,habitLog=L,projects=[dict(id="p1",name="Harbor Dental site",status="active",deadline="2027-01-15")],
 notes=[dict(id="n1",title="Pricing idea",text="Offer the 3-page plan first",day=W[0])],
 weeks={W[0]:dict(priorities=[dict(text="Send 3 proposals",done=False),dict(text="Finish the gym demo",done=False),dict(text="Gym 4 times",done=False)])},
 wins=[dict(id="v1",day="2026-12-26",text="Finished the first demo site",kind="business")],
 waiting=[dict(id="q1",text="Logo files",who="Harbor Dental",since="2026-12-23",due=W[2])],
 prefs=dict(wake="06:30",sleep="22:30",daySet=True,peak="morning"))
SAVE={"ren.planner.tasks":json.dumps(T),"ren.planner.v2":json.dumps(ST)}
for _i, _t in enumerate(T):   # written over the last two weeks (not in 1970: Goal roads counts from the first task)
    _t["created"] = 1797000000000 + _i * 7000000
SAVE["ren.planner.tasks"] = json.dumps(T)
