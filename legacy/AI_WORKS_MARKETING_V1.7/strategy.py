"""V1.1 additive storage and deterministic content calendar."""
from datetime import date, timedelta, datetime
from core import Store, CHANNELS, now

STATES=('기획 예정','제작 중','검토 완료','발행 완료','보류')
class MarketingStore(Store):
    def __init__(self,path=None):
        super().__init__(path) if path is not None else super().__init__()
        with self.connect() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS strategies(brand_id INTEGER PRIMARY KEY REFERENCES brands(id) ON DELETE RESTRICT, goal TEXT NOT NULL, pillars TEXT NOT NULL, kpi TEXT NOT NULL, updated TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS calendar(id INTEGER PRIMARY KEY, brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE RESTRICT, day TEXT NOT NULL, time TEXT NOT NULL, channel TEXT NOT NULL, topic TEXT NOT NULL, goal TEXT NOT NULL, status TEXT NOT NULL DEFAULT '기획 예정', plan_id INTEGER REFERENCES plans(id), UNIQUE(brand_id,day,time,channel,topic));''')
    def strategy(self,bid):
        rows=self.query('SELECT * FROM strategies WHERE brand_id=?',(bid,))
        return rows[0] if rows else None
    def save_strategy(self,bid,goal,pillars,kpi):
        if not all(x.strip() for x in (goal,pillars,kpi)):raise ValueError('목표, 콘텐츠 주제, KPI를 모두 입력하세요.')
        self.write('INSERT INTO strategies VALUES(?,?,?,?,?) ON CONFLICT(brand_id) DO UPDATE SET goal=excluded.goal,pillars=excluded.pillars,kpi=excluded.kpi,updated=excluded.updated',(bid,goal.strip(),pillars.strip(),kpi.strip(),now()))
    def calendar(self,bid,start,end):
        a=date.fromisoformat(start); b=date.fromisoformat(end)
        if a>b:raise ValueError('종료일은 시작일 이후여야 합니다.')
        return self.query('SELECT * FROM calendar WHERE brand_id=? AND day BETWEEN ? AND ? ORDER BY day,time,id',(bid,a.isoformat(),b.isoformat()))
    def generate_calendar(self,bid,start,days,channels,frequency,time):
        a=date.fromisoformat(start); time=datetime.strptime(time,'%H:%M').strftime('%H:%M')
        if days not in (7,30) or not 1<=frequency<=7 or not channels or any(ch not in CHANNELS for ch in channels):raise ValueError('기간, 채널, 주간 횟수를 확인하세요.')
        s=self.strategy(bid)
        if not s:raise ValueError('먼저 브랜드 전략을 저장하세요.')
        topics=[x.strip() for x in s['pillars'].splitlines() if x.strip()]
        count=0
        with self.connect() as c:
            for i in range(days):
                if i%7 not in {j*7//frequency for j in range(frequency)}:continue
                d=(a+timedelta(days=i)).isoformat()
                for ch in dict.fromkeys(channels):
                    topic=topics[i%len(topics)]
                    count+=c.execute('INSERT INTO calendar(brand_id,day,time,channel,topic,goal) VALUES(?,?,?,?,?,?) ON CONFLICT(brand_id,day,time,channel,topic) DO NOTHING',(bid,d,time,ch,topic,s['goal'])).rowcount
        return count
    def save_event(self,bid,day,time,ch,topic,goal,status,eid=None):
        day=date.fromisoformat(day).isoformat(); time=datetime.strptime(time,'%H:%M').strftime('%H:%M')
        if ch not in CHANNELS or status not in STATES or not topic.strip():raise ValueError('채널, 주제, 상태를 확인하세요.')
        args=(bid,day,time,ch,topic.strip(),goal.strip(),status)
        if eid is None:return self.write('INSERT INTO calendar(brand_id,day,time,channel,topic,goal,status) VALUES(?,?,?,?,?,?,?)',args)
        self.write('UPDATE calendar SET brand_id=?,day=?,time=?,channel=?,topic=?,goal=?,status=? WHERE id=? AND brand_id=?',args+(eid,bid)); return eid
    def delete_event(self,eid):self.write('DELETE FROM calendar WHERE id=?',(eid,))
