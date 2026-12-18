"""Private offline snapshot adapter. Python 3.10+."""
import os, json, time, urllib.request as http
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime,timezone
state=json.loads(Path("snapshot.json").read_text())
def stats():
    today=int(time.time()/86400)
    sales=[x for x in state['deals'] if x['stage']==3 and x['t']>today-30]
    return dict(revenue=sum(x['sum'] for x in sales),payments=len(sales),clients=len(state['clients']))
def post(url,body):
    request=http.Request(url,json.dumps(body).encode(),{'Content-Type':'application/json'})
    return json.load(http.urlopen(request,timeout=60))
class Api(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host")!="127.0.0.1:8787" or self.path!="/stats":
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.end_headers()
        self.wfile.write(json.dumps(stats()).encode())
def bot():
    token=os.environ["BOT_TOKEN"]
    chat=os.environ["CHAT_ID"]
    def call(method,**body):
        return post("https://api.telegram.org/bot"+token+"/"+method,body)["result"]
    offset=0
    while True:
        try:
            for update in call("getUpdates",offset=offset,timeout=25):
                offset=update["update_id"]+1
                m=update.get("message",{})
                if str(m.get("chat",{}).get("id"))!=chat or m["chat"]["type"]!="private":continue
                t=m.get("text","")
                if t.startswith("/lead ") and t[6:].strip():
                    with open("leads.jsonl","a") as f:f.write(json.dumps(t[6:160])+"\n")
                    reply="Заявка записана"
                elif t=="/debts":
                    reply="\n".join(state["clients"][x["c"]]["name"]+" · "+str(x["sum"]) for x in state["deals"] if x["stage"]==2 and x["due"]<int(time.time()/86400)) or "Нет долгов"
                else:
                    s=stats()
                    reply=f'30 дней · {s["payments"]} оплат на {s["revenue"]} ₽. /debts — долги, /lead Имя — заявка'
                call("sendMessage",chat_id=chat,text=reply[:4000])
        except Exception:
            print("Проверьте сеть и настройки бота")
            time.sleep(10)
if __name__=="__main__":
    import sys
    if "bot" in sys.argv:bot()
    elif "ai" in sys.argv:
        print(post("http://127.0.0.1:11434/api/generate",dict(model=os.environ["MODEL"],stream=False,prompt=str(stats())+" "+input("Запрос: ")))["response"])
    else: HTTPServer(("127.0.0.1",8787),Api).serve_forever()
