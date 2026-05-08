from flask import Blueprint, render_template, request, session, redirect, url_for
from models.data import FEMMES, DIRECTRICE, dm

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def index():
    return render_template('accueil.html')

@auth_bp.route('/login_femme', methods=['POST'])
def login_femme():
    femme_id = request.form.get('femme_id')
    femme = next((f for f in FEMMES if f['id'] == femme_id), None)
    if femme:
        session['user'] = femme
        session['role'] = 'femme'
        session['saisies_session'] = []
        dm.log_connexion(femme, "connexion")
        return redirect(url_for('femme.choix_palier'))
    return redirect(url_for('auth.index'))

@auth_bp.route('/login_directrice', methods=['POST'])
def login_directrice():
    pwd = request.form.get('password')
    if pwd == DIRECTRICE['password']:
        session['user'] = DIRECTRICE
        session['role'] = 'directrice'
        dm.log_connexion(DIRECTRICE, "connexion directrice")
        return redirect(url_for('directrice.dashboard'))
    return redirect(url_for('auth.index'))

@auth_bp.route('/logout')
def logout():
    if 'user' in session:
        dm.log_connexion(session['user'], "déconnexion")
    session.clear()
    return redirect(url_for('auth.index'))
