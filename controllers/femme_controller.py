from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.data import PLANTES, PRODUITS, RECETTES, PLANTES_IDX, dm
import datetime

femme_bp = Blueprint('femme', __name__)

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'femme':
            return redirect(url_for('auth.index'))
        return f(*args, **kwargs)
    return decorated

@femme_bp.route('/choix_palier')
@login_required
def choix_palier():
    return render_template('choix_palier.html', user=session['user'])

@femme_bp.route('/selection/<palier>')
@login_required
def selection(palier):
    elements = PLANTES if palier == 'plantes' else PRODUITS
    return render_template('selection.html', user=session['user'],
                           palier=palier, elements=elements)

@femme_bp.route('/saisie/<palier>/<code>')
@login_required
def saisie(palier, code):
    if palier == 'plantes':
        element = next((p for p in PLANTES if p['code']==code), None)
        questions = [
            {"id":"qp1","darija":f"شحال من غرام استعملتي من {element['nom_ar']}؟ قوليلي بالغرامات",
             "question_fr":"Quantité utilisée (g)","unite":"g","cle_audio":"question_utilise","qte_recette":None},
            # Q2 : récolte → unité KG (au lieu de g)
            {"id":"qp2","darija":f"شحال من كيلوغرام جمعتي من {element['nom_ar']} اليوم؟",
             "question_fr":"Quantité récoltée (kg)","unite":"kg","cle_audio":"question_recolte","qte_recette":None},
        ]
    else:
        element = next((p for p in PRODUITS if p['code']==code), None)
        recette = RECETTES.get(code, [])
        questions = []
        for c_ing, qte_rec in recette:
            pl = PLANTES_IDX.get(c_ing, {})
            questions.append({
                "id":f"ing_{c_ing}",
                "darija":f"شحال من غرام ديال {pl.get('nom_ar',c_ing)} خلطتي في {element['nom_ar']}؟ الوصفة كتقول {qte_rec} غرام",
                "question_fr":f"Ingrédient : {pl.get('nom_fr',c_ing)} (recette: {qte_rec}g)",
                "unite":"g","cle_audio":"question_ingredient","qte_recette":qte_rec,
                "ingredient_code":c_ing,"ingredient_ar":pl.get('nom_ar',c_ing),
                # NOUVEAU : on injecte les infos de la plante pour pouvoir afficher SA photo
                "element_override": {
                    "code": pl.get('code', c_ing),
                    "nom_ar": pl.get('nom_ar', c_ing),
                    "nom_fr": pl.get('nom_fr', c_ing),
                    "emoji": pl.get('emoji', '🌿'),
                }
            })
        questions.append({
            "id":"qte_produite",
            "darija":f"شحال وحدة درتي من {element['nom_ar']} اليوم؟ قوليلي العدد",
            "question_fr":f"Quantité produite ({element.get('conditionnement','')})",
            "unite":element.get('conditionnement','unité'),
            "cle_audio":"question_produit","qte_recette":None
        })

    session['questions'] = questions
    session['element'] = element
    session['palier'] = palier
    session['q_idx'] = 0
    return render_template('saisie.html', user=session['user'],
                           element=element, palier=palier,
                           questions=questions, q_idx=0)

@femme_bp.route('/api/sauvegarder', methods=['POST'])
@login_required
def sauvegarder():
    data = request.json
    saisie = {
        "date": datetime.datetime.now().isoformat(),
        "prenom_ar": session['user']['prenom_ar'],
        "prenom_fr": session['user']['prenom_fr'],
        "id_femme": session['user']['id'],
        "palier": data.get('palier'),
        "element_code": data.get('element_code'),
        "element_nom_ar": data.get('element_nom_ar'),
        "element_nom_fr": data.get('element_nom_fr'),
        "question_id": data.get('question_id'),
        "question_fr": data.get('question_fr'),
        "valeur": data.get('valeur'),
        "unite": data.get('unite','g'),
        "qte_recette": data.get('qte_recette'),
        "anomalie": data.get('anomalie', False),
        "mode": data.get('mode','manuel'),
    }
    dm.ajouter_saisie(saisie)
    saisies = session.get('saisies_session', [])
    saisies.append(saisie)
    session['saisies_session'] = saisies
    return jsonify({"ok": True})

@femme_bp.route('/fin_session')
@login_required
def fin_session():
    saisies = session.get('saisies_session', [])
    user = session['user']
    dm.log_connexion(user, "déconnexion")
    return render_template('fin_session.html', user=user, saisies=saisies)
