"""MODEL — Données et DataManager"""
import json, os, datetime

FEMMES = [
    {"id":"F01","prenom_ar":"فاطمة","prenom_fr":"Fatima"},
    {"id":"F02","prenom_ar":"خديجة","prenom_fr":"Khadija"},
    {"id":"F03","prenom_ar":"عائشة","prenom_fr":"Aicha"},
    {"id":"F04","prenom_ar":"نعيمة","prenom_fr":"Naima"},
    {"id":"F05","prenom_ar":"سميرة","prenom_fr":"Samira"},
    {"id":"F06","prenom_ar":"لطيفة","prenom_fr":"Latifa"},
    {"id":"F07","prenom_ar":"مريم","prenom_fr":"Maryam"},
    {"id":"F08","prenom_ar":"زهرة","prenom_fr":"Zahra"},
    {"id":"F09","prenom_ar":"رقية","prenom_fr":"Rokia"},
    {"id":"F10","prenom_ar":"حليمة","prenom_fr":"Halima"},
    {"id":"F11","prenom_ar":"أمينة","prenom_fr":"Amina"},
]
DIRECTRICE = {"id":"D01","prenom_ar":"زكية","prenom_fr":"Zakia","password":"zakia123"}

PLANTES = [
    {"code":"P001","nom_fr":"Basilic (Reyhane)","nom_ar":"الريحان","emoji":"🌿","unite":"g"},
    {"code":"P002","nom_fr":"Absinthe (Chih)","nom_ar":"الشيح","emoji":"🌱","unite":"g"},
    {"code":"P003","nom_fr":"Lavande (Khzama)","nom_ar":"الخزامة","emoji":"💜","unite":"g"},
    {"code":"P004","nom_fr":"Rose de pays","nom_ar":"الورد البلدي","emoji":"🌹","unite":"g"},
    {"code":"P005","nom_fr":"Camomille (Babounj)","nom_ar":"البابونج","emoji":"🌼","unite":"g"},
    {"code":"P006","nom_fr":"Atarsha","nom_ar":"العطرشة","emoji":"🌿","unite":"g"},
    {"code":"P007","nom_fr":"Henné (Hnna)","nom_ar":"الحناء","emoji":"🍃","unite":"g"},
    {"code":"P008","nom_fr":"Écorce grenade","nom_ar":"قشور الرمان","emoji":"🍊","unite":"g"},
    {"code":"P009","nom_fr":"Feuilles jujubier","nom_ar":"ورق السدر","emoji":"🌳","unite":"g"},
    {"code":"P010","nom_fr":"Genévrier (Araar)","nom_ar":"العرعار","emoji":"🌲","unite":"g"},
    {"code":"P011","nom_fr":"Sauge (Salmiya)","nom_ar":"السالمية","emoji":"🌿","unite":"g"},
    {"code":"P012","nom_fr":"Romarin","nom_ar":"إكليل الجبل","emoji":"🌿","unite":"g"},
    {"code":"P013","nom_fr":"Thym (Zaitra)","nom_ar":"الزعيترة","emoji":"🌿","unite":"g"},
    {"code":"P014","nom_fr":"Dbagh","nom_ar":"الدباغ","emoji":"🌱","unite":"g"},
    {"code":"P015","nom_fr":"Argile naturelle","nom_ar":"الطين الطبيعي","emoji":"🪨","unite":"g"},
    {"code":"P016","nom_fr":"Argile blanche","nom_ar":"الطين الأبيض","emoji":"⬜","unite":"g"},
    {"code":"P017","nom_fr":"Fenugrec (Hlba)","nom_ar":"الحلبة","emoji":"🌾","unite":"g"},
    {"code":"P018","nom_fr":"Fèves (Ful)","nom_ar":"الفول","emoji":"🫘","unite":"g"},
    {"code":"P019","nom_fr":"Belaamam","nom_ar":"بلعمام","emoji":"🌿","unite":"g"},
    {"code":"P020","nom_fr":"Avocado","nom_ar":"الأفوكا","emoji":"🥑","unite":"g"},
    {"code":"P021","nom_fr":"Racines roseau","nom_ar":"جدور القصب","emoji":"🌾","unite":"g"},
]
PLANTES_IDX = {p["code"]: p for p in PLANTES}

PRODUITS = [
    {"code":"PF001","nom_fr":"Tabrima","nom_ar":"التبريمة","emoji":"📦","conditionnement":"Boîte 60g"},
    {"code":"PF002","nom_fr":"Ghassoul Cheveux","nom_ar":"غاسول الشعر","emoji":"💆","conditionnement":"Boîte 100g"},
    {"code":"PF003","nom_fr":"Ghassoul Visage","nom_ar":"غاسول الوجه","emoji":"✨","conditionnement":"Boîte 60g"},
    {"code":"PF004","nom_fr":"Ghassoul Corps","nom_ar":"غاسول الجسم","emoji":"🧴","conditionnement":"Boîte 100g"},
    {"code":"PF005","nom_fr":"Khilta Cheveux","nom_ar":"خلطة الشعر","emoji":"🌿","conditionnement":"Sachet"},
]
PRODUITS_IDX = {p["code"]: p for p in PRODUITS}

RECETTES = {
    "PF001":[("P001",100),("P002",100),("P003",100),("P004",50),("P005",100),("P006",100),("P007",100),("P008",50),("P009",100),("P010",100),("P011",100)],
    "PF002":[("P015",3500),("P001",50),("P012",100),("P010",50),("P009",100),("P013",40),("P014",50),("P004",20),("P003",100)],
    "PF003":[("P016",750),("P017",100),("P018",100),("P008",50),("P019",20)],
    "PF004":[("P015",3500),("P010",50),("P009",100),("P003",50),("P011",50),("P004",20),("P013",50),("P008",100)],
    "PF005":[("P010",100),("P012",100),("P001",100),("P009",100),("P013",100),("P020",100),("P014",50),("P021",100),("P004",50)],
}

DATA_FILE = "collectra_data.json"

class DataManager:
    def __init__(self):
        self._f = DATA_FILE
        self._d = self._load()

    def _load(self):
        if os.path.exists(self._f):
            try:
                with open(self._f,"r",encoding="utf-8") as f:
                    d = json.load(f)
                    for k in ["saisies","connexions"]:
                        if k not in d: d[k]=[]
                    return d
            except: pass
        return {"saisies":[],"connexions":[]}

    def _save(self):
        with open(self._f,"w",encoding="utf-8") as f:
            json.dump(self._d,f,ensure_ascii=False,indent=2)

    def log_connexion(self, user, action="connexion"):
        self._d["connexions"].append({
            "date": datetime.datetime.now().isoformat(),
            "prenom_ar": user.get("prenom_ar",""),
            "prenom_fr": user.get("prenom_fr",""),
            "id": user.get("id",""),
            "action": action
        })
        self._save()

    def ajouter_saisie(self, s):
        self._d["saisies"].append(s)
        self._save()

    def get_toutes_saisies(self):
        return list(self._d.get("saisies",[]))

    def get_saisies_du_jour(self):
        today = datetime.date.today().isoformat()
        return [s for s in self._d["saisies"] if s.get("date","")[:10]==today]

    def get_connexions(self):
        return list(self._d.get("connexions",[]))

    def get_anomalies_jour(self):
        today = datetime.date.today().isoformat()
        return [s for s in self._d["saisies"] if s.get("anomalie") and s.get("date","")[:10]==today]

dm = DataManager()
